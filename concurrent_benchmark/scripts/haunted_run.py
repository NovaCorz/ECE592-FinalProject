#!/usr/bin/env python3
"""Experiment 1 driver: run Binsec/Haunted (inside its container, in a Slurm job) on
  (a) Haunted's own litmus benchmarks (tool validation against published outcomes),
  (b) our 32-bit analysis binaries: 17 configs (cfg -1 + 0..15) x entry points + negative-control mutants.
Arguments mirror haunted_bench/python_scripts (_ARG_FORALL); window = 200 (tool default).
Classification (pre-registered): verified-within-model | violated | unresolved.
usage: haunted_run.py BINSEC OUTDIR [--suite litmus|sites|all] [--timeout 3600] [--label orig|patched]"""
import argparse, csv, json, pathlib, subprocess, time

ROOT = pathlib.Path(__file__).resolve().parents[1]
ap = argparse.ArgumentParser()
ap.add_argument("binsec"); ap.add_argument("outdir")
ap.add_argument("--suite", default="all"); ap.add_argument("--timeout", type=int, default=3600)
ap.add_argument("--label", default="orig"); ap.add_argument("--only", default="")
a = ap.parse_args()
out = pathlib.Path(a.outdir); out.mkdir(parents=True, exist_ok=True)
SECS = ".got,.got.plt,.data,.plt,.data.rel.ro"
BASE = (f"-relse -relse-fp 1 -sse-depth 0 -sse-load-ro-sections -sse-load-sections {SECS} -fml-solver boolector "
        f"-fml-solver-timeout 0 -relse-debug-level 0 -relse-paths 0 -x86-handle-seg gs").split()


def analyze(binary, ep, high, memfile, pht, tag):
    stat = out / f"stat_{tag}.csv"
    cmd = [a.binsec, str(binary), *BASE, "-relse-stat-file", str(stat), "-relse-timeout", str(a.timeout),
           "-entrypoint", ep, "-relse-stat-prefix", tag, "-relse-spectre-pht", pht,
           "-relse-spectre-dyn-pht", "full" if pht != "none" else "none", "-relse-speculative-window", "200",
           "-relse-spectre-stl", "none"]
    if high:
        cmd += ["-relse-high-sym", high]
    if memfile:
        cmd += ["-sse-memory", str(memfile)]
    t0 = time.time()
    try:
        p = subprocess.run(cmd, capture_output=True, text=True, timeout=a.timeout + 300)
        rc, log = p.returncode, p.stdout + p.stderr
    except subprocess.TimeoutExpired as e:
        rc, log = "wallclock-timeout", (e.stdout or "") + (e.stderr or "") if isinstance(e.stdout, str) else ""
    (out / f"log_{tag}.txt").write_text(" ".join(cmd) + "\n\n" + (log if isinstance(log, str) else ""))
    row = {}
    if stat.exists():
        rows = list(csv.DictReader(open(stat)))
        row = rows[-1] if rows else {}
    status = (row.get("exit_code") or "").strip()
    unsupported = "nsupported" in (log or "") or "not_yet_implemented" in (log or "").lower()
    incomplete = any(str(row.get(k, "0")).strip() not in ("0", "") for k in
                     ("max_depth_reached", "max_paths_reached", "solver_timeout_reached", "enum_limit_reached",
                      "timeout_reached", "interrupted", "out_of_memory"))
    viol = int(row["violations"]) if row.get("violations", "").strip().isdigit() else None
    if viol and viol > 0 or status.lower() == "insecure":
        cls = "violated"
    elif status.lower() == "secure" and viol == 0 and not incomplete and not unsupported and rc in (0,):
        cls = "verified_within_model"
    else:
        cls = "unresolved"
    rec = {"tag": tag, "binary": str(binary), "entrypoint": ep, "pht": pht, "label": a.label, "returncode": rc,
           "tool_status": status, "violations": viol, "incomplete_flags": incomplete, "unsupported_instruction": unsupported,
           "classification": cls, "seconds": round(time.time() - t0, 2),
           "x86_instructions": row.get("x86instructions"), "paths": row.get("paths"),
           "transient_paths_pht": row.get("transient_paths_pht"), "max_spec_depth": row.get("max_spec_depth")}
    with (out / "results.jsonl").open("a") as f:
        f.write(json.dumps(rec) + "\n")
    print(json.dumps(rec), flush=True)
    return rec


if a.suite in ("litmus", "all"):
    B = ROOT / "third_party/haunted_bench/src"
    eps = ["case_1", "case_2", "case_3", "case_4", "case_5", "case_6", "case_7", "case_8", "case_9", "case_10",
           "case_11gcc", "case_11ker", "case_11sub", "case_12", "case_13", "case_14"]
    # default memory file of haunted_bench (benchs.py: programs/memory.txt sets esp/ebp)
    for prog, mem in (("litmus-pht/programs/spectrev1", B / "litmus-pht/programs/memory.txt"),
                      ("litmus-pht-masked/programs/spectrev1_masking", B / "litmus-pht-masked/programs/memory.txt")):
        for ep in eps:
            for pht in ("none", "haunted"):
                analyze(B / prog, ep, "secretarray", mem, pht, f"{a.label}_litmus_{pathlib.Path(prog).name}_{ep}_{pht}")

if a.suite in ("sites", "all"):
    BIN = ROOT / "build/haunted"
    MEM = ROOT / "src/haunted/memory.txt"
    cfgs = ["cfg_unprot"] + [f"cfg{c:02d}" for c in range(16)]
    for c in cfgs:
        if a.only and c not in a.only.split(","):
            continue
        for ep in ("case_site0", "case_site1", "case_site2", "case_site3", "case_all"):
            for pht in ("none", "haunted"):
                analyze(BIN / f"sites_{c}", ep, "secretarray", MEM, pht, f"{a.label}_{c}_{ep}_{pht}")
    for ep in ("case_m1", "case_m2", "case_m3"):  # negative controls (mutants), linked into every binary
        analyze(BIN / "sites_cfg15", ep, "secretarray", MEM, "haunted", f"{a.label}_mutant_{ep}")
