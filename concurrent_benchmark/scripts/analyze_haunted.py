#!/usr/bin/env python3
"""Experiment 1 analysis. Writes results/processed/haunted_{analyses.csv,configs.csv,summary.md}."""
import csv, glob, json, pathlib
import pandas as pd

ROOT = pathlib.Path(__file__).resolve().parents[1]
H = ROOT / "results/raw/haunted"
P = ROOT / "results/processed"
rows = []
for f in sorted(glob.glob(str(H / "*_21*/results.jsonl"))):
    if any(x in f for x in ("INVALID", "FAILED", "INEFFECTIVE", "SUPERSEDED")):
        continue
    for l in open(f):
        r = json.loads(l)
        r["tool"] = {"orig": "A: published artifact a3bb479", "orig_litmus": "A: published artifact a3bb479",
                     "head": "B: GitHub HEAD 2508b22", "head_patched": "C: HEAD + LFENCE patch"}.get(r["label"], r["label"])
        r["run_dir"] = pathlib.Path(f).parent.name
        rows.append(r)
df = pd.DataFrame(rows)
df.to_csv(P / "haunted_analyses.csv", index=False)

# 1) tool validation on published litmus tests
pub = {}
for sub, prog in (("litmus-pht", "spectrev1"), ("litmus-pht-masked", "spectrev1_masking")):
    for r in csv.DictReader(open(ROOT / f"third_party/haunted_bench/src/{sub}/stats/results.csv")):
        st = {"NoPHT": "none", "Haunted": "haunted"}.get(r["pht_status"])
        if st:
            pub[(prog, r["label"].split(prog + "_")[1], st)] = r["exit_code"].strip().lower()
lit = df[df.tag.str.contains("_litmus_")].copy()
lit["prog"] = lit.binary.str.split("/").str[-1]
lit["published"] = [pub.get((p, e, s)) for p, e, s in zip(lit.prog, lit.entrypoint, lit.pht)]
lit["agree"] = lit.published == lit.tool_status.str.lower()
litsum = lit.groupby("tool").agg(analyses=("agree", "size"), agree=("agree", "sum")).reset_index()

# 2) our configurations
s = df[df.tag.str.contains("_cfg")].copy()
s["cfg"] = s.tag.str.extract(r"_(cfg\w+?)_case")[0]
spec = s[s.pht == "haunted"]


def agg(g):
    c = set(g.classification)
    v = "violated" if "violated" in c else "verified within model" if c == {"verified_within_model"} else "unresolved"
    per = {e.replace("case_", ""): k for e, k in zip(g.entrypoint, g.classification)}
    return pd.Series(dict(verdict=v, unsupported=int(g.unsupported_instruction.sum()), violations=int(g.violations.fillna(0).sum()),
                          seconds=g.seconds.sum(), **per))


conf = spec.groupby(["tool", "cfg"]).apply(agg).reset_index()
conf.to_csv(P / "haunted_configs.csv", index=False)
mut = df[df.tag.str.contains("mutant")][["tool", "entrypoint", "tool_status", "violations", "classification"]]
seq = s[s.pht == "none"].groupby(["tool", "cfg"]).classification.agg(lambda c: "verified" if set(c) == {"verified_within_model"}
                                                                      else "violated" if "violated" in set(c) else "unresolved").unstack(0)
short = {"verified_within_model": "V", "violated": "X", "unresolved": "U"}
with open(P / "haunted_summary.md", "w") as f:
    f.write("Tool validation on Haunted's published litmus tests (16 cases x 2 programs x {no speculation, Haunted-PHT}):\n\n")
    f.write("| tool | analyses | agree with published outcome |\n|---|---|---|\n")
    for r in litsum.itertuples():
        f.write(f"| {r.tool} | {r.analyses} | {int(r.agree)} |\n")
    f.write("\nPer configuration, speculative analysis (Haunted-PHT, window 200). V = verified within model, "
            "X = violation, U = unresolved (unsupported instruction / incomplete). A configuration is verified only if all "
            "four sites and the combined entry point are verified.\n\n")
    f.write("| config | tool | site0 | site1 | site2 | site3 | all | configuration verdict | unsupported-instruction aborts |\n|---|---|---|---|---|---|---|---|---|\n")
    for r in conf.sort_values(["cfg", "tool"]).itertuples():
        f.write(f"| {r.cfg} | {r.tool} | {short[r.site0]} | {short[r.site1]} | {short[r.site2]} | {short[r.site3]} | {short[r.all]} | {r.verdict} | {r.unsupported} |\n")
    f.write("\nNegative-control mutants (must be violations):\n\n| tool | mutant | tool status | violations | classification |\n|---|---|---|---|---|\n")
    for r in mut.itertuples():
        f.write(f"| {r.tool} | {r.entrypoint} | {r.tool_status} | {r.violations} | {r.classification} |\n")
    f.write("\nSequential (no speculation) analyses per configuration:\n\n| config | " + " | ".join(seq.columns) + " |\n|---|"
            + "---|" * len(seq.columns) + "\n")
    for cfg, r in seq.iterrows():
        f.write(f"| {cfg} | " + " | ".join(str(x) for x in r) + " |\n")
print(open(P / "haunted_summary.md").read())
