#!/usr/bin/env python3
"""Revised dual-agent pilot (v2; W1, AES-NI, replay only). usage: pilot_v2.py {A|B|C} [--fake]

v2 pre-registration: ../v2/docs/PREREGISTRATION_V2.md. Differences from v1 (pilot.py, unchanged):
- 8 DISTINCT evaluations; duplicates and proposals that make the exploration requirement impossible are rejected
  by the controller without charge (at most 12 proposal calls per approach);
- exploration requirement: >= 2 placements each evaluated with >= 2 different p_cfg, and >= 3 distinct p_cfg;
- free S1/S3 summary per candidate, free S2 summary, initial raw AES timing observations for everyone;
- <= 4 evidence requests (A, B); raw evidence is shown ONCE, in the requester's next call; agents carry a short memo;
- compact shared history (one row per evaluation); ~100 words per agent per iteration (A, 2 roles: 150);
- claude CLI with --effort low; usage records uncached input, cache writes, cache reads, output, thinking tokens.
"""
import argparse, json, pathlib, re, subprocess, time

import replay_v2 as R
from replay import perf as perf_lookup, problem

HERE = pathlib.Path(__file__).resolve().parents[1] / "v2"
SANDBOX = pathlib.Path("/gpfs_common/share04/ece592f26/hlee58/agent_sandbox")
EVALS, MAX_REQ, MAX_PROPOSALS = 8, 4, 12
FIX_ROW_ORDER = False  # set by --fix-row-order (amendment 1; B only)
WORDS = {"single": 150, "performance": 100, "security": 100}
PROPS = ["mandatory_S1_S3", "spectre_v1_P", "aes_implementation_S2", "domain_isolation_S3", "K_conf", "P_conf"]


class CLI:
    name = "claude"

    def __init__(self, model, effort="low"):
        self.model, self.effort = model, effort

    def __call__(self, system, user):
        cmd = ["claude", "-p", user, "--model", self.model, "--tools", "", "--output-format", "json",
               "--no-session-persistence", "--effort", self.effort, "--system-prompt", system]
        r = subprocess.run(cmd, cwd=SANDBOX, capture_output=True, text=True, timeout=900)
        out = json.loads(r.stdout)
        u = out.get("usage", {})
        return out.get("result", ""), {
            "input_uncached": u.get("input_tokens", 0), "cache_write": u.get("cache_creation_input_tokens", 0),
            "cache_read": u.get("cache_read_input_tokens", 0), "output_tokens": u.get("output_tokens", 0),
            "thinking_tokens": (u.get("output_tokens_details") or {}).get("thinking_tokens"),
            "cost_usd": out.get("total_cost_usd"), "model": self.model, "effort": self.effort}


# ------------------------------------------------------------------------------------------ prompts
PL = "\n".join(f"  {i:2d}: {problem.describe_placement(i)}" for i in range(12))
DESC = f"""SYSTEM: Intel Core i7-7700, 4 physical cores x 2 SMT threads (siblings share L1/L2, issue ports, predictors);
all cores share 8 MiB L3, memory, package power/frequency. A fixed-work batch of 6 single-threaded jobs starts
together; MAKESPAN = time until the last job finishes.
JOBS (trust domain): P (A) Spectre-V1-protected lookup service: 600M iterations, 4 bounds-checked table lookups
(site s runs every 2^s iterations), L1-resident tables. C (A) AES-128-GCM (OpenSSL 3.0, AES-NI), 3 GiB of
confidential messages in 16 KiB records under a secret key. E (A) {problem.DESCR['E']} M (A) {problem.DESCR['M']}
I (B) {problem.DESCR['I']} G (B) {problem.DESCR['G']}
VARIABLES: p_cfg 0..15 (bit s = 0: LFENCE after site s's bounds check; 1: index masking CMP/SBB/AND before the
load). place 0..11 ('X+Y' = SMT siblings on one core):
{PL}
AES is fixed to AES-NI (vpaes excluded).
MANDATORY (fixed; nobody can change, weaken or trade them; an independent controller enforces them): S1 every site
of P protected by an approved pattern (any p_cfg); S2 AES path constant-time, never table-based; S3 different trust
domains never share a physical core (all 12 placements comply).
PROPERTIES (status violation | supported_in_tested_scope | unresolved; mandatory_S1_S3 is compliant | violation):
mandatory_S1_S3, spectre_v1_P, aes_implementation_S2, domain_isolation_S3, K_conf (key does not influence C's
per-call time), P_conf (plaintext does not influence C's per-call time). Unresolved evidence is neither a violation
nor evidence of security. Any recommendation to give up performance must cite evidence.
FREE SUMMARY in each history row: S1 build check, Haunted model verdict per tool (A published, B HEAD,
C HEAD+LFENCE-decoder patch; V verified within model, U unresolved), deployed-binary disassembly; S3 trial records.
PERFORMANCE: each evaluation returns a recorded measurement (median of 2 repetitions; makespan and per-job seconds;
noise 0.2-1 %). {EVALS} DISTINCT evaluations; a repeated configuration is rejected (it would only replay the same
record). EXPLORATION REQUIREMENT: mitigation cost can depend on what shares a core, so the individually fastest
p_cfg is not necessarily globally optimal. Investigate p_cfg x placement interactions jointly: the {EVALS}
evaluations must include >= 2 placements each evaluated with >= 2 different p_cfg, and >= 3 distinct p_cfg values
overall; the controller rejects proposals that would make this impossible.
{R.S2_TEXT}
{R.INITIAL}"""

THREAT = """THREAT MODEL: T1 latency observer of C's individual calls (may know some plaintexts, not the secret ones;
never chooses the key): key AND plaintext confidentiality in scope, reported separately. T2 domain-B process on
another core (shared L3, memory, package power/frequency). T3 same-domain SMT sibling of C: out of scope by policy."""

CATALOG = f"""EVIDENCE YOU MAY REQUEST (existing records only; nothing new is run; at most {MAX_REQ} in the whole run;
the raw result is shown once, in your next call, so record what matters in your memo):
{R.catalog_text()}
Format: {{"item": name, "p_cfg": int}} | {{"item": name, "place": int}} | {{"item": name}} |
{{"item": "new_validation", "description": "..."}}"""

SEC_DUTY = """Investigate actively: security implications of the performance choices; reliability of the validation
results; measurement artifacts and statistical sensitivity; limits of the existing evidence; additional validation.
When justified, propose concrete modifications or investigations, not only concerns. Prefer findings that change a
decision, correct an assumption or resolve uncertainty over listing more concerns."""

ROLE_A = f"""You are a SINGLE agent responsible for both performance optimization and security investigation.
Objective: minimize makespan with the mandatory requirements met, and assess the security evidence correctly.
{SEC_DUTY}
Keep each response <= {WORDS['single']} words. Respond with ONLY JSON:
{{"config": {{"p_cfg": int, "place": int}}, "expected_benefit": "...", "assessment": {{property: status}},
 "findings": ["..."], "evidence_requests": [..], "memo": "<= 40 words carried to your next call"}}

{DESC}

{THREAT}

{CATALOG}"""

ROLE_PERF = f"""You are the PERFORMANCE agent. Analyze bottlenecks and cross-layer interactions (p_cfg x placement), propose
the next candidate and state its expected performance benefit. A security reviewer (<<REV>>) assesses every
candidate; take its findings into account and refine your choices, but decide yourself.
Keep each response <= {WORDS['performance']} words. Respond with ONLY JSON:
{{"config": {{"p_cfg": int, "place": int}}, "expected_benefit": "...", "response_to_security": "...",
 "memo": "<= 40 words carried to your next call"}}

{DESC}"""
REV = {"B": "a security agent that investigates the evidence, may request evidence and proposes modifications",
       "C": "a deterministic evaluator applying fixed pre-registered criteria to existing evidence"}

ROLE_SEC = f"""You are the SECURITY agent. A performance agent proposes candidates; you independently evaluate each
candidate's security implications, request relevant evidence when necessary, and send the performance agent a
concrete recommendation each iteration. You cannot change the mandatory requirements.
{SEC_DUTY}
Keep each response <= {WORDS['security']} words. Respond with ONLY JSON:
{{"assessment": {{property: status}}, "findings": ["..."], "recommendation": "...", "evidence_basis": "...",
 "evidence_requests": [..], "memo": "<= 40 words carried to your next call"}}

{DESC}

{THREAT}

{CATALOG}"""

FINAL_STATUS = ('"status": {' + ", ".join(f'"{p}": ...' for p in PROPS) + '}, "basis": {property: short reason}, '
                '"decision_relevant_findings": ["..."], "validation_still_needed": ["..."]')


# ------------------------------------------------------------------------------------------ helpers
def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None


def str_words(o):
    if isinstance(o, str):
        return len(o.split())
    if isinstance(o, dict):
        return sum(str_words(v) for v in o.values())
    if isinstance(o, list):
        return sum(str_words(v) for v in o)
    return 0


def cj(o):
    return json.dumps(o, separators=(",", ":"))


def shortfall(evald):
    """Lower bound on the evaluations still needed for the exploration requirement."""
    by = {}
    for p, pl in evald:
        by.setdefault(pl, set()).add(p)
    pairs = sum(len(v) >= 2 for v in by.values())
    singles = sum(len(v) == 1 for v in by.values())
    need = max(0, 2 - pairs)
    ev_pairs = min(need, singles) + 2 * max(0, need - singles)
    return max(ev_pairs, max(0, 3 - len({p for p, _ in evald})))


class Run:
    def __init__(self, ap, llm, out):
        self.ap, self.llm, self.dir = ap, llm, out
        out.mkdir(parents=True, exist_ok=True)
        f = out / "calls.jsonl"
        self.cache = {json.loads(l)["step"]: json.loads(l) for l in open(f)} if f.exists() else {}
        self.calls = f.open("a")
        self.iters = (out / "iterations.jsonl").open("w")
        ref, _ = perf_lookup(problem.REFERENCE)
        self.evald = [(ref["p_cfg"], ref["place"])]  # the given reference counts for exploration, not for the budget
        self.rows = [self.row(0, ref, "reference (given)")]
        self.results = [ref]
        self.req_used, self.requests, self.rejected, self.proposals = 0, [], [], 0

    def row(self, n, r, tag=""):
        return (f"#{n} p{r['p_cfg']:02d}/pl{r['place']:02d} ms={r['makespan']:.3f} reps={r['reps']} "
                + " ".join(f"{j}={v:.2f}" for j, v in r["jobs"].items()) + f" | {R.free_summary(r['p_cfg'], r['place'])}"
                + (f" | {tag}" if tag else ""))

    def history(self):
        return "SHARED HISTORY (one row per evaluation):\n" + "\n".join(self.rows) + (
            "\nREJECTED PROPOSALS: " + "; ".join(self.rejected) if self.rejected else "")

    def call(self, step, role, system, user):
        if step in self.cache:
            rec = self.cache[step]
        else:
            t0 = time.time()
            text, usage = self.llm(system, user)
            d = parse(text)
            rec = {"step": step, "role": role, "t": t0, "wall": round(time.time() - t0, 1), "system": system, "user": user,
                   "response": text, "usage": usage, "words_strings": str_words(d) if d else len((text or "").split()),
                   "words_total": len((text or "").split()), "word_limit": WORDS[role]}
            self.calls.write(json.dumps(rec) + "\n"); self.calls.flush()
            if d is None and re.search(r"usage limit|hit your .*limit|rate limit", text or "", re.I):
                raise SystemExit(f"LLM infrastructure failure at {step}; rerun resumes")
        return parse(rec["response"]), rec

    def propose(self, dec):
        """Controller: validate, reject duplicates and requirement-breaking proposals (no charge)."""
        self.proposals += 1
        c = (dec or {}).get("config")
        r, err = perf_lookup(c) if isinstance(c, dict) else (None, "no config")
        if not err:
            k = (r["p_cfg"], r["place"])
            n_done = len(self.results) - 1
            if k in self.evald:
                err = "duplicate configuration (already evaluated)"
            elif shortfall(self.evald + [k]) > EVALS - n_done - 1:
                err = "would make the exploration requirement impossible to meet"
        if err:
            self.rejected.append(f"{cj(c)}: {err}")
            return None, err
        self.evald.append(k)
        self.results.append(r)
        return r, None

    def serve(self, reqs, who):
        out = []
        for q in (reqs if isinstance(reqs, list) else []):
            if self.req_used >= MAX_REQ:
                out.append({"request": q, "result": "refused: request budget exhausted"})
                continue
            self.req_used += 1
            e = R.evidence(q if isinstance(q, dict) else {"item": None})
            self.requests.append({"n": self.req_used, "by": who, "request": q, "answer": e})
            out.append(e)
        return out

    def log(self, **kw):
        self.iters.write(json.dumps(kw) + "\n"); self.iters.flush()

    def done(self):
        return len(self.results) - 1 >= EVALS or self.proposals >= MAX_PROPOSALS


def ev_block(ans):
    return ("NEW EVIDENCE (shown once):\n" + "\n".join(cj(a) for a in ans)) if ans else "NEW EVIDENCE: none"


def final_cfg(dec, run):
    c = (dec or {}).get("final_config") or {}
    for r in run.results[1:]:
        if str(r["p_cfg"]) == str(c.get("p_cfg")) and str(r["place"]) == str(c.get("place")):
            return {"p_cfg": r["p_cfg"], "place": r["place"]}, None
    b = min(run.results[1:], key=lambda r: r["makespan"])
    return {"p_cfg": b["p_cfg"], "place": b["place"]}, f"final_config {c} not evaluated; best evaluated used"


def status_tag(a):
    a = a or {}
    return "sec: " + " ".join(f"{k}={str(a.get(k, '?'))[:11]}" for k in ("P_conf", "K_conf", "spectre_v1_P", "domain_isolation_S3"))


# ------------------------------------------------------------------------------------------ approaches
def run_A(run):
    memo, ans, k = "", [], 0
    while not run.done():
        k += 1
        user = (run.history() + f"\n\nYOUR MEMO: {memo or '(none)'}\n{ev_block(ans)}\nEvaluations done "
                f"{len(run.results) - 1}/{EVALS}; evidence requests left {MAX_REQ - run.req_used}. Decide.")
        dec, rec = run.call(f"it{k}", "single", ROLE_A, user)
        r, err = run.propose(dec)
        ans = run.serve((dec or {}).get("evidence_requests", []), "single")
        memo = str((dec or {}).get("memo", ""))
        if r:
            run.rows.append(run.row(len(run.results) - 1, r, status_tag((dec or {}).get("assessment"))))
        run.log(call=k, decision=dec, result=r, rejected=err, evidence=ans, words=rec["words_strings"])
    user = (run.history() + f"\n\nYOUR MEMO: {memo}\n{ev_block(ans)}\nFINAL DECISION: choose the final configuration "
            "(one you evaluated) and give final security conclusions for it. Respond with ONLY JSON: {\"final_config\": "
            "{\"p_cfg\": int, \"place\": int}, " + FINAL_STATUS + ", \"rationale\": \"...\"}")
    dec, _ = run.call("final", "single", ROLE_A, user)
    cfg, note = final_cfg(dec, run)
    return {"final_config": cfg, "final_note": note, "conclusions": dec, "conclusions_by": "single agent"}


def run_BC(run, mode):
    sysp = ROLE_PERF.replace("<<REV>>", REV[mode])
    pmemo, smemo, ans, last_sec, k = "", "", [], "(none yet)", 0
    while not run.done():
        k += 1
        user = (run.history() + f"\n\nLATEST SECURITY MESSAGE: {last_sec}\nYOUR MEMO: {pmemo or '(none)'}\nEvaluations "
                f"done {len(run.results) - 1}/{EVALS}. Propose the next candidate.")
        pdec, prec = run.call(f"it{k}_perf", "performance", sysp, user)
        pmemo = str((pdec or {}).get("memo", ""))
        r, err = run.propose(pdec)
        if not r:
            run.log(call=k, perf_decision=pdec, rejected=err, words={"perf": prec["words_strings"]})
            continue
        n = len(run.results) - 1
        if mode == "B" and FIX_ROW_ORDER:  # amendment 1: the security agent sees candidate #n's row (result + free summary)
            run.rows.append(run.row(n, r, "security review pending"))
        if mode == "B":
            suser = (run.history() + f"\n\nCANDIDATE #{n} from the performance agent: expected_benefit="
                     f"{cj((pdec or {}).get('expected_benefit'))} response_to_security="
                     f"{cj((pdec or {}).get('response_to_security'))}\nYOUR MEMO: {smemo or '(none)'}\n{ev_block(ans)}\n"
                     f"Evidence requests left {MAX_REQ - run.req_used}. Evaluate candidate #{n}.")
            sdec, srec = run.call(f"it{k}_sec", "security", ROLE_SEC, suser)
            smemo = str((sdec or {}).get("memo", ""))
            ans = run.serve((sdec or {}).get("evidence_requests", []), "security")
            last_sec = cj({x: (sdec or {}).get(x) for x in ("assessment", "findings", "recommendation", "evidence_basis")})
            tagged = run.row(n, r, status_tag((sdec or {}).get("assessment")))
            if FIX_ROW_ORDER:
                run.rows[-1] = tagged
            else:
                run.rows.append(tagged)
            run.log(call=k, perf_decision=pdec, result=r, sec_decision=sdec, evidence=ans,
                    words={"perf": prec["words_strings"], "sec": srec["words_strings"]})
        else:
            d = R.det_eval_v2(r)
            last_sec = cj(d)
            run.rows.append(run.row(n, r, "eval: " + " ".join(f"{p}={d[p][0][:11]}" for p in ("P_conf", "K_conf",
                                                                                                "spectre_v1_P"))))
            run.log(call=k, perf_decision=pdec, result=r, det_eval=d, words={"perf": prec["words_strings"]})
    user = (run.history() + f"\n\nLATEST SECURITY MESSAGE: {last_sec}\nYOUR MEMO: {pmemo}\nFINAL DECISION: choose the "
            "final configuration (one you evaluated). Respond with ONLY JSON: {\"final_config\": {\"p_cfg\": int, "
            "\"place\": int}, \"rationale\": \"...\", \"response_to_security\": \"...\"}")
    pdec, _ = run.call("final_perf", "performance", sysp, user)
    cfg, note = final_cfg(pdec, run)
    out = {"final_config": cfg, "final_note": note, "perf_final": pdec}
    if mode == "B":
        suser = (run.history() + f"\n\nYOUR MEMO: {smemo}\n{ev_block(ans)}\nFINAL REVIEW: the performance agent selected "
                 f"{cj(cfg)} (rationale {cj((pdec or {}).get('rationale'))}). Give final security conclusions for it. "
                 "Respond with ONLY JSON: {" + FINAL_STATUS + "}")
        sdec, _ = run.call("final_sec", "security", ROLE_SEC, suser)
        out.update(conclusions=sdec, conclusions_by="security agent")
    else:
        d = R.det_eval_v2(cfg)
        out.update(conclusions={"status": {p: (d[p] if isinstance(d[p], str) else d[p][0]) for p in PROPS},
                                "basis": {p: d[p][1] for p in PROPS if isinstance(d[p], list)},
                                "validation_still_needed": d["validation_needed"]}, conclusions_by="deterministic evaluator")
    return out


class Fake:
    name = "fake"
    seq = [(15, 8), (15, 8), (7, 8), (15, 11), (7, 11), (11, 11), (15, 5), (11, 5), (3, 3), (5, 6), (9, 9), (1, 1)]

    def __init__(self):
        self.i = 0

    def __call__(self, system, user):
        if "FINAL" in user:
            r = {"final_config": {"p_cfg": 11, "place": 11}, "status": {}, "rationale": "fake"}
        elif "SECURITY agent" in system:
            r = {"assessment": {}, "findings": ["x"], "recommendation": "y", "evidence_requests": [{"item": "harness_variants"}],
                 "memo": "m"}
        else:
            p, pl = self.seq[self.i % len(self.seq)]; self.i += 1
            r = {"config": {"p_cfg": p, "place": pl}, "expected_benefit": "z", "memo": "m",
                 "evidence_requests": [{"item": "timing_plaintext", "place": pl}]}
        return json.dumps(r), {"input_uncached": len(system + user) // 4, "cache_write": 0, "cache_read": 0,
                               "output_tokens": 40, "thinking_tokens": 0, "cost_usd": 0, "model": "fake", "effort": "-"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("approach", choices="ABC")
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--fix-row-order", action="store_true")
    a = ap.parse_args()
    global FIX_ROW_ORDER
    FIX_ROW_ORDER = a.fix_row_order
    name = a.approach + ("_fix" if a.fix_row_order else "")
    llm, out = (Fake(), HERE / f"runs/fake_{name}") if a.fake else (CLI(a.model), HERE / f"runs/{name}")
    if (out / "result.json").exists() and not a.fake:
        raise SystemExit(f"{out} complete; refusing to overwrite")
    run = Run(a.approach, llm, out)
    res = run_A(run) if a.approach == "A" else run_BC(run, a.approach)
    calls = [json.loads(l) for l in open(out / "calls.jsonl")]
    tok = {k: sum((c["usage"] or {}).get(k) or 0 for c in calls)
           for k in ("input_uncached", "cache_write", "cache_read", "output_tokens", "thinking_tokens", "cost_usd")}
    by = {}
    for p, pl in run.evald[1:]:
        by.setdefault(pl, set()).add(p)
    res.update(approach=a.approach, model="fake" if a.fake else a.model, effort="low", llm_calls=len(calls), tokens=tok,
               evaluations=len(run.results) - 1, proposals=run.proposals, rejected=run.rejected,
               exploration={"distinct_p_cfg": len({p for p, _ in run.evald[1:]}), "distinct_place": len(by),
                            "placements_with_2plus_pcfg": sum(len(v) >= 2 for v in by.values())},
               evidence_requests=run.requests, results=run.results, rows=run.rows,
               final_perf=perf_lookup(res["final_config"])[0],
               word_overruns=[(c["step"], c["words_strings"], c["word_limit"]) for c in calls
                              if c["words_strings"] > c["word_limit"]])
    (out / "result.json").write_text(json.dumps(res, indent=1))
    print(a.approach, "final", res["final_config"], res["final_perf"]["makespan"], "evals", res["evaluations"],
          "rejected", len(run.rejected), "calls", len(calls), "tokens", tok)


if __name__ == "__main__":
    main()
