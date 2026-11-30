#!/usr/bin/env python3
"""PRE-JOINT ANALYSIS. Uses the exhaustive grid (baseline phase) to answer, BEFORE any agent runs:
 1. Is the benchmark repeatable (noise floor)?          2. What does each layer's security cost?
 3. How sensitive is runtime to each layer?              4. Do layers interact (does the best setting of one layer move when another changes)?
 5. How much headroom does joint optimisation have over optimising each layer separately?"""
import csv, math, statistics as st
from common import *

PAIRS = [(x, y) for x in LAYERS for y in LAYERS if x != y]


def lvl(d, layer): return tuple(d[k] for k in LAYERS[layer])


def two_way(secure, base, X, Y):
    """Optimum of layer X given each setting of layer Y (third layer at baseline); regret of reusing the optimum found at baseline Y."""
    Z = [l for l in LAYERS if l not in (X, Y)][0]; tab = {}
    for c, t in secure.items():
        d = cfg_parse(c)
        if lvl(d, Z) == lvl(base, Z): tab[(lvl(d, X), lvl(d, Y))] = t
    xs = sorted({x for x, _ in tab}); ys = sorted({y for _, y in tab}); by = lvl(base, Y)
    opt = {y: min((tab[(x, y)], x) for x in xs if (x, y) in tab)[1] for y in ys}
    if by not in opt: return None
    regs = [(tab[(opt[by], y)] - tab[(opt[y], y)]) / tab[(opt[y], y)] * 100 for y in ys if (opt[by], y) in tab]
    return {"X": X, "given": Y, "distinct_optima": len(set(opt.values())), "n_contexts": len(ys), "max_regret_pct": max(regs), "mean_regret_pct": st.mean(regs)}


def additive_fit(secure):
    """Backfit log(runtime) ~ f(spectre) + g(aes) + h(sched). 1-R^2 = share of variance caused by interactions."""
    rows = []
    for c, t in secure.items():
        d = cfg_parse(c); rows.append((lvl(d, "spectre"), lvl(d, "aes"), lvl(d, "sched"), math.log(t), c))
    mu = st.mean(r[3] for r in rows); eff = [{}, {}, {}]
    for _ in range(60):
        for f in range(3):
            acc = {}
            for r in rows:
                resid = r[3] - mu - sum(eff[g].get(r[g], 0.0) for g in range(3) if g != f); acc.setdefault(r[f], []).append(resid)
            eff[f] = {k: st.mean(v) for k, v in acc.items()}
    pred = [mu + sum(eff[g].get(r[g], 0.0) for g in range(3)) for r in rows]
    ss_tot = sum((r[3] - mu) ** 2 for r in rows); ss_res = sum((r[3] - p) ** 2 for r, p in zip(rows, pred))
    best = rows[min(range(len(rows)), key=lambda i: pred[i])]
    return {"r2_additive": 1 - ss_res / ss_tot if ss_tot else 1.0, "interaction_share": ss_res / ss_tot if ss_tot else 0.0, "additive_pick": best[4]}


def analyze(mid, label):
    g = load_grid(mid, label)
    if not g: return None
    T = {c: st.median(v["t"]) for c, v in g.items()}; secure = {c: t for c, t in T.items() if g[c]["security"] == "PASS"}
    base = baseline(mid, label); bs = cfg_str(base)
    if bs not in T: return {"machine": mid, "label": label, "error": "baseline config missing from grid"}
    t0 = T[bs]
    cvs = [st.pstdev(v["t"]) / st.mean(v["t"]) * 100 for v in g.values() if len(v["t"]) >= 2]
    noise = st.median(cvs) if cvs else float("nan")
    joint_c = min(secure, key=secure.get); iso = dict(base); sens = {}
    for layer, knobs in LAYERS.items():
        cands = {c: t for c, t in secure.items() if all(cfg_parse(c)[k] == base[k] for k in KEYS if k not in knobs)}
        b = min(cands, key=cands.get); iso.update({k: cfg_parse(b)[k] for k in knobs})
        sens[layer] = {"best_gain_pct": (t0 - cands[b]) / t0 * 100, "worst_loss_pct": (max(cands.values()) - t0) / t0 * 100, "options": len(cands)}
    iso_c = cfg_str(iso); iso_t = secure.get(iso_c)
    def ref(cfg): return T.get(cfg_str(cfg))
    off = {"spectre_off": ref(dict(base, A=0, B=0, C=0, D=0)), "aes_off": ref(dict(base, aes=0)), "sched_off": ref(dict(base, sched=3)),
           "all_off": ref(dict(base, A=0, B=0, C=0, D=0, aes=0, sched=3))}
    sw = ref(baseline_sw(mid, label))
    out = {"machine": mid, "label": label, "n_secure": len(secure), "noise_cv_pct": noise, "baseline": bs, "baseline_ns": t0,
           "joint_opt": joint_c, "joint_ns": secure[joint_c], "joint_gain_pct": (t0 - secure[joint_c]) / t0 * 100,
           "iso_opt": iso_c, "iso_ns": iso_t, "iso_gain_pct": (t0 - iso_t) / t0 * 100 if iso_t else None,
           "joint_over_iso_pct": (iso_t - secure[joint_c]) / iso_t * 100 if iso_t else None,
           "sw_baseline_ns": sw, "joint_gain_vs_sw_pct": (sw - secure[joint_c]) / sw * 100 if sw else None, "sens": sens, "off": off}
    out["two_way"] = [r for r in (two_way(secure, base, x, y) for x, y in PAIRS) if r]
    out.update(additive_fit(secure))
    out["add_pick_regret_pct"] = (secure[out["additive_pick"]] - secure[joint_c]) / secure[joint_c] * 100
    return out


def oracle(mid, label):
    a = analyze(mid, label); return a if a and "error" not in a else None


def f(x, p=1): return "-" if x is None or (isinstance(x, float) and math.isnan(x)) else f"{x:.{p}f}"


def main():
    L = ["# Pre-joint analysis (from the exhaustive grid, before any agent run)", "",
         "Gain = runtime reduction vs the conservative baseline (LFENCE everywhere + AES-NI 1-block + isolated single worker). All numbers are *secure* configurations unless marked.", "",
         "## 1. Summary per machine/core", "",
         "| machine/core | noise CV % | baseline ns/req | best isolated (per-layer) gain % | best joint gain % | joint over isolated % | interaction share of variance | joint gain vs portable-SW baseline % |", "|---|---|---|---|---|---|---|---|"]
    res = []
    for mid, m in machines().items():
        for label, core in m["runs"]:
            a = analyze(mid, label)
            if a: res.append(a)
    for a in res:
        if "error" in a: L.append(f"| {a['machine']}/{a['label']} | ERROR: {a['error']} |"); continue
        L.append(f"| {a['machine']}/{a['label']} | {f(a['noise_cv_pct'],2)} | {f(a['baseline_ns'])} | {f(a['iso_gain_pct'])} | {f(a['joint_gain_pct'])} | {f(a['joint_over_iso_pct'])} | {f(a['interaction_share']*100,1)}% | {f(a['joint_gain_vs_sw_pct'])} |")
    good = [a for a in res if "error" not in a]
    L += ["", "## 2. Cost of each protection (share of baseline runtime removed if that layer is switched OFF; INSECURE reference points; negative = the insecure option is actually slower, e.g. a table-based AES versus AES-NI)", "",
          "| machine/core | spectre off | aes table (leaky) | naive co-tenant on SMT sibling | all off |", "|---|---|---|---|---|"]
    for a in good:
        o = a["off"]; b = a["baseline_ns"]
        L.append(f"| {a['machine']}/{a['label']} | " + " | ".join(f(((b - o[k]) / b * 100) if o[k] else None) + "%" for k in ("spectre_off", "aes_off", "sched_off", "all_off")) + " |")
    L += ["", "## 3. Sensitivity: one layer at a time, others at baseline (best gain % / worst loss % among secure options)", "", "| machine/core | spectre (options) | aes | sched |", "|---|---|---|---|"]
    for a in good:
        s = a["sens"]; L.append(f"| {a['machine']}/{a['label']} | " + " | ".join(f"{f(s[l]['best_gain_pct'])} / {f(s[l]['worst_loss_pct'])} ({s[l]['options']})" for l in LAYERS) + " |")
    L += ["", "## 4. Interaction tests: does the best setting of layer X depend on layer Y?", "",
          "`regret` = extra runtime (%) if you keep the X-setting that was optimal at the baseline Y-setting after Y changes. Significant when regret > max(1%, 2x noise CV).", "",
          "| machine/core | X (optimised) | given Y | distinct optima / contexts | max regret % | mean regret % | significant? |", "|---|---|---|---|---|---|---|"]
    sig_n = tot_n = 0
    for a in good:
        for r in a["two_way"]:
            s = r["max_regret_pct"] > max(1.0, 2 * (a["noise_cv_pct"] if a["noise_cv_pct"] == a["noise_cv_pct"] else 0)); sig_n += s; tot_n += 1
            L.append(f"| {a['machine']}/{a['label']} | {r['X']} | {r['Y'] if 'Y' in r else r['given']} | {r['distinct_optima']} / {r['n_contexts']} | {f(r['max_regret_pct'])} | {f(r['mean_regret_pct'])} | {'YES' if s else 'no'} |")
    L += ["", f"Significant interactions: **{sig_n} of {tot_n}** tested (machine, layer-pair, direction) cases.", "",
          "## 5. Is the system additive? (log-runtime ~ spectre + aes + sched)", "", "| machine/core | R^2 additive | interaction share | additive-model pick regret vs true optimum % |", "|---|---|---|---|"]
    for a in good: L.append(f"| {a['machine']}/{a['label']} | {f(a['r2_additive'],3)} | {f(a['interaction_share']*100,1)}% | {f(a['add_pick_regret_pct'])} |")
    if good:
        L += ["", "## 6. Pre-joint conclusion (computed)", "",
              f"- Mean best-joint gain over the conservative baseline: **{st.mean(a['joint_gain_pct'] for a in good):.1f}%** (teammate's preliminary figure for reference: about 25%).",
              f"- Mean best-isolated (per-layer) gain: **{st.mean(a['iso_gain_pct'] for a in good if a['iso_gain_pct'] is not None):.1f}%**.",
              f"- Mean extra gain of joint over isolated: **{st.mean(a['joint_over_iso_pct'] for a in good if a['joint_over_iso_pct'] is not None):.1f}%**; machines where it exceeds the noise floor: "
              f"{sum(1 for a in good if a['joint_over_iso_pct'] is not None and a['joint_over_iso_pct'] > max(1.0, 2*a['noise_cv_pct']))} of {len(good)}.",
              "- If joint-over-isolated is within noise on a machine, joint optimisation has no headroom there and agents cannot be expected to show a joint benefit."]
    (ROOT / "results").mkdir(exist_ok=True); (ROOT / "results" / "analysis_pre_joint.md").write_text("\n".join(L) + "\n")
    with open(ROOT / "results" / "pre_joint_analysis.csv", "w", newline="") as fh:
        w = csv.writer(fh); w.writerow(["machine", "label", "noise_cv_pct", "baseline_ns", "iso_gain_pct", "joint_gain_pct", "joint_over_iso_pct", "interaction_share", "joint_cfg", "iso_cfg"])
        for a in good: w.writerow([a["machine"], a["label"], f(a["noise_cv_pct"], 3), f(a["baseline_ns"], 2), f(a["iso_gain_pct"], 2), f(a["joint_gain_pct"], 2), f(a["joint_over_iso_pct"], 2), f(a["interaction_share"], 4), a["joint_opt"], a["iso_opt"]])
    print("\n".join(L))


if __name__ == "__main__": main()
