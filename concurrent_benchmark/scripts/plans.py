#!/usr/bin/env python3
"""Generate static trial plans. Usage: plans.py calib OUT.json | feas OUT.json [opts]"""
import json, random, sys

def iso(i, w, rep, slot=(0, 0, 0), timeout=400):
    return {"id": f"iso_{w.replace(':', '_')}_r{rep}", "rot": rep, "timeout": timeout,
            "tasks": [{"name": "W", "workload": w, "domain": "A", "slot": list(slot)}]}

def calib(seed=1):
    ws = [f"npb:{b}.A" for b in "ep cg mg is ft bt lu sp".split()] + [f"npb:{b}.B" for b in "ep cg mg is ft".split()]
    ws += [f"spectre:{v}_{c}:200000000" for v in ("L1", "LLC") for c in ("unprot", "cfg00", "cfg07", "cfg15")]
    trials = [iso(0, w, r) for w in ws for r in range(2)]
    random.Random(seed).shuffle(trials)
    return {"domains_needed": 2, "trials": trials}

def feas(iters_l1, iters_llc, reps=5, seed=2, cfgs=(0, 7, 15), partners=("npb:mg.B", "npb:ep.B"), bg=("cg.B", "is.B"),
         smt=False):
    """Phase A factorial on L3-domain (CCX) placement under a trust-domain LLC-isolation policy.
    Domain A = {P (Spectre-protected app), X (partner)}; domain B = background tenant pair (always
    in its own L3 domain, slot 2). pack: P,X share L3 domain 0. spread: X alone in domain 1.
    Partners/background run in loop mode so P (fixed work) is fully overlapped."""
    iters = {"L1": iters_l1, "LLC": iters_llc}
    trials = []
    for rep in range(reps):
        for v in ("L1", "LLC"):
            for cfg in cfgs:
                P = {"name": "P", "workload": f"spectre:{v}_cfg{cfg:02d}:{iters[v]}", "domain": "A", "slot": [0, 0, 0], "delay": 2.0}
                if smt:  # one L3 domain; B on its own physical core(s) at the top of the chip
                    B = [{"name": f"B{i}", "workload": f"npb:{w}", "domain": "B", "slot": [0, -1 - i, 0], "mode": "loop"} for i, w in enumerate(bg)]
                else:
                    B = [{"name": f"B{i}", "workload": f"npb:{w}", "domain": "B", "slot": [2, i, 0], "mode": "loop"} for i, w in enumerate(bg)]
                trials.append({"id": f"iso_{v}_c{cfg}_r{rep}", "rot": rep, "cell": {"var": v, "cfg": cfg, "place": "alone", "partner": None},
                               "tasks": [P] + B})
                for x in partners:
                    places = (("pack", [0, 0, 1]), ("spread", [0, 1, 0])) if smt else (("pack", [0, 1, 0]), ("spread", [1, 0, 0]))
                    for place, slot in places:
                        X = {"name": "X", "workload": x, "domain": "A", "slot": slot, "mode": "loop"}
                        trials.append({"id": f"{v}_c{cfg}_{x}_{place}_r{rep}", "rot": rep,
                                       "cell": {"var": v, "cfg": cfg, "place": place, "partner": x}, "tasks": [P, X] + B})
    random.Random(seed).shuffle(trials)
    if smt:  # controller on the sibling of core 1 is unused only in pack; use core -2 thread 1 instead
        return {"domains_needed": 1, "policy": "smt", "controller_slot": [0, -2, 1],
                "trials": [dict(t, policy="smt") for t in trials]}
    return {"domains_needed": 3, "trials": trials}

ZEN_EVENTS = ["task-clock", "cycles:u", "instructions:u", "ls_dmnd_fills_from_sys.local_l2:u",
              "ls_dmnd_fills_from_sys.local_ccx:u", "ls_dmnd_fills_from_sys.dram_io_near:u", "ls_alloc_mab_count:u"]


def mech(reps=5, seed=3, iters_llc=100000000, iters_s3=600000000):
    """Phase C on Zen: (1) LLC-variant MLP / fill-source mechanism, (2) pre-registered flip test."""
    bg = [{"name": f"B{i}", "workload": f"npb:{w}", "domain": "B", "slot": [2, i, 0], "mode": "loop"}
          for i, w in enumerate(("cg.B", "is.B"))]
    places = {"alone": None, "pack": [0, 1, 0], "spread": [1, 0, 0]}
    cells = [("LLC", c, iters_llc) for c in ("unprot", "cfg00", "cfg07", "cfg15")]
    cells += [(f"S3_{k}", c, iters_s3) for k in (64, 512, 4096) for c in ("cfg07", "cfg15")]
    trials = []
    for rep in range(reps):
        for var, c, it in cells:
            for place, slot in places.items():
                P = {"name": "P", "workload": f"spectre:{var}_{c}:{it}", "domain": "A", "slot": [0, 0, 0], "delay": 2.0}
                tasks = [P] + bg
                if slot:
                    tasks.append({"name": "X", "workload": "npb:mg.B", "domain": "A", "slot": slot, "mode": "loop"})
                trials.append({"id": f"mech_{var}_{c}_{place}_r{rep}", "rot": rep, "tasks": tasks,
                               "cell": {"var": var, "cfg": -1 if c == "unprot" else int(c[3:]), "place": place,
                                        "partner": "mg.B" if slot else None}})
    random.Random(seed).shuffle(trials)
    return {"domains_needed": 3, "events": ZEN_EVENTS, "trials": trials}


if __name__ == "__main__":
    kind, out = sys.argv[1], sys.argv[2]
    if kind == "calib":
        plan = calib()
    elif kind == "feas":
        plan = feas(*map(int, sys.argv[3:5]))
    elif kind == "mech":
        plan = mech()
    elif kind == "feas_smt_nobg":  # host with only 2 complete SMT cores in our cpuset (upgrade)
        plan = feas(int(sys.argv[3]), int(sys.argv[4]), smt=True, bg=(),
                    partners=("npb:ep.A", "npb:mg.A", "npb:is.A", "aes:aesni:4096", "aes:vpaes:1024"))
        plan.pop("controller_slot")
    elif kind == "feas_smt":  # lab SMT hosts: class-A partners incl. AES implementations
        plan = feas(int(sys.argv[3]), int(sys.argv[4]), smt=True, bg=("cg.A",),
                    partners=("npb:ep.A", "npb:mg.A", "npb:is.A", "aes:aesni:4096", "aes:vpaes:1024"))
    json.dump(plan, open(out, "w"), indent=1)
    print(f"{len(plan['trials'])} trials -> {out}")
