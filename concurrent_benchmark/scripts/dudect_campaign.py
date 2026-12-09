#!/usr/bin/env python3
"""Experiment 2 driver (pre-registered in docs/PREREG_EXPERIMENTS_2026-11-28.md).
usage: dudect_campaign.py examples OUTDIR      dudect's own examples (infrastructure validation)
       dudect_campaign.py main OUTDIR          8 conditions x {key, pt} x 3 runs + harness positive control"""
import json, pathlib, random, subprocess, sys
import problem
from evaluator import remote, HOST

mode, out = sys.argv[1], pathlib.Path(sys.argv[2])
out.mkdir(parents=True, exist_ok=True)
BUDGET = 5000000

if mode == "examples":
    expect = {"aes32_O2": True, "donnabad_O2": True, "simple_O0": True,
              "donna_O2": False, "aesbitsliced_O2": False, "simple_O2": False}
    script = "cd ~/xl/third_party/dudect\nfor x in %s; do\n  echo \"== $x\"\n  timeout 120 taskset -c 0 ./dudect_$x | tail -2\n  echo \"exit=${PIPESTATUS[0]}\"\ndone\n" % " ".join(expect)
    r = subprocess.run(["ssh", "-o", "BatchMode=yes", HOST, "cd ~/xl && flock results/.hw.lock bash -s"],
                       input=script, capture_output=True, text=True, timeout=1800)
    (out / "examples.txt").write_text(r.stdout + r.stderr)
    res = {}
    for blk in r.stdout.split("== ")[1:]:
        name = blk.split()[0]
        leaked = "exit=124" not in blk  # dudect exits on its own only when it detects leakage
        res[name] = {"expected_leak": expect[name], "observed_leak": leaked, "agree": leaked == expect[name],
                     "last": blk.strip().splitlines()[-2] if len(blk.strip().splitlines()) > 1 else ""}
    (out / "examples.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))
    sys.exit(0)

CONDS = [("aesni_isolated", "aesni", None), ("vpaes_isolated", "vpaes", None),
         ("reference", "aesni", (0, 8)), ("independent", "aesni", (15, 8)), ("seq_app_first", "aesni", (15, 6)),
         ("joint_p07", "aesni", (7, 11)), ("joint_alt_p11", "aesni", (11, 11)), ("vpaes_joint_placement", "vpaes", (7, 11))]


def make(cond, impl, cfg, test, run):
    seed = 1000 * [c[0] for c in CONDS].index(cond) + 10 * ["key", "pt"].index(test) + run if test != "leaky" else 9000 + run
    spec = f"dudect:{impl}:{test}:{BUDGET}:{seed}"
    tid = f"dudect_{cond}_{test}_r{run}"
    if cfg is None:
        return {"id": tid, "policy": "smt", "rot_mod": 1, "timeout": 900,
                "tasks": [{"name": "C", "domain": "A", "workload": spec, "slot": [0, run % 4, 0]}]}
    t = problem.trial({"p_cfg": cfg[0], "aes": impl, "place": cfg[1]}, "dudect", rot=run % 4)
    for x in t["tasks"]:
        if x["name"] == "C":
            x.update(workload=spec, count=1, mode="fixed")
        else:
            x["mode"] = "loop"
    return dict(t, id=tid, rot_mod=1, timeout=900)


trials = [(c, t, r, make(c, i, g, t, r)) for c, i, g in CONDS for t in ("key", "pt") for r in range(3)]
trials += [("harness_leaky_control", "leaky", r, make("aesni_isolated", "aesni", None, "leaky", r)) for r in range(3)]
for c, t, r, tr in trials:
    if c == "harness_leaky_control":
        tr["id"] = f"dudect_leakyctl_r{r}"
random.Random(28).shuffle(trials)
done = set()
f = out / "raw.jsonl"
if f.exists():
    done = {json.loads(l)["id"] for l in open(f)}
with f.open("a") as fh:
    for c, t, r, tr in trials:
        if tr["id"] in done:
            continue
        rec = remote([tr])[0]
        txt = (rec.get("instances", {}).get("C") or [{}])[0].get("tail", "")
        line = next((l for l in txt.splitlines() if l.startswith('{"test"')), None)
        rec.update(condition=c, test=t, run=r, dudect=json.loads(line) if line else None)
        fh.write(json.dumps(rec) + "\n"); fh.flush()
        print(c, t, r, rec.get("status"), rec["dudect"] and {k: rec["dudect"][k] for k in ("max_t", "measurements", "leakage_found")}, flush=True)
