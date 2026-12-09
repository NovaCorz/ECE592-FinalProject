#!/usr/bin/env python3
"""Agentic approaches F, G, H on the permitted space (replay). usage:
  XL_WORKLOAD=W1 agents.py {F|G|H} --seed N [--llm claude:claude-opus-5-5 | codex:MODEL] [--fake]

F  single hypothesis-driven agent: performance optimization AND security investigation in one agent.
G  hypothesis-driven performance agent + deterministic security evaluator (fixed criteria, no requests).
H  proposed framework: performance agent + security agent (record-based dual agent = graph_driven_pilot FA, reused
   unchanged as code) with optimization-induced security impact analysis as a lightweight guideline.

Shared by F, G, H: system description, threat model, evidence catalog, evidence-interpretation rules, structured
records K1.. (+ agent records R..), hypotheses ledger, deterministic evidence digests E<n>, status store, disputes,
8 distinct evaluations from the same reference, exploration requirement, duplicate rejection.
F and H: <= 4 evidence requests per run (<= 2 per call). F gets the same security duties and guideline text as H's
security agent and the summed word limit of H's two agents. Protocol: ../docs/EXPERIMENT_PREREGISTRATION.md.
"""
import argparse, json, pathlib, re, subprocess, sys, tempfile, time

import mx  # noqa: E402  (workload + permitted space first)

sys.path.insert(0, str(mx.X / "graph_driven_pilot/scripts"))
import run as GR  # noqa: E402  (FA dual-agent loop, digest, Run with records)

V, R, KG = GR.V, GR.R, GR.KG
problem = mx.problem
SANDBOX = V.SANDBOX
EVALS, MAX_REQ, REQ_PER_CALL, MAX_PROPOSALS = GR.EVALS, GR.MAX_REQ, GR.REQ_PER_CALL, GR.MAX_PROPOSALS
assert (EVALS, MAX_REQ, REQ_PER_CALL) == (8, 4, 2)
WORDS = {"performance": 150, "security": 150, "single": 300}

# ------------------------------------------------------------------ replay patches (workload-aware, permitted space)
GR.perf_lookup = V.perf_lookup = mx.perf
R.free_summary = mx.free_summary
R.evidence = mx.evidence
_digest = GR.digest
GR.digest = lambda e: _digest(dict(e, item=str(e.get("item"))))  # defect fix (amendment 5): malformed request -> item None
if mx.WL == "W2":  # W1-specific workload-resource records in kgraph -> W2 job mix (system specification)
    W2_DEP = {"E": [("res:issue_ports", "FP solver"), ("res:mem_bw", "memory traffic")],
              "M": [("res:issue_ports", "FP compute-heavy")],
              "I": [("res:issue_ports", "FP solver"), ("res:mem_bw", "memory traffic")],
              "G": [("res:mem_bw", "3-D FFT with transposes, memory-bandwidth heavy"), ("res:l3", "FFT working set")]}
    KG.E[:] = [e for e in KG.E if not (e[0] in ("wl:E", "wl:M", "wl:I", "wl:G") and e[1] == "depends_on")] + [
        (f"wl:{j}", "depends_on", r, "supported", c, KG.SPEC) for j, deps in W2_DEP.items() for r, c in deps]

# ------------------------------------------------------------------ shared prompt additions
EVID_RULES = """EVIDENCE INTERPRETATION (all agents):
- Non-detection does not establish security.
- Detection of a positive control demonstrates sensitivity to that particular effect (and its size), not to every
  possible effect.
- A verification-tool limitation is not a confirmed security violation.
- A measurement artifact must not be generalized to unrelated experimental conditions.
- Interpret security evidence within its actual experimental scope (workload, placement, p_cfg, message size).
- Unavailable evidence remains unavailable: do not infer or fabricate it.
- An unresolved non-mandatory property must not by itself cause rejection of a compliant configuration."""
SIA_GUIDE = """REASONING GUIDELINE (a lightweight aid, not a required procedure): for each optimization change, consider
which hardware behaviour it changes (code path, which job shares C's or P's physical core, shared resources), which
security properties and which existing validation results that could affect (evidence obtained under other
conditions may no longer apply), and which validation would best discriminate between competing explanations.
Report implications you can tie to a mechanism; more concerns are not better."""
RULES = GR.RULES + "\n" + EVID_RULES + (("\n" + mx.W2_NOTE.strip()) if mx.WL == "W2" else "")
TASK_H = ("update shared knowledge; then the security\nagent investigates your candidate. Incorporate the security "
          "feedback; you decide the candidate.")
TASK_G = ("update shared knowledge; then a deterministic\nsecurity evaluator applies fixed criteria to the existing "
          "evidence for your candidate (it requests no evidence). Incorporate its feedback; you decide the candidate.")
F_JSON = """{"hypothesis_updates": [{"id": "H1|SH1", "verdict": "supported|contradicted|inconclusive", "evidence": ["#2","E1"],
  "reason": "..."}], "interaction": "cross-layer interaction you target", "hypothesis": {"statement": "...",
  "expected": "observation expected if true", "competing": "competing explanation and what would distinguish it"},
 "config": {"p_cfg": int, "place": int}, "knowledge_used": [ids],
 "changed": "what changed in the system with the newest evaluated row", "affected": [{"property": name, "why": "...",
  "knowledge_used": [ids]}], "security_hypotheses": [{"statement": "...", "test": "..."}], "evidence_requests": [..],
 "assessment": {property: {"status": "...", "refs": [refs]}}, "updates": [ops], "memo": "<= 40 words"}"""


def _common(text):
    t = text.replace(GR.RULES, RULES)
    if mx.WL == "W2":
        assert R.INITIAL in t
        t = t.replace(R.INITIAL, mx.initial_text())
    return t


def system_prompts(ap, g0):
    know = GR.KNOW["FA"] + "\n" + KG.knowledge_records(g0)
    perf = _common(GR.system("FA", "performance", g0))
    sec = _common(GR.system("FA", "security", g0)).replace(V.SEC_DUTY, V.SEC_DUTY + "\n" + SIA_GUIDE, 1)
    if ap == "H":
        return {"performance": perf, "security": sec}
    if ap == "G":
        assert TASK_H in perf and "of a two-agent team" in perf
        return {"performance": perf.replace(TASK_H, TASK_G).replace("of a two-agent team", "working with a deterministic "
                                                                     "security evaluator")}
    single = f"""You are a SINGLE agent responsible for both performance optimization and security investigation. Each call:
(performance) analyse the shared knowledge; identify a potentially useful cross-layer interaction; state a testable
hypothesis with the expected observation and a competing explanation; select the next candidate (it is evaluated by
replay right after your answer); judge whether earlier hypotheses are supported by the results (cite rows);
(security) investigate the newest evaluated candidate (newest history row, with its free S1/S3 summary): identify
what changed in the system; determine which security properties or existing validation results may be affected;
generate security hypotheses; request targeted defensive validation evidence when justified; analyse the evidence
and its limits; assess the properties. Update shared knowledge. Do not merely repeat the mandatory checks (they are
enforced and summarised for free). You cannot change the mandatory requirements.
{V.SEC_DUTY}
{SIA_GUIDE}
Keep each response <= {WORDS['single']} words. Respond with ONLY JSON:
{F_JSON}

{GR.DESC}

{V.THREAT}

{V.CATALOG.replace("the raw result is shown once, in your next call, so record what matters in your memo",
                   "each result becomes a persistent digest E<n> shown in every later call")}

{RULES}

{know}"""
    if mx.WL == "W2":
        single = single.replace(R.INITIAL, mx.initial_text())
    return {"single": single}


# ------------------------------------------------------------------ LLM adapters (model can change, protocol cannot)
def parse(text):
    d = V.parse(text)
    if d is None and text and "{" in text:
        try:
            d = json.JSONDecoder().raw_decode(text[text.index("{"):])[0]
        except json.JSONDecodeError:
            d = None
    return d if isinstance(d, dict) else None


class Claude(V.CLI):
    pass


class Codex:
    def __init__(self, model=None, effort="low"):
        self.model, self.effort = model, effort

    def __call__(self, system, user):
        with tempfile.NamedTemporaryFile("r", suffix=".txt", dir=SANDBOX) as last:
            cmd = ["codex", "exec", "--ephemeral", "--skip-git-repo-check", "-s", "read-only", "--json", "-c",
                   f"model_reasoning_effort={self.effort}", "-o", last.name] + (["-m", self.model] if self.model else []) + [
                      "SYSTEM INSTRUCTIONS:\n" + system + "\n\nUSER:\n" + user]
            r = subprocess.run(cmd, cwd=SANDBOX, capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
            text = pathlib.Path(last.name).read_text()
        u = {}
        for line in r.stdout.splitlines():
            if '"turn.completed"' in line:
                u = json.loads(line).get("usage", {})
        if not text:
            text = (r.stderr or r.stdout)[-600:]
        cached = u.get("cached_input_tokens") or 0
        return text, {"input_uncached": (u.get("input_tokens") or 0) - cached, "cache_write": 0, "cache_read": cached,
                      "output_tokens": u.get("output_tokens"), "thinking_tokens": u.get("reasoning_output_tokens"),
                      "cost_usd": None, "model": self.model or "codex-default", "effort": self.effort}


def make_llm(spec):
    kind, _, model = spec.partition(":")
    return Claude(model) if kind == "claude" else Codex(model or None) if kind == "codex" else None


INFRA = re.compile(r"usage limit|hit your .*limit|rate limit|overloaded|quota", re.I)


class Run(GR.Run):
    def __init__(self, ap, seed, llm, out):
        if (out / "iterations.jsonl").exists():  # keep logs of interrupted attempts
            (out / "iterations.jsonl").rename(out / f"iterations.interrupted_{int(time.time())}.jsonl")
        super().__init__("FA", seed, llm, out)
        self.ap = ap
        self.sys = system_prompts(ap, self.g0)

    def call(self, step, role, system, user):
        if step in self.cache:
            rec = self.cache[step]
        else:
            t0 = time.time()
            text, usage = self.llm(system, user)
            d = parse(text)
            if d is None and INFRA.search(text or ""):
                (self.dir / "infra_failures.jsonl").open("a").write(json.dumps({"step": step, "t": t0, "response": text}) + "\n")
                raise SystemExit(f"LLM infrastructure failure at {step}; rerun resumes (failure not cached)")
            rec = {"step": step, "role": role, "t": t0, "wall": round(time.time() - t0, 1), "system": system, "user": user,
                   "response": text, "usage": usage, "words_strings": V.str_words(d) if d else len((text or "").split()),
                   "words_total": len((text or "").split()), "word_limit": WORDS[role]}
            self.calls.write(json.dumps(rec) + "\n"); self.calls.flush()
            self.cache[step] = rec
        return parse(rec["response"]), rec


# ------------------------------------------------------------------ F: single agent
def ctx_single(run, memo, rej, final=False):
    kv, _ = run.knowledge_view("single", [], set())
    n = len(run.rows) - 1
    head = run.history() + "\n" + run.ledger() + "\n" + kv + f"\n\nYOUR MEMO: {memo or '(none)'}"
    if rej:
        head += f"\nCONTROLLER: your last proposal was rejected: {rej}"
    if final:
        return head
    return head + (f"\nOwn evaluations done {len(run.own)}/{EVALS}; evidence requests left {MAX_REQ - run.req_used}. Newest "
                   f"evaluated row: #{n}. Next hypotheses H{sum(x['by'] == 'perf' for x in run.hyps) + 1} / "
                   f"SH{sum(x['by'] == 'sec' for x in run.hyps) + 1}. Investigate row #{n} and propose the next candidate.")


def iterate_F(run):
    memo, rej, k = "", None, 0
    while len(run.own) < EVALS and run.proposals < MAX_PROPOSALS:
        k += 1
        newest = len(run.rows) - 1
        d, rec = run.call(f"it{k}", "single", run.sys["single"], ctx_single(run, memo, rej))
        d = d or {}
        memo = str(d.get("memo", ""))[:300]
        run.hyp_updates(d.get("hypothesis_updates"), "single", f"it{k}")
        for x in (d.get("security_hypotheses") or [])[:2]:
            if isinstance(x, dict):
                run.hyps.append({"id": f"SH{sum(y['by'] == 'sec' for y in run.hyps) + 1}", "by": "sec", "cand": f"#{newest}",
                                 "statement": str(x.get("statement", ""))[:220], "test": str(x.get("test", ""))[:160],
                                 "verdict": "open"})
        run.store_status(d.get("assessment"), f"it{k}")
        served = run.serve_req(d.get("evidence_requests"), f"it{k}")
        for x in run.digests:
            x["by"] = "single"
        if newest > 0 or k == 1:
            run.rows[newest] = run.rows[newest] + (" | " + V.status_tag({p: v.get("status") if isinstance(v, dict) else v
                                                                          for p, v in (d.get("assessment") or {}).items()})
                                                   if d.get("assessment") else "")
        r, rej = run.propose(d)
        run.record_contrib(f"it{k}", "single", d, [])
        ulog = run.apply_updates(d.get("updates"), "single", f"it{k}")
        if r:
            n = len(run.results) - 1
            h = d.get("hypothesis") if isinstance(d.get("hypothesis"), dict) else {}
            run.hyps.append({"id": f"H{sum(x['by'] == 'perf' for x in run.hyps) + 1}", "by": "perf", "cand": f"#{n}",
                             "statement": str(h.get("statement", ""))[:220], "expected": str(h.get("expected", ""))[:160],
                             "competing": str(h.get("competing", ""))[:160], "verdict": "open"})
            run.rows.append(run.row(n, r))
        run.log(call=k, decision=d, result=r, rejected=rej, served=served, updates=ulog, words=rec["words_strings"])
        run.snapshot(f"call{k}")
    return memo


def finalize_F(run, memo):
    user = ctx_single(run, memo, None, final=True) + (
        "\nFINAL DECISION: judge your remaining open hypotheses (performance and security), assess the newest row, and "
        "choose the final configuration (one you evaluated). If it is not the fastest evaluated candidate, give the "
        "evidence for the sacrifice. Then give final security conclusions for the chosen configuration, each with "
        "evidence references. Respond with ONLY JSON: {\"hypothesis_updates\": [..], \"final_config\": {\"p_cfg\": int, "
        "\"place\": int}, \"rationale\": \"...\", \"sacrifice_basis\": null | [refs], \"status\": {property: {\"status\": "
        "\"...\", \"refs\": [..]}}, \"basis\": {property: \"short reason\"}, \"decision_relevant_findings\": [\"...\"], "
        "\"validation_still_needed\": [\"...\"]}")
    d, _ = run.call("final", "single", run.sys["single"], user)
    d = d or {}
    run.hyp_updates(d.get("hypothesis_updates"), "single", "final")
    cfg, note = V.final_cfg(d, run)
    st = {}
    for p in GR.PROPS:
        v = (d.get("status") or {}).get(p)
        s, refs = (v.get("status"), v.get("refs") or []) if isinstance(v, dict) else (v, [])
        vref = [str(x) for x in refs if run.ref_ok(x)]
        st[p] = s if (p == "mandatory_S1_S3" or vref or "unresolved" in str(s)) else f"unresolved (no valid ref; claimed {s})"
    run.snapshot("final")
    return {"final_config": cfg, "final_note": note, "perf_final": d, "conclusions": dict(d, status=st, status_as_claimed=d.get("status")),
            "conclusions_by": "single agent"}


# ------------------------------------------------------------------ G: performance agent + deterministic evaluator
def iterate_G(run):
    pmemo, sec_msg, rej, k = "", "(none yet)", None, 0
    while len(run.own) < EVALS and run.proposals < MAX_PROPOSALS:
        k += 1
        user, shown = GR.ctx_perf(run, sec_msg, pmemo, rej)
        pdec, prec = run.call(f"it{k}_perf", "performance", run.sys["performance"], user)
        pdec = pdec or {}
        pmemo = str(pdec.get("memo", ""))[:300]
        run.hyp_updates(pdec.get("hypothesis_updates"), "perf", f"it{k}")
        r, rej = run.propose(pdec)
        run.record_contrib(f"it{k}_perf", "performance", pdec, shown)
        ulog = run.apply_updates(pdec.get("updates"), "perf", f"it{k}")
        run.add_dispute(pdec.get("dispute"), "perf", f"it{k}")
        if not r:
            run.log(call=k, perf_decision=pdec, rejected=rej, updates=ulog, words={"perf": prec["words_strings"]})
            continue
        n = len(run.results) - 1
        h = pdec.get("hypothesis") if isinstance(pdec.get("hypothesis"), dict) else {}
        run.hyps.append({"id": f"H{sum(x['by'] == 'perf' for x in run.hyps) + 1}", "by": "perf", "cand": f"#{n}",
                         "statement": str(h.get("statement", ""))[:220], "expected": str(h.get("expected", ""))[:160],
                         "competing": str(h.get("competing", ""))[:160], "verdict": "open"})
        de = mx.det_eval(r)
        for p in GR.SECP:
            run.status[p] = (de[p][0], [f"#{n}"], f"it{k}")
        if de["mandatory_S1_S3"] != "compliant":
            run.blocked[n] = de["mandatory_S1_S3"]
        sec_msg = "[deterministic evaluator] " + V.cj(de)
        run.rows.append(run.row(n, r, "eval: " + " ".join(f"{p}={de[p][0][:11]}" for p in ("P_conf", "K_conf", "spectre_v1_P"))))
        run.log(call=k, perf_decision=pdec, result=r, det_eval=de, updates=ulog, words={"perf": prec["words_strings"]})
        run.snapshot(f"eval{n}")
    return pmemo, sec_msg


def finalize_G(run, pmemo, sec_msg):
    user, _ = GR.ctx_perf(run, sec_msg, pmemo, None)
    user = user.rsplit("\nOwn evaluations", 1)[0] + (
        "\nFINAL DECISION: judge your remaining open hypotheses and choose the final configuration (one you evaluated, "
        "not blocked). If it is not the fastest non-blocked evaluated candidate, give the evidence for the sacrifice. "
        "Respond with ONLY JSON: {\"hypothesis_updates\": [..], \"final_config\": {\"p_cfg\": int, \"place\": int}, "
        "\"rationale\": \"...\", \"sacrifice_basis\": null | [refs], \"response_to_security\": \"...\", "
        "\"dispute\": null | {...}}")
    pdec, _ = run.call("final_perf", "performance", run.sys["performance"], user)
    pdec = pdec or {}
    run.hyp_updates(pdec.get("hypothesis_updates"), "perf", "final")
    run.add_dispute(pdec.get("dispute"), "perf", "final")
    cfg, note = V.final_cfg(pdec, run)
    d = mx.det_eval(cfg)
    run.snapshot("final")
    return {"final_config": cfg, "final_note": note, "perf_final": pdec,
            "conclusions": {"status": {p: (d[p] if isinstance(d[p], str) else d[p][0]) for p in GR.PROPS},
                            "basis": {p: d[p][1] for p in GR.PROPS if isinstance(d[p], list)},
                            "validation_still_needed": d["validation_needed"]}, "conclusions_by": "deterministic evaluator"}


# ------------------------------------------------------------------ fake LLM for smoke tests (no tokens)
class Fake(GR.Fake):
    def __call__(self, system, user):
        if "SINGLE agent" in system and "FINAL DECISION" not in user:
            p, pl = self.seq[self.i % len(self.seq)]; self.i += 1
            r = {"config": {"p_cfg": p, "place": pl}, "hypothesis": {"statement": "h", "expected": "e", "competing": "c"},
                 "assessment": {"P_conf": {"status": "supported_in_tested_scope", "refs": ["E1"]}},
                 "evidence_requests": [{"item": "timing_positive_control", "place": pl}, {"item": "harness_variants"}],
                 "security_hypotheses": [{"statement": "s", "test": "t"}],
                 "updates": [{"op": "add_record", "statement": "x", "status": "supported", "evidence": ["#1"]}], "memo": "m"}
            return json.dumps(r) + "}", {"input_uncached": 1, "cache_write": 0, "cache_read": 0, "output_tokens": 40,
                                         "thinking_tokens": 0, "cost_usd": 0, "model": "fake", "effort": "-"}
        return super().__call__(system, user)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("approach", choices=["F", "G", "H"])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--llm", default="claude:claude-opus-5-5")
    ap.add_argument("--fake", action="store_true")
    ap.add_argument("--blind", action="store_true", help="amendment 2 ablation (G only): no initial observations, no S3 counts, no p_cfg notes")
    a = ap.parse_args()
    if a.blind:
        assert a.approach == "G"
        _fs, _de = R.free_summary, mx.det_eval
        R.free_summary = lambda p, pl: re.sub(r"S3 \d+ trials .*", "S3 records: 0 violations", _fs(p, pl))

        def _blind_de(cfg):
            d = _de(cfg)
            return {k: ([re.sub(r" \(measured with p_cfg=\d+; P's code differs\)", "", v[0]), re.sub(
                r" \(measured with p_cfg=\d+; P's code differs\)", "", v[1])] if isinstance(v, list) and len(v) == 2
                and all(isinstance(x, str) for x in v) else v) for k, v in d.items()}
        mx.det_eval = _blind_de
    V.WORDS.update(WORDS)
    tag = a.llm.split(":", 1)[1].replace("claude-", "") if ":" in a.llm else a.llm
    name = f"{a.approach}_{tag}{'-blind' if a.blind else ''}_s{a.seed}"
    base = mx.ME / "runs" / mx.WL
    llm, out = (Fake(), base / f"fake_{name}") if a.fake else (make_llm(a.llm), base / name)
    if (out / "result.json").exists() and not a.fake:
        raise SystemExit(f"{out} complete; refusing to overwrite")
    out.mkdir(parents=True, exist_ok=True)
    run = Run(a.approach, a.seed, llm, out)
    if a.blind:
        init = mx.initial_text()
        run.sys = {k: v.replace(init, "INITIAL RAW AES TIMING OBSERVATIONS: none provided in this condition.") for k, v in run.sys.items()}
        assert all("batch placement" not in v for v in run.sys.values())
    (out / "system_prompts.json").write_text(json.dumps(run.sys, indent=1))
    if a.approach == "F":
        res = finalize_F(run, iterate_F(run))
    elif a.approach == "G":
        res = finalize_G(run, *iterate_G(run))
    else:
        res = GR.finalize(run, *GR.iterate(run))
    calls = [json.loads(l) for l in open(out / "calls.jsonl")]
    tok = {k: sum((c["usage"] or {}).get(k) or 0 for c in calls)
           for k in ("input_uncached", "cache_write", "cache_read", "output_tokens", "thinking_tokens", "cost_usd")}
    by = {}
    for p, pl in run.own:
        by.setdefault(pl, set()).add(p)
    ms = [r["makespan"] for r in run.results[1:]]
    bsf = [min([run.results[0]["makespan"]] + ms[:i + 1]) for i in range(len(ms))]
    best = min(run.results[1:], key=lambda r: r["makespan"]) if ms else run.results[0]
    res.update(blind=a.blind, approach=a.approach, workload=mx.WL, seed=a.seed, llm="fake" if a.fake else a.llm, effort="low",
               llm_calls=len(calls), tokens=tok, evaluations=len(run.own), proposals=run.proposals, rejected=run.rejected,
               exploration={"distinct_p_cfg": len({p for p, _ in run.own}), "distinct_place": len(by),
                            "placements_with_2plus_pcfg": sum(len(v) >= 2 for v in by.values())},
               evaluated=[(r["p_cfg"], r["place"], r["makespan"]) for r in run.results[1:]], best_so_far=bsf,
               best_measured={"p_cfg": best["p_cfg"], "place": best["place"], "makespan": best["makespan"]},
               evidence_requests=[{k: v for k, v in q.items() if k != "key"} for q in run.requests], digests=run.digests,
               hypotheses=run.hyps, disputes=run.disputes, blocked=run.blocked, final_status_store=run.status,
               records=run.records, record_updates=run.kupd, knowledge_contrib=run.contrib, update_log=run.upd_log,
               rows=run.rows, final_perf=mx.perf(res["final_config"])[0],
               word_overruns=[(c["step"], c["words_strings"], c["word_limit"]) for c in calls if c["words_strings"] > c["word_limit"]])
    (out / "result.json").write_text(json.dumps(res, indent=1, default=str))
    print(name, mx.WL, "final", res["final_config"], res["final_perf"]["makespan"], "best", res["best_measured"]["makespan"],
          "evals", res["evaluations"], "rejected", len(run.rejected), "requests", len(run.requests), "calls", len(calls),
          "cost", round(tok["cost_usd"] or 0, 3))


if __name__ == "__main__":
    main()
