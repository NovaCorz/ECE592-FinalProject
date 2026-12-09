#!/usr/bin/env python3
"""Environment A ("SMT-OS") configuration space and its translation into xworker trials.

A configuration is a dict
  {"p_cfg": 0..15, "threads": {"E":1|2, "M":1|2, "I":1|2, "G":1|2}, "mech": "pinned"|"partition"|"coresched",
   "layout": [[slot, slot], ...]   (pinned only: one entry per physical core, slots are thread labels or "-")
   "b_cores": 1..ncores-1          (partition only: physical cores given to domain B)
   "excl": "P"|"C"|"E"|"M"         (4x only, partition or coresched, optional: that domain-A job gets physical core 0
                                    to itself; every other job is kept off core 0. Partition needs b_cores <= ncores-2)}
Jobs: P, C, E, M in trust domain A; I, G in domain B. P and C are single-threaded.
Thread vectors: E/M/I/G each 1 or 2 OpenMP threads with at most 8 threads in total (11 vectors).
Pinned layouts are canonical up to permutation of physical cores and of the two SMT slots of a core; one thread per
logical CPU; a core never holds threads of both domains (S3).
usage: space.py   (self-check: prints the space size)
"""
import itertools, json, os

CORES4 = [(0, 4), (1, 5), (2, 6), (3, 7)]  # Ookay physical cores (cpu k <-> k+4)
# XL_ENV selects the environment: "4c" (registered main pilot) or "3r" (reduced 3-core pilot, PILOT_PROTOCOL.md §12:
# jobs P C E | G on Ookay cores 0, 1, 3 while core 2 is occupied by another user's job).
# "4x" (PILOT_PROTOCOL.md §14): 4c plus the exclusive-core option, the one permitted environment revision.
ENV = os.environ.get("XL_ENV", "4c")
assert ENV in ("4c", "3r", "4x"), ENV
if ENV == "3r":
    JOBS = {"P": "A", "C": "A", "E": "A", "G": "B"}
    VAR = ("E", "G")
    CORES = [(0, 4), (1, 5), (3, 7)]
else:
    JOBS = {"P": "A", "C": "A", "E": "A", "M": "A", "I": "B", "G": "B"}
    VAR = ("E", "M", "I", "G")
    CORES = CORES4
NCORES = len(CORES)
MECHS = ("pinned", "partition", "coresched")
EXCL = ("P", "C", "E", "M") if ENV == "4x" else ()  # jobs that may get an exclusive core
MLEVELS = MECHS + (("partition+excl", "coresched+excl") if EXCL else ())  # analysis levels of the scheduling decision


def mlevel(cfg):
    return cfg["mech"] + ("+excl" if cfg.get("excl") else "")


def thread_vectors(max_threads=2 * NCORES):
    out = []
    for v in itertools.product((1, 2), repeat=len(VAR)):
        if 2 + sum(v) <= max_threads:
            out.append(dict(zip(VAR, v)))
    return out


def labels(th):
    return [j for j in JOBS if j not in VAR] + [j for j in VAR for _ in range(th[j])]


def canon_layout(layout):
    return sorted(sorted(c) for c in layout)


def layouts(th, ncores=NCORES):
    """All canonical pinned layouts for a thread vector."""
    labs = sorted(labels(th))
    slots = labs + ["-"] * (2 * ncores - len(labs))
    if len(slots) != 2 * ncores:
        return []
    seen = set()
    for perm in set(itertools.permutations(slots)):
        cores = [sorted(perm[2 * i:2 * i + 2]) for i in range(ncores)]
        if any(len({JOBS[x] for x in c if x != "-"}) > 1 for c in cores):
            continue
        key = json.dumps(canon_layout(cores))
        seen.add(key)
    return [json.loads(k) for k in sorted(seen)]


def enumerate_space(ncores=NCORES, pcfgs=range(16)):
    out = []
    for th in thread_vectors(2 * ncores if ncores == NCORES else 99):
        base = [{"mech": "pinned", "layout": L} for L in layouts(th, ncores)]
        base += [{"mech": "partition", "b_cores": k} for k in range(1, ncores)]
        base += [{"mech": "coresched"}]
        base += [{"mech": "partition", "b_cores": k, "excl": x} for k in range(1, ncores - 1) for x in EXCL]
        base += [{"mech": "coresched", "excl": x} for x in EXCL]
        for b in base:
            for p in pcfgs:
                out.append(dict(b, p_cfg=p, threads=dict(th)))
    return out


def key(cfg):
    """Canonical string key (cache key)."""
    c = {"p_cfg": int(cfg["p_cfg"]), "threads": {j: int(cfg["threads"][j]) for j in VAR}, "mech": cfg["mech"]}
    if cfg["mech"] == "pinned":
        c["layout"] = canon_layout(cfg["layout"])
    if cfg["mech"] == "partition":
        c["b_cores"] = int(cfg["b_cores"])
    if cfg.get("excl"):
        c["excl"] = cfg["excl"]
    return json.dumps(c, sort_keys=True, separators=(",", ":"))


def validate(cfg, ncores=NCORES):
    """Return (canonical cfg, None) or (None, reason). Used on agent proposals."""
    try:
        p = int(cfg["p_cfg"])
        th = {j: int(cfg["threads"][j]) for j in VAR}
        mech = cfg["mech"]
    except (KeyError, TypeError, ValueError) as e:
        return None, f"malformed configuration ({e})"
    if not 0 <= p <= 15:
        return None, "p_cfg must be 0..15"
    if any(v not in (1, 2) for v in th.values()):
        return None, f"threads must be 1 or 2 for {', '.join(VAR)}"
    if 2 + sum(th.values()) > 2 * ncores:
        return None, f"at most {2 * ncores} threads in total"
    c = {"p_cfg": p, "threads": th, "mech": mech}
    if mech == "pinned":
        L = cfg.get("layout")
        if not isinstance(L, list) or len(L) != ncores or any(not isinstance(x, list) or len(x) != 2 for x in L):
            return None, f"pinned layout must be a list of {ncores} cores, each a list of 2 slots"
        L = [[str(s) for s in x] for x in L]
        if any(s not in JOBS and s != "-" for x in L for s in x) or sorted(s for x in L for s in x if s != "-") != sorted(labels(th)):
            return None, f"layout must contain exactly one slot per thread (P, C, and each {'/'.join(VAR)} thread) and '-' for idle"
        if any(len({JOBS[s] for s in x if s != "-"}) > 1 for x in L):
            return None, "REJECTED BY MANDATORY CHECK S3: a physical core would hold threads of both trust domains"
        c["layout"] = canon_layout(L)
    elif mech == "partition":
        k = cfg.get("b_cores")
        if not isinstance(k, int) or not 1 <= k < ncores:
            return None, f"b_cores must be 1..{ncores - 1}"
        c["b_cores"] = k
    elif mech != "coresched":
        return None, f"mech must be one of {MECHS}"
    x = cfg.get("excl") if EXCL else None  # 4c/3r: an "excl" field is ignored, as before the revision
    if x:
        if x not in EXCL or mech == "pinned":
            return None, f"excl must be one of {EXCL} and only with partition or coresched"
        if mech == "partition" and c["b_cores"] > ncores - 2:
            return None, f"excl with partition needs b_cores <= {ncores - 2}"
        c["excl"] = x
    return c, None


def job_cpus(cfg, cores=CORES):
    """Job -> sorted CPU list. Pinned: CPUs of its slots. Partition: its domain's cores. Coresched: all CPUs."""
    allc = sorted(c for core in cores for c in core)
    x = cfg.get("excl")
    if cfg["mech"] == "coresched":
        if x:  # x alone on core 0; everyone else on cores 1..
            return {j: (sorted(cores[0]) if j == x else sorted(c for core in cores[1:] for c in core)) for j in JOBS}
        return {j: allc for j in JOBS}
    if cfg["mech"] == "partition":
        k = cfg["b_cores"]
        b = sorted(c for core in cores[len(cores) - k:] for c in core)
        a = sorted(c for core in cores[:len(cores) - k] for c in core)
        if x:
            a = sorted(c for core in cores[1:len(cores) - k] for c in core)
            return {j: (sorted(cores[0]) if j == x else a if d == "A" else b) for j, d in JOBS.items()}
        return {j: (a if d == "A" else b) for j, d in JOBS.items()}
    out = {j: [] for j in JOBS}
    for core, slots in zip(cores, cfg["layout"]):
        for cpu, s in zip(core, slots):
            if s != "-":
                out[s].append(cpu)
    return {j: sorted(v) for j, v in out.items()}


def workloads(cfg, scenario="X1"):
    """Job -> (workload spec, repetitions). X1 = the W1-like batch of FS-3 with OpenMP thread counts."""
    th = cfg["threads"]
    assert scenario == "X1"
    w = {"P": (f"spectre:L1_cfg{cfg['p_cfg']:02d}:600000000", 1), "C": ("crypto:gcm:8192", 1),
         "E": (f"omp:ep.A:{th['E']}", 1), "M": (f"omp:mg.A:{th.get('M')}", 3),
         "I": (f"omp:is.A:{th.get('I')}", 3), "G": (f"omp:cg.A:{th['G']}", 3)}
    return {j: w[j] for j in JOBS}


def trial(cfg, tid, cores=CORES, scenario="X1", replace=None, extra=(), loop_all=False, timeout=None):
    """xworker trial. replace: {job: (workload, mode, delay)} substitutes a job (e.g. C -> timing harness);
    extra: additional tasks [{name, domain, workload, cpus}] (e.g. probes); loop_all: non-replaced jobs loop."""
    cpus, wl = job_cpus(cfg, cores), workloads(cfg, scenario)
    tasks = []
    for j, d in JOBS.items():
        w, cnt = wl[j]
        t = {"name": j, "domain": d, "workload": w, "cpus": cpus[j], "mode": "fixed", "count": cnt}
        if replace and j in replace:
            t["workload"], t["mode"], t["delay"] = replace[j]
            t["count"] = 1
        elif loop_all:
            t["mode"] = "loop"
        tasks.append(t)
    tasks += [dict(e) for e in extra]
    tr = {"id": tid, "sched": "coresched" if cfg["mech"] == "coresched" else "affinity", "tasks": tasks}
    if timeout:
        tr["timeout"] = timeout
    return tr


def describe(cfg):
    th = "".join(f"{j}{cfg['threads'][j]}" for j in VAR)
    if cfg["mech"] == "pinned":
        m = "pinned " + " | ".join("+".join(c) for c in cfg["layout"])
    elif cfg["mech"] == "partition":
        m = f"partition B={cfg['b_cores']} core(s)"
    else:
        m = "coresched"
    if cfg.get("excl"):
        m += f" excl={cfg['excl']}"
    return f"p{cfg['p_cfg']:02d} {th} {m}"


if __name__ == "__main__":
    vec = thread_vectors()
    n_lay = sum(len(layouts(t)) for t in vec)
    sp = enumerate_space()
    print("thread vectors", len(vec), "pinned layouts", n_lay, "per p_cfg", n_lay + 3 * len(vec) + len(vec), "total", len(sp))
    assert (len(vec), n_lay, len(sp)) == ({"4c": (11, 54, 1568), "3r": (4, 10, 352), "4x": (11, 54, 3680)}[ENV])
    assert len({key(c) for c in sp}) == len(sp)
    for c in sp:  # every enumerated configuration validates, maps one CPU per pinned thread, and is S3-clean
        v, why = validate(c)
        assert v is not None and key(v) == key(c), why
        jc = job_cpus(c)
        if c["mech"] == "pinned":
            assert all(len(jc[j]) == (c["threads"].get(j, 1)) for j in JOBS)
            assert len({x for v_ in jc.values() for x in v_}) == sum(len(v_) for v_ in jc.values())
        if c["mech"] != "coresched":
            ca = {x % 4 for j in JOBS if JOBS[j] == "A" for x in jc[j]}
            cb = {x % 4 for j in JOBS if JOBS[j] == "B" for x in jc[j]}
            assert not ca & cb
        if c.get("excl"):  # the exclusive job owns core 0 alone; no other job can touch it
            assert set(jc[c["excl"]]) == set(CORES[0]) and not any(set(jc[j]) & set(CORES[0]) for j in JOBS if j != c["excl"])
            assert all(jc[j] for j in JOBS)
    bad = {"p_cfg": 3, "threads": {j: 1 for j in VAR}, "mech": "pinned",
           "layout": ([["P", "I"], ["C", "E"], ["M", "G"], ["-", "-"]] if ENV != "3r" else [["P", "G"], ["C", "E"], ["-", "-"]])}
    assert "S3" in validate(bad)[1]
    if EXCL:
        assert validate({"p_cfg": 0, "threads": {j: 1 for j in VAR}, "mech": "partition", "b_cores": 3, "excl": "C"})[0] is None
        assert validate({"p_cfg": 0, "threads": {j: 1 for j in VAR}, "mech": "coresched", "excl": "I"})[0] is None
    if ENV == "4c":
      print("3-core variant (cores 0,1,3):", len(enumerate_space(3)), "configurations;",
            sum(len(layouts(t, 3)) for t in thread_vectors(99)), "pinned layouts")
    print("example:", describe(sp[0]), job_cpus(sp[0]))
