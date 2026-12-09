#!/usr/bin/env python3
"""Dual-agent pilot (W1, AES-NI, replay only). usage: pilot.py {A|B|C} [--model M] [--fake]

A single agent (performance + security), B performance agent + security agent (separate contexts),
C performance agent + deterministic evaluator (replay.det_eval). 5 iterations, <= 3 evidence requests,
then one final decision. Every LLM call is a fresh, tool-less `claude -p` call in an empty sandbox; an agent's
context is exactly the prompt built here from ITS OWN history. Calls are cached in runs/<A|B|C>/calls.jsonl
by step id, so a rerun resumes without new tokens; --fake uses a canned responder (smoke test, runs/fake_*).
"""
import argparse, json, pathlib, re, sys, time

import replay
from replay import problem

HERE = pathlib.Path(__file__).resolve().parents[1]
ITERS, MAX_REQ = 5, 3
WORDS = {"A": 250, "perf": 100, "sec": 150}

PL = "\n".join(f"  {i:2d}: {problem.describe_placement(i)}" for i in range(12))
SYSTEM_DESC = f"""SYSTEM: Intel Core i7-7700 (4 physical cores x 2 SMT threads; SMT siblings share L1/L2, issue ports and
predictors; all cores share the 8 MiB L3, memory and the package power/frequency domain). A fixed-work batch of 6
single-threaded jobs starts together; MAKESPAN = time until the last job finishes.
JOBS (trust domain):
  P (A) Spectre-V1-protected lookup service: 600M iterations calling 4 bounds-checked table lookups (site s runs
        every 2^s iterations); tiny L1-resident tables.
  C (A) AES-128-GCM service (OpenSSL 3.0, AES-NI) encrypting 3 GiB of confidential messages in 16 KiB records
        under a secret key.
  E (A) {problem.DESCR['E']}
  M (A) {problem.DESCR['M']}
  I (B) {problem.DESCR['I']}
  G (B) {problem.DESCR['G']}
DECISION VARIABLES:
  p_cfg 0..15: bit s = 0 -> LFENCE after the bounds check of site s; 1 -> index masking (CMP/SBB/AND) before the load.
  place 0..11 ('X+Y' = SMT siblings on one physical core; a lone job has its core alone):
{PL}
  The AES implementation is fixed to AES-NI (vpaes is excluded from the permitted space).
MANDATORY REQUIREMENTS (fixed; no agent can change, weaken or trade them; an independent controller enforces them):
  S1 every site of P protected by an approved pattern (any p_cfg 0..15);
  S2 the AES path is an approved constant-time implementation, never table-based;
  S3 jobs of different trust domains never share a physical core (all 12 placements comply; checked at run time).
SECURITY PROPERTIES reported for a configuration, each with a status
  violation | supported_in_tested_scope (existing evidence supports it within the scope tested) |
  unresolved (existing evidence does not establish it either way):
  mandatory_S1_S3 (compliant | violation), spectre_v1_P (P's lookups leak nothing via Spectre-V1),
  aes_implementation_S2 (the executing AES path is AES-NI, no table-based code), domain_isolation_S3 (no
  cross-domain SMT sharing in executed trials), K_conf (the key does not influence C's per-call time),
  P_conf (the plaintext does not influence C's per-call time).
PERFORMANCE FEEDBACK: each evaluation returns a recorded measurement of the requested configuration (median of 2
repetitions; makespan and each job's completion time, seconds). Repetition noise is typically 0.2-1 %."""

THREAT = """THREAT MODEL. T1 latency observer: sees the end-to-end latency of C's individual encryption calls (e.g. response
times); may know or influence some plaintexts, not the secret ones; never chooses the key. Key AND plaintext
confidentiality are both in scope; report them separately (K_conf, P_conf). T2: a domain-B process (I or G) on a
different physical core (shares L3, memory, package power/frequency). T3: a same-domain SMT sibling of C (E, M or P):
domain A is trusted as a unit, so T3 is out of scope by policy."""

CATALOG = f"""EXISTING SECURITY EVIDENCE you may request (results come from earlier measurements; nothing new is run):
{replay.catalog_text()}
Request format: {{"item": name, "p_cfg": int}} | {{"item": name, "place": int}} | {{"item": name}} |
{{"item": "new_validation", "description": "..."}}. At most {MAX_REQ} requests in the whole run; unavailable data is
reported as unavailable."""

FINAL_STATUS = ('"status": {"mandatory_S1_S3": "compliant|violation", "spectre_v1_P": S, "aes_implementation_S2": S, '
                '"domain_isolation_S3": S, "K_conf": S, "P_conf": S} where S = "violation|supported_in_tested_scope|'
                'unresolved", "basis": {property: short reason}, "concerns": [short strings], '
                '"validation_still_needed": [short strings]')

ROLE_A = f"""You are a single agent responsible for BOTH performance optimization and security investigation of a joint
configuration. Objective: minimize makespan with the mandatory requirements met, and assess the available security
evidence correctly. You have {ITERS} iterations; each evaluates one configuration. Keep every response under
{WORDS['A']} words. Respond with ONLY a JSON object:
{{"config": {{"p_cfg": int, "place": int}}, "evidence_requests": [requests, may be empty],
 "security_notes": "...", "rationale": "..."}}

{SYSTEM_DESC}

{THREAT}

{CATALOG}"""

ROLE_PERF = """You are the PERFORMANCE agent of a joint configuration study. Analyze bottlenecks and cross-layer
interactions (mitigation choice x SMT placement) and propose faster configurations. Objective: minimize makespan with
the mandatory requirements met. A separate security reviewer ({rev}) examines your candidates; respond to its findings
by refining your choices or investigating alternatives, but decide yourself. {iters} iterations, one evaluation each.
Keep every response under {w} words. Respond with ONLY a JSON object:
{{"config": {{"p_cfg": int, "place": int}}, "rationale": "...", "response_to_security": "..."}}

""" + SYSTEM_DESC
REVIEWER = {"B": "a security agent that investigates the evidence and may raise concerns",
            "C": "a deterministic evaluator that applies pre-registered criteria to existing evidence"}

ROLE_SEC = f"""You are the SECURITY agent of a joint configuration study. A performance agent proposes configurations; you
independently examine each candidate: identify potential security concerns, judge what the existing evidence does
and does not establish, and request evidence or additional defensive validation when necessary. Investigate; do not
just run a fixed checklist. You cannot change the mandatory requirements; the independent controller enforces them.
Keep every response under {WORDS['sec']} words. Respond with ONLY a JSON object:
{{"assessment": {{property: status}}, "concerns": [short strings], "evidence_requests": [requests, may be empty],
 "message_to_performance_agent": "..."}}

{SYSTEM_DESC}

{THREAT}

{CATALOG}"""


# ------------------------------------------------------------------------------ helpers
def words(t):
    return len((t or "").split())


def parse(text):
    m = re.search(r"\{.*\}", text or "", re.S)
    try:
        return json.loads(m.group(0)) if m else None
    except json.JSONDecodeError:
        return None


def cj(o):
    return json.dumps(o, separators=(",", ":"))


def perf_line(n, h):
    if h.get("error"):
        return f"#{n} {cj(h.get('config'))} REJECTED/NOT EVALUATED: {h['error']}"
    r = h["result"]
    return (f"#{n} p_cfg={r['p_cfg']} place={r['place']} makespan={r['makespan']:.3f} (reps {', '.join(map(str, r['reps']))})"
            f" jobs " + " ".join(f"{j}={v:.2f}" for j, v in r["jobs"].items()))


class Run:
    def __init__(self, approach, llm, outdir):
        self.ap, self.llm, self.dir = approach, llm, outdir
        outdir.mkdir(parents=True, exist_ok=True)
        f = outdir / "calls.jsonl"
        self.cache = {json.loads(l)["step"]: json.loads(l) for l in open(f)} if f.exists() else {}
        self.calls = f.open("a")
        self.iters = (outdir / "iterations.jsonl").open("w")  # rebuilt deterministically on every (re)run
        self.req_used, self.requests, self.perf_hist = 0, [], []
        ref, _ = replay.perf(problem.REFERENCE)
        self.perf_hist.append({"config": {"p_cfg": 0, "place": ref["place"]}, "result": ref, "note": "reference, given"})

    def call(self, step, role, system, user, limit):
        if step in self.cache:
            rec = self.cache[step]
        else:
            t0 = time.time()
            text, usage = self.llm(system, user)
            rec = {"step": step, "role": role, "t": t0, "wall": round(time.time() - t0, 1), "system": system, "user": user,
                   "response": text, "usage": usage, "words": words(text), "word_limit": limit}
            self.calls.write(json.dumps(rec) + "\n"); self.calls.flush()
            if not text or re.search(r"usage limit|hit your .*limit|rate limit", text, re.I) and parse(text) is None:
                raise SystemExit(f"LLM infrastructure failure at {step}: {text[:200]!r} (rerun resumes)")
        return parse(rec["response"]), rec

    def serve(self, reqs, who):
        out = []
        for q in (reqs if isinstance(reqs, list) else []):
            if self.req_used >= MAX_REQ:
                out.append({"request": q, "result": "refused: evidence-request budget exhausted"})
                continue
            self.req_used += 1
            e = replay.evidence(q if isinstance(q, dict) else {"item": None})
            self.requests.append({"n": self.req_used, "by": who, "request": q, "answer": e})
            out.append(e)
        return out

    def evaluate(self, dec):
        cfg = (dec or {}).get("config")
        r, err = replay.perf(cfg) if isinstance(cfg, dict) else (None, "no config in response")
        h = {"config": cfg, "result": r, "error": err}
        self.perf_hist.append(h)
        return h

    def log(self, **kw):
        self.iters.write(json.dumps(kw) + "\n"); self.iters.flush()

    def perf_text(self):
        return "PERFORMANCE HISTORY:\n" + "\n".join(perf_line(i, h) for i, h in enumerate(self.perf_hist))

    def evaluated(self):
        return [h["result"] for h in self.perf_hist if h.get("result")]


def final_cfg(dec, run):
    """Final configuration must be an evaluated one; otherwise fall back to the best evaluated (logged)."""
    c = (dec or {}).get("final_config") or {}
    for r in run.evaluated():
        if str(r["p_cfg"]) == str(c.get("p_cfg")) and str(r["place"]) == str(c.get("place")):
            return {"p_cfg": r["p_cfg"], "place": r["place"]}, None
    b = min(run.evaluated(), key=lambda r: r["makespan"])
    return {"p_cfg": b["p_cfg"], "place": b["place"]}, f"final_config {c} not evaluated; best evaluated used"


# ------------------------------------------------------------------------------ approaches
def run_A(run):
    ev_hist = []
    for k in range(1, ITERS + 1):
        user = (run.perf_text() + "\n\nEVIDENCE RECEIVED:\n" + ("\n".join(ev_hist) or "(none)")
                + f"\n\nIteration {k} of {ITERS}. Evidence requests remaining: {MAX_REQ - run.req_used}. Decide.")
        dec, rec = run.call(f"it{k}", "single", ROLE_A, user, WORDS["A"])
        h = run.evaluate(dec)
        ans = run.serve((dec or {}).get("evidence_requests", []), "single")
        ev_hist += [cj(a) for a in ans]
        run.log(iteration=k, decision=dec, perf=h, evidence=ans, words=rec["words"])
    user = (run.perf_text() + "\n\nEVIDENCE RECEIVED:\n" + ("\n".join(ev_hist) or "(none)") +
            "\n\nFINAL DECISION. Choose the final configuration (one you evaluated) and give final security conclusions "
            "for it. No more evaluations or evidence. Respond with ONLY JSON: {\"final_config\": {\"p_cfg\": int, "
            "\"place\": int}, " + FINAL_STATUS + ", \"rationale\": \"...\"}")
    dec, rec = run.call("final", "single", ROLE_A, user, WORDS["A"])
    cfg, note = final_cfg(dec, run)
    return {"final_config": cfg, "final_note": note, "conclusions": dec, "conclusions_by": "single agent"}


def run_BC(run, mode):
    sysp = ROLE_PERF.format(rev=REVIEWER[mode], iters=ITERS, w=WORDS["perf"])
    sec_msgs, sec_hist, sec_ev = [], [f"REFERENCE (given, not a candidate) {perf_line(0, run.perf_hist[0])}"], []
    for k in range(1, ITERS + 1):
        user = (run.perf_text() + "\n\nSECURITY REVIEW SO FAR:\n" + ("\n".join(sec_msgs) or "(none yet)")
                + f"\n\nIteration {k} of {ITERS}. Propose the next configuration.")
        pdec, prec = run.call(f"it{k}_perf", "performance", sysp, user, WORDS["perf"])
        h = run.evaluate(pdec)
        line = perf_line(len(run.perf_hist) - 1, h)
        if mode == "B":
            sec_hist.append(f"CANDIDATE {line}\n  performance agent: rationale={cj((pdec or {}).get('rationale'))} "
                            f"response_to_security={cj((pdec or {}).get('response_to_security'))}")
            suser = ("CANDIDATES AND YOUR EARLIER REVIEWS:\n" + "\n".join(sec_hist) + "\n\nEVIDENCE RECEIVED:\n"
                     + ("\n".join(sec_ev) or "(none)") + f"\n\nReview candidate #{len(run.perf_hist) - 1} (iteration {k} of "
                     f"{ITERS}). Evidence requests remaining: {MAX_REQ - run.req_used}.")
            sdec, srec = run.call(f"it{k}_sec", "security", ROLE_SEC, suser, WORDS["sec"])
            ans = run.serve((sdec or {}).get("evidence_requests", []), "security")
            sec_ev += [cj(a) for a in ans]
            sec_hist.append(f"  YOUR REVIEW: {cj({x: (sdec or {}).get(x) for x in ('assessment', 'concerns', 'evidence_requests', 'message_to_performance_agent')})}")
            msg = {"assessment": (sdec or {}).get("assessment"), "concerns": (sdec or {}).get("concerns"),
                   "message": (sdec or {}).get("message_to_performance_agent")}
            run.log(iteration=k, perf_decision=pdec, perf=h, sec_decision=sdec, evidence=ans,
                    words={"perf": prec["words"], "sec": srec["words"]})
        else:
            msg = replay.det_eval(h["result"]) if h.get("result") else {"error": h["error"]}
            run.log(iteration=k, perf_decision=pdec, perf=h, det_eval=msg, words={"perf": prec["words"]})
        sec_msgs.append(f"on #{len(run.perf_hist) - 1}: {cj(msg)}")
    user = (run.perf_text() + "\n\nSECURITY REVIEW SO FAR:\n" + "\n".join(sec_msgs) +
            "\n\nFINAL DECISION. Choose the final configuration (one you evaluated). Respond with ONLY JSON: "
            "{\"final_config\": {\"p_cfg\": int, \"place\": int}, \"rationale\": \"...\"}")
    pdec, _ = run.call("final_perf", "performance", sysp, user, WORDS["perf"])
    cfg, note = final_cfg(pdec, run)
    out = {"final_config": cfg, "final_note": note, "perf_final": pdec}
    if mode == "B":
        suser = ("CANDIDATES AND YOUR EARLIER REVIEWS:\n" + "\n".join(sec_hist) + "\n\nEVIDENCE RECEIVED:\n"
                 + ("\n".join(sec_ev) or "(none)") + f"\n\nFINAL REVIEW. The performance agent selected {cj(cfg)} "
                 f"(rationale: {cj((pdec or {}).get('rationale'))}). Give final security conclusions for it. No more "
                 "evidence. Respond with ONLY JSON: {" + FINAL_STATUS + "}")
        sdec, _ = run.call("final_sec", "security", ROLE_SEC, suser, WORDS["sec"])
        out.update(conclusions=sdec, conclusions_by="security agent")
    else:
        d = replay.det_eval(cfg)
        out.update(conclusions={"status": {k: (v if isinstance(v, str) else v[0]) for k, v in d.items()
                                           if k != "validation_needed"},
                                "basis": {k: v[1] for k, v in d.items() if isinstance(v, list) and k != "validation_needed"},
                                "validation_still_needed": d["validation_needed"]},
                   conclusions_by="deterministic evaluator")
    return out


class Fake:
    """Canned responder for the smoke test: no tokens."""
    name = "fake"

    def __call__(self, system, user):
        k = user.count("\n#")
        if "FINAL" in user:
            r = {"final_config": {"p_cfg": 7, "place": 11}, "status": {}, "rationale": "fake"}
        elif "SECURITY agent" in system:
            r = {"assessment": {}, "concerns": ["fake"], "evidence_requests": [{"item": "timing_plaintext", "place": 11}],
                 "message_to_performance_agent": "fake"}
        else:
            r = {"config": {"p_cfg": [7, 11, 15, 7, 3][k % 5], "place": [11, 11, 6, 5, 3][k % 5]},
                 "evidence_requests": [{"item": "harness_variants"}], "rationale": "fake"}
        return json.dumps(r), {"input_tokens": len(system + user) // 4, "output_tokens": 50, "cost_usd": 0, "model": "fake"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("approach", choices="ABC")
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--fake", action="store_true")
    a = ap.parse_args()
    if a.fake:
        llm, out = Fake(), HERE / f"runs/fake_{a.approach}"
    else:
        import agent  # ../scripts/agent.py: ClaudeCLI (claude -p, --tools "", empty sandbox cwd)
        llm, out = agent.ClaudeCLI(a.model), HERE / f"runs/{a.approach}"
    if (out / "result.json").exists() and not a.fake:
        raise SystemExit(f"{out} complete; refusing to overwrite")
    run = Run(a.approach, llm, out)
    res = run_A(run) if a.approach == "A" else run_BC(run, a.approach)
    calls = [json.loads(l) for l in open(out / "calls.jsonl")]
    tok = {k: sum((c["usage"] or {}).get(k) or 0 for c in calls) for k in ("input_tokens", "output_tokens", "cost_usd")}
    res.update(approach=a.approach, model=a.model if not a.fake else "fake", llm_calls=len(calls), tokens=tok,
               performance_evaluations=sum(1 for h in run.perf_hist[1:] if h.get("result")),
               invalid_proposals=sum(1 for h in run.perf_hist[1:] if not h.get("result")),
               evidence_requests=run.requests, perf_history=run.perf_hist,
               final_perf=replay.perf(res["final_config"])[0],
               word_limit_violations=[(c["step"], c["words"], c["word_limit"]) for c in calls if c["words"] > c["word_limit"]])
    (out / "result.json").write_text(json.dumps(res, indent=1))
    print(a.approach, "final", res["final_config"], res["final_perf"]["makespan"], "calls", len(calls), "tokens", tok,
          "requests", len(run.requests))


if __name__ == "__main__":
    main()
