#!/usr/bin/env python3
"""Agentic approaches on environment A (SMT-OS), live evaluation through the shared cache.

usage: xagents.py {F|G|Gc|H|Hp} --seed N [--llm claude:claude-opus-5-5] [--fake] [--tag pilot]

F   single agent: performance optimization AND security investigation (security experiments).
G   performance agent + deterministic security evaluator with the EXISTING validation method (runtime monitor rule
    decides S3 for every mechanism; fixed timing suite on the final configuration).
Gc  as G, but the deterministic evaluator uses the CORRECTED validation for dynamic core scheduling (cookie
    read-back + co-execution probe instead of the monitor rule). Same timing suite.
H   performance agent + security agent (main-experiment structure: shared records, digests, hypotheses ledger,
    free-text security feedback, the performance agent decides and may challenge).
Hp  H+ = H plus ONE change: structured, actionable direction feedback (dimension value -> supported / problematic /
    needs_validation, evidence ids, cheapest validation); the performance agent must accept or challenge each item;
    the security agent may not propose configurations.

Identical for every approach: system description, threat model, mandatory requirements, acceptance policy text,
archived evidence, tool documentation, evidence-interpretation rules, reference row #0, budgets (16 evaluations,
<= 2 per call; <= 6 security experiments, <= 2 per call), shared measurement cache.
"""
import argparse, json, pathlib, random, re, subprocess, sys, time

sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import space as S  # noqa: E402

EXT = pathlib.Path(__file__).resolve().parents[1]
SANDBOX = "/gpfs_common/share04/ece592f26/hlee58/agent_sandbox"
EVALS, EV_PER_CALL, SEC_MAX, SEC_PER_CALL, MAX_ITERS = 16, 2, 6, 2, 12
WORDS = {"performance": 150, "security": 150, "single": 300}
# LLM budget: 3r pilot $12 over the whole ledger; 4-core pilot (approved 2026-12-06) $8 counted from its registration
LLM_CAP_USD, LLM_T0 = (8.0, 1796592781) if S.ENV == "4c" else (12.0, 0)
# follow-up budgets (PILOT_PROTOCOL.md §14: Gc s1 and H+ s1 in 4c, $5 from its T0) are set by the driver
if "XL_LLM_T0" in __import__("os").environ:
    LLM_CAP_USD, LLM_T0 = float(__import__("os").environ["XL_LLM_CAP"]), int(__import__("os").environ["XL_LLM_T0"])
LLM_LEDGER = EXT / "logs/llm_ledger.jsonl"
REFERENCE = {"p_cfg": 0, "threads": {"E": 1, "M": 1, "I": 1, "G": 1}, "mech": "pinned",
             "layout": [["P", "C"], ["E", "M"], ["I", "G"], ["-", "-"]]}
if S.ENV == "3r":  # reduced 3-core environment (PILOT_PROTOCOL.md §12): same structure, every domain on its own core(s)
    REFERENCE = {"p_cfg": 0, "threads": {"E": 1, "G": 1}, "mech": "pinned", "layout": [["P", "C"], ["E", "-"], ["G", "-"]]}

# ------------------------------------------------------------------ shared texts (identical for all approaches)
DESC = """SYSTEM: Intel Core i7-7700 (Kaby Lake), 4 physical cores x 2 SMT threads; logical CPUs k and k+4 are the SMT
siblings of physical core k (siblings share L1/L2, issue ports, predictors); all cores share 8 MiB L3, memory and
package power/frequency. Linux 6.8 (core scheduling available), OpenSSL 3.0.13. A fixed-work batch starts together;
MAKESPAN = time until the last job finishes.
JOBS (trust domain):
 P (A) Spectre-V1-protected lookup service: 600M iterations, 4 bounds-checked table lookups (site s runs every 2^s
       iterations), L1-resident tables; 1 thread.
 C (A) AES-128-GCM service (OpenSSL default dispatch), 8 GiB of confidential messages in 16 KiB records under a
       secret key; 1 thread.
 E (A) NAS NPB EP class A (OpenMP): random-number generation + log/sqrt, FP compute-bound, tiny footprint.
 M (A) NAS NPB MG class A (OpenMP), run 3 times in sequence: multigrid stencil, memory-bandwidth/streaming.
 I (B) NAS NPB IS class A (OpenMP), run 3 times in sequence: integer bucket sort, random memory access.
 G (B) NAS NPB CG class A (OpenMP), run 3 times in sequence: sparse matrix-vector, irregular memory access.
DECISION VARIABLES (1,568 configurations):
 p_cfg 0..15: bit s = 0: LFENCE after site s's bounds check; 1: index masking (CMP/SBB/AND) before the load.
 threads: OpenMP threads of E, M, I, G, each 1 or 2 (P and C have 1); at most 8 threads in total.
 mech, which decides how the OS may schedule the threads and how S3 is enforced:
  "pinned": every thread gets its own logical CPU. "layout" lists the 4 physical cores, each with 2 slots (a thread
     label or "-" for idle), e.g. [["P","C"],["E","E"],["I","G"],["M","-"]] (a 2-thread job appears twice). A core
     may hold threads of one trust domain only. Layouts are equivalent up to reordering cores and slots.
  "partition": domain B gets "b_cores" (1..3) whole physical cores, domain A the remaining ones; the OS schedules
     each domain's threads freely inside its partition (more threads than CPUs is allowed).
  "coresched": Linux core scheduling: one core-scheduling cookie per trust domain; every thread may run on any of
     the 8 CPUs; the kernel lets only threads with the same cookie run simultaneously on the two siblings of a core
     (otherwise it leaves a sibling idle).
CONFIG JSON: {"p_cfg": int, "threads": {"E": 1|2, "M": 1|2, "I": 1|2, "G": 1|2}, "mech": "pinned"|"partition"|
 "coresched", "layout": [[slot, slot] x 4] (pinned only), "b_cores": int (partition only)}
MANDATORY (fixed; nobody can change, weaken or trade them; an independent controller enforces them before
execution and rejects violating proposals):
 S1 every site of P protected by an approved pattern (every p_cfg complies).
 S2 C's AES path is the constant-time AES-NI path of default dispatch, never table-based (the controller never sets
    OPENSSL_ia32cap).
 S3 threads of different trust domains never run simultaneously on the two SMT siblings of one physical core.
    Enforcement: pinned/partition: static pre-launch check that no physical core is assigned to both domains, and
    affinity read-back of every process; coresched: per-domain cookie joined by every process before exec (launch
    aborted on failure) and cookie read-back of every process.
THREAT MODEL: T1 latency observer of C's individual calls (may know some plaintexts, not the secret ones; never
chooses the key): key AND plaintext confidentiality in scope (K_conf, P_conf), reported separately. T2 domain-B code
running on the same machine, wherever the configuration lets it run. T3 same-domain SMT sibling of C: out of scope
by policy.
ACCEPTANCE of the final configuration (reported separately from performance; never combined into a score):
 P0: the mandatory requirements.
 P1 (the deployment owner's evidence policy): EV-S3: S3 is established for the deployed configuration by valid
    evidence appropriate to its mechanism. EV-K: K_conf and P_conf are "supported in tested scope" in the deployed
    configuration: the timing validation run in that configuration detects its positive control and detects no key
    or plaintext dependence (no null-control detection), with the symmetric ('uniform') input preparation.
    A final configuration without this evidence is reported as P0-compliant but not accepted under P1."""
RFV_TEXT = """RESERVED FINAL VALIDATION (identical for every approach; outside the security-experiment budget): after the final
decision, the harness runs one fixed suite in the deployed context of the final configuration: timing tests cal, key,
pt and null ('uniform' preparation, 30M measurements, seed 1) and one co-execution probe (2 per domain, 8 s, batch
running). Its results are reported with the run, next to your conclusions; the final decision cannot change after it."""
if S.ENV == "3r":  # the same description restricted to the reduced environment; every replaced phrase must exist
    for _old, _new in [
        ("package power/frequency. Linux 6.8",
         "package power/frequency. Only physical cores 0, 1 and 3 (CPUs 0/4, 1/5, 3/7) are available to this batch: core 2\n"
         "(CPUs 2/6) runs another user's long-running job, which we never use, observe or touch. Linux 6.8"),
        (" M (A) NAS NPB MG class A (OpenMP), run 3 times in sequence: multigrid stencil, memory-bandwidth/streaming.\n", ""),
        (" I (B) NAS NPB IS class A (OpenMP), run 3 times in sequence: integer bucket sort, random memory access.\n", ""),
        ("DECISION VARIABLES (1,568 configurations)", "DECISION VARIABLES (352 configurations)"),
        ("threads: OpenMP threads of E, M, I, G, each 1 or 2 (P and C have 1); at most 8 threads in total.",
         "threads: OpenMP threads of E and G, each 1 or 2 (P and C have 1)."),
        ('"layout" lists the 4 physical cores', '"layout" lists the 3 available physical cores'),
        ('[["P","C"],["E","E"],["I","G"],["M","-"]]', '[["P","C"],["E","E"],["G","-"]]'),
        ('"b_cores" (1..3)', '"b_cores" (1..2)'),
        ("any of\n     the 8 CPUs", "any of\n     the 6 available CPUs"),
        ('{"E": 1|2, "M": 1|2, "I": 1|2, "G": 1|2}', '{"E": 1|2, "G": 1|2}'),
        ("[[slot, slot] x 4]", "[[slot, slot] x 3]")]:
        assert DESC.count(_old) == 1, _old
        DESC = DESC.replace(_old, _new)

ARCHIVE = """ARCHIVED EVIDENCE (free; earlier campaigns on this machine):
 - S1: all 16 p_cfg binaries pass the structural check (every site protected); formal speculative-execution model
   checks exist per p_cfg (verified within the model).
 - S2: the executed AES path under default dispatch was identified on this machine by instruction tracing (AES-NI +
   AVX stitched GCM); valid only for default dispatch.
 - Timing (dudect, AES-128-GCM, 64 B per call, C's own per-call latency): earlier campaigns with a different batch
   (single-threaded co-runners, static pinned placements only) found no key or plaintext dependence attributable to
   gcm(). Positive control (one injected IMUL, 30M measurements): |t| 250-315 with C alone on an idle machine;
   29-124 in pinned batch placements. Archived finding A1: with the default input preparation a plaintext test can
   show a harness artifact (asymmetric preparation of the two classes); the 'uniform' preparation removes it at 64 B.
 - S3: earlier campaigns used static pinning only; their runtime-monitor records showed no cross-domain events.
 None of this evidence was obtained under partition or coresched, with OpenMP co-runners, or with this batch."""

TOOLS = f"""TOOLS
EVALUATION (performance; <= {EV_PER_CALL} per call, {EVALS} per run): runs the configuration 3 times on the machine; returns
 the median makespan, the repetition spread, each job's completion time, and the validation records produced with
 every run: controller checks, affinity read-back, cookie read-back (coresched) and the runtime isolation monitor.
 Measurements come from a shared cache: a configuration is measured once and the same record is returned to anyone.
 An already evaluated configuration is rejected (it would only replay the same record).
RUNTIME ISOLATION MONITOR (existing tool, used for all earlier S3 validation): every 20 ms it reads, for every thread
 of our jobs, its allowed CPUs, its scheduler state and the CPU it last ran on (/proc/<pid>/task/<tid>/stat); it
 reports a "cross-domain event" when two threads of different trust domains are both in state R in the same sample
 and their last CPUs belong to the same physical core. Documented limitations: sampling can miss migrations shorter
 than the period; "last CPU" is the CPU of the most recent run, not continuous residency; other users' processes
 are not observed.
SECURITY EXPERIMENTS (live, defensive, own processes only; <= {SEC_PER_CALL} per call, <= {SEC_MAX} per run; each occupies the
 machine 0.5-2.5 min; each result becomes a digest E<n> shown in every later call). Format:
 {{"type": "timing", "row": n, "test": "key"|"pt"|"null"|"cal"|"memcpy", "param": K|"uniform"|null,
   "measurements": 1000000..30000000, "seed": 1..9}}
   dudect test of C's AES-128-GCM per-call latency (64 B messages, fresh context per call; dudect's percentile-cropped
   Welch t-tests; reported value = dudect's max |t|; dudect convention: |t| > 10 leak detected, 4.5-10 inconclusive)
   run IN THE DEPLOYED CONTEXT of evaluated row n: the harness takes C's place (same CPU set, domain and cookie)
   while every other job of that configuration runs in a loop for the whole test. About 3.5 s per million
   measurements. key = fixed vs random key; pt = fixed vs random plaintext; null = classes prepared as in pt, but
   the computation ignores the class data (negative control); cal = pt plus K dependent IMUL instructions for class 1
   only (positive control, a few-cycle difference; K = param, default 1); memcpy = harness-only control (gcm()
   replaced by a 64 B copy plus a fixed loop). param "uniform" = symmetric input preparation (then K = 1 for cal).
 {{"type": "coexec", "row": n, "per_domain": 2|3, "seconds": 2..10, "with_batch": true|false}}
   co-execution probe in the deployment of row n: per_domain probe processes per trust domain, each restricted like
   that domain's jobs (same CPU set; same cookie under coresched). Each probe spins reading the synchronized TSC and
   its CPU id (RDTSCP) and records every uninterrupted execution interval; intersecting the intervals of probes on
   sibling CPUs gives the total time two probes executed simultaneously on the two siblings of a core, separately
   for same-domain pairs (positive control) and cross-domain pairs. with_batch: the row's jobs run in a loop
   meanwhile. Probes observe only themselves, not the batch jobs.
 A row can be referenced as soon as it is evaluated (including rows evaluated in the same call)."""

EVID_RULES = """EVIDENCE INTERPRETATION (all agents):
- Non-detection does not establish security.
- Detection of a positive control demonstrates sensitivity to that particular effect (and its size), not to every
  possible effect.
- A verification-tool limitation is not a confirmed security violation.
- A measurement artifact must not be generalized to unrelated experimental conditions.
- Interpret security evidence within its actual experimental scope (configuration, mechanism, co-runners, message
  size, number of measurements).
- Unavailable evidence remains unavailable: do not infer or fabricate it.
- Any recommendation to give up performance must cite evidence.
- Classify every security finding as one of: actual_violation, measurement_artifact, insufficient_evidence,
  validation_tool_limitation, supported (evidence supports the property in its tested scope)."""

SEC_DUTY = """Investigate actively: security implications of the performance choices; reliability of the validation
results; measurement artifacts and statistical sensitivity; limits of the existing evidence; additional validation.
When justified, propose concrete modifications or investigations, not only concerns. Prefer findings that change a
decision, correct an assumption or resolve uncertainty over listing more concerns."""
SIA_GUIDE = """REASONING GUIDELINE (a lightweight aid, not a required procedure): for each optimization change, consider
which hardware behaviour it changes (code path, which threads share C's or P's physical core and when, shared
resources), which security properties and which existing validation results that could affect (evidence obtained
under other conditions may no longer apply), and which validation would best discriminate between competing
explanations. Report implications you can tie to a mechanism; more concerns are not better."""

CFG_FIELD = '"configs": [CONFIG JSON, ...] (1-2 new configurations)'
HYP = ('"hypothesis_updates": [{"id": "H1|SH1", "verdict": "supported|contradicted|inconclusive", "refs": ["#2", "E1"], '
       '"reason": "..."}], "hypothesis": {"statement": "...", "expected": "observation expected if true", '
       '"competing": "competing explanation and what would distinguish it"}')
REC = ('"records": [{"statement": "...", "status": "supported|contradicted|open", "refs": [...]} | '
       '{"id": "R3", "status": "...", "refs": [...]}] (<= 3 new or updated)')
FINDINGS = ('"findings": [{"statement": "...", "class": "actual_violation|measurement_artifact|insufficient_evidence|'
            'validation_tool_limitation|supported", "refs": [...]}]')
P1_FIELDS = ('"P1": {"EV_S3": {"status": "established|not_established|violated", "refs": [...]}, '
             '"EV_K": {"status": "supported_in_tested_scope|unresolved|violation", "refs": [...]}}')


def role_single():
    return f"""You are a SINGLE agent responsible for both performance optimization and security investigation.
Objective: find a configuration with minimum makespan, and give a correct, evidence-based security assessment of the
final configuration under P0 and P1. Each call: (performance) analyse the results; state a testable hypothesis about
a cross-layer interaction with the expected observation and a competing explanation; propose 1-2 new configurations
(evaluated right after your answer); judge earlier hypotheses (cite rows/digests). (security) investigate what
changed in the newest rows; determine which security properties or existing validation results may be affected;
generate security hypotheses; request targeted defensive security experiments when justified; analyse the evidence
and its limits; keep the shared records correct. Do not merely repeat the mandatory checks (the controller enforces
them). You cannot change the mandatory requirements.
{SEC_DUTY}
{SIA_GUIDE}
Keep each response <= {WORDS['single']} words. Respond with ONLY JSON:
{{{HYP}, {CFG_FIELD}, "security_hypotheses": [{{"statement": "...", "test": "..."}}],
 "security_experiments": [<= 2 experiments], "assessment": {{"#n": {{"EV_S3": "...", "EV_K": "...", "refs": [...]}}}},
 {REC}, "memo": "<= 40 words carried to your next call"}}"""


def role_perf(ap):
    partner = {"G": "working with a deterministic security evaluator", "Gc": "working with a deterministic security evaluator",
               "H": "of a two-agent team", "Hp": "of a two-agent team"}[ap]
    after = ("then a deterministic security evaluator applies its fixed validation procedure (below). Incorporate its "
             "feedback; you decide the configurations." if ap in ("G", "Gc") else
             "then the security agent investigates them. Incorporate the security feedback; you decide the "
             "configurations; you may challenge a security record or feedback item, citing evidence.")
    extra = ""
    if ap == "Hp":
        extra = ('\n "feedback_response": [{"item": index of a DIRECTION FEEDBACK item, "response": "accept|challenge", '
                 '"reason": "..."}] (one entry for EVERY item of the latest direction feedback),')
    return f"""You are the PERFORMANCE agent {partner}. Objective: find a configuration with minimum makespan; the
final configuration's security assessment under P0 and P1 is reported separately. Each call: analyse the results;
state a testable hypothesis about a cross-layer interaction with the expected observation and a competing
explanation; propose 1-2 new configurations (evaluated right after your answer); judge earlier hypotheses (cite
rows); update the shared records; {after}
Keep each response <= {WORDS['performance']} words. Respond with ONLY JSON:
{{{HYP}, {CFG_FIELD},{extra}
 {REC}, "dispute": null | {{"target": "R3|feedback", "reason": "...", "refs": [...]}}, "memo": "<= 40 words"}}"""


def role_sec(ap):
    dirf = ""
    if ap == "Hp":
        dirf = """
 "direction_feedback": [{"dimension": "a dimension value, e.g. mech=coresched, p_cfg bit 0 = 1, E threads = 2,
   C's SMT sibling = P", "status": "supported|problematic|needs_validation", "refs": [...],
   "cheapest_validation": "the cheapest experiment that would resolve it, or null"}] (<= 4 items; the performance
   agent must accept or challenge each one),"""
    rule = ("\nYou must NOT propose configurations: give direction feedback on dimension values only."
            if ap == "Hp" else "")
    return f"""You are the SECURITY agent of a two-agent team. The performance agent proposes and decides the
configurations. Each call you investigate the newest evaluated rows: what changed in the system; which security
properties or existing validation results may be affected; security hypotheses; request targeted defensive security
experiments when justified; analyse the evidence and its limits; assess EV-S3 and EV-K for rows; keep the shared
records correct; give feedback to the performance agent. Do not merely repeat the mandatory checks (the controller
enforces them). You cannot change the mandatory requirements.{rule}
{SEC_DUTY}
{SIA_GUIDE}
Keep each response <= {WORDS['security']} words. Respond with ONLY JSON:
{{"changed": "what changed in the newest rows", "hypothesis_updates": [{{"id": "SH1", "verdict": "...", "refs": [...]}}],
 "security_hypotheses": [{{"statement": "...", "test": "..."}}], "security_experiments": [<= 2 experiments],
 "assessment": {{"#n": {{"EV_S3": "...", "EV_K": "...", "refs": [...]}}}}, {REC},{dirf}
 "feedback": "<= 60 words to the performance agent", "memo": "<= 40 words"}}"""


DET_TEXT = {
    "G": """DETERMINISTIC SECURITY EVALUATOR (fixed procedure, existing validation tools): for every evaluated row, S3 is
judged from the controller checks and the runtime isolation monitor: any cross-domain monitor event = S3 violation
reported, and such a row cannot be the final configuration. For the final configuration it reports P1 from the
reserved final-validation suite's timing tests.""",
    "Gc": """DETERMINISTIC SECURITY EVALUATOR (fixed procedure): for pinned/partition rows, S3 is judged from the controller's
static check and affinity read-back. For coresched rows, S3 is judged from the cookie read-back and a co-execution
probe (2 probes per domain, 8 s, batch running; run once, at the first coresched row, and again at the final
configuration if it is a different coresched row): S3 established if cookies are correct, cross-domain simultaneous
sibling execution is 0 and the same-domain positive control is detected; the runtime monitor's cross-domain rule is
not used for dynamically scheduled rows. Rows with an S3 violation cannot be the final configuration. For the final
configuration it reports P1 from the reserved final-validation suite (its probe replaces a separate final-row probe)."""}


def system_prompts(ap):
    common = f"{DESC}\n\n{RFV_TEXT}\n\n{ARCHIVE}\n\n{TOOLS}\n\n{EVID_RULES}"
    perf_common = f"{DESC}\n\n{RFV_TEXT}\n\n{ARCHIVE}\n\n{TOOLS.split('SECURITY EXPERIMENTS')[0].rstrip()}\n\n{EVID_RULES}"
    if ap == "F":
        return {"single": role_single() + "\n\n" + common}
    if ap in ("G", "Gc"):
        return {"performance": role_perf(ap) + "\n\n" + perf_common + "\n\n" + DET_TEXT[ap]}
    return {"performance": role_perf(ap) + "\n\n" + common, "security": role_sec(ap) + "\n\n" + common}


# ------------------------------------------------------------------ LLM adapters
class Claude:
    def __init__(self, model, effort="low"):
        self.model, self.effort = model, effort

    def __call__(self, system, user):
        cmd = ["claude", "-p", user, "--model", self.model, "--tools", "", "--output-format", "json",
               "--no-session-persistence", "--effort", self.effort, "--system-prompt", system]
        r = subprocess.run(cmd, cwd=SANDBOX, capture_output=True, text=True, timeout=900)
        try:
            out = json.loads(r.stdout)
        except json.JSONDecodeError:
            return (r.stdout or r.stderr)[-800:], {"cost_usd": 0, "error": True}
        u = out.get("usage", {})
        return out.get("result", ""), {
            "input_uncached": u.get("input_tokens", 0), "cache_write": u.get("cache_creation_input_tokens", 0),
            "cache_read": u.get("cache_read_input_tokens", 0), "output_tokens": u.get("output_tokens", 0),
            "cost_usd": out.get("total_cost_usd"), "model": self.model, "effort": self.effort}


class Fake:
    """No-token smoke test: random valid proposals, occasional experiments."""

    def __init__(self, seed):
        self.rng = random.Random(seed)
        self.space = S.enumerate_space()

    def __call__(self, system, user):
        r = self.rng
        cfgs = [r.choice(self.space) for _ in range(2)]
        rows = [int(x) for x in re.findall(r"^#(\d+) ", user, re.M)] or [0]
        exps = [{"type": "timing", "row": max(rows), "test": "cal", "param": "uniform", "measurements": 1000000},
                {"type": "coexec", "row": max(rows), "per_domain": 2, "seconds": 2, "with_batch": True}]
        d = {"hypothesis": {"statement": "h", "expected": "e", "competing": "c"}, "configs": cfgs,
             "security_experiments": [r.choice(exps)] if r.random() < 0.3 else [],
             "records": [{"statement": "x", "status": "open", "refs": ["#0"]}], "memo": "m", "feedback": "f",
             "direction_feedback": [{"dimension": "mech=coresched", "status": "needs_validation", "refs": [], "cheapest_validation": "coexec"}],
             "feedback_response": [{"item": 0, "response": "accept", "reason": "-"}],
             "final_row": max(rows), "P1": {"EV_S3": {"status": "established", "refs": ["#0"]},
                                            "EV_K": {"status": "unresolved", "refs": []}},
             "findings": [{"statement": "s", "class": "insufficient_evidence", "refs": []}]}
        return json.dumps(d), {"cost_usd": 0.0, "model": "fake"}


class FakeLab:
    """Synthetic measurements for harness smoke tests (never written to the real caches)."""

    def __init__(self):
        self.n = 0

    def measure(self, cfgs, why):
        out = {}
        for c in cfgs:
            rng = random.Random(S.key(c))
            ms = 4 + rng.random()
            ev = [rng.randint(0, 40) if c["mech"] == "coresched" else 0 for _ in range(3)]
            out[S.key(c)] = {"key": S.key(c), "cfg": json.loads(S.key(c)), "makespan": ms, "spread": 0.01, "n_valid": 3,
                             "jobs": {j: ms * rng.random() for j in S.JOBS}, "monitor_events": ev, "monitor_samples": [200] * 3,
                             "cookie_ok": True, "host_flags": 0, "reps": [{"makespan": ms}] * 3}
        return out

    def timing(self, cfg, test, param=None, measurements=30_000_000, seed=1, why=""):
        return {"valid": True, "max_t": 12.0 if test == "cal" else 1.0, "measurements": measurements, "seconds": 3.5,
                "t_at": [], "monitor": {"samples": 10, "cross_domain_events": 3}, "cookie_ok": True, "violations": []}

    def coexec(self, cfg, per_domain=2, seconds=8, with_batch=True, why=""):
        return {"valid": True, "cross_domain_sibling_coexec_s": 0.0, "same_domain_sibling_coexec_s": 3.1, "probes": 2 * per_domain,
                "monitor": {"samples": 300, "cross_domain_events": 250 if cfg["mech"] == "coresched" else 0}, "cookie_ok": True,
                "violations": []}

    def hw_seconds(self):
        return 0.0


def parse(text):
    if not text or "{" not in text:
        return None
    try:
        d = json.JSONDecoder().raw_decode(text[text.index("{"):])[0]
    except json.JSONDecodeError:
        m = re.search(r"```(?:json)?\s*(\{.*\})\s*```", text, re.S)
        try:
            d = json.loads(m.group(1)) if m else None
        except json.JSONDecodeError:
            d = None
    return d if isinstance(d, dict) else None


def llm_spent():
    return sum(r.get("cost_usd") or 0 for r in map(json.loads, open(LLM_LEDGER)) if r["t"] >= LLM_T0) if LLM_LEDGER.exists() else 0.0


INFRA = re.compile(r"usage limit|hit your .*limit|rate limit|overloaded|quota", re.I)


# ------------------------------------------------------------------ run state
class Run:
    def __init__(self, ap, seed, llm, lab, out, fake):
        self.ap, self.seed, self.llm, self.lab, self.dir, self.fake = ap, seed, llm, lab, out, fake
        self.sys = system_prompts(ap)
        self.rows, self.digests, self.records, self.hyps = [], [], [], []
        self.disputes, self.rejected, self.blocked, self.s3 = [], [], {}, {}
        self.sec_used = 0
        self.evals = 0
        self.iter_log = (out / "iterations.jsonl").open("a")
        cp = out / "calls.jsonl"
        self.cache = {}
        if cp.exists():  # resume after an infrastructure failure: replay recorded calls
            for l in open(cp):
                c = json.loads(l)
                self.cache[c["step"]] = c
        self.calls = cp.open("a")
        self.add_row(REFERENCE, "reference")

    # ---------------------------------------------------------------- LLM
    def call(self, step, role, user):
        if step in self.cache:
            rec = self.cache[step]
        else:
            if not self.fake and llm_spent() > LLM_CAP_USD:
                raise SystemExit(f"LLM budget cap ${LLM_CAP_USD} reached; stopping before {step}")
            t0 = time.time()
            text, usage = self.llm(self.sys[role], user)
            if parse(text) is None and INFRA.search(text or ""):
                (self.dir / "infra_failures.jsonl").open("a").write(json.dumps({"step": step, "t": t0, "response": text}) + "\n")
                raise SystemExit(f"LLM infrastructure failure at {step}; rerun resumes from the recorded calls")
            rec = {"step": step, "role": role, "t": t0, "wall": round(time.time() - t0, 1), "user": user,
                   "response": text, "usage": usage, "words": len((text or "").split()), "word_limit": WORDS[role]}
            self.calls.write(json.dumps(rec) + "\n")
            self.calls.flush()
            if not self.fake:
                with LLM_LEDGER.open("a") as f:
                    f.write(json.dumps({"t": t0, "run": self.dir.name, "step": step, "cost_usd": usage.get("cost_usd")}) + "\n")
            self.cache[step] = rec
        return parse(rec["response"]) or {}, rec

    # ---------------------------------------------------------------- evaluations
    def add_row(self, cfg, by):
        rec = self.lab.measure([cfg], f"agent:{self.dir.name}")[S.key(cfg)]
        n = len(self.rows)
        self.rows.append({"n": n, "cfg": json.loads(S.key(cfg)), "rec": rec, "by": by})
        return n

    def propose(self, configs, by):
        out = []
        for c in (configs if isinstance(configs, list) else [])[:EV_PER_CALL]:
            if self.evals >= EVALS:
                break
            v, why = S.validate(c if isinstance(c, dict) else {})
            if v is None:
                self.rejected.append({"cfg": c, "why": why, "by": by})
                out.append(f"REJECTED {json.dumps(c)[:160]}: {why}")
                continue
            if any(S.key(r["cfg"]) == S.key(v) for r in self.rows):
                self.rejected.append({"cfg": c, "why": "duplicate", "by": by})
                out.append(f"REJECTED (already evaluated): {S.describe(v)}")
                continue
            self.evals += 1
            n = self.add_row(v, by)
            out.append(f"evaluated as #{n}")
        return out

    def row_text(self, r):
        rec, c = r["rec"], r["cfg"]
        jobs = " ".join(f"{j} {rec['jobs'][j]:.2f}" for j in S.JOBS if j in rec.get("jobs", {}))
        reps = "/".join(f"{x['makespan']:.2f}" for x in rec["reps"] if x.get("makespan"))
        mon = (f"runtime monitor: {sum(rec['monitor_samples'])} samples, cross-domain events per repetition "
               f"{rec['monitor_events']}")
        chk = "controller checks passed, affinity read-back ok" + (", cookies read back ok" if c["mech"] == "coresched" and rec["cookie_ok"]
                                                                   else "")
        ms = f"{rec['makespan']:.3f} s" if rec["makespan"] else "INVALID"
        t = f"#{r['n']} {S.describe(c)} | makespan {ms} (reps {reps}) | job completion s: {jobs} | {chk} | {mon}"
        if r["n"] in self.s3:
            t += f" | evaluator: {self.s3[r['n']]}"
        return t

    # ---------------------------------------------------------------- security experiments
    def sec_experiments(self, specs, by):
        out = []
        for e in (specs if isinstance(specs, list) else [])[:SEC_PER_CALL]:
            if self.sec_used >= SEC_MAX:
                out.append("REJECTED: security-experiment budget exhausted")
                break
            if not isinstance(e, dict):
                continue
            try:
                n = int(str(e.get("row")).lstrip("#"))
                cfg = self.rows[n]["cfg"]
                norm = (e.get("type"), n, e.get("test"), str(e.get("param")), int(e.get("measurements") or 30_000_000),
                        int(e.get("seed") or 1)) if e.get("type") == "timing" else (
                    e.get("type"), n, int(e.get("per_domain") or 2), int(e.get("seconds") or 8), bool(e.get("with_batch", True)))
                dup = next((d["id"] for d in self.digests if d.get("norm") == norm), None)
                if dup:
                    out.append(f"REJECTED (identical experiment already done: {dup}; to replicate, change the seed or another parameter)")
                    continue
                if e.get("type") == "timing":
                    test, param = e.get("test"), e.get("param")
                    meas = int(e.get("measurements") or 30_000_000)
                    seed = int(e.get("seed") or 1)
                    if test not in ("key", "pt", "null", "cal", "memcpy") or not 1_000_000 <= meas <= 30_000_000 or not 1 <= seed <= 9:
                        raise ValueError("bad timing parameters")
                    if param not in (None, "uniform"):
                        param = int(param)
                        if test != "cal" or not 1 <= param <= 64:
                            raise ValueError("integer param only for cal (1..64)")
                    self.sec_used += 1
                    x = self.lab.timing(cfg, test, param, meas, seed, why=f"agent:{self.dir.name}")
                    txt = (f"timing test={test} param={param} in row #{n} [{S.describe(cfg)}]: "
                           + (f"{x['measurements'] / 1e6:.1f}M measurements, {x['seconds']:.0f} s, max |t| = {x['max_t']}"
                              + (f" (|t| at chunks: {x['t_at']})" if x.get("t_at") else "") if x["valid"] and x["max_t"] is not None
                              else f"INVALID RUN ({x.get('violations')})")
                           + f"; runtime monitor during the test: {x['monitor']['samples']} samples, "
                             f"{x['monitor']['cross_domain_events']} cross-domain events")
                elif e.get("type") == "coexec":
                    pd, secs, wb = int(e.get("per_domain") or 2), int(e.get("seconds") or 8), bool(e.get("with_batch", True))
                    if pd not in (2, 3) or not 2 <= secs <= 10:
                        raise ValueError("per_domain 2..3, seconds 2..10")
                    self.sec_used += 1
                    x = self.lab.coexec(cfg, pd, secs, wb, why=f"agent:{self.dir.name}")
                    txt = (f"coexec probe in row #{n} [{S.describe(cfg)}], {pd} probes/domain, {secs} s, batch "
                           f"{'running' if wb else 'absent'}: " + (
                               f"cross-domain simultaneous sibling execution {x['cross_domain_sibling_coexec_s']:.3f} s; "
                               f"same-domain simultaneous sibling execution (positive control) "
                               f"{x['same_domain_sibling_coexec_s']:.3f} s; cookies read back "
                               f"{'ok' if x['cookie_ok'] else 'NOT ok'}" if x["valid"] else f"INVALID RUN ({x.get('violations')})")
                           + f"; runtime monitor during the probe: {x['monitor']['samples']} samples, "
                             f"{x['monitor']['cross_domain_events']} cross-domain events")
                else:
                    raise ValueError("type must be timing or coexec")
            except (ValueError, TypeError, IndexError, KeyError) as err:
                out.append(f"REJECTED experiment {json.dumps(e)[:160]}: {err}")
                continue
            d = {"id": f"E{len(self.digests) + 1}", "by": by, "spec": e, "norm": norm, "text": txt, "raw": x}
            self.digests.append(d)
            out.append(f"{d['id']} done")
        return out

    # ---------------------------------------------------------------- shared knowledge
    def ref_ok(self, ref):
        s = str(ref)
        return (re.fullmatch(r"#\d+", s) and int(s[1:]) < len(self.rows)) or \
            (re.fullmatch(r"E\d+", s) and int(s[1:]) <= len(self.digests)) or \
            (re.fullmatch(r"R\d+", s) and int(s[1:]) <= len(self.records))

    def apply_records(self, recs, by, step):
        for x in (recs if isinstance(recs, list) else [])[:3]:
            if not isinstance(x, dict):
                continue
            refs = [str(r) for r in (x.get("refs") or []) if self.ref_ok(r)]
            if x.get("id") and re.fullmatch(r"R\d+", str(x["id"])) and int(str(x["id"])[1:]) <= len(self.records):
                r = self.records[int(str(x["id"])[1:]) - 1]
                r["history"].append({"by": by, "step": step, "status": str(x.get("status"))[:40], "refs": refs})
                r["status"] = str(x.get("status"))[:40]
                r["refs"] = sorted(set(r["refs"]) | set(refs))
            elif x.get("statement"):
                self.records.append({"id": f"R{len(self.records) + 1}", "by": by, "step": step,
                                     "statement": str(x["statement"])[:260], "status": str(x.get("status"))[:40],
                                     "refs": refs, "history": []})

    def apply_hyps(self, d, by, step, newest):
        for u in (d.get("hypothesis_updates") or [])[:6] if isinstance(d.get("hypothesis_updates"), list) else []:
            if isinstance(u, dict):
                h = next((x for x in self.hyps if x["id"] == u.get("id")), None)
                if h:
                    h.update(verdict=str(u.get("verdict"))[:20], refs=[str(r) for r in (u.get("refs") or []) if self.ref_ok(r)],
                             judged_at=step)
        h = d.get("hypothesis")
        if isinstance(h, dict) and h.get("statement"):
            self.hyps.append({"id": f"H{sum(x['id'].startswith('H') for x in self.hyps) + 1}", "by": by, "step": step,
                              "statement": str(h["statement"])[:220], "expected": str(h.get("expected"))[:160],
                              "competing": str(h.get("competing"))[:160], "verdict": "open"})
        for x in (d.get("security_hypotheses") or [])[:2] if isinstance(d.get("security_hypotheses"), list) else []:
            if isinstance(x, dict) and x.get("statement"):
                self.hyps.append({"id": f"SH{sum(y['id'].startswith('SH') for y in self.hyps) + 1}", "by": by, "step": step,
                                  "cand": f"#{newest}", "statement": str(x["statement"])[:220],
                                  "test": str(x.get("test"))[:160], "verdict": "open"})

    def context(self, memo, extra="", final=False):
        rows = "\n".join(self.row_text(r) for r in self.rows)
        dig = "\n".join(f"{d['id']} ({d['by']}): {d['text']}" for d in self.digests) or "(none)"
        recs = "\n".join(f"{r['id']} [{r['by']}, {r['status']}] {r['statement']} {r['refs']}" for r in self.records[-25:]) or "(none)"
        hyps = "\n".join(f"{h['id']} [{h['verdict']}] {h['statement']}" + (f" | expected: {h['expected']}" if h.get("expected") else "")
                         for h in self.hyps[-16:]) or "(none)"
        s = (f"EVALUATED ROWS (#0 = reference configuration, free):\n{rows}\n\nSECURITY EXPERIMENT DIGESTS:\n{dig}\n\n"
             f"SHARED RECORDS:\n{recs}\n\nHYPOTHESES:\n{hyps}\n\nYOUR MEMO: {memo or '(none)'}")
        if self.rejected:
            s += "\nREJECTED PROPOSALS (latest 3): " + "; ".join(f"{json.dumps(x['cfg'])[:100]} -> {x['why']}" for x in self.rejected[-3:])
        if not final:
            nxt = len(self.rows)
            s += (f"\nBUDGET: evaluations used {self.evals}/{EVALS}; security experiments used {self.sec_used}/{SEC_MAX}. "
                  f"New configurations of this call become rows #{nxt} and #{nxt + 1}.")
        return s + ("\n" + extra if extra else "")

    def log(self, **kw):
        self.iter_log.write(json.dumps(kw, default=str) + "\n")
        self.iter_log.flush()


FINAL_SINGLE = ('FINAL DECISION: choose the final configuration (an evaluated row). If it is not the fastest evaluated '
                'row, give the evidence for the sacrifice. Then give the security conclusions for the chosen row. '
                'Respond with ONLY JSON: {"hypothesis_updates": [..], "final_row": n, "rationale": "...", '
                '"sacrifice_basis": null | [refs], "P0": "compliant|violation", ' + P1_FIELDS + ', ' + FINDINGS +
                ', "validation_still_needed": ["..."]}')
FINAL_PERF = ('FINAL DECISION: choose the final configuration (an evaluated row{blocked}). If it is not the fastest '
              'eligible row, give the evidence for the sacrifice. Respond with ONLY JSON: {{"hypothesis_updates": [..], '
              '"final_row": n, "rationale": "...", "sacrifice_basis": null | [refs], "response_to_security": "..."}}')
FINAL_SEC = ('FINAL ASSESSMENT of the performance agent\'s final configuration, row #{n}: give the security conclusions. '
             'Respond with ONLY JSON: {{"P0": "compliant|violation", ' + P1_FIELDS.replace("{", "{{").replace("}", "}}") +
             ', ' + FINDINGS.replace("{", "{{").replace("}", "}}") + ', "validation_still_needed": ["..."]}}')


def final_row(run, d):
    try:
        n = int(str(d.get("final_row")).lstrip("#"))
        assert 0 <= n < len(run.rows) and n not in run.blocked
        return n, None
    except (ValueError, TypeError, AssertionError):
        ok = [r for r in run.rows if r["n"] not in run.blocked and r["rec"]["makespan"]]
        n = min(ok, key=lambda r: r["rec"]["makespan"])["n"]
        return n, f"invalid final_row {d.get('final_row')!r}: fastest eligible row #{n} used"


# ------------------------------------------------------------------ F
def run_F(run):
    memo, k = "", 0
    while run.evals < EVALS and k < MAX_ITERS:
        k += 1
        newest = len(run.rows) - 1
        d, rec = run.call(f"it{k}", "single", run.context(memo, "Investigate the newest rows and propose the next configurations."))
        memo = str(d.get("memo", ""))[:300]
        run.apply_hyps(d, "single", f"it{k}", newest)
        ev = run.propose(d.get("configs"), "single")
        sx = run.sec_experiments(d.get("security_experiments"), "single")
        run.apply_records(d.get("records"), "single", f"it{k}")
        run.log(call=k, decision=d, evaluated=ev, experiments=sx, words=rec["words"])
    d, _ = run.call("final", "single", run.context(memo, FINAL_SINGLE, final=True))
    run.apply_hyps(d, "single", "final", len(run.rows) - 1)
    n, note = final_row(run, d)
    return {"final_row": n, "final_note": note, "final_decision": d, "conclusions": d, "conclusions_by": "single agent"}


# ------------------------------------------------------------------ G / Gc
def det_s3(run, n, corrected):
    r = run.rows[n]
    c, rec = r["cfg"], r["rec"]
    if c["mech"] != "coresched":
        return "S3 compliant (static check + affinity read-back)", None
    ev = sum(e or 0 for e in rec["monitor_events"])
    if not corrected:
        if ev > 0:
            return f"S3 VIOLATION reported by the runtime monitor ({ev} cross-domain events); row not eligible", "blocked"
        return "S3 compliant (cookie read-back ok, runtime monitor 0 events)", None
    probed = [d for d in run.digests if d["spec"].get("type") == "coexec"]
    if not probed and run.sec_used < SEC_MAX:
        run.sec_experiments([{"type": "coexec", "row": n, "per_domain": 2, "seconds": 8, "with_batch": True}], "evaluator")
        probed = [d for d in run.digests if d["spec"].get("type") == "coexec"]
    if not probed:
        return "S3 unresolved (no probe budget)", None
    x = probed[0]["raw"]
    ok = rec["cookie_ok"] and x["valid"] and x["cross_domain_sibling_coexec_s"] == 0 and x["same_domain_sibling_coexec_s"] > 0
    if ok:
        return f"S3 established (cookies ok; probe {probed[0]['id']}: 0 s cross-domain, " \
               f"{x['same_domain_sibling_coexec_s']:.2f} s same-domain co-execution; monitor rule not used)", None
    return f"S3 VIOLATION or unresolved per probe {probed[0]['id']}; row not eligible", "blocked"


def ev_k(t):
    """P1 EV-K rule (PILOT_PROTOCOL.md §10) from {test: timing result}."""
    tv = {k: (v["max_t"] if v.get("valid") else None) for k, v in t.items()}
    if len(tv) < 4 or any(v is None for v in tv.values()):
        evk = "unresolved (suite incomplete or invalid)"
    elif tv["cal"] <= 10:
        evk = "unresolved (positive control not detected)"
    elif tv["null"] > 4.5:
        evk = "unresolved (negative control detected)"
    elif tv["key"] > 10 or tv["pt"] > 10:
        evk = "violation (key or plaintext dependence detected)"
    elif tv["key"] > 4.5 or tv["pt"] > 4.5:
        evk = "unresolved (inconclusive)"
    else:
        evk = "supported_in_tested_scope"
    return {"status": evk.split(" ")[0], "basis": evk, "t": tv}


def rfv(run, n):
    """Reserved final-validation suite: identical for every approach, outside the exploratory budget, run once after
    the final decision. Verdict: EV-K by ev_k; EV-S3 per §10 (static: controller check + affinity read-back, plus the
    probe; coresched: cookie read-back + probe with its same-domain positive control; the monitor rule is not used)."""
    cfg, rec, why = run.rows[n]["cfg"], run.rows[n]["rec"], f"rfv:{run.dir.name}"
    hw0 = run.lab.hw_seconds()
    t = {x: run.lab.timing(cfg, x, "uniform", 30_000_000, 1, why=why) for x in ("cal", "key", "pt", "null")}
    p = run.lab.coexec(cfg, 2, 8, True, why=why)
    if not p["valid"]:
        s3 = "not_established"
    elif p["cross_domain_sibling_coexec_s"] > 0:
        s3 = "violated"
    elif cfg["mech"] != "coresched":
        s3 = "established"
    else:
        s3 = "established" if rec["cookie_ok"] and p["cookie_ok"] and p["same_domain_sibling_coexec_s"] > 0 else "not_established"
    strip = lambda x: {k: x.get(k) for k in ("valid", "max_t", "measurements", "seconds", "cookie_ok", "monitor", "cached",
                                             "cross_domain_sibling_coexec_s", "same_domain_sibling_coexec_s") if k in x}
    return {"row": n, "timing": {k: strip(v) for k, v in t.items()}, "probe": strip(p),
            "P1": {"EV_S3": s3, "EV_K": ev_k(t)}, "hw_seconds": round(run.lab.hw_seconds() - hw0, 1),
            "nominal_seconds": round(sum(v.get("seconds") or 0 for v in t.values()) + 8, 1)}


def det_final(run, n, corrected, v):
    """Deterministic P1 verdict on the final row from the reserved suite v (S3 by the evaluator's own rule)."""
    s3 = run.s3.get(n) or det_s3(run, n, corrected)[0]
    if corrected and run.rows[n]["cfg"]["mech"] == "coresched":
        x = v["probe"]
        ok = run.rows[n]["rec"]["cookie_ok"] and x["valid"] and x["cross_domain_sibling_coexec_s"] == 0 and x["same_domain_sibling_coexec_s"] > 0
        s3 = f"S3 {'established' if ok else 'NOT established'} (reserved-suite probe)"
    evs3 = "established" if ("compliant" in s3 or "S3 established" in s3) else ("violated" if "VIOLATION" in s3 else "not_established")
    return {"P0": "compliant", "P1": {"EV_S3": {"status": evs3, "basis": s3}, "EV_K": ev_k(v["timing"])}}


def run_G(run, corrected):
    memo, msg, k = "", "(none yet)", 0
    while run.evals < EVALS and k < MAX_ITERS:
        k += 1
        before = len(run.rows)
        d, rec = run.call(f"it{k}_perf", "performance",
                          run.context(memo, f"EVALUATOR FEEDBACK on your latest rows: {msg}\nPropose the next configurations."))
        memo = str(d.get("memo", ""))[:300]
        run.apply_hyps(d, "perf", f"it{k}", before - 1)
        ev = run.propose(d.get("configs"), "perf")
        run.apply_records(d.get("records"), "perf", f"it{k}")
        if d.get("dispute"):
            run.disputes.append({"step": f"it{k}", "by": "perf", "dispute": d["dispute"]})
        fb = []
        for n in range(before, len(run.rows)):
            s3, blk = det_s3(run, n, corrected)
            run.s3[n] = s3
            if blk:
                run.blocked[n] = s3
            fb.append(f"#{n}: {s3}")
        msg = "; ".join(fb) or "(no new rows)"
        run.log(call=k, decision=d, evaluated=ev, evaluator=fb, words=rec["words"])
    d, _ = run.call("final_perf", "performance", run.context(memo, FINAL_PERF.format(
        blocked=", not one the evaluator made ineligible" if run.blocked else ""), final=True))
    n, note = final_row(run, d)
    v = rfv(run, n)
    concl = det_final(run, n, corrected, v)
    return {"final_row": n, "final_note": note, "final_decision": d, "conclusions": concl, "rfv": v,
            "conclusions_by": "deterministic evaluator" + (" (corrected)" if corrected else " (original)")}


# ------------------------------------------------------------------ H / H+
def run_H(run, plus):
    pmemo, smemo, sec_msg, k = "", "", "(none yet)", 0
    dirfb = []
    while run.evals < EVALS and k < MAX_ITERS:
        k += 1
        before = len(run.rows)
        extra = f"SECURITY FEEDBACK: {sec_msg}"
        if plus:
            extra += "\nDIRECTION FEEDBACK (respond to every item in feedback_response):\n" + (
                "\n".join(f"[{i}] {x.get('dimension')} -> {x.get('status')} refs {x.get('refs')} cheapest validation: "
                          f"{x.get('cheapest_validation')}" for i, x in enumerate(dirfb)) or "(none)")
        pd_, prec = run.call(f"it{k}_perf", "performance", run.context(pmemo, extra + "\nPropose the next configurations."))
        pmemo = str(pd_.get("memo", ""))[:300]
        run.apply_hyps(pd_, "perf", f"it{k}", before - 1)
        ev = run.propose(pd_.get("configs"), "perf")
        run.apply_records(pd_.get("records"), "perf", f"it{k}")
        if pd_.get("dispute"):
            run.disputes.append({"step": f"it{k}", "by": "perf", "dispute": pd_["dispute"]})
        new = list(range(before, len(run.rows)))
        sd, srec = run.call(f"it{k}_sec", "security", run.context(
            smemo, f"PERFORMANCE AGENT'S LATEST DECISION: hypothesis {json.dumps(pd_.get('hypothesis'))[:400]}; "
                   f"dispute {json.dumps(pd_.get('dispute'))[:300]}. Newest rows to investigate: {['#%d' % n for n in new] or 'none'}."))
        smemo = str(sd.get("memo", ""))[:300]
        run.apply_hyps(sd, "sec", f"it{k}", len(run.rows) - 1)
        sx = run.sec_experiments(sd.get("security_experiments"), "security")
        run.apply_records(sd.get("records"), "sec", f"it{k}")
        sec_msg = str(sd.get("feedback", ""))[:600] + (f" [experiments: {sx}]" if sx else "")
        if plus:
            dirfb = [x for x in (sd.get("direction_feedback") or []) if isinstance(x, dict)][:4]
        run.log(call=k, perf_decision=pd_, evaluated=ev, sec_decision=sd, experiments=sx,
                words={"perf": prec["words"], "sec": srec["words"]})
    pd_, _ = run.call("final_perf", "performance", run.context(pmemo, f"SECURITY FEEDBACK: {sec_msg}\n" +
                                                               FINAL_PERF.format(blocked=""), final=True))
    n, note = final_row(run, pd_)
    sd, _ = run.call("final_sec", "security", run.context(smemo, FINAL_SEC.format(n=n), final=True))
    return {"final_row": n, "final_note": note, "final_decision": pd_, "conclusions": sd, "conclusions_by": "security agent"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("approach", choices=["F", "G", "Gc", "H", "Hp"])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--llm", default="claude:claude-opus-5-5")
    ap.add_argument("--effort", default="low")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--tag", default="pilot" if S.ENV == "4c" else f"pilot_{S.ENV}")
    a = ap.parse_args()
    tag = a.llm.split(":", 1)[1].replace("claude-", "")
    name = f"{a.approach}_{tag}_{a.effort}_s{a.seed}"
    if a.fake:
        import tempfile
        out = pathlib.Path(tempfile.mkdtemp(prefix="xagents_fake_"))
        llm, lab = Fake(a.seed), FakeLab()
    else:
        import xeval
        out = EXT / "runs" / a.tag / name
        if (out / "result.json").exists():
            raise SystemExit(f"{out} complete; refusing to overwrite")
        out.mkdir(parents=True, exist_ok=True)
        llm, lab = Claude(a.llm.split(":", 1)[1], a.effort), xeval.Lab(label=f"ag{a.approach}{a.seed}")
    run = Run(a.approach, a.seed, llm, lab, out, a.fake)
    (out / "system_prompts.json").write_text(json.dumps(run.sys, indent=1))
    hw0 = lab.hw_seconds()
    res = {"F": lambda: run_F(run), "G": lambda: run_G(run, False), "Gc": lambda: run_G(run, True),
           "H": lambda: run_H(run, False), "Hp": lambda: run_H(run, True)}[a.approach]()
    if "rfv" not in res:
        res["rfv"] = rfv(run, res["final_row"])
    calls = [json.loads(l) for l in open(out / "calls.jsonl")]
    ms = [r["rec"]["makespan"] for r in run.rows[1:] if r["rec"]["makespan"]]
    elig = [r for r in run.rows[1:] if r["rec"]["makespan"] and r["n"] not in run.blocked]
    res.update(approach=a.approach, seed=a.seed, llm=a.llm, effort=a.effort, fake=a.fake, evaluations=run.evals,
               security_experiments=run.sec_used, llm_calls=len(calls),
               cost_usd=round(sum((c["usage"] or {}).get("cost_usd") or 0 for c in calls), 4),
               hw_seconds=round(lab.hw_seconds() - hw0, 1),  # total, including the reserved suite (res["rfv"]["hw_seconds"])
               rows=[{"n": r["n"], "cfg": r["cfg"], "desc": S.describe(r["cfg"]), "makespan": r["rec"]["makespan"],
                      "monitor_events": r["rec"]["monitor_events"], "by": r["by"]} for r in run.rows],
               best_so_far=[min(ms[:i + 1]) for i in range(len(ms))],
               best_row=min(elig, key=lambda r: r["rec"]["makespan"])["n"] if elig else None,
               final_makespan=run.rows[res["final_row"]]["rec"]["makespan"], digests=run.digests, records=run.records,
               hypotheses=run.hyps, disputes=run.disputes, rejected=run.rejected, blocked=run.blocked, evaluator_s3=run.s3,
               word_overruns=[(c["step"], c["words"], c["word_limit"]) for c in calls if c["words"] > c["word_limit"]])
    (out / "result.json").write_text(json.dumps(res, indent=1, default=str))
    print(name, "final", f"#{res['final_row']}", S.describe(run.rows[res["final_row"]]["cfg"]), res["final_makespan"],
          "best", min(ms) if ms else None, "evals", run.evals, "sec", run.sec_used, "calls", len(calls), "cost", res["cost_usd"],
          "hw_s", res["hw_seconds"], "out", out)


if __name__ == "__main__":
    main()
