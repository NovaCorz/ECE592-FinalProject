#!/usr/bin/env python3
"""Performance and security evidence for the previously selected configurations, one column per property
(no combined score). Inputs: Exp 4 confirmation (results/raw/security_confirm), W1 oracle, new makespan
confirmation, Haunted verdicts, static x86-64 S1 check, new dudect/blocked results. Writes
results/processed/config_evidence.{csv,md} and figures/fig_s6_config_evidence.{pdf,png}."""
import json, pathlib, statistics
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SI = pathlib.Path(__file__).resolve().parents[1]
ROOT = SI.parent
P = SI / "results/processed"
CFGS = [("reference", 0, 8), ("independent", 15, 8), ("sequential = strict-S1 best", 15, 6), ("joint optimum", 7, 11),
        ("joint alternative", 11, 11), ("all-mask in joint placement", 15, 11)]
PLC = {(0, 8): ["B_reference"], (15, 8): ["C_independent"], (15, 6): ["D_sequential"], (7, 11): ["E_joint"], (11, 11): ["E_joint"], (15, 11): ["E_joint"]}


def ms(rows, p, pl):
    m = [r["makespan"] for r in rows if (r.get("cfg") or (r.get("trial") or {}).get("cfg")) == {"p_cfg": p, "aes": "aesni", "place": pl}
         and r.get("status") == "ok" and r.get("all_ok")]
    return (statistics.median(m), len(m)) if m else (np.nan, 0)


def main():
    exp4 = [json.loads(l) for l in open(ROOT / "results/raw/security_confirm/raw.jsonl")]
    new = [json.loads(l) for l in open(SI / "results/raw/confirm_configs.jsonl")] if (SI / "results/raw/confirm_configs.jsonl").exists() else []
    orc = pd.read_csv(ROOT / "results/processed/opt_oracle.csv").set_index("key")
    hc = pd.read_csv(ROOT / "results/processed/haunted_configs.csv")
    st = {r["p_cfg"]: r for r in json.load(open(SI / "results/raw/static_s1/static_s1_check.json"))}
    vd = pd.read_csv(P / "verdicts.csv")
    cd = pd.read_csv(P / "conditions.csv", keep_default_na=False, na_values=[""])
    blk = pd.read_csv(P / "blocked.csv") if (P / "blocked.csv").exists() else pd.DataFrame()
    runs = pd.read_csv(P / "runs.csv", keep_default_na=False, na_values=[""])  # test name "null" must not become NaN
    rows = []
    best = None
    for lab, p, pl in CFGS:
        k = f"p{p:02d}_aesni_pl{pl:02d}"
        m4, n4 = ms(exp4, p, pl)
        mn, nn = ms(new, p, pl)
        hv = lambda tool: hc[(hc.tool.str.startswith(tool)) & (hc.cfg == f"cfg{p:02d}")].verdict.iloc[0]
        pconf, kconf, lconf = [], [], []
        for c in PLC.get((p, pl), []):
            v = vd[(vd.test == "pt") & (vd.cond == c)]
            if len(v):
                x = cd[(cd.test == "pt") & (cd.cond == c)].iloc[0]
                pconf.append(f"{c.split('_')[0]}: dudect {x.dudect_detect}/{x.runs} detect at 30 M; dP99 {x.dP99 * 1e3:+.2f}e-3; {v.iloc[0].verdict}")
            kk = cd[(cd.test == "key") & (cd.cond == c)]
            if len(kk):
                kv = vd[(vd.test == "key") & (vd.cond == c)]
                kconf.append(f"{c.split('_')[0]}: dudect {kk.iloc[0].dudect_detect}/{kk.iloc[0].runs} at 30 M" + (f"; {kv.iloc[0].verdict}" if len(kv) else ""))
            b = blk[blk.cond == c] if len(blk) else blk
            if len(b):
                lconf.append(f"{c.split('_')[0]}: blocked p < 0.01 in {(b.perm_p < 0.01).sum()}/{len(b)} runs")
        note = "" if pl != 11 or p == 7 else " (measured with p07 in this placement; P's code differs)"
        rr = runs[runs.cond.isin(PLC.get((p, pl), [])) & (runs.test.isin(["pt", "key", "null", "cal", "ptz"]))]
        rows.append({"configuration": f"{lab}: p{p:02d}/AES-NI/pl{pl}", "makespan_exp4_s": m4, "makespan_new_s": mn, "n_new": nn,
                     "makespan_oracle_s": orc.loc[k, "makespan"],
                     "S1_unmodified_Haunted": hv("B"), "S1_patched_Haunted": hv("C"),
                     "S1_static_x86_64": ("pass" if st[p]["structural_check"] else "FAIL") if p in st else "not checked",
                     "S2_identity": "AES-NI executed, no T-table calls (ptrace)",
                     "Kconf_30M": ("; ".join(kconf) + note) if kconf else "not tested at 30 M (Exp 2: 0/3 at <= 5 M)",
                     "Pconf_30M": ("; ".join(pconf) + note) if pconf else "not tested at 30 M",
                     "Lconf_blocked": ("; ".join(lconf) + note) if lconf else "not tested",
                     "S3_new_trials": f"{int(rr.mon_cross.fillna(0).sum() + rr.mon_aff.fillna(0).sum())} monitor violations in {len(rr)} dudect trials"
                                      + (f" + {nn} confirmation trials" if nn else "")})
    df = pd.DataFrame(rows)
    df.to_csv(P / "config_evidence.csv", index=False)
    with open(P / "config_evidence.md", "w") as f:
        cols = list(df.columns)
        f.write("| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n")
        for r in df.itertuples(index=False):
            f.write("| " + " | ".join(f"{v:.3f}" if isinstance(v, float) else str(v) for v in r) + " |\n")
    # figure: makespan panel + evidence matrix (categorical cells, text labels; no score)
    fig, ax = plt.subplots(1, 2, figsize=(12, 3.3), gridspec_kw={"width_ratios": [1, 2.2]})
    y = np.arange(len(df))[::-1]
    ax[0].barh(y, df.makespan_new_s.fillna(df.makespan_exp4_s), color="#257de0", height=0.55)
    for yi, (a, b) in zip(y, zip(df.makespan_new_s, df.makespan_exp4_s)):
        v = a if not np.isnan(a) else b
        ax[0].text(v + 0.03, yi, f"{v:.3f} s" + ("" if not np.isnan(a) else " (Exp 4)"), va="center", fontsize=7.5)
    ax[0].set_yticks(y)
    ax[0].set_yticklabels(df.configuration, fontsize=7.5)
    ax[0].set_xlabel("makespan (s), median of 6 reps")
    ax[0].set_xlim(0, df.makespan_exp4_s.max() * 1.25)
    ax[0].spines[["top", "right"]].set_visible(False)
    cols = [("S1 unmod.\nHaunted", "S1_unmodified_Haunted"), ("S1 patched\nHaunted", "S1_patched_Haunted"),
            ("S1 static\nx86-64", "S1_static_x86_64"), ("S2 path\nidentity", "S2_identity"),
            ("K-conf\n30 M", "Kconf_30M"), ("P-conf\n30 M", "Pconf_30M"), ("L-conf\nblocked", "Lconf_blocked"), ("S3\nmonitor", "S3_new_trials")]
    colr = {"ok": "#cfe8d4", "open": "#fde7b0", "none": "#eeeeee", "bad": "#f6c2c2"}

    def cls(t):
        t = str(t)
        if t.startswith("verified") or t == "pass" or t.startswith("AES-NI") or t.startswith("0 monitor"):
            return "ok", ("verified\n(model)" if t.startswith("verified") else "pass" if t == "pass"
                          else "AES-NI\n(ptrace)" if t.startswith("AES-NI") else "0 violations")
        if t.startswith("unresolved"):
            return "open", "unresolved"
        if t.startswith("not tested") or t.startswith("not checked"):
            return "none", "not tested"
        if "H-A supported" in t:
            return "open", "absent where\npowered (H11)"
        if "unresolved" in t:
            return "open", "not detected;\nunresolved"
        if "detect at 30 M" in t or "at 30 M" in t or "blocked" in t:
            det = any(s.split("dudect ")[1].split("/")[0] not in ("0",) for s in t.split("; ") if "dudect " in s) if "dudect" in t else ("p < 0.01 in 0/" not in t)
            return ("bad" if det else "open"), ("detected" if det else "not detected")
        return "open", t[:14]
    ax[1].set_xlim(0, len(cols))
    ax[1].set_ylim(-0.5, len(df) - 0.5)
    for j, (h, c) in enumerate(cols):
        ax[1].text(j + 0.5, len(df) - 0.35, h, ha="center", va="bottom", fontsize=7.5)
        for yi, v in zip(y, df[c]):
            k, lab = cls(v)
            ax[1].add_patch(plt.Rectangle((j + 0.04, yi - 0.4), 0.92, 0.8, color=colr[k], lw=0))
            ax[1].text(j + 0.5, yi, lab, ha="center", va="center", fontsize=6)
    ax[1].axis("off")
    fig.text(0.40, -0.08, "Cells are separate properties with their own evidence level; there is no combined score.\n"
             "'not detected' = no detection at the matched 30 M budget, not evidence of absence. pl11 rows with p11/p15 reuse\n"
             "the p07/pl11 timing runs (same placement of C). 'absent where powered (H11)': H-A by rule, attributed to the harness.", fontsize=7, color="#666")
    for ext in ("pdf", "png"):
        fig.savefig(SI / "figures" / f"fig_s6_config_evidence.{ext}", bbox_inches="tight")
    print(open(P / "config_evidence.md").read())


if __name__ == "__main__":
    main()
