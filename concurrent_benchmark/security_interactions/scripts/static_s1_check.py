#!/usr/bin/env python3
"""Static S1 check of the x86-64 Spectre binaries DEPLOYED on Ookay (requested as 'NEW' by agents
proposed_s0/s1/s2). Copies the binaries under the hardware lock, disassembles them off-host, applies the
existing structural rule (build_spectre.structural: LFENCE or CMP/SBB mask strictly between the bounds-check
branch and the protected load) and records, per site, the instruction sequence from the bounds compare to the
load. This is a structural pattern check, not a proof and not a leakage test.
usage: static_s1_check.py CFG [CFG ...]"""
import hashlib, json, pathlib, re, subprocess, sys, tarfile, io

SI = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SI.parent / "scripts"))
import build_spectre as bs  # noqa: E402
from evaluator import HOST  # noqa: E402

out = SI / "results/raw/static_s1"
out.mkdir(parents=True, exist_ok=True)
cfgs = [int(c) for c in sys.argv[1:]]
names = " ".join(f"build/spectre/L1_cfg{c:02d}" for c in cfgs)
tar = subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, f"cd ~/xl && flock results/.hw.lock tar c {names}"],
                     capture_output=True, check=True).stdout
tarfile.open(fileobj=io.BytesIO(tar)).extractall(out)
res = []
for c in cfgs:
    exe = out / f"build/spectre/L1_cfg{c:02d}"
    asm = subprocess.run(["objdump", "-d", "-M", "intel", str(exe)], capture_output=True, text=True, check=True).stdout
    (out / f"L1_cfg{c:02d}.objdump.txt").write_text(asm)
    try:
        checks, err = bs.structural(asm, c), None
    except ValueError as e:
        checks, err = None, str(e)
    seqs = []
    for site in range(4):
        b = bs.body(asm, f"protected_site{site}")
        ins = [re.sub(r"\s+", " ", ln.split("\t")[-1]).strip() for ln in b.splitlines() if "\t" in ln]
        i0 = next((i for i, x in enumerate(ins) if x.startswith("cmp")), 0)
        i1 = next((i for i, x in enumerate(ins) if re.match(r"mov eax,DWORD PTR \[", x)), len(ins) - 1)
        seqs.append({"site": site, "bit": (c >> site) & 1, "expected": "mask (CMP/SBB/AND)" if (c >> site) & 1 else "LFENCE",
                     "sequence_cmp_to_load": ins[i0:i1 + 1]})
    callers = [ln for ln in bs.body(asm, "run_workload").splitlines() if "call" in ln and "protected_site" in ln]
    res.append({"p_cfg": c, "sha256": hashlib.sha256(exe.read_bytes()).hexdigest(), "structural_check": checks,
                "error": err, "sites": seqs, "run_workload_calls_protected_sites": len(callers)})
(out / "static_s1_check.json").write_text(json.dumps(res, indent=1))
for r in res:
    print(f"p_cfg {r['p_cfg']:02d}: {'PASS' if r['structural_check'] else 'FAIL ' + r['error']}  calls={r['run_workload_calls_protected_sites']}")
    for s in r["sites"]:
        print(f"   site {s['site']} expect {s['expected']}: {' ; '.join(s['sequence_cmp_to_load'])}")
