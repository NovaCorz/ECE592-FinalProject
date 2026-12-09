#!/usr/bin/env python3
"""Final-campaign hardware driver (docs/PROTOCOL.md). Reuses expansion_campaign/scripts/camp.py unchanged; only the
output root (raw/, logs/) is redirected to final_campaign/ and the new environments are registered here.
usage: fc.py calib | levels | plan EXP | run {XA|XB|confirm} [--reps 3] [--seed 0]"""
import argparse, json, pathlib, statistics, sys

FC = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(FC.parent / "expansion_campaign/scripts"))
import camp  # noqa: E402

camp.CAMP = FC  # raw/<EXP>.jsonl, logs/hw_ledger.jsonl, logs/host_gate.jsonl now go to final_campaign/
R = FC / "results"
TSTAR = 4.678  # D-MIX full-joint makespan (s), PROTOCOL.md Experiment A
XA_CRYPTO = {"ossl1": ("ossl", 1), "noavx1": ("ossl_noavx", 1), "ossl2": ("ossl", 2)}
XA_APP = ["gcc_lfence", "gcc_mixed", "icx_mask"]
XA_OS = ["part2", "pl00", "pl01", "pl02", "pl11", "coresched"]
XB_BUILDS = ["gcc13_L1_cfg00", "gcc13_L1_cfg07", "gcc13_L1_cfg15", "icx_mask", "icx_lfence", "icx_slh"]
XB_OS = {"XB_CMP": ["part2", "coresched", "pl09", "pl07", "pl05"], "XB_DOM": ["part2", "coresched", "pl07", "pl04", "pl03"],
         "XB_MEM": XA_OS, "XB_NC": ["part2", "coresched", "pl10", "pl07", "pl04"]}

P600, P200 = ("A", "spec2:{app}:600000000", 1), ("A", "spec2:{app}:200000000", 1)
camp.SCEN["CAL"] = {"C": ("A", "aead:ossl:4096:16384:1", 1)}
for c in ("NC", "NEAR", "CRIT", "CRIT1K"):
    camp.SCEN["XA_" + c] = dict(camp.DENV["MIX"])
camp.SCEN["XB_CMP"] = dict(camp.SCEN["CMP"], P=P600)
camp.SCEN["XB_DOM"] = dict(camp.SCEN["DOM"], P=P600)
camp.SCEN["XB_NC"] = dict(camp.SCEN["W1"], P=P200)
camp.SCEN["XB_MEM"] = dict(camp.DENV["MEM"], P=P600, C=("A", "aead:ossl:8192:16384:1", 1))

_trial = camp.trial


def trial(scen, cfg, tid, cores, jobs=None):
    """camp.trial + the two-thread rule: a 2-thread C alone on its core in a pinned placement gets both siblings."""
    tr = _trial(scen, cfg, tid, cores, jobs)
    if XA_CRYPTO.get(cfg.get("crypto"), (0, 1))[1] == 2:
        o = camp.os_levels(scen)[cfg["os"]]
        if o["kind"] == "pinned":
            for core, grp in zip(cores, o["cores"]):
                if tuple(grp) == ("C",):
                    next(t for t in tr["tasks"] if t["name"] == "C")["cpus"] = list(core)
    return tr


camp.trial = trial
LOCK = FC / "logs/.sec.lock"
_run = camp.Lab.run


def locked_run(self, trials, why, raw_p, timeout=3600):
    """camp.Lab.run under the controller-wide lock shared with replay.ReplayLab: gate-before, run and gate-after of one
    process never overlap another controller process's block (so our own work is never seen as foreign load)."""
    import fcntl
    with open(LOCK, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        return _run(self, trials, why, raw_p, timeout)


camp.Lab.run = locked_run


def xa_jobs(cond, crypto, lv):
    impl, thr = XA_CRYPTO[crypto]
    mib, req = lv["XA"][cond]["mib"], lv["XA"][cond]["req"]
    return dict(camp.SCEN["XA_" + cond], P=("A", "{app_w}", 1), C=("A", f"aead:{impl}:{mib}:{req}:{thr}", 1))


def design(exp):
    if exp == "calib":
        return [("CAL", {"os": "pl00", "req": r}, {"C": ("A", f"aead:ossl:4096:{r}:1", 1)}) for r in (16384, 1024)]
    lv = json.load(open(R / "levels.json"))
    if exp == "XA":
        return [("XA_" + c, {"app": a, "crypto": k, "os": o}, xa_jobs(c, k, lv))
                for c in lv["XA"] for a in XA_APP for k in XA_CRYPTO for o in XA_OS]
    if exp == "XB":
        return [(s, {"app": b, "os": o}) for s in XB_OS for b in XB_BUILDS for o in XB_OS[s]]
    if exp == "confirm":
        out = []
        for c in json.load(open(R / "confirm_set.json")):
            j = xa_jobs(c["scen"][3:], c["cfg"]["crypto"], lv) if c["scen"].startswith("XA_") else None
            out.append((c["scen"], c["cfg"], j) if j else (c["scen"], c["cfg"]))
        return out
    raise SystemExit("unknown experiment")


def levels():
    """Experiment A sizes from the calibration (rule in PROTOCOL.md); written once."""
    p = R / "levels.json"
    assert not p.exists(), "refusing to overwrite results/levels.json"
    t = {}
    for x in camp.XE.jl_read(FC / "raw/calib.jsonl"):
        if camp.valid(x):
            t.setdefault(x["trial"]["cfg"]["req"], []).append(x["makespan"] / 4.0)  # s per GiB
    t16, t1 = statistics.median(t[16384]), statistics.median(t[1024])
    mib = lambda s, tg: int(round(s * TSTAR / tg * 1024 / 256)) * 256
    out = {"calibration_s_per_GiB": {"16384": t16, "1024": t1, "reps": {k: len(v) for k, v in t.items()}}, "TSTAR": TSTAR,
           "XA": {"NC": {"mib": 8192, "req": 16384}, "NEAR": {"mib": mib(0.6, t16), "req": 16384},
                  "CRIT": {"mib": mib(1.0, t16), "req": 16384}, "CRIT1K": {"mib": mib(1.0, t1), "req": 1024}}}
    out["XA"]["NC"]["solo_fraction_of_TSTAR"] = 8 * t16 / TSTAR
    json.dump(out, open(p, "w"), indent=1)
    print(json.dumps(out, indent=1))


def selfcheck():
    """No hardware: OS-level names match the earlier landscapes; the two-thread rule only touches pl11-like cases."""
    for new, old in (("XA_NC", "D_MIX"), ("XB_MEM", "D_MEM"), ("XB_CMP", "CMP"), ("XB_DOM", "DOM"), ("XB_NC", "W1")):
        a, b = camp.os_levels(new), camp.os_levels(old)
        assert {k: camp.describe_os(v) for k, v in a.items()} == {k: camp.describe_os(v) for k, v in b.items()}, new
    for s, lv in XB_OS.items():
        assert all(o in camp.os_levels(s) for o in lv), s
    cores = camp.HOST_CORES["ookay"]
    lv = {"XA": {"NC": {"mib": 8192, "req": 16384}}}
    for o, want in (("pl11", 2), ("pl00", 1), ("part2", 4)):
        tr = trial("XA_NC", {"app": "icx_mask", "crypto": "ossl2", "os": o}, "x", cores, xa_jobs("NC", "ossl2", lv))
        c = next(t for t in tr["tasks"] if t["name"] == "C")
        assert len(c["cpus"]) == want and c["workload"] == "aead:ossl:8192:16384:2", (o, c)
    tr = trial("XA_NC", {"app": "icx_mask", "crypto": "ossl1", "os": "pl11"}, "x", cores, xa_jobs("NC", "ossl1", lv))
    assert len(next(t for t in tr["tasks"] if t["name"] == "C")["cpus"]) == 1
    tr = trial("XB_NC", {"app": "icx_slh", "os": "pl10"}, "x", cores)
    assert next(t for t in tr["tasks"] if t["name"] == "P")["workload"] == "spec2:icx_slh:200000000"
    print("fc selfcheck pass")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["calib", "levels", "plan", "run", "selfcheck"])
    ap.add_argument("exp", nargs="?")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    if a.cmd == "selfcheck":
        return selfcheck()
    if a.cmd == "levels":
        return levels()
    exp = "calib" if a.cmd == "calib" else a.exp
    d = design(exp)
    print(exp, len(d), "configurations,", len(d) * a.reps, "trials")
    if a.cmd in ("run", "calib"):
        camp.run_design(exp, d, "ookay", a.reps, a.seed)
        camp.run_design(exp, d, "ookay", a.reps, a.seed + 100)  # second pass: repetitions discarded by the gate


if __name__ == "__main__":
    main()
