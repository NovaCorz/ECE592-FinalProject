#!/usr/bin/env python3
"""Follow-up analysis (docs/EXPERIMENT_PREREGISTRATION.md amendment 3): H11 harness-artifact decision,
ptz, 16 KiB, and the F2 r0 rerun sensitivity check. Uses analyze.run_stats unchanged; 16 KiB runs are scaled
against the 16 KiB A median (never the 64 B reference).
Writes results/processed/{followup_runs.csv, followup.md}."""
import json
import numpy as np, pandas as pd
from analyze import RAW, OUT, run_stats, ci


def group(name):
    msg = "16 KiB" if "_16k" in name else "64 B"
    prep = "ustore" if "_16kus" in name else "uniform" if name.endswith("_uniform") else "default"
    binary = "16kus" if "_16kus" in name else "16k" if "_16k" in name else "v2" if "_v2" in name else "main"
    return msg, prep, binary


def main():
    recs = [json.loads(l) for ph in ("followup", "followup2") if (RAW / f"{ph}.jsonl").exists() for l in open(RAW / f"{ph}.jsonl")]
    recs = [r for r in recs if r.get("fetched") and (RAW / "hist" / f"{r['name']}.json").exists()]
    main_recs = [json.loads(l) for l in open(RAW / "main.jsonl")]
    mA64 = float(np.mean([run_stats(r)[0]["median"] for r in main_recs if r["cond"] == "A_isolated" and r["test"] == "pt"]))
    a16 = [r for r in recs if r["name"].endswith("_16k") and r["cond"] == "A_isolated" and r["test"] == "pt"]  # default-prep 16 KiB pt
    mA16 = float(np.mean([run_stats(r)[0]["median"] for r in a16])) if a16 else np.nan
    rows = []
    for r in recs:
        msg, prep, binary = group(r["name"])
        st = run_stats(r, mA16 if msg == "16 KiB" else mA64)[0]
        st.update(msg=msg, prep=prep, binary=binary, rerun="rerun" in r["name"])
        rows.append(st)
    df = pd.DataFrame(rows).sort_values(["msg", "test", "prep", "cond", "run"])
    df.to_csv(OUT / "followup_runs.csv", index=False)
    mainA = pd.read_csv(OUT / "runs.csv").query("test == 'pt' and cond == 'A_isolated'")
    out = []
    for (msg, test, prep, cond, rr), g in df.groupby(["msg", "test", "prep", "cond", "rerun"], sort=False):
        m, lo, hi = ci(g.dP_990)
        m = g.dP_990.mean()  # n = 1 groups: show the value, CI stays NaN
        bm, blo, bhi = ci(g.band_dP)
        bm = g.band_dP.mean()
        out.append(dict(msg=msg, test=test, prep=prep, cond=cond, rerun=rr, runs=len(g), valid=int(g.valid.sum()),
                        dP99=m, dP99_lo=lo, dP99_hi=hi, RR99=g.RR_990.mean(), z99=list(g.z99_used.round(1)),
                        runs_z99_gt3=int((g.z99_used > 3).sum()), band_dP=bm, band_lo=blo, band_hi=bhi, band_RR=g.band_RR.mean(),
                        band_z=list(g.band_z.round(1)), dudect=list(g.dudect_max_t.round(1)), dudect_detect=int((g.dudect_max_t > 10).sum()),
                        median=g["median"].mean(), tail_base=g.tail_base.mean(), sd_crop99=g.sd_crop99.mean(),
                        mon_viol=int(g.mon_cross.fillna(0).sum() + g.mon_aff.fillna(0).sum())))
    cd = pd.DataFrame(out)

    def get(msg, test, prep, cond="A_isolated"):
        x = cd[(cd.msg == msg) & (cd.test == test) & (cd.prep == prep) & (cd.cond == cond) & ~cd.rerun]
        return x.iloc[0] if len(x) else None

    # amendment 3 decision rule (64 B; the 16 KiB part is the replication clause)
    lines = []
    mc, un = get("64 B", "memcpy", "default"), get("64 B", "pt", "uniform")
    mA_lo, mA_hi = ci(mainA.dP_990)[1:]
    if mc is not None and un is not None:
        memcpy_effect = mc.RR99 > 1.1 and mc.runs_z99_gt3 >= 1
        uni_none = mc is not None and (un.dP99_lo <= 0 <= un.dP99_hi) and (un.runs - un.runs_z99_gt3) >= 2
        uni_keeps = un.runs_z99_gt3 >= 2 and mA_lo <= un.dP99 <= mA_hi
        if memcpy_effect and uni_none:
            v = "H11 supported (memcpy control shows the effect; uniform preparation removes it)"
        elif not memcpy_effect and uni_keeps:
            v = "H11 rejected: the effect is in gcm() (memcpy shows none; uniform preparation keeps it)"
        else:
            v = f"mixed (memcpy effect: {memcpy_effect}; uniform removes: {uni_none}; uniform keeps: {uni_keeps})"
        lines.append(f"**H11 decision (64 B, amendment 3 rule): {v}.**")
    p16, u16 = get("16 KiB", "pt", "default"), get("16 KiB", "pt", "uniform")
    if p16 is not None and u16 is not None:
        lines.append(f"16 KiB replication: default-prep pt z99 {p16.z99}, dudect {p16.dudect}; uniform-prep pt z99 {u16.z99}, "
                     f"dudect {u16.dudect} -> uniform removes the 16 KiB effect: "
                     f"{bool((u16.dP99_lo <= 0 <= u16.dP99_hi) and u16.runs_z99_gt3 == 0)}.")
    # amendment 4 (post hoc): R1 memcpy/uniform, R2 pt/ustore, R3 memcpy/ustore, all 16 KiB isolated; detect = dudect |t| > 10
    R1, R2, R3 = get("16 KiB", "memcpy", "uniform"), get("16 KiB", "pt", "ustore"), get("16 KiB", "memcpy", "ustore")
    if R1 is not None and R2 is not None and R3 is not None:
        r1d, r2d, r3d = R1.dudect_detect, R2.dudect_detect, R3.dudect_detect
        if r1d == R1.runs and r2d == 0 and r3d == 0:
            v = "residual 16 KiB difference is a write-path harness artifact (R1 detects, R2 and R3 do not)"
        elif r1d == 0 and r2d == R2.runs:
            v = "residual 16 KiB difference is in gcm() (R1 does not detect, R2 keeps it)"
        else:
            v = f"mixed (R1 {r1d}/{R1.runs}, R2 {r2d}/{R2.runs}, R3 {r3d}/{R3.runs} detect): open harness question, no 16 KiB statement about gcm()"
        lines.append(f"**Amendment 4 decision [post hoc] (16 KiB): {v}.** dudect |t|: R1 {R1.dudect}, R2 {R2.dudect}, R3 {R3.dudect}.")
    rr = df[df.rerun]
    if len(rr):
        orig = pd.read_csv(OUT / "runs.csv").query("name == 'F2_sibling_P_pt_r0_30M'").iloc[0]
        x = rr.iloc[0]
        lines.append(f"F2 r0 sensitivity: original (perturbed by the unlocked compile) dP99 {orig.dP_990 * 1e3:+.3f}e-3, band "
                     f"{orig.band_dP * 1e3:+.3f}e-3, dudect {orig.dudect_max_t:.2f}; same-seed rerun dP99 {x.dP_990 * 1e3:+.3f}e-3, "
                     f"band {x.band_dP * 1e3:+.3f}e-3, dudect {x.dudect_max_t:.2f}.")
    with open(OUT / "followup.md", "w") as f:
        f.write(f"References: 64 B A median {mA64:.1f} ticks (main campaign); 16 KiB A median {mA16:.1f} ticks.\n"
                f"Main-campaign A pt dP99 95% CI: [{mA_lo * 1e3:+.2f}, {mA_hi * 1e3:+.2f}] x1e-3.\n\n")
        f.write("| msg | test | prep | condition | runs (valid) | dP99 x1e3 [95% CI] | RR99 | z99 per run | band dP x1e3 [CI] | band RR | band z per run "
                "| dudect max|t| per run | median ticks | tail base | SD (99% crop) | monitor viol. |\n|" + "---|" * 16 + "\n")
        for x in cd.itertuples():
            f.write(f"| {x.msg} | {x.test} | {x.prep} | {x.cond}{' (rerun)' if x.rerun else ''} | {x.runs} ({x.valid}) | "
                    f"{x.dP99 * 1e3:+.2f} [{x.dP99_lo * 1e3:+.2f}, {x.dP99_hi * 1e3:+.2f}] | {x.RR99:.3f} | {x.z99} | "
                    f"{x.band_dP * 1e3:+.2f} [{x.band_lo * 1e3:+.2f}, {x.band_hi * 1e3:+.2f}] | {x.band_RR:.3f} | {x.band_z} | {x.dudect} | "
                    f"{x.median:,.0f} | {x.tail_base:.4f} | {x.sd_crop99:.1f} | {x.mon_viol} |\n")
        f.write("\n" + "\n\n".join(lines) + "\n")
    print(open(OUT / "followup.md").read())


if __name__ == "__main__":
    main()
