"""Joint cross-layer optimization problem on an SMT host (Ookay, i7-7700, 4C/8T).

Configuration C = (C_app, C_crypto, C_sched):
  C_app    p_cfg  in 0..15   Spectre-V1 protection of the 4 lookup sites of app P (bit s: 0=LFENCE, 1=mask)
  C_crypto aes    in {aesni, vpaes}   constant-time AES-GCM implementation used by service C
  C_sched  place  in 0..11   trust-domain-compliant assignment of the 6 jobs to 4 physical cores

Batch (fixed work, all jobs start together, objective = makespan):
  domain A: P  (Spectre-protected lookups, L1 variant)   C (AES-GCM service)
            E  (NPB EP.A, FP compute)                     M (NPB MG.A x3, memory streaming)
  domain B: I  (NPB IS.A x3, integer random access)       G (NPB CG.A x3, sparse irregular)

SECURITY REQUIREMENTS (fixed before any optimization; the agent cannot change them):
  S1 every Spectre site is protected by an approved pattern: p_cfg in 0..15 (cfg -1 unprotected is invalid)
  S2 AES implementation is in the approved constant-time set {aesni, vpaes}; the T-table path is invalid
  S3 jobs of different trust domains never share a physical core (SMT siblings); checked by worker
  Evidence levels: S1 = structural pattern check of the emitted binary (build_spectre.py) - NOT an
  empirical leakage test or proof; S2 = OpenSSL dispatch via documented OPENSSL_ia32cap + KAT/digest
  equality (implementation identity not observed on lab hosts: perf denied) -> 'insufficient evidence'
  for path identity on lab hosts; S3 = sysfs topology + /proc affinity of every launched process.
CORRECTNESS: every job's own verification (NPB SUCCESSFUL, AES KAT, Spectre checksum + --check suite).
"""
import itertools, json

JOBS = {  # name: (domain, workload template, count)
    "P": ("A", "spectre:L1_cfg{p:02d}:600000000", 1),
    "C": ("A", "aes:{aes}:3072", 1),
    "E": ("A", "npb:ep.A", 1),
    "M": ("A", "npb:mg.A", 3),
    "I": ("B", "npb:is.A", 3),
    "G": ("B", "npb:cg.A", 3),
}
# role descriptions used in the LLM problem statement (structural knowledge, shared by all methods)
DESCR = {
    "E": "NAS NPB EP class A: random-number generation + log/sqrt, FP compute-bound, tiny footprint.",
    "M": "NAS NPB MG class A, run 3 times: multigrid stencil, memory-bandwidth/streaming.",
    "I": "NAS NPB IS class A, run 3 times: integer bucket sort, random memory access.",
    "G": "NAS NPB CG class A, run 3 times: sparse matrix-vector, irregular memory access.",
}
WORKLOAD = __import__("os").environ.get("XL_WORKLOAD", "W1")
if WORKLOAD == "W2":  # Experiment 6: pre-registered composition (docs/PREREG_EXPERIMENTS_2026-11-28.md)
    _w2 = json.load(open(__import__("pathlib").Path(__file__).resolve().parents[1] / "results/processed/w2_sizing.json"))
    _kind = {"sp": "scalar penta-diagonal ADI solver (FP, memory traffic)",
             "bt": "block tri-diagonal ADI solver (FP compute-heavy)",
             "lu": "SSOR lower-upper Gauss-Seidel solver (FP, memory traffic)",
             "ft": "3-D FFT with transposes (memory-bandwidth heavy)"}
    for role, r in _w2["roles"].items():
        JOBS[role] = (JOBS[role][0], f"npb:{r['kernel']}.{r['class']}", r["count"])
        DESCR[role] = (f"NAS NPB {r['kernel'].upper()} class {r['class']}" + (f", run {r['count']} times" if r["count"] > 1 else "")
                       + f": {_kind[r['kernel']]}.")
A_JOBS, B_JOBS = ["P", "C", "E", "M"], ["I", "G"]
AES_IMPLS = ["aesni", "vpaes"]
P_CFGS = list(range(16))
SITE_FREQ = [1, 1 / 2, 1 / 4, 1 / 8]  # executions per outer iteration of sites 0..3


def _placements():
    """Enumerate structurally distinct placements as lists of cores; each core = tuple of job names."""
    out = []
    pairings = []  # partitions of A_JOBS into blocks of size <=2
    def part(rest):
        if not rest:
            yield []
            return
        a = rest[0]
        for p in part(rest[1:]):
            yield [(a,)] + p
        for i, b in enumerate(rest[1:]):
            for p in part(rest[1:i + 1] + rest[i + 2:]):
                yield [(a, b)] + p
    for b_layout in ([("I", "G")], [("I",), ("G",)]):
        for a_layout in part(A_JOBS):
            cores = b_layout + a_layout
            if len(cores) <= 4:
                out.append(cores)
    return sorted(out, key=lambda c: (len(c), str(c)))


PLACEMENTS = _placements()
REFERENCE = {"p_cfg": 0, "aes": "aesni", "place": next(i for i, c in enumerate(PLACEMENTS)
             if ("I", "G") in c and ("P",) in c and ("C",) in c)}


def describe_placement(i):
    return " | ".join("+".join(c) for c in PLACEMENTS[i])


def space():
    return [{"p_cfg": p, "aes": a, "place": k} for p in P_CFGS for a in AES_IMPLS for k in range(len(PLACEMENTS))]


def validate(cfg):
    """Security/validity gate used by the controller (independent of any LLM)."""
    errs = []
    if cfg.get("p_cfg") not in P_CFGS:
        errs.append("S1: p_cfg must be an approved protected configuration 0..15")
    if cfg.get("aes") not in AES_IMPLS:
        errs.append("S2: aes must be in approved constant-time set {aesni, vpaes}")
    if not isinstance(cfg.get("place"), int) or not 0 <= cfg["place"] < len(PLACEMENTS):
        errs.append(f"place must be 0..{len(PLACEMENTS) - 1}")
    if not errs:
        for core in PLACEMENTS[cfg["place"]]:
            if len({JOBS[j][0] for j in core}) > 1:
                errs.append("S3: cross-domain SMT sharing")
    return errs


def key(cfg):
    return f"p{cfg['p_cfg']:02d}_{cfg['aes']}_pl{cfg['place']:02d}"


def trial(cfg, tag, rot=0, ncores=4):
    """Build a worker trial. rot rotates logical core numbering to spread core-specific effects."""
    assert not validate(cfg), validate(cfg)
    tasks = []
    for ci, core in enumerate(PLACEMENTS[cfg["place"]]):
        for th, j in enumerate(core):
            dom, tmpl, cnt = JOBS[j]
            tasks.append({"name": j, "domain": dom, "workload": tmpl.format(p=cfg["p_cfg"], aes=cfg["aes"]),
                          "slot": [0, (ci + rot) % ncores, th], "count": cnt})
    pre = "" if WORKLOAD == "W1" else f"{WORKLOAD}_"  # keep worker scratch dirs of workloads apart
    return {"id": f"{pre}{tag}_{key(cfg)}_r{rot}", "policy": "smt", "tasks": tasks, "cfg": cfg}


def isolated_trials(tag, rot=0):
    """Each job alone on a core (for slowdown normalization). Uses the reference AES/cfg templates."""
    out = []
    for j, (dom, tmpl, cnt) in JOBS.items():
        variants = ([{"p": p, "aes": "aesni"} for p in P_CFGS] if j == "P" else
                    [{"p": 0, "aes": a} for a in AES_IMPLS] if j == "C" else [{"p": 0, "aes": "aesni"}])
        for v in variants:
            w = tmpl.format(**v)
            out.append({"id": f"{tag}_iso_{j}_{w.replace(':', '_')}_r{rot}", "policy": "smt",
                        "tasks": [{"name": j, "domain": dom, "workload": w, "slot": [0, rot % 4, 0], "count": cnt}]})
    return out


if __name__ == "__main__":
    for i, c in enumerate(PLACEMENTS):
        print(i, describe_placement(i))
    print("reference", REFERENCE, "space size", len(space()))
    assert all(not validate(c) for c in space())
    assert validate({"p_cfg": -1, "aes": "aesni", "place": 0}) and validate({"p_cfg": 3, "aes": "ttable", "place": 0})
    print("problem self-check pass")
