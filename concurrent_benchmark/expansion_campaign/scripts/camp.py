#!/usr/bin/env python3
"""Expansion campaign controller (Hazel login node; it only dispatches over SSH, all execution is on the lab host).

Scenario = jobs {role: (trust domain, workload template, count)}; a configuration = (app level, crypto level, OS level).
OS levels (S3 always enforced by the worker):
  pinned placements  every structurally distinct assignment of jobs to physical cores (<= 2 jobs per core, never two
                     trust domains on one core), job k of a core on SMT slot k -> CPU core / core+4 (problem.py rule)
  part<k>            static domain partitioning: domain-B jobs float on the last k physical cores, domain A on the rest
  coresched          all jobs float on all CPUs; Linux core scheduling with one cookie per trust domain
usage:
  camp.py run EXP [--host ookay] [--reps 3] [--seed 0] [--scen S1,S2]   measure missing repetitions (resumable)
  camp.py plan EXP                                                       print the design size
Raw records: raw/<EXP>.jsonl (append-only). Ledger: logs/hw_ledger.jsonl.
"""
import argparse, itertools, json, pathlib, random, subprocess, sys, time

CAMP = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(CAMP.parent / "extended_experiment/scripts"))
import xeval as XE  # noqa: E402  (host gate / busy sampling reused unchanged)

HOST_CORES = {"ookay": [(0, 4), (1, 5), (2, 6), (3, 7)], "upgrade": [(0, 6), (1, 7)]}
SPEC = "spectre:L1_cfg{p:02d}:600000000"
P_LEVELS = [0, 1, 3, 7, 15]  # number of masked sites from the hottest: LFENCE share of protected executions 100/47/20/7/0 %


def roles(**kw):
    return kw


# ---------------------------------------------------------------- Experiment A scenarios (C = W1 crypto service)
SCEN = {
    "W1": roles(P=("A", SPEC, 1), C=("A", "aes:aesni:3072", 1), E=("A", "npb:ep.A", 1), M=("A", "npb:mg.A", 3),
                I=("B", "npb:is.A", 3), G=("B", "npb:cg.A", 3)),
    "CMP": roles(P=("A", SPEC, 1), C=("A", "aes:aesni:3072", 1), E=("A", "npb:ep.A", 1), M=("A", "npb:bt.W", 2),
                 I=("B", "npb:bt.W", 2), G=("B", "npb:ep.A", 1)),
    "MEM": roles(P=("A", "spectre:LLC_cfg{p:02d}:{llc_iters}", 1), C=("A", "aes:aesni:3072", 1), E=("A", "npb:mg.A", 3),
                 M=("A", "npb:ft.A", 2), I=("B", "npb:is.A", 3), G=("B", "npb:cg.A", 3)),
    "CRY": roles(P=("A", SPEC, 1), C=("A", "aes:aesni:12288", 1), E=("A", "npb:ep.A", 1), M=("A", "npb:mg.A", 3),
                 I=("B", "aes:aesni:12288", 1), G=("B", "npb:cg.A", 3)),
    "DOM": roles(P=("A", SPEC, 1), C=("B", "aes:aesni:3072", 1), E=("A", "npb:ep.A", 1), M=("B", "npb:mg.A", 3),
                 I=("A", "npb:is.A", 3), G=("B", "npb:cg.A", 3)),
}
# ---------------------------------------------------------------- Experiment D (levels fixed in docs/PROTOCOL_D.md)
APP_W = {"gcc_lfence": "spec2:gcc13_L1_cfg00:600000000", "gcc_mask": "spec2:gcc13_L1_cfg15:600000000",
         "gcc_mixed": "spec2:gcc13_L1_cfg07:600000000", "icx_slh": "spec2:icx_slh:600000000",
         "icx_lfence": "spec2:icx_lfence:600000000", "icx_mask": "spec2:icx_mask:600000000"}
CRYPTO_W = {f"{i}@{r}": f"aead:{i}:8192:{r}:1" for i in ("ossl", "ossl_noavx", "ipp", "bssl_ni") for r in (1024, 16384, 262144)}
DJOBS = {"P": ("A", "{app_w}", 1), "C": ("A", "{crypto_w}", 1)}
DENV = {"MIX": dict(DJOBS, E=("A", "npb:ep.A", 1), M=("A", "npb:mg.A", 3), I=("B", "npb:is.A", 3), G=("B", "npb:cg.A", 3)),
        "CMP": dict(DJOBS, E=("A", "npb:ep.A", 1), M=("A", "npb:bt.W", 2), I=("B", "npb:bt.W", 2), G=("B", "npb:ep.A", 1)),
        "MEM": dict(DJOBS, E=("A", "npb:mg.A", 3), M=("A", "npb:ft.A", 2), I=("B", "npb:is.A", 3), G=("B", "npb:cg.A", 3))}
for _e, _j in DENV.items():
    SCEN["D_" + _e] = _j
PARAMS = {"llc_iters": None}  # set from results/calibration.json (rule in docs/PROTOCOL.md)


def load_params():
    p = CAMP / "results/calibration.json"
    if p.exists():
        PARAMS.update(json.load(open(p))["params"])


def pinned_placements(jobs):
    """All distinct placements: per domain a partition of its jobs into blocks of size <= 2; total blocks <= 4.
    Same construction as problem.py _placements, generalized to any domain assignment."""
    def parts(rest):
        if not rest:
            yield []
            return
        a = rest[0]
        for p in parts(rest[1:]):
            yield [(a,)] + p
        for i, b in enumerate(rest[1:]):
            for p in parts(rest[1:i + 1] + rest[i + 2:]):
                yield [(a, b)] + p
    doms = sorted({d for d, *_ in jobs.values()})
    per = [list(parts([j for j in jobs if jobs[j][0] == d])) for d in doms]
    out = [sum(c, []) for c in itertools.product(*per) if sum(len(x) for x in c) <= 4]
    return sorted(out, key=lambda c: (len(c), str(c)))


def os_levels(scen, ncores=4):
    jobs = SCEN[scen]
    nb = sum(1 for d, *_ in jobs.values() if d == "B")
    lv = {f"pl{i:02d}": {"kind": "pinned", "cores": c} for i, c in enumerate(pinned_placements(jobs))}
    for k in range(1, ncores):
        na = len(jobs) - nb
        if 2 * k >= nb and 2 * (ncores - k) >= na:  # each domain keeps >= 1 CPU per job
            lv[f"part{k}"] = {"kind": "partition", "b_cores": k}
    lv["coresched"] = {"kind": "coresched"}
    return lv


def describe_os(o):
    if o["kind"] == "pinned":
        return " | ".join("+".join(c) for c in o["cores"])
    return o["kind"] + (f" B={o['b_cores']}" if "b_cores" in o else "")


def job_cpus(o, jobs, cores):
    if o["kind"] == "pinned":
        out = {}
        for core, js in zip(cores, o["cores"]):
            for slot, j in enumerate(js):
                out[j] = [core[slot]]
        return out
    allc = sorted(c for core in cores for c in core)
    if o["kind"] == "coresched":
        return {j: allc for j in jobs}
    k = o["b_cores"]
    b = sorted(c for core in cores[len(cores) - k:] for c in core)
    a = sorted(c for core in cores[:len(cores) - k] for c in core)
    return {j: (a if d == "A" else b) for j, (d, *_r) in jobs.items()}


def trial(scen, cfg, tid, cores, jobs=None):
    """cfg = {"app": p_cfg or a build name, "os": level name}; jobs overrides the scenario's job table."""
    jobs = jobs or SCEN[scen]
    o = os_levels(scen)[cfg["os"]] if isinstance(cfg["os"], str) else cfg["os"]
    cpus = job_cpus(o, jobs, cores)
    tasks = []
    for j, (d, tmpl, cnt) in jobs.items():
        w = tmpl.format(p=cfg.get("app", 0) if isinstance(cfg.get("app", 0), int) else 0, app=cfg.get("app"),
                        crypto=cfg.get("crypto"), app_w=APP_W.get(cfg.get("app")), crypto_w=CRYPTO_W.get(cfg.get("crypto")), **PARAMS)
        tasks.append({"name": j, "domain": d, "workload": w, "cpus": cpus[j], "mode": "fixed", "count": cnt})
    return {"id": tid, "sched": "coresched" if o["kind"] == "coresched" else "affinity", "tasks": tasks}


def ckey(cfg):
    return "_".join(f"{k}={cfg[k]}" for k in sorted(cfg))


# ---------------------------------------------------------------- hardware access
class Lab(XE.Lab):
    def __init__(self, host):
        super().__init__(host=host, cores=HOST_CORES[host], label="camp")
        self.ledger_p, self.gate_p = CAMP / "logs/hw_ledger.jsonl", CAMP / "logs/host_gate.jsonl"

    def busy(self):  # retry transient SSH failures (empty reply) instead of aborting the campaign
        for k in range(5):
            try:
                return super().busy()
            except (ValueError, subprocess.SubprocessError):
                time.sleep(15 * (k + 1))
        return super().busy()

    def run(self, trials, why, raw_p, timeout=3600):
        self.gate("before")
        t0 = time.time()
        r = subprocess.run(XE.SSH + [XE.HOSTS[self.host], "cd ~/xl && XL_LAB=1 flock results/.hw.lock python3 camp/scripts/cworker.py eval"],
                           input=json.dumps({"trials": trials}), capture_output=True, text=True, timeout=timeout)
        wall = time.time() - t0
        if r.returncode:
            XE.jl_append(self.ledger_p, {"t": t0, "host": self.host, "why": why, "n": len(trials), "wall_s": wall, "error": r.stderr[-800:]})
            raise RuntimeError(r.stderr[-1500:])
        ok, b = self.gate("after")
        XE.jl_append(self.ledger_p, {"t": t0, "host": self.host, "why": why, "n": len(trials), "wall_s": round(wall, 1), "foreign_after": not ok})
        res = json.loads(r.stdout)["results"]
        for x in res:
            x["host_flag"], x["dispatch"], x["host"] = not ok, why, self.host
            XE.jl_append(raw_p, x)
        return res, ok


def valid(x):
    iso = x.get("isolation") or {}
    return bool(x.get("status") == "ok" and not x.get("violations") and x.get("all_ok") and x.get("affinity_ok")
                and x.get("cookie_ok") and not iso.get("n_affinity_violations") and not iso.get("n_cookie_violations")
                and not x.get("host_flag"))


def run_design(exp, design, host, reps, seed, chunk=8):
    """design: list of (scen, cfg[, jobs]). Measures missing valid repetitions in a random order (resumable)."""
    lab, raw_p = Lab(host), CAMP / f"raw/{exp}.jsonl"
    have = {}
    for x in XE.jl_read(raw_p):
        if valid(x):
            have[x["trial"]["ckey"]] = have.get(x["trial"]["ckey"], 0) + 1
    todo, stamp = [], time.strftime("%m%d%H%M%S")
    for i, (scen, cfg, *jobs) in enumerate(design):
        k = f"{scen}|{ckey(cfg)}"
        for r in range(have.get(k, 0), reps):
            t = trial(scen, cfg, f"{exp}_{scen}_{i}_r{r}_{stamp}", lab.cores, jobs[0] if jobs else None)
            t.update(ckey=k, scen=scen, cfg=cfg)
            todo.append(t)
    random.Random(seed).shuffle(todo)
    print(f"[{exp}] {len(todo)} trials to run on {host}", flush=True)
    for i in range(0, len(todo), chunk):
        res, ok = lab.run(todo[i:i + chunk], f"{exp}", raw_p)
        bad = [x["id"] for x in res if not valid(x)]
        print(f"  [{exp}] {min(i + chunk, len(todo))}/{len(todo)}  invalid={len(bad)} foreign_after={not ok}  {time.strftime('%H:%M:%S')}", flush=True)
    return raw_p


def design_A(scens):
    return [(s, {"app": p, "os": o}) for s in scens for o in os_levels(s) for p in P_LEVELS]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "plan"])
    ap.add_argument("exp")
    ap.add_argument("--host", default="ookay")
    ap.add_argument("--reps", type=int, default=3)
    ap.add_argument("--seed", type=int, default=0)
    ap.add_argument("--scen", default="W1,MEM,CMP,CRY,DOM")
    a = ap.parse_args()
    load_params()
    if a.exp == "A":
        for s in a.scen.split(","):
            d = design_A([s])
            print(s, len(os_levels(s)), "OS levels,", len(d), "configs")
            if a.cmd == "run":
                run_design("A", d, a.host, a.reps, a.seed)
                run_design("A", d, a.host, a.reps, a.seed + 100)  # second pass: repetitions discarded by the host gate
    elif a.exp == "D":  # levels registered in results/D_levels.json (docs/PROTOCOL_D.md) before the run
        lv = json.load(open(CAMP / "results/D_levels.json"))
        for e in lv["envs"]:
            s = "D_" + e
            d = [(s, {"app": ap, "crypto": cr, "os": o}) for ap in lv["app"] for cr in lv["crypto"] for o in lv["os"]]
            assert all(o in os_levels(s) for o in lv["os"])
            print(s, len(d), "configs")
            if a.cmd == "run":
                run_design("D", d, a.host, a.reps, a.seed)
                run_design("D", d, a.host, a.reps, a.seed + 100)  # second pass: repetitions discarded by the host gate
    elif a.exp == "confirm":  # fresh interleaved re-measurement of method-selected configurations
        sel = json.load(open(CAMP / "results/confirm_set.json"))
        d = [(c["scen"], c["cfg"]) for c in sel]
        print(len(d), "configs")
        if a.cmd == "run":
            run_design("confirm", d, a.host, a.reps, a.seed)
            run_design("confirm", d, a.host, a.reps, a.seed + 100)
    else:
        sys.exit("unknown experiment")


if __name__ == "__main__":
    main()
