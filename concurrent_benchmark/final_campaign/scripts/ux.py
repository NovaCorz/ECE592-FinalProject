#!/usr/bin/env python3
"""Experiment U (PROTOCOL.md Amendment 3): targeted three-layer factorial on Upgrade (i7-8700, Coffee Lake), using only
its two complete SMT cores (CPUs 0/6 and 1/7) of our affinity mask.
Jobs = the trust-domain-A subset of D-MIX: P (Spectre-V1 lookup service, 600M iterations), C (AES-128-GCM service,
aead_bench 8 GiB @ 16 KiB), E (NPB ep.A), M (NPB mg.A x3). Layers: app (6 S1-admitted builds) x crypto (3 S2-admitted
implementations) x placement (3 core pairings + OS-scheduled float). Standalone runs of every job at every level,
interleaved with the factorial, for weighted speedup / maximum slowdown.
Reuses camp.py/fc.py/cworker.py unchanged; only adds a per-host lock, a separate gate log and an Upgrade budget guard.
usage: ux.py plan | selfcheck | run [--reps 3] [--seed 0]"""
import argparse, fcntl, json, sys

import fc

camp = fc.camp
FC = fc.FC
CAP_H = 1.25  # Upgrade share of the 4.0 h hardware cap (Amendment 3)
APP = ["gcc_lfence", "gcc_mixed", "gcc_mask", "icx_lfence", "icx_mask", "icx_slh"]
CRYPTO = ["ossl@16384", "ossl_noavx@16384", "bssl_ni@16384"]
JOBS = {"P": ("A", "{app_w}", 1), "C": ("A", "{crypto_w}", 1), "E": ("A", "npb:ep.A", 1), "M": ("A", "npb:mg.A", 3)}
OS = {"pPC": {"kind": "pinned", "cores": [("P", "C"), ("E", "M")]},
      "pPE": {"kind": "pinned", "cores": [("P", "E"), ("C", "M")]},
      "pPM": {"kind": "pinned", "cores": [("P", "M"), ("C", "E")]},
      "float": {"kind": "partition", "b_cores": 0}}  # one trust domain: all four float on CPUs 0,1,6,7 (Linux CFS)
BASE = {"app": "gcc_lfence", "crypto": "ossl@16384", "os": "float"}  # conservative build, default library, OS scheduling
camp.SCEN["U"] = JOBS
for _j in JOBS:
    camp.SCEN["U_SOLO_" + _j] = {_j: JOBS[_j]}

_osl = camp.os_levels


def os_levels(scen, ncores=4):
    if scen == "U":
        return OS
    if scen.startswith("U_SOLO_"):
        return {"solo": {"kind": "pinned", "cores": [(scen[7:],)]}}  # alone on CPU 0, sibling 6 and core 1 idle
    return _osl(scen, ncores)


camp.os_levels = os_levels
_init = camp.Lab.__init__


def lab_init(self, host):
    _init(self, host)
    self.gate_p = FC / f"logs/host_gate_{host}.jsonl"  # keep Ookay's gate log (watched by the chain) clean


def run_guarded(self, trials, why, raw_p, timeout=3600):
    """fc's unlocked camp.Lab.run under a per-host lock (Ookay's chain holds logs/.sec.lock while it waits), refusing to
    start a block once the Upgrade ledger total reaches CAP_H."""
    used = sum(x.get("wall_s", 0) for x in camp.XE.jl_read(FC / "logs/hw_ledger.jsonl") if x.get("host") == self.host) / 3600
    if used >= CAP_H:
        raise SystemExit(f"Upgrade budget reached: {used:.2f} h >= {CAP_H} h")
    with open(FC / f"logs/.{self.host}.lock", "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        return fc._run(self, trials, why, raw_p, timeout)


camp.Lab.__init__, camp.Lab.run = lab_init, run_guarded


def design():
    d = [("U", {"app": a, "crypto": c, "os": o}) for a in APP for c in CRYPTO for o in OS]
    d += [("U_SOLO_P", {"app": a, "os": "solo"}) for a in APP]
    d += [("U_SOLO_C", {"crypto": c, "os": "solo"}) for c in CRYPTO]
    d += [("U_SOLO_E", {"os": "solo"}), ("U_SOLO_M", {"os": "solo"})]
    return d


def selfcheck():
    cores = camp.HOST_CORES["upgrade"]
    assert cores == [(0, 6), (1, 7)]
    cpus = lambda tr: {t["name"]: t["cpus"] for t in tr["tasks"]}
    wl = lambda tr: {t["name"]: (t["workload"], t["count"]) for t in tr["tasks"]}
    tr = fc.trial("U", {"app": "icx_slh", "crypto": "ossl_noavx@16384", "os": "pPC"}, "x", cores)
    assert cpus(tr) == {"P": [0], "C": [6], "E": [1], "M": [7]} and tr["sched"] == "affinity"
    assert wl(tr) == {"P": ("spec2:icx_slh:600000000", 1), "C": ("aead:ossl_noavx:8192:16384:1", 1),
                      "E": ("npb:ep.A", 1), "M": ("npb:mg.A", 3)}, wl(tr)
    assert cpus(fc.trial("U", {"app": "gcc_mask", "crypto": "bssl_ni@16384", "os": "pPM"}, "x", cores)) == {"P": [0], "M": [6], "C": [1], "E": [7]}
    assert all(v == [0, 1, 6, 7] for v in cpus(fc.trial("U", {"app": "gcc_mixed", "crypto": "ossl@16384", "os": "float"}, "x", cores)).values())
    tr = fc.trial("U_SOLO_P", {"app": "gcc_lfence", "os": "solo"}, "x", cores)
    assert cpus(tr) == {"P": [0]} and wl(tr) == {"P": ("spec2:gcc13_L1_cfg00:600000000", 1)}
    assert wl(fc.trial("U_SOLO_C", {"crypto": "bssl_ni@16384", "os": "solo"}, "x", cores)) == {"C": ("aead:bssl_ni:8192:16384:1", 1)}
    assert wl(fc.trial("U_SOLO_M", {"os": "solo"}, "x", cores)) == {"M": ("npb:mg.A", 3)}
    assert all(a in camp.APP_W for a in APP) and all(c in camp.CRYPTO_W for c in CRYPTO)
    assert len(design()) == 72 + 11
    print("ux selfcheck pass")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["plan", "selfcheck", "run"])
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    a = ap.parse_args()
    if a.cmd == "selfcheck":
        return selfcheck()
    d = design()
    print("U", len(d), "configurations,", len(d) * a.reps, "trials")
    if a.cmd == "run":
        camp.run_design("U", d, "upgrade", a.reps, a.seed)
        camp.run_design("U", d, "upgrade", a.reps, a.seed + 100)  # second pass: repetitions discarded by the gate


if __name__ == "__main__":
    sys.exit(main())
