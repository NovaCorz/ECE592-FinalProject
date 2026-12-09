#!/usr/bin/env python3
"""Stage-1 feasibility screens on the lab host (controller only dispatches over SSH; never measures locally).
usage: screen.py {pairs|threads|coexec} [--host ookay] [--reps N]
Writes ../hardware/screen_<name>.jsonl (refuses to overwrite). Trials are shuffled with a fixed seed.
Cores used: physical cores {0,4} {1,5} {3,7}; core {2,6} is avoided while an external process occupies cpu2."""
import argparse, json, pathlib, random, subprocess, sys

EXT = pathlib.Path(__file__).resolve().parents[1]
HOSTS = {"ookay": "ookay.ece.ncsu.edu", "upgrade": "upgrade.ece.ncsu.edu"}


def remote(trials, host, timeout=3600):
    cmd = ["ssh", "-o", "BatchMode=yes", HOSTS[host],
           "cd ~/xl && XL_LAB=1 flock results/.hw.lock python3 ext/scripts/xworker.py eval"]
    r = subprocess.run(cmd, input=json.dumps({"trials": trials}), capture_output=True, text=True, timeout=timeout)
    if r.returncode:
        raise RuntimeError(r.stderr[-1500:])
    return json.loads(r.stdout)["results"]


def T(name, dom, w, cpus, mode="fixed", count=1):
    return {"name": name, "domain": dom, "workload": w, "cpus": cpus, "mode": mode, "count": count}


CRYPTO = {"gcm": 8192, "gcm_noavx": 6144, "chacha": 4096, "chacha_noavx2": 2048}  # ~2 s alone each
SIBS = {"none": None, "P_lfence": "spectre:L1_cfg00:600000000", "P_mask": "spectre:L1_cfg15:600000000",
        "E": "npb:ep.A", "M": "npb:mg.A", "I": "npb:is.A", "C_gcm": "crypto:gcm:8192"}


def pairs(reps):
    out = []
    for c, mib in CRYPTO.items():
        for s, w in SIBS.items():
            for r in range(reps):
                core = [(0, 4), (1, 5), (3, 7)][r % 3]
                t = [T("C", "A", f"crypto:{c}:{mib}", [core[0]])]
                if w:
                    t.append(T("S", "A", w, [core[1]], mode="loop"))
                out.append({"id": f"pairs_{c}_{s}_r{r}", "sched": "affinity", "tasks": t})
    return out


def threads(reps):
    out = []
    for b in ("ep.A", "mg.A", "is.A", "cg.A", "ft.A"):
        for lay, cpus, thr in (("t1", [0], 1), ("t2_sib", [0, 4], 2), ("t2_cores", [0, 1], 2)):
            for r in range(reps):
                out.append({"id": f"thr_{b}_{lay}_r{r}", "sched": "affinity",
                            "tasks": [T("J", "A", f"omp:{b}:{thr}", cpus)]})
    return out


def coexec(reps):
    """Probe pairs: 3 per domain on the 6 usable CPUs. Modes: core scheduling (all six CPUs), static partition."""
    six = [0, 1, 3, 4, 5, 7]
    out = []
    for r in range(reps):
        for mode in ("coresched", "partition"):
            tasks = []
            for d, k in (("A", 0), ("B", 1)):
                for i in range(3):
                    cpus = six if mode == "coresched" else ([0, 4, 1, 5] if d == "A" else [3, 7])
                    tasks.append(T(f"{d}{i}", d, f"coexec:8:{mode}_r{r}_{d}{i}", cpus))
            out.append({"id": f"coexec_{mode}_r{r}", "sched": "coresched" if mode == "coresched" else "affinity",
                        "tasks": tasks})
    return out


def mech3(reps):
    """3-core preliminary (cores {0,4},{1,5},{3,7}): S3 mechanism x p_cfg x M threads on a W1-like batch."""
    A_cpus, B_cpus, six = [0, 4, 1, 5], [3, 7], [0, 1, 3, 4, 5, 7]
    out = []
    for p in (0, 11):
        for mt in (1, 2):
            for mech in ("pinned", "partition", "coresched"):
                if mech == "pinned" and mt == 2:
                    continue
                jobs = [("P", "A", f"spectre:L1_cfg{p:02d}:600000000", 1, [0]), ("C", "A", "crypto:gcm:8192", 1, [4]),
                        ("E", "A", "npb:ep.A", 1, [1]), ("M", "A", f"omp:mg.A:{mt}", 3, [5]),
                        ("I", "B", "npb:is.A", 3, [3]), ("G", "B", "npb:cg.A", 3, [7])]
                for r in range(reps):
                    tasks = [T(n, d, w, pin if mech == "pinned" else (six if mech == "coresched" else
                                                                      (A_cpus if d == "A" else B_cpus)), count=k)
                             for n, d, w, k, pin in jobs]
                    out.append({"id": f"mech3_p{p:02d}_M{mt}_{mech}_r{r}",
                                "sched": "coresched" if mech == "coresched" else "affinity", "tasks": tasks})
    return out


def timing3(reps):
    """Positive-control sensitivity of the deployed-context timing test (existing dudect histogram harness, cal K=1)
    with C's slot taken by the harness, other jobs looping, in the 3-core p11 batch under each S3 mechanism."""
    A_cpus, B_cpus, six = [0, 4, 1, 5], [3, 7], [0, 1, 3, 4, 5, 7]
    out = []
    for r in range(reps):
        for mech in ("pinned", "partition", "coresched"):
            name = f"EXT_timing3_{mech}_cal_r{r}"
            jobs = [("P", "A", "spectre:L1_cfg11:600000000", [0]),
                    ("C", "A", f"dudecth:aesni:cal:30000000:{73500 + r}:{name}:1", [4]),
                    ("E", "A", "npb:ep.A", [1]), ("M", "A", "npb:mg.A", [5]), ("I", "B", "npb:is.A", [3]),
                    ("G", "B", "npb:cg.A", [7])]
            tasks = []
            for n, d, w, pin in jobs:
                t = T(n, d, w, pin if mech == "pinned" else (six if mech == "coresched" else
                                                             (A_cpus if d == "A" else B_cpus)),
                      mode="fixed" if n == "C" else "loop")
                if n == "C":
                    t["delay"] = 3.0
                tasks.append(t)
            out.append({"id": name, "sched": "coresched" if mech == "coresched" else "affinity", "tasks": tasks,
                        "timeout": 2400})
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("screen", choices=["pairs", "threads", "coexec", "mech3", "timing3"])
    ap.add_argument("--host", default="ookay")
    ap.add_argument("--reps", type=int, default=2)
    a = ap.parse_args()
    trials = globals()[a.screen](a.reps)
    random.Random(20261205).shuffle(trials)
    out = EXT / "hardware" / f"screen_{a.screen}_{a.host}.jsonl"
    assert not out.exists(), "refusing to overwrite"
    with out.open("w") as f:
        step = 1 if a.screen.startswith("timing") else 8
        for i in range(0, len(trials), step):
            for rec in remote(trials[i:i + step], a.host):
                f.write(json.dumps(rec) + "\n")
            f.flush()
            print(f"{min(i + step, len(trials))}/{len(trials)}", flush=True)


if __name__ == "__main__":
    sys.exit(main())
