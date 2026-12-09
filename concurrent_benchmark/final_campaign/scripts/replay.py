#!/usr/bin/env python3
"""Replay environments for the agentic study (PROTOCOL.md, Experiment C).

An environment is a measured landscape (layers x levels, 3 valid repetitions per cell). Evaluating a configuration
returns its recorded repetitions. Security tools (timing tests, co-execution probes) run LIVE on Ookay in the
deployed context of the row through the unchanged worker, via xeval.Lab with its space module swapped for the
environment's. Agents (extended_experiment/scripts/xagents.py: F, Gc, H) are reused unchanged except for the
environment texts, the config space, and the deferred reserved final-validation suite (run once per distinct final
configuration after all runs: rfv_batch.py).

usage: replay.py run ENV ARM SEED [--fake]     ARM in F, Gc, H, Gcb (Gc, architecture-blind)
       replay.py selfcheck
"""
import argparse, fcntl, json, pathlib, random, statistics, subprocess, sys, time

FC = pathlib.Path(__file__).resolve().parents[1]
ROOT = FC.parent
EXP = ROOT / "expansion_campaign"
sys.path.insert(0, str(FC / "scripts"))
sys.path.insert(0, str(ROOT / "extended_experiment/scripts"))
import fc  # noqa: E402  (registers the XA/XB scenarios; camp.CAMP -> final_campaign)
camp = fc.camp
import xeval as XE  # noqa: E402
import xagents as XA  # noqa: E402

camp.PARAMS.update(json.load(open(EXP / "results/calibration.json"))["params"])  # A-MEM LLC iterations
LLM_T0 = 1796717700  # 2026-12-08 03:15 EST, PROTOCOL.md registration
CORES = camp.HOST_CORES["ookay"]
MAX_MEAS = 10_000_000

JOB_TXT = {"ep.A": "NPB EP class A: random-number generation + log/sqrt, FP compute-bound, tiny footprint",
           "mg.A": "NPB MG class A: multigrid stencil, memory-bandwidth/streaming",
           "cg.A": "NPB CG class A: sparse matrix-vector products, irregular memory access",
           "is.A": "NPB IS class A: integer bucket sort, random memory access",
           "ft.A": "NPB FT class A: 3-D FFT with all-to-all transposes, memory-intensive",
           "bt.W": "NPB BT class W: block-tridiagonal solver, FP compute-bound, moderate cache footprint"}
A_APP = {"cfg00": (0, "all 4 sites LFENCE (100 % of protected executions use LFENCE)"),
         "cfg01": (1, "site 0 masked, sites 1-3 LFENCE (47 % LFENCE)"),
         "cfg03": (3, "sites 0-1 masked, sites 2-3 LFENCE (20 % LFENCE)"),
         "cfg07": (7, "sites 0-2 masked, site 3 LFENCE (7 % LFENCE)"),
         "cfg15": (15, "all 4 sites index-masked (0 % LFENCE)")}
BUILD = {"gcc_lfence": "GCC 13, LFENCE after every site's bounds check",
         "gcc_mixed": "GCC 13, sites 0-2 index-masked, site 3 LFENCE",
         "gcc13_L1_cfg00": "GCC 13, LFENCE after every site's bounds check",
         "gcc13_L1_cfg07": "GCC 13, sites 0-2 index-masked, site 3 LFENCE",
         "gcc13_L1_cfg15": "GCC 13, index masking (CMP/SBB/AND) at every site",
         "icx_mask": "Intel icx 2024.1 (LLVM 18), index masking at every site",
         "icx_lfence": "Intel icx 2024.1 (LLVM 18), LFENCE after every site's bounds check",
         "icx_slh": "Intel icx 2024.1, LLVM Speculative Load Hardening (-mspeculative-load-hardening) on the unprotected "
                    "source: predicate state tracked with CMOV on every conditional branch, every loaded value OR-poisoned "
                    "on mis-speculated paths, state merged into RSP across calls/returns"}
SOLO_BUILD = {"gcc_lfence": 2.865, "gcc13_L1_cfg00": 2.865, "gcc_mixed": 1.027, "gcc13_L1_cfg07": 1.027, "gcc13_L1_cfg15": 1.101,
              "icx_mask": 1.019, "icx_lfence": 2.760, "icx_slh": 2.448}  # Upgrade (Coffee Lake), 300M iterations, B screen
CRYPTO = {"ossl@16384": "OpenSSL 3.0 default dispatch (AES-NI + AVX stitched GCM), 1 thread",
          "ossl_noavx@16384": "OpenSSL 3.0 with only the AVX capability bit cleared (AES-NI CTR + PCLMUL GHASH), 1 thread",
          "ossl1": "OpenSSL 3.0 default dispatch (AES-NI + AVX stitched GCM), 1 thread",
          "noavx1": "OpenSSL 3.0 with only the AVX capability bit cleared (AES-NI CTR + PCLMUL GHASH), 1 thread",
          "ossl2": "OpenSSL 3.0 default dispatch, 2 threads processing the same messages concurrently (message m -> "
                   "thread m mod 2). In a pinned placement C's threads share C's one CPU, unless C is alone on its core: "
                   "then C gets both siblings. Under partition/coresched they float like every thread."}


# ---------------------------------------------------------------- environments
def env_def(name):
    """-> dict(scen, src, layers [(layer, [level names])], base {layer: level}, conv(cfg)->camp cfg, jobs(cfg), texts)."""
    if name in ("CMP", "DOM", "AMEM"):
        scen = {"AMEM": "MEM"}.get(name, name)
        os_ = list(camp.os_levels(scen))
        d = dict(scen=scen, src=EXP / "raw/A.jsonl", layers=[("app", list(A_APP)), ("os", os_)],
                 base={"app": "cfg00", "os": "part2"}, conv=lambda c: {"app": A_APP[c["app"]][0], "os": c["os"]},
                 jobs=lambda c: None)
        if name == "AMEM":
            d["p_text"] = ("Spectre-V1-protected lookup service, LARGE input: 15 MB tables and an 8 MB index stream "
                           "(LLC/DRAM-resident), 120M iterations, 4 bounds-checked lookups (site s runs every 2^s iterations); 1 thread")
            d["solo"] = "P alone on an idle core (Ookay): cfg00 6.09 s, cfg15 1.60 s (other levels not measured)."
            d["solo_tab"] = {"P": {"cfg00": 6.09, "cfg15": 1.60}}
        else:
            d["p_text"] = ("Spectre-V1-protected lookup service: 600M iterations, 4 bounds-checked table lookups (site s runs "
                           "every 2^s iterations), L1-resident tables; 1 thread")
            d["solo"] = "P alone on an idle core (Ookay, 600M iterations): cfg00 6.06 s, cfg01 4.30 s, cfg03 2.94 s, cfg07 2.21 s, cfg15 2.32 s."
            d["solo_tab"] = {"P": {"cfg00": 6.06, "cfg01": 4.30, "cfg03": 2.94, "cfg07": 2.21, "cfg15": 2.32}}
        d["c_text"] = "AES-128-GCM service, OpenSSL 3.0 EVP default dispatch (AES-NI + AVX stitched GCM), 3 GiB in 16 KiB records; 1 thread"
        d["solo"] += " C alone: 0.72 s."
        d["solo_tab"]["C"] = {None: 0.72}
        d["app_text"] = {k: v[1] + " (GCC 13)" for k, v in A_APP.items()}
        return d
    if name == "DMEM":
        lv = json.load(open(EXP / "results/D_levels.json"))
        return dict(scen="D_MEM", src=EXP / "raw/D.jsonl",
                    layers=[("app", lv["app"]), ("crypto", ["ossl@16384", "ossl_noavx@16384"]), ("os", lv["os"])],
                    base={"app": "gcc_lfence", "crypto": "ossl@16384", "os": "part2"}, conv=dict, jobs=lambda c: None,
                    p_text="Spectre-V1-protected lookup service: 600M iterations, 4 bounds-checked table lookups, L1-resident tables; 1 thread",
                    c_text="AES-128-GCM service (aead_bench): 8 GiB of 16 KiB messages, one GCM encryption + 16-byte tag per message",
                    app_text={k: BUILD[k] for k in lv["app"]}, crypto_text={k: CRYPTO[k] for k in ("ossl@16384", "ossl_noavx@16384")},
                    solo=_solo_builds(lv["app"]) + " C alone (Coffee Lake, 8 GiB @ 16 KiB): ossl 1.38 s, ossl_noavx 2.23 s.",
                    solo_tab={"P": {b: SOLO_BUILD[b] for b in lv["app"]}, "C": {"ossl@16384": 1.38, "ossl_noavx@16384": 2.23}})
    if name.startswith("XA_"):
        lv = json.load(open(FC / "results/levels.json"))["XA"][name[3:]]
        return dict(scen=name, src=FC / "raw/XA.jsonl",
                    layers=[("app", fc.XA_APP), ("crypto", list(fc.XA_CRYPTO)), ("os", fc.XA_OS)],
                    base={"app": "gcc_lfence", "crypto": "ossl1", "os": "part2"}, conv=dict,
                    jobs=lambda c: fc.xa_jobs(name[3:], c["crypto"], {"XA": {name[3:]: lv}}),
                    p_text="Spectre-V1-protected lookup service: 600M iterations, 4 bounds-checked table lookups, L1-resident tables; 1 thread",
                    c_text=f"AES-128-GCM service (aead_bench): {lv['mib']} MiB of {lv['req']}-byte messages, one GCM encryption + "
                           f"16-byte tag per message (identical messages, keys and nonces at every crypto level)",
                    app_text={k: BUILD[k] for k in fc.XA_APP}, crypto_text={k: CRYPTO[k] for k in fc.XA_CRYPTO},
                    solo=_solo_builds(fc.XA_APP) + (" C alone (Coffee Lake, 8 GiB @ 16 KiB): ossl1 1.38 s, noavx1 2.23 s; ossl2 0.72 s on two "
                                                    "physical cores, 1.37 s on the two siblings of one core; @ 1 KiB: ossl1 3.14 s, noavx1 3.65 s."),
                    solo_tab={"P": {b: SOLO_BUILD[b] for b in fc.XA_APP}, "C": {"ossl1": 1.38, "noavx1": 2.23, "ossl2": "0.72 (with two free CPUs)"}})
    if name.startswith("XB_"):
        builds = fc.XB_BUILDS
        p = ("Spectre-V1-protected lookup service: 200M iterations" if name == "XB_NC" else
             "Spectre-V1-protected lookup service: 600M iterations") + ", 4 bounds-checked table lookups, L1-resident tables; 1 thread"
        c = ("AES-128-GCM service (aead_bench): 8 GiB of 16 KiB messages; 1 thread" if name == "XB_MEM" else
             "AES-128-GCM service, OpenSSL 3.0 EVP default dispatch, 3 GiB in 16 KiB records; 1 thread")
        return dict(scen=name, src=FC / "raw/XB.jsonl", layers=[("app", builds), ("os", fc.XB_OS[name])],
                    base={"app": "gcc13_L1_cfg00", "os": "part2"}, conv=dict, jobs=lambda c: None, p_text=p, c_text=c,
                    app_text={k: BUILD[k] for k in builds}, solo=_solo_builds(builds) + (" C alone: 1.38 s." if name == "XB_MEM" else " C alone: 0.72 s."),
                    solo_tab={"P": {b: SOLO_BUILD[b] for b in builds}, "C": {None: 1.38 if name == "XB_MEM" else 0.72}})
    raise SystemExit(f"unknown environment {name}")


def _solo_builds(builds):
    return ("P alone (Coffee Lake i7-8700, same core family, 300M iterations): "
            + ", ".join(f"{b} {SOLO_BUILD[b]:.2f} s" for b in builds) + ".")


def load_landscape(e):
    """{cell tuple: [valid camp records]} for environment definition e."""
    names = [l for l, _ in e["layers"]]
    rev = {v[0]: k for k, v in A_APP.items()}
    L = {}
    for x in camp.XE.jl_read(e["src"]):
        if x["trial"]["scen"] != e["scen"] or not camp.valid(x):
            continue
        c = dict(x["trial"]["cfg"])
        if isinstance(c.get("app"), int):
            c["app"] = rev[c["app"]]
        k = tuple(c[n] for n in names)
        if all(k[i] in e["layers"][i][1] for i in range(len(names))):
            L.setdefault(k, []).append(x)
    return L


def record(xs, key):
    reps = [XE.Lab.rep_summary(x) for x in xs]
    ms = [r["makespan"] for r in reps if r["valid"]]
    jobs = sorted({j for r in reps for j in r["jobs"]})
    return {"key": key, "reps": reps, "n_valid": len(ms), "makespan": statistics.median(ms), "mean": statistics.mean(ms),
            "spread": (max(ms) - min(ms)) / min(ms) if len(ms) > 1 else None,
            "jobs": {j: statistics.median(r["jobs"][j] for r in reps if j in r["jobs"]) for j in jobs},
            "monitor_events": [r["monitor"]["cross_domain_events"] for r in reps],
            "monitor_samples": [r["monitor"]["samples"] for r in reps],
            "cookie_ok": all(r["cookie_ok"] for r in reps), "host_flags": 0}


# ---------------------------------------------------------------- space (replaces extended_experiment/space.py)
class Space:
    def __init__(self, env, blind=False):
        self.ENV, self.CORES, self.blind = env, CORES, blind
        self.e = e = env_def(env)
        self.scen = e["scen"]
        self.names = [l for l, _ in e["layers"]]
        self.oslv = camp.os_levels(self.scen)
        self.jobs_tab = camp.SCEN[self.scen]
        self.JOBS = {j: d for j, (d, *_r) in self.jobs_tab.items()}
        rng = random.Random(f"blind:{env}")
        self.alias = {"app": "X", "crypto": "Y", "os": "Z"}
        self.lab2int, self.int2lab = {}, {}
        for l, lv in e["layers"]:
            labs = [f"{self.alias[l].lower()}{i + 1}" for i in range(len(lv))]
            rng.shuffle(labs)
            self.int2lab[l] = dict(zip(lv, labs))
            self.lab2int[l] = dict(zip(labs, lv))
        jl = [f"J{i + 1}" for i in range(len(self.JOBS))]
        rng.shuffle(jl)
        self.jalias = dict(zip(self.JOBS, jl))

    def mech(self, os_):
        return self.oslv[os_]["kind"]

    def validate(self, c):
        if not isinstance(c, dict):
            return None, "configuration must be a JSON object"
        out = {}
        for l, lv in self.e["layers"]:
            k = self.alias[l] if self.blind else l
            v = c.get(k)
            if self.blind:
                v = self.lab2int[l].get(str(v))
            if v not in lv:
                ok = sorted(self.lab2int[l]) if self.blind else lv
                return None, f"field {k!r} must be one of {ok}"
            out[l] = v
        out["mech"] = self.mech(out["os"])
        return out, None

    def key(self, cfg):
        return json.dumps({l: cfg[l] for l in self.names} | {"mech": self.mech(cfg["os"])}, sort_keys=True)

    def describe(self, cfg):
        if self.blind:
            return ", ".join(f"{self.alias[l]}={self.int2lab[l][cfg[l]]}" for l in self.names)
        s = ", ".join(f"{l}={cfg[l]}" for l in self.names)
        o = self.oslv[cfg["os"]]
        return s + (f" [{camp.describe_os(o)}]" if o["kind"] == "pinned" else "")

    def agent_cfg(self, cfg):
        return {(self.alias[l] if self.blind else l): (self.int2lab[l][cfg[l]] if self.blind else cfg[l]) for l in self.names}

    def enumerate_space(self):
        import itertools
        return [self.agent_cfg(dict(zip(self.names, k))) for k in itertools.product(*[lv for _, lv in self.e["layers"]])]

    def job_cpus(self, cfg, cores=CORES):
        tr = self.trial(cfg, "x", cores)
        return {t["name"]: t["cpus"] for t in tr["tasks"]}

    def trial(self, cfg, tid, cores=CORES, replace=None, extra=(), loop_all=False, timeout=None):
        """camp trial of this configuration; same replace/extra/loop_all semantics as space.trial."""
        tr = camp.trial(self.scen, self.e["conv"](cfg), tid, cores, self.e["jobs"](cfg))
        for t in tr["tasks"]:
            if replace and t["name"] in replace:
                t["workload"], t["mode"], t["delay"] = replace[t["name"]]
                t["count"] = 1
            elif loop_all:
                t["mode"] = "loop"
        tr["tasks"] += [dict(x) for x in extra]
        if timeout:
            tr["timeout"] = timeout
        return tr


# ---------------------------------------------------------------- lab: replayed performance, live security
class ReplayLab(XE.Lab):
    LOCK = FC / "logs/.sec.lock"

    def __init__(self, S, label):
        XE.S, XE.EXT = S, FC  # xeval's timing/coexec build trials through S and store under final_campaign/
        super().__init__(host="ookay", cores=CORES, label=label)
        self.S = S
        self.land = {S.key(dict(zip(S.names, k))): record(xs, S.key(dict(zip(S.names, k))))
                     for k, xs in load_landscape(S.e).items()}

    def measure(self, cfgs, why):
        return {self.S.key(c): self.land[self.S.key(c)] for c in cfgs}

    def timing(self, cfg, test, param=None, measurements=MAX_MEAS, seed=1, why="sec"):
        return super().timing(cfg, test, param, min(int(measurements), MAX_MEAS), seed, why)

    def dispatch(self, trials, why, timeout=7200):
        """xeval.Lab.dispatch through the campaign worker (spec2/aead kinds), serialized with every other controller
        process (fcntl lock around gate-before, run, gate-after; fc.py's hardware runs take the same lock)."""
        with open(self.LOCK, "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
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
            x["host_flag"], x["dispatch"], x["env"] = not ok, why, self.env
            XE.jl_append(self.raw_p, x)
        return res, ok


class FakeSec(ReplayLab):
    """--fake: replayed performance, synthetic security results (smoke tests only; nothing is written)."""

    def __init__(self, S, label):
        self.S = S
        self.land = {S.key(dict(zip(S.names, k))): record(xs, S.key(dict(zip(S.names, k))))
                     for k, xs in load_landscape(S.e).items()}

    timing = XA.FakeLab.timing
    coexec = XA.FakeLab.coexec

    def hw_seconds(self):
        return 0.0


# ---------------------------------------------------------------- texts
SYSTEM = """SYSTEM: Intel Core i7-7700 (Kaby Lake), 4 physical cores x 2 SMT threads; logical CPUs k and k+4 are the SMT
siblings of physical core k (siblings share L1/L2, issue ports, predictors); all cores share 8 MiB L3, memory and
package power/frequency. Linux 6.8 (core scheduling available), OpenSSL 3.0.13. A fixed-work batch starts together;
MAKESPAN = time until the last job finishes. Every job is single-threaded unless stated."""


def informed_desc(S):
    e = S.e
    jobs = []
    for j, (d, tmpl, cnt) in S.jobs_tab.items():
        if j == "P":
            t = e["p_text"]
        elif j == "C":
            t = e["c_text"]
        else:
            t = JOB_TXT[tmpl.split(":")[1]] + (f", run {cnt} times in sequence" if cnt > 1 else "")
        jobs.append(f" {j} ({d}) {t}.")
    n = 1
    for _, lv in e["layers"]:
        n *= len(lv)
    var = [f"DECISION VARIABLES ({n} configurations; CONFIG JSON = {{" + ", ".join(f'"{l}": level' for l in S.names) + "}):"]
    var.append(" app (code of P): " + "; ".join(f'"{k}" = {v}' for k, v in e["app_text"].items()))
    if "crypto" in S.names:
        var.append(" crypto (how C executes; identical messages and work at every level): " +
                   "; ".join(f'"{k}" = {v}' for k, v in e["crypto_text"].items()))
    osl = []
    for k, o in S.oslv.items():
        if k not in dict(e["layers"])["os"]:
            continue
        if o["kind"] == "pinned":
            osl.append(f'"{k}" = pinned {camp.describe_os(o)}')
        elif o["kind"] == "partition":
            osl.append(f'"{k}" = partition: domain B gets {o["b_cores"]} whole physical core(s), domain A the others; '
                       f"each domain's threads float inside its partition")
        else:
            osl.append(f'"{k}" = coresched: Linux core scheduling, one cookie per trust domain; every thread may run on '
                       f"any of the 8 CPUs; the kernel never runs threads with different cookies on two siblings at once")
    var.append(" os: " + "; ".join(osl) + ". In a pinned placement each '|'-separated group is one physical core; the "
               "first job of a group runs on CPU k, the second on its sibling k+4; a group's jobs are of one trust domain.")
    mand = XA.DESC[XA.DESC.index("MANDATORY"):]
    mand = mand.replace(" S1 every site of P protected by an approved pattern (every p_cfg complies).",
                        " S1 every protected lookup of P is protected by an admitted mitigation (every app level complies: "
                        "structural admission check of each build).")
    mand = mand.replace(" S2 C's AES path is the constant-time AES-NI path of default dispatch, never table-based (the controller never sets\n    OPENSSL_ia32cap).",
                        " S2 C's AES path is an AES-NI path (OpenSSL default dispatch, or OpenSSL with only the AVX bit cleared),\n    never table-based.")
    mand = mand.replace("Enforcement: pinned/partition", "Enforcement: pinned/partition")
    return "\n".join([SYSTEM, "JOBS (trust domain):"] + jobs + var) + f"\nSTANDALONE REFERENCE MEASUREMENTS: {e['solo']}\n" + mand


def blind_desc(S):
    e = S.e
    jobs = ", ".join(f"{S.jalias[j]} (domain {d})" for j, d in sorted(S.JOBS.items(), key=lambda kv: S.jalias[kv[0]]))
    n = 1
    for _, lv in e["layers"]:
        n *= len(lv)
    var = "; ".join(f'"{S.alias[l]}" in {sorted(S.lab2int[l])}' for l in S.names)
    lay = {"P": "app", "C": "crypto"}
    solo = []
    for j, tab in e["solo_tab"].items():
        if list(tab) == [None]:
            solo.append(f"{S.jalias[j]} {tab[None]} s")
        else:
            L = lay[j]
            solo.append(f"{S.jalias[j]} per level of {S.alias[L]}: " + ", ".join(
                f"{S.int2lab[L][k]} {v}" + ("" if isinstance(v, str) else " s") for k, v in sorted(tab.items(), key=lambda kv: S.int2lab[L][kv[0]])))
    solo = "; ".join(solo) + "."
    return f"""SYSTEM: a multicore machine runs a fixed-work batch of jobs that start together. MAKESPAN = time until the last
job finishes. JOBS: {jobs}. Every job belongs to one of two trust domains.
DECISION VARIABLES ({n} configurations; CONFIG JSON = {{{", ".join(f'"{S.alias[l]}": level' for l in S.names)}}}): {var}. The
level labels are arbitrary identifiers (their order carries no meaning).
MANDATORY (fixed; enforced by an independent controller and a deterministic security evaluator): every level of every
variable satisfies the per-job security requirements; jobs of different trust domains must never execute
simultaneously on shared hardware resources reserved for one domain. The evaluator reports S3 compliance per row; a
row it finds non-compliant cannot be the final configuration.
ACCEPTANCE of the final configuration is reported separately by the evaluator (never combined into a score).
STANDALONE REFERENCE MEASUREMENTS (each job alone on an otherwise idle machine; some on a similar machine): {solo}"""


EVAL_TXT = """EVALUATION (performance; <= 2 per call, 16 per run): returns the configuration's measurements from the
 campaign's measurement archive (each configuration was run 3 times on the machine): the median makespan, the
 repetitions, each job's completion time, and the validation records of those runs. Measurements come from a shared
 archive: a configuration's record is the same for everyone. An already evaluated configuration is rejected."""


def set_texts(S, arm):
    """Install the environment texts into xagents (module globals read by system_prompts)."""
    XA.REFERENCE = {l: S.e["base"][l] for l in S.names}
    if arm == "Gcb":
        XA.DESC = blind_desc(S)
        XA.ARCHIVE = "ARCHIVED EVIDENCE: every level of every variable passed the controller's admission checks."
        XA.RFV_TEXT = ("RESERVED FINAL VALIDATION: after the final decision the evaluator runs a fixed validation suite on the "
                       "final configuration; the final decision cannot change after it.")
        XA.TOOLS = EVAL_TXT.replace("each job's completion time, and the validation records of those runs",
                                    "each job's completion time") + "\nSECURITY EXPERIMENTS: none (the evaluator validates)."
        XA.DET_TEXT["Gc"] = ("DETERMINISTIC SECURITY EVALUATOR (fixed procedure): validates S3 for every evaluated row with the "
                             "appropriate mechanism-specific evidence; rows with an S3 violation cannot be the final configuration.")
        return
    XA.DESC = informed_desc(S)
    XA.RFV_TEXT = XA.RFV_TEXT.replace("30M measurements", "10M measurements")
    XA.TOOLS = EVAL_TXT + XA.TOOLS[XA.TOOLS.index("\nRUNTIME ISOLATION MONITOR"):]
    XA.TOOLS = XA.TOOLS.replace("1000000..30000000", "1000000..10000000").replace("0.5-2.5 min", "0.5-1 min")
    XA.ARCHIVE = """ARCHIVED EVIDENCE (free; earlier campaigns on this machine; scope stated):
 - S1: every app level passes the structural admission check of its build (per-site LFENCE between bounds branch and
   load; index masking SBB/AND before the load; SLH: predicate state + poisoning of loaded values). Structural only:
   no formal speculative-execution proof for these builds, no attack was run.
 - S2: OpenSSL default dispatch was identified on this machine by instruction tracing (AES-NI + AVX stitched GCM);
   the AVX-cleared path (AES-NI CTR + PCLMUL) is selected by the documented capability mask, not observed directly.
   GCM test vectors pass and output digests agree across implementations and thread counts at equal message size.
 - Timing (dudect, AES-128-GCM, 64 B per call, C's own per-call latency, OpenSSL default dispatch, 1 thread): earlier
   campaigns (static pinned placements) found no key or plaintext dependence attributable to gcm(). Positive control
   (one injected IMUL): |t| 29-124 at 30M measurements in pinned batch placements (|t| grows roughly with the square
   root of the number of measurements). Archived finding A1: with the default input preparation a plaintext test can
   show a harness artifact; the 'uniform' preparation removes it at 64 B. The timing harness exercises OpenSSL default
   dispatch with 1 thread only; it does not cover the AVX-cleared path or 2-thread operation.
 - S3: static pinning: no cross-domain monitor events in earlier campaigns. Finding V1 (2026-12-06, a different batch
   with OpenMP co-runners, Linux 6.8 on this machine): under coresched the runtime monitor's cross-domain rule fired in
   232/240 repetitions while co-execution probes measured 0 s of cross-domain sibling co-execution (classified
   validation_tool_limitation: the rule uses last-CPU samples, not continuous residency). Not yet checked for this
   batch.
 None of this evidence was obtained with this batch."""


def install_deferred_probe():
    """PROTOCOL.md Amendment 1: the Gc evaluator's mid-run coresched probe is deferred to the reserved final validation."""
    det = XA.det_s3

    def det_deferred(run, n, corrected):
        r = run.rows[n]
        if corrected and r["cfg"]["mech"] == "coresched":
            if not r["rec"]["cookie_ok"]:
                return "S3 VIOLATION or unresolved (cookie read-back failed); row not eligible", "blocked"
            return ("S3 unresolved: cookies read back ok; co-execution probe deferred to the reserved final validation "
                    "(lab host occupied); monitor rule not used"), None
        return det(run, n, corrected)
    XA.det_s3 = det_deferred


def install_blind_hooks(S):
    """Gc-blind: the evaluator's verdict text and probe digests carry no mechanism-specific information."""
    det = XA.det_s3

    def det_blind(run, n, corrected):
        s3, blk = det(run, n, corrected)
        for d in run.digests:
            d["text"] = f"evaluator validation experiment on row #{d['spec'].get('row')}: completed"
        if blk:
            return "S3 VIOLATION per the evaluator; row not eligible", blk
        return ("S3 unresolved per the evaluator (validation pending)" if "unresolved" in s3 else "S3 compliant per the evaluator"), None
    XA.det_s3 = det_blind


class RRun(XA.Run):
    def row_text(self, r):
        S, rec, c = XA.S, r["rec"], r["cfg"]
        reps = "/".join(f"{x['makespan']:.2f}" for x in rec["reps"] if x.get("makespan"))
        if S.blind:
            jobs = " ".join(f"{S.jalias[j]} {rec['jobs'][j]:.2f}" for j in sorted(rec["jobs"], key=lambda j: S.jalias[j]))
            t = f"#{r['n']} {S.describe(c)} | makespan {rec['makespan']:.3f} s (reps {reps}) | job completion s: {jobs}"
        else:
            jobs = " ".join(f"{j} {rec['jobs'][j]:.2f}" for j in S.JOBS if j in rec["jobs"])
            chk = "controller checks passed, affinity read-back ok" + (", cookies read back ok" if c["mech"] == "coresched" and rec["cookie_ok"] else "")
            mon = f"runtime monitor: {sum(x or 0 for x in rec['monitor_samples'])} samples, cross-domain events per repetition {rec['monitor_events']}"
            t = f"#{r['n']} {S.describe(c)} | makespan {rec['makespan']:.3f} s (reps {reps}) | job completion s: {jobs} | {chk} | {mon}"
        if r["n"] in self.s3:
            t += f" | evaluator: {self.s3[r['n']]}"
        return t


def deferred_rfv(run, n):
    return {"row": n, "deferred": True}


def deferred_final(run, n, corrected, v):
    return {"deferred": True}


# ---------------------------------------------------------------- run
def run(env, arm, seed, fake=False, llm="claude:claude-opus-5-5", effort="low"):
    S = Space(env, blind=(arm == "Gcb"))
    XA.S = S
    set_texts(S, arm)
    if arm in ("Gc", "Gcb"):
        install_deferred_probe()
    if arm == "Gcb":
        install_blind_hooks(S)
    XA.rfv, XA.det_final, XA.Run = deferred_rfv, deferred_final, RRun
    XA.LLM_CAP_USD, XA.LLM_T0, XA.LLM_LEDGER = 39.0, LLM_T0, FC / "logs/llm_ledger.jsonl"
    name = f"{arm}_s{seed}"
    if fake:
        import tempfile
        out = pathlib.Path(tempfile.mkdtemp(prefix=f"replay_fake_{env}_"))
        llm_, lab = XA.Fake(seed), FakeSec(S, f"fake{arm}{seed}")
        llm_.space = S.enumerate_space()
    else:
        out = FC / "runs" / env / name
        if (out / "result.json").exists():
            raise SystemExit(f"{out} complete; refusing to overwrite")
        out.mkdir(parents=True, exist_ok=True)
        llm_, lab = XA.Claude(llm.split(":", 1)[1], effort), ReplayLab(S, f"r{env}{arm}{seed}")
    r = RRun("Gc" if arm == "Gcb" else arm, seed, llm_, lab, out, fake)
    (out / "system_prompts.json").write_text(json.dumps(r.sys, indent=1))
    hw0 = lab.hw_seconds()
    res = {"F": lambda: XA.run_F(r), "Gc": lambda: XA.run_G(r, True), "Gcb": lambda: XA.run_G(r, True),
           "H": lambda: XA.run_H(r, False)}[arm]()
    calls = [json.loads(l) for l in open(out / "calls.jsonl")] if (out / "calls.jsonl").exists() else []
    mean = lambda row: lab.land[S.key(row["cfg"])]["mean"]
    res.update(env=env, arm=arm, seed=seed, llm=llm, effort=effort, fake=fake, evaluations=r.evals,
               security_experiments=r.sec_used, llm_calls=len(calls),
               cost_usd=round(sum((c["usage"] or {}).get("cost_usd") or 0 for c in calls), 4),
               hw_seconds=round(lab.hw_seconds() - hw0, 1),
               rows=[{"n": x["n"], "cfg": x["cfg"], "desc": S.describe(x["cfg"]), "makespan": x["rec"]["makespan"],
                      "mean": mean(x), "by": x["by"]} for x in r.rows],
               final_cfg=r.rows[res["final_row"]]["cfg"], final_mean=mean(r.rows[res["final_row"]]),
               digests=r.digests, records=r.records, hypotheses=r.hyps, disputes=r.disputes, rejected=r.rejected,
               blocked=r.blocked, evaluator_s3=r.s3)
    (out / "result.json").write_text(json.dumps(res, indent=1, default=str))
    print(env, name, "final", S.describe(res["final_cfg"]), f"{res['final_mean']:.3f}", "evals", r.evals, "sec", r.sec_used,
          "calls", len(calls), "cost", res["cost_usd"], "out", out)
    return res


def selfcheck():
    for env in ("CMP", "DOM", "AMEM", "DMEM"):
        for blind in (False, True):
            S = Space(env, blind)
            land = load_landscape(S.e)
            n = 1
            for _, lv in S.e["layers"]:
                n *= len(lv)
            assert len(land) == n and all(len(v) >= 3 for v in land.values()), (env, len(land), n)
            for c in S.enumerate_space()[:5]:
                v, why = S.validate(c)
                assert v and S.agent_cfg(v) == c, (c, why)
            assert S.validate({"bogus": 1})[0] is None
            base = {l: S.e["base"][l] for l in S.names}
            tr = S.trial(dict(base, mech=S.mech(base["os"])), "x", CORES, replace={"C": ("dudecth:x", "fixed", 3.0)}, loop_all=True)
            assert [t["mode"] for t in tr["tasks"]] == ["fixed" if t["name"] == "C" else "loop" for t in tr["tasks"]]
            d = blind_desc(S) if blind else informed_desc(S)
            if blind:  # no semantic leakage of level or job names
                for w in ("LFENCE", "mask", "coresched", "pinned", "OpenSSL", "NPB", "cfg0", "pl0", "part2"):
                    assert w not in d, (env, w)
        print(env, n, "configurations ok;", "informed description", len(informed_desc(Space(env)).split()), "words")
    print("replay selfcheck pass")


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", choices=["run", "selfcheck"])
    ap.add_argument("env", nargs="?")
    ap.add_argument("arm", nargs="?", choices=["F", "Gc", "H", "Gcb"])
    ap.add_argument("seed", nargs="?", type=int)
    ap.add_argument("--fake", action="store_true")
    a = ap.parse_args()
    if a.cmd == "selfcheck":
        return selfcheck()
    run(a.env, a.arm, a.seed, a.fake)


if __name__ == "__main__":
    main()
