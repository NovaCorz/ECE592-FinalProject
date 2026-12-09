#!/usr/bin/env python3
"""AES-NI GCM timing under workload placements (security_interactions/, pre-registered in
docs/EXPERIMENT_PREREGISTRATION.md). Runs on Ookay through the existing worker/evaluator (flock-serialized,
policy-checked, runtime isolation monitor). Every placement is built by problem.trial(), which asserts the
trust-domain policy (S3) before anything runs; dudect replaces job C in its assigned slot, the other five
jobs run in loop mode as co-runners. Raw histogram/JSON files are copied back and the trial record kept.

usage: campaign.py PHASE        PHASE in {pilot, main, followup}
"""
import json, pathlib, random, subprocess, sys

HERE = pathlib.Path(__file__).resolve().parent
SI = HERE.parent
sys.path.insert(0, str(SI.parent / "scripts"))
import problem  # noqa: E402
from evaluator import remote, HOST  # noqa: E402

RAW = SI / "results/raw"
# condition -> (p_cfg, place) or None for isolated; C's SMT sibling noted for the analysis
CONDS = {
    "A_isolated": None,                 # C alone, rest of the machine idle
    "B_reference": (0, 8),              # I+G | P | C | E+M   sibling: none
    "C_independent": (15, 8),           # I+G | P | C | E+M   sibling: none
    "D_sequential": (15, 6),            # I+G | P | C+E | M   sibling: E
    "E_joint": (7, 11),                 # I | G | P+M | C+E   sibling: E
    "F1_sibling_M": (7, 10),            # I | G | P+E | C+M   sibling: M
    "F2_sibling_P": (7, 9),             # I | G | P+C | E+M   sibling: P
}
SEED0 = {"pt": 50000, "key": 51000, "null": 52000, "cal": 53000, "blk": 54000, "ptz": 55000, "memcpy": 56000}


def make(cond, test, run, budget, param=None, delay=3.0, impl="aesni"):
    seed = SEED0[test] + run  # identical fixed inputs across conditions for a given (test, run)
    name = (f"{cond}_{test}_r{run}_{budget // 1000000}M" + ("" if impl == "aesni" else f"_{impl.split('_')[1]}")
            + ("_uniform" if param == "uniform" else ""))
    spec = f"dudecth:{impl}:{test}:{budget}:{seed}:{name}" + (f":{param}" if param is not None else "")
    cfg = CONDS[cond]
    if cfg is None:
        tr = {"id": f"si_{name}", "policy": "smt", "rot_mod": 1, "timeout": 2400,
              "tasks": [{"name": "C", "domain": "A", "workload": spec, "slot": [0, run % 4, 0]}]}
    else:
        tr = problem.trial({"p_cfg": cfg[0], "aes": "aesni", "place": cfg[1]}, "si", rot=run % 4)
        for x in tr["tasks"]:
            if x["name"] == "C":
                x.update(workload=spec, count=1, mode="fixed", delay=delay)
            else:
                x["mode"] = "loop"
        tr.update(id=f"si_{name}", rot_mod=1, timeout=2400)
    return dict(tr, cond=cond, test=test, run=run, budget=budget, name=name)


def plan(phase):
    if phase == "pilot":
        return [make("A_isolated", "pt", 0, 3000000), make("E_joint", "pt", 0, 3000000),
                make("A_isolated", "cal", 0, 3000000, 1), make("E_joint", "blk", 0, 3000000)]
    if phase == "main":  # docs/EXPERIMENT_PREREGISTRATION.md section 4
        B = 30000000
        t = [make(c, "pt", r, B) for c in CONDS for r in range(5)]
        t += [make(c, "null", r, B) for c in ("A_isolated", "B_reference", "E_joint") for r in range(3)]
        t += [make(c, "cal", r, B, 1) for c in ("A_isolated", "B_reference", "E_joint", "F1_sibling_M") for r in range(3)]
        t += [make(c, "key", r, B) for c in ("A_isolated", "E_joint") for r in range(3)]
        t += [make(c, "blk", r, B) for c in ("A_isolated", "E_joint") for r in range(3)]
        return t
    if phase == "followup":  # docs/EXPERIMENT_PREREGISTRATION.md amendment 3
        B, v2, k16 = 30000000, "aesni_v2", "aesni_16k"
        t = [make("A_isolated", "memcpy", r, B, impl=v2) for r in range(2)]                     # proposed_s2
        t += [make(c, "pt", r, B, "uniform", impl=v2) for c, n in (("A_isolated", 3), ("E_joint", 2)) for r in range(n)]  # H11
        t += [make(c, "ptz", r, B) for c in ("A_isolated", "E_joint") for r in range(2)]         # H8 + proposed_s0
        t += [make(c, "pt", r, B, impl=k16) for c in ("A_isolated", "E_joint") for r in range(2)]  # proposed_s1
        t += [make("A_isolated", "key", 0, B, impl=k16)]                                          # proposed_s1
        t += [make("A_isolated", "pt", r, B, "uniform", impl=k16) for r in range(2)]             # H11 at 16 KiB
        t += [make("A_isolated", "memcpy", 0, B, impl=k16)]                                       # H11 at 16 KiB
        rr = make("F2_sibling_P", "pt", 0, B)  # same-seed rerun of the trial perturbed by the unlocked compile
        for x in rr["tasks"]:
            if x["name"] == "C":
                x["workload"] = x["workload"].replace("F2_sibling_P_pt_r0_30M", "F2_sibling_P_pt_r0_30M_rerun")
        rr.update(id=rr["id"] + "_rerun", name=rr["name"] + "_rerun")
        return t + [rr]
    if phase == "followup2":  # docs/EXPERIMENT_PREREGISTRATION.md amendment 4 (post hoc)
        B = 30000000
        t = [make("A_isolated", "memcpy", r, B, "uniform", impl="aesni_16k") for r in range(2)]  # R1
        t += [make("A_isolated", "pt", r, B, "uniform", impl="aesni_16kus") for r in range(2)]   # R2
        t += [make("A_isolated", "memcpy", 0, B, "uniform", impl="aesni_16kus")]                 # R3
        return t
    raise SystemExit(f"unknown phase {phase}")


def fetch(name):
    dst = RAW / "hist"
    dst.mkdir(parents=True, exist_ok=True)
    r = subprocess.run(["rsync", "-a", "--remove-source-files", f"{HOST}:xl/security_interactions/results/raw/hist/{name}.*",
                        str(dst) + "/"], capture_output=True, text=True)
    if r.returncode == 0:
        subprocess.run(["gzip", "-f", "-1", str(dst / f"{name}.hist")])
    return r.returncode == 0


def main():
    phase = sys.argv[1]
    trials = plan(phase)
    random.Random(f"si-{phase}").shuffle(trials)  # interleave conditions to spread drift
    out = RAW / f"{phase}.jsonl"
    done = {json.loads(l)["id"] for l in open(out)} if out.exists() else set()
    with out.open("a") as fh:
        for tr in trials:
            if tr["id"] in done:
                continue
            meta = {k: tr.pop(k) for k in ("cond", "test", "run", "budget", "name")}
            rec = remote([tr], timeout=3000)[0]
            rec.update(meta, fetched=fetch(meta["name"]))
            for L in rec.get("instances", {}).values():  # keep record small: drop long co-runner tails
                for i in L:
                    if "tail" in i and not i["tail"].count("DUDECT"):
                        i["tail"] = i["tail"][-200:]
            fh.write(json.dumps(rec) + "\n")
            fh.flush()
            iso = rec.get("isolation") or {}
            print(meta["name"], rec.get("status"), rec.get("all_ok"), rec.get("mapping"),
                  "viol", rec.get("violations"), "mon", iso.get("n_cross_domain"), iso.get("n_affinity_violations"),
                  "fetched", rec["fetched"], flush=True)


if __name__ == "__main__":
    main()
