#!/usr/bin/env python3
"""Pre-registered analysis (docs/EXPERIMENT_PREREGISTRATION.md §5-§7, amendment 1).
Reads results/raw/{main,followup}.jsonl + results/raw/hist/*, writes results/processed/*.
usage: analyze.py [PHASE ...]   (default: main)"""
import json, pathlib, sys
import numpy as np, pandas as pd
from scipy import stats
import histlib as hl

SI = pathlib.Path(__file__).resolve().parents[1]
RAW, OUT = SI / "results/raw", SI / "results/processed"
OUT.mkdir(parents=True, exist_ok=True)
QS = [0.5, 0.75, 0.9, 0.95, 0.98, 0.99, 0.995, 0.998, 0.999]
SIB = {"A_isolated": "isolated", "B_reference": "none", "C_independent": "none", "D_sequential": "E",
       "E_joint": "E", "F1_sibling_M": "M", "F2_sibling_P": "P"}
ORDER = list(SIB)
U_LO, U_HI = -600, 4000  # offset window (ticks from the run median) of the A difference function


def survival(h, ov, T):
    return (h[int(T):].sum() + ov) if T < len(h) else ov


def run_stats(rec, mA=None):
    name = rec["name"]
    meta, H, OV, hdr = hl.load(RAW / "hist" / name)
    h = H.sum(0).astype(np.float64)
    ov = OV.sum(0)[:, 0]
    n = h.sum(1) + ov
    pool = h.sum(0)
    med = hl.quantile(pool, ov.sum(), 0.5)
    s = 1.0 if (mA is None or rec["cond"] == "A_isolated") else med / mA
    r = dict(name=name, cond=rec["cond"], test=rec["test"], run=rec["run"], sibling=SIB[rec["cond"]],
             valid=bool(rec.get("status") == "ok" and rec.get("all_ok") and not rec.get("violations") and rec.get("fetched")),
             mon_cross=(rec.get("isolation") or {}).get("n_cross_domain"),
             mon_aff=(rec.get("isolation") or {}).get("n_affinity_violations"),
             mapping=json.dumps(rec.get("mapping")), n0=n[0], n1=n[1], N=n.sum(), median=med, scale=s,
             seconds=meta["seconds"], nivcsw=meta["nivcsw"],
             freq_mhz=np.mean([c["freq_khz"] for c in meta["chunks"] if c["freq_khz"] > 0]) / 1000)
    # E1/E2 exceedance curve
    for q in QS:
        T = hl.threshold(pool, ov.sum(), q)
        e0, e1 = survival(h[0], ov[0], T) / n[0], survival(h[1], ov[1], T) / n[1]
        pp = (e0 * n[0] + e1 * n[1]) / n.sum()
        se = np.sqrt(pp * (1 - pp) * (1 / n[0] + 1 / n[1]))
        k = f"{q * 1000:g}"
        r.update({f"T_{k}": T, f"P0_{k}": e0, f"P1_{k}": e1, f"dP_{k}": e1 - e0, f"z_{k}": (e1 - e0) / se,
                  f"se_{k}": se, f"RR_{k}": e1 / e0 if e0 > 0 else np.nan})
    # chunk-based SE of dP99 (threshold fixed at the run level)
    T99 = r["T_990"]
    dpk = [survival(H[c, 1].astype(float), OV[c, 1, 0], T99) / max(1, H[c, 1].sum() + OV[c, 1, 0])
           - survival(H[c, 0].astype(float), OV[c, 0, 0], T99) / max(1, H[c, 0].sum() + OV[c, 0, 0])
           for c in range(len(H)) if H[c].sum() > 0]
    r["se99_chunk"] = np.std(dpk, ddof=1) / np.sqrt(len(dpk)) if len(dpk) > 2 else np.nan
    r["se99_used"] = np.nanmax([r["se_990"], r["se99_chunk"]])
    r["z99_used"] = r["dP_990"] / r["se99_used"]
    # E3 scaled slow-event band
    a, b = int(round(med + 150 * s)), int(round(med + 700 * s))
    p0, p1 = h[0, a:b].sum() / n[0], h[1, a:b].sum() / n[1]
    pp = (p0 * n[0] + p1 * n[1]) / n.sum()
    seb = np.sqrt(pp * (1 - pp) * (1 / n[0] + 1 / n[1]))
    bk = [H[c, 1, a:b].sum() / max(1, H[c, 1].sum() + OV[c, 1, 0]) - H[c, 0, a:b].sum() / max(1, H[c, 0].sum() + OV[c, 0, 0])
          for c in range(len(H)) if H[c].sum() > 0]
    sebk = np.std(bk, ddof=1) / np.sqrt(len(bk)) if len(bk) > 2 else np.nan
    seb_used = np.nanmax([seb, sebk])
    r.update(band_lo=a, band_hi=b, band_P0=p0, band_P1=p1, band_dP=p1 - p0, band_RR=p1 / p0 if p0 else np.nan,
             band_z=(p1 - p0) / seb_used, band_se=seb_used, band_se_binom=seb, band_se_chunk=sebk)
    # E4 conventional dudect
    tall = np.array([abs(x[2]) for x in meta["t_all"]])
    r.update(dudect_max_t=tall.max(), dudect_idx=int(tall.argmax()), dudect_raw_t=tall[0], dudect_second_order_t=tall[-1])
    ch = meta["chunks"]
    r["dudect_max_t_5M"] = next((c["max_t"] for c in ch if c["n"] >= 5e6), np.nan)
    # E5 KS
    c0 = np.cumsum(h[0]) / n[0]
    c1 = np.cumsum(h[1]) / n[1]
    r["ks_D"] = np.abs(c1 - c0).max()
    # variability
    q1, q3 = hl.quantile(pool, ov.sum(), 0.25), hl.quantile(pool, ov.sum(), 0.75)
    w = hl.welch(h[0], h[1], below=T99)
    mom = hl.moments(pool, None)
    r.update(IQR=q3 - q1, sd_crop99=(w["sd0"] + w["sd1"]) / 2, overflow_rate=ov.sum() / n.sum(),
             tail_base=r["band_P0"], P_above_med150=survival(pool, ov.sum(), int(med + 150 * s)) / n.sum(),
             cv_raw=np.sqrt(((pool * (np.arange(len(pool)) - mom[1]) ** 2).sum() + 0) / pool.sum()) / mom[1],
             chunk_median_sd=np.std([hl.quantile(H[c].sum(0), 0, 0.5) for c in range(len(H)) if H[c].sum() > 0], ddof=1))
    mad_c = np.cumsum(np.bincount(np.abs(np.arange(len(pool)) - int(med)), weights=pool))
    r["MAD"] = float(np.searchsorted(mad_c, 0.5 * mad_c[-1]))
    return r, h, ov, n, med, H, OV, hdr


def diff_function(A):
    """Signed class-difference density of A's pt runs on offsets u = v - median (pooled over runs)."""
    u = np.arange(U_LO, U_HI)
    acc = np.zeros(len(u))
    for (h, ov, n, med) in A:
        idx = (int(med) + u).clip(0, h.shape[1] - 1)
        acc += h[1, idx] / n[1] - h[0, idx] / n[0]
    return u, acc / len(A)


def predict(u, d, h0, ov0, n0, med, s, T_lo, T_hi=None):
    """H-B predicted dP in [T_lo, T_hi) for the four variants (shift/conv x s=1/s)."""
    out = {}
    c = np.concatenate([[0], np.cumsum(h0)])  # c[x] = count below x
    tot = n0

    def frac_ge(x):  # P(X0_c >= x) with x array, overflow counted above everything
        x = np.clip(np.floor(x).astype(int), 0, len(h0))
        return (tot - c[x]) / tot
    for sc in ("unscaled", "scaled"):
        ss = 1.0 if sc == "unscaled" else s
        pos = med + ss * u
        inb = (pos >= T_lo) & ((pos < T_hi) if T_hi is not None else True)
        out[f"shift_{sc}"] = float((d * inb).sum())
        # noise smear: event at offset ss*u lands at X0_c - med + med + ss*u  ->  X = X0_c + ss*u
        p = frac_ge(T_lo - ss * u) - (frac_ge(T_hi - ss * u) if T_hi is not None else 0)
        out[f"conv_{sc}"] = float((d * p).sum())
    return out


def blocked(name):
    meta, H, OV, hdr = hl.load(RAW / "hist" / name)
    cls = hdr[:, 2]
    pool = H.sum((0, 1))
    T = hl.threshold(pool, OV[:, :, 0].sum(), 0.99)
    bm = np.array([hl.moments(H[k, cls[k]], T)[1] for k in range(len(cls))])
    x0, x1 = bm[cls == 0], bm[cls == 1]
    t = stats.ttest_ind(x1, x0, equal_var=False).statistic
    rng = np.random.default_rng(1)
    obs = abs(x1.mean() - x0.mean())
    perm = [abs(bm[p == 1].mean() - bm[p == 0].mean()) for p in (rng.permutation(cls) for _ in range(10000))]
    fq = np.array([c["freq_khz"] for c in meta["chunks"]]) / 1000
    return dict(name=name, batches=len(cls), n_c0=int((cls == 0).sum()), n_c1=int((cls == 1).sum()),
                mean_c0=x0.mean(), mean_c1=x1.mean(), diff=x1.mean() - x0.mean(), batch_sd=bm.std(ddof=1),
                welch_t=t, perm_p=(np.sum(np.array(perm) >= obs) + 1) / 10001,
                freq_c0=fq[cls == 0].mean(), freq_c1=fq[cls == 1].mean())


def ci(x):
    x = np.asarray(x, float)
    x = x[~np.isnan(x)]
    if len(x) < 2:
        return (np.nan, np.nan, np.nan)
    m, se = x.mean(), x.std(ddof=1) / np.sqrt(len(x))
    h = stats.t.ppf(0.975, len(x) - 1) * se
    return m, m - h, m + h


def main():
    phases = sys.argv[1:] or ["main"]
    recs = [json.loads(l) for ph in phases for l in open(RAW / f"{ph}.jsonl")]
    recs = [r for r in recs if r.get("fetched") and (RAW / "hist" / f"{r['name']}.json").exists()]
    # reference median of A (pt runs)
    first = [run_stats(r) for r in recs if r["cond"] == "A_isolated" and r["test"] == "pt" and r["name"].endswith("_30M")]  # main-campaign 64 B reference only
    mA = float(np.mean([x[0]["median"] for x in first]))
    u, dA = diff_function([(x[1], x[2], x[3], x[4]) for x in first])
    np.save(OUT / "A_pt_difference_function.npy", np.vstack([u, dA]))
    rows, blk = [], []
    for r in recs:
        if r["test"] == "blk":
            b = blocked(r["name"])
            b.update(cond=r["cond"], run=r["run"], valid=r.get("status") == "ok" and r.get("all_ok") and not r.get("violations"))
            blk.append(b)
            continue
        st, h, ov, n, med, H, OV, hdr = run_stats(r, mA)
        if r["test"] in ("pt", "key", "ptz", "null", "cal"):
            pr = predict(u, dA, h[0], ov[0], n[0], med, st["scale"], st["T_990"])
            pb = predict(u, dA, h[0], ov[0], n[0], med, st["scale"], st["band_lo"], st["band_hi"])
            st.update({f"pred99_{k}": v for k, v in pr.items()}, **{f"predband_{k}": v for k, v in pb.items()})
            st["pred99_min"], st["pred99_max"] = min(pr.values()), max(pr.values())
            st["predband_min"], st["predband_max"] = min(pb.values()), max(pb.values())
            st["z99_pred_min"] = st["pred99_min"] / st["se99_used"]
            st["below_all_pred_3se"] = st["dP_990"] < st["pred99_min"] - 3 * st["se99_used"]
            st["within_3se_any_pred"] = any(abs(st["dP_990"] - v) <= 3 * st["se99_used"] for v in pr.values())
            st["zband_pred_min"] = st["predband_min"] / st["band_se"]
            st["band_below_all_pred_3se"] = st["band_dP"] < st["predband_min"] - 3 * st["band_se"]
            st["band_within_3se_any_pred"] = any(abs(st["band_dP"] - v) <= 3 * st["band_se"] for v in pb.values())
        rows.append(st)
    df = pd.DataFrame(rows).sort_values(["test", "cond", "run"])
    df.to_csv(OUT / "runs.csv", index=False)
    if blk:
        pd.DataFrame(blk).sort_values(["cond", "run"]).to_csv(OUT / "blocked.csv", index=False)
    # condition level
    out = []
    A = df[(df.test == "pt") & (df.cond == "A_isolated")].set_index("run")
    for (test, cond), g in df.groupby(["test", "cond"]):
        g = g[g.valid]
        m, lo, hi = ci(g.dP_990)
        bm, blo, bhi = ci(g.band_dP)
        row = dict(test=test, cond=cond, sibling=SIB[cond], runs=len(g), dP99=m, dP99_lo=lo, dP99_hi=hi,
                   RR99=g.RR_990.mean(), z99_median=g.z99_used.median(), runs_z99_gt3=int((g.z99_used > 3).sum()),
                   band_dP=bm, band_lo=blo, band_hi=bhi, band_RR=g.band_RR.mean(),
                   dudect_max_t_median=g.dudect_max_t.median(), dudect_detect=int((g.dudect_max_t > 10).sum()),
                   dudect_t5M_median=g.dudect_max_t_5M.median(),
                   median_ticks=g["median"].mean(), IQR=g.IQR.mean(), MAD=g.MAD.mean(), sd_crop99=g.sd_crop99.mean(),
                   tail_base=g.tail_base.mean(), overflow_rate=g.overflow_rate.mean(), chunk_median_sd=g.chunk_median_sd.mean(),
                   se99=g.se99_used.mean(), ks_D=g.ks_D.mean(), freq_mhz=g.freq_mhz.mean(),
                   sign_agree=int(max((g.dP_990 > 0).sum(), (g.dP_990 < 0).sum())),
                   mon_viol=int(g.mon_cross.fillna(0).sum() + g.mon_aff.fillna(0).sum()))
        if "pred99_min" in g:
            row.update(pred99_min=g.pred99_min.mean(), pred99_max=g.pred99_max.mean(),
                       predband_min=g.predband_min.mean(), predband_max=g.predband_max.mean(),
                       runs_below_all_pred=int(g.below_all_pred_3se.sum()), runs_within_any_pred=int(g.within_3se_any_pred.sum()),
                       z99_pred_min_median=g.z99_pred_min.median(), zband_pred_min_median=g.zband_pred_min.median(),
                       band_runs_below_all_pred=int(g.band_below_all_pred_3se.sum()),
                       band_runs_within_any_pred=int(g.band_within_3se_any_pred.sum()), band_z_median=g.band_z.median())
        if test == "pt" and cond != "A_isolated":
            pa = g.set_index("run").dP_990 - A.dP_990
            row["paired_diff"], row["paired_lo"], row["paired_hi"] = ci(pa.dropna())
            pb_ = g.set_index("run").band_dP - A.band_dP
            row["paired_band_diff"], row["paired_band_lo"], row["paired_band_hi"] = ci(pb_.dropna())
        out.append(row)
    cd = pd.DataFrame(out)
    cd["o"] = cd.cond.map(ORDER.index)
    cd = cd.sort_values(["test", "o"]).drop(columns="o")
    # decision rules (pt; key uses rules 1 and 6)
    ctrl = {(t, c): g for (t, c), g in df.groupby(["test", "cond"])}
    verdicts = []
    for x in cd.itertuples():
        if x.test not in ("pt", "key"):
            continue
        n = x.runs
        need = 3 if n >= 5 else 2
        present = (x.dP99_lo > 0 or x.dP99_hi < 0) and x.runs_z99_gt3 >= need
        conv = "detected" if x.dudect_detect >= need else "not detected"
        hc = []
        nl = ctrl.get(("null", x.cond))
        if nl is not None and (((nl.z99_used > 3).sum() >= 2) or ((nl.dudect_max_t > 10).sum() >= 2)):
            hc.append("null control fires")
        if x.sign_agree <= 3 and n >= 5:
            hc.append("sign inconsistent across runs")
        cl = ctrl.get(("cal", x.cond))
        if cl is not None and (cl.dudect_max_t <= 10).sum() >= 2:
            hc.append("cal control not detected")
        A_row = cd[(cd.test == x.test) & (cd.cond == "A_isolated")].iloc[0]
        if x.cond == "A_isolated":
            v, disc = "reference condition", ""
        else:  # amendment 2: only discriminating estimands decide H-A vs H-B
            est = {"dP99": (x.z99_pred_min_median, x.paired_lo, x.paired_hi, x.runs_below_all_pred, x.runs_within_any_pred),
                   "band": (x.zband_pred_min_median, x.paired_band_lo, x.paired_band_hi, x.band_runs_below_all_pred, x.band_runs_within_any_pred)}
            D = {k: e for k, e in est.items() if e[0] >= 3}
            excl0 = lambda e: bool(e[1] > 0 or e[2] < 0)                   # NaN CI -> False
            incl0 = lambda e: bool(not np.isnan(e[1]) and e[1] <= 0 <= e[2])  # NaN CI -> False
            disc = ",".join(D) or "none"
            ha = any(excl0(e) and e[3] >= need for e in D.values())
            noise_higher = x.tail_base > A_row.tail_base or x.sd_crop99 > A_row.sd_crop99
            lower = x.dudect_max_t_median < A_row.dudect_max_t_median or x.z99_median < A_row.z99_median
            hb = bool(D) and all(incl0(e) or e[4] >= need for e in D.values()) and lower and noise_higher
            v = ("unresolved: no estimand has power to discriminate" if not D else
                 "H-A supported" if ha else "H-B supported" if hb else "unresolved")
        verdicts.append(dict(test=x.test, cond=x.cond, sibling=x.sibling, effect_present=present,
                             conventional=conv, verdict=v, discriminating=disc, artifact_flags="; ".join(hc) or "none"))
    vd = pd.DataFrame(verdicts)
    cd.to_csv(OUT / "conditions.csv", index=False)
    vd.to_csv(OUT / "verdicts.csv", index=False)
    with open(OUT / "tables.md", "w") as f:
        f.write(f"Reference median of A (pt runs): {mA:.1f} ticks\n\n")
        for test in cd.test.unique():
            g = cd[cd.test == test]
            f.write(f"### test `{test}` (30 M per run)\n\n| condition | sibling | runs | dP99 x1e3 [95% CI] | RR99 | median z99 | runs z99>3 | "
                    "H-B pred. dP99 x1e3 [min, max] | band dP x1e3 [CI] | band RR | dudect max|t| median (detect >10) | dudect |t| at 5 M | "
                    "median ticks | MAD | SD (99% crop) | tail base rate | se99 x1e3 | freq MHz |\n|" + "---|" * 18 + "\n")
            for x in g.itertuples():
                pr = f"[{x.pred99_min * 1e3:.2f}, {x.pred99_max * 1e3:.2f}]" if hasattr(x, "pred99_min") and not pd.isna(x.pred99_min) else ""
                f.write(f"| {x.cond} | {x.sibling} | {x.runs} | {x.dP99 * 1e3:+.2f} [{x.dP99_lo * 1e3:+.2f}, {x.dP99_hi * 1e3:+.2f}] | {x.RR99:.3f} | "
                        f"{x.z99_median:.1f} | {x.runs_z99_gt3}/{x.runs} | {pr} | {x.band_dP * 1e3:+.2f} [{x.band_lo * 1e3:+.2f}, {x.band_hi * 1e3:+.2f}] | "
                        f"{x.band_RR:.3f} | {x.dudect_max_t_median:.1f} ({x.dudect_detect}/{x.runs}) | {x.dudect_t5M_median:.1f} | "
                        f"{x.median_ticks:,.0f} | {x.MAD:.0f} | {x.sd_crop99:.1f} | {x.tail_base:.4f} | {x.se99 * 1e3:.3f} | {x.freq_mhz:,.0f} |\n")
            f.write("\n")
        p = cd[(cd.test == "pt") & (cd.cond != "A_isolated")]
        f.write("### pt: paired (same seed) difference to A_isolated, and H-B predictions\n\n| condition | dP99 diff x1e3 [95% CI] | median z_pred,min dP99 | dP99 runs below / within | band dP diff x1e3 [95% CI] | band H-B pred x1e3 [min, max] | median z_pred,min band | band runs below / within |\n|---|---|---|---|---|---|---|---|\n")
        for x in p.itertuples():
            f.write(f"| {x.cond} | {x.paired_diff * 1e3:+.2f} [{x.paired_lo * 1e3:+.2f}, {x.paired_hi * 1e3:+.2f}] | {x.z99_pred_min_median:.1f} | "
                    f"{x.runs_below_all_pred}/{x.runs_within_any_pred} of {x.runs} | "
                    f"{x.paired_band_diff * 1e3:+.2f} [{x.paired_band_lo * 1e3:+.2f}, {x.paired_band_hi * 1e3:+.2f}] | "
                    f"[{x.predband_min * 1e3:.2f}, {x.predband_max * 1e3:.2f}] | {x.zband_pred_min_median:.1f} | {x.band_runs_below_all_pred}/{x.band_runs_within_any_pred} of {x.runs} |\n")
        f.write("\n### Pre-registered verdicts\n\n| test | condition | sibling | effect present (rule 1) | conventional dudect (rule 6) | discriminating estimands | H-A / H-B (rules 2-4, amendment 2) | H-C flags (rule 5) |\n|---|---|---|---|---|---|---|---|\n")
        for x in vd.itertuples():
            f.write(f"| {x.test} | {x.cond} | {x.sibling} | {'yes' if x.effect_present else 'no'} | {x.conventional} | {x.discriminating} | {x.verdict} | {x.artifact_flags} |\n")
        if blk:
            f.write("\n### Blocked design (unit = 100 k batch; zero vs random key+plaintext)\n\n| run | batches c0/c1 | mean c0 | mean c1 | diff (ticks) | batch SD | Welch t | permutation p | freq MHz c0 / c1 |\n|---|---|---|---|---|---|---|---|---|\n")
            for b in sorted(blk, key=lambda b: (b["cond"], b["run"])):
                f.write(f"| {b['name']} | {b['n_c0']}/{b['n_c1']} | {b['mean_c0']:.1f} | {b['mean_c1']:.1f} | {b['diff']:+.2f} | {b['batch_sd']:.2f} | "
                        f"{b['welch_t']:.2f} | {b['perm_p']:.4f} | {b['freq_c0']:.0f} / {b['freq_c1']:.0f} |\n")
    print(open(OUT / "tables.md").read())


if __name__ == "__main__":
    main()
