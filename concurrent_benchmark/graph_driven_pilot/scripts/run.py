#!/usr/bin/env python3
"""Graph-driven vs hypothesis-driven dual agents (W1, AES-NI, replay only).
usage: run.py {FA|FB} [--seed N] [--fake]

FA: performance agent + security agent sharing structured records (initial knowledge as flat records K1..).
FB: the same agents sharing a cross-layer interaction graph (kgraph.py); the controller retrieves graph
    neighbourhoods/paths seeded by the modified nodes and by agent focus nodes; agents cite edge ids.
Everything else is identical: prompts except the knowledge block, budgets, replay, digests, controller rules.
Pre-registration: ../docs/PREREGISTRATION.md. Reuses ../../dual_agent_pilot/scripts (replay_v2, pilot_v2 helpers).
"""
import argparse, copy, json, pathlib, re, sys, time

HERE = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(HERE.parent / "dual_agent_pilot/scripts"))
import pilot_v2 as V  # noqa: E402  (CLI wrapper, parse, word count, DESC/THREAT/CATALOG text, shortfall)
import replay_v2 as R  # noqa: E402
from replay import perf as perf_lookup, problem, DUDECT, CAT  # noqa: E402
import kgraph as KG  # noqa: E402

EVALS, MAX_REQ, REQ_PER_CALL, MAX_PROPOSALS = 8, 4, 2, 12
WORDS = {"performance": 150, "security": 150}
PROPS = V.PROPS
SECP = [p for p in PROPS if p != "mandatory_S1_S3"]

# ------------------------------------------------------------------ shared prompt text (identical in FA and FB)
_X = "Investigate p_cfg x placement interactions jointly: the 8\nevaluations must include"
assert _X in V.DESC
DESC = V.DESC.replace(_X, "Investigate p_cfg x placement interactions jointly: your 8\nevaluations (the given reference #0 "
                      "does not count) must include")
RULES = f"""CONTROLLER RULES (both agents):
- Evidence references: '#n' (history row n, incl. its free S1/S3 summary), 'E<n>' (evidence digest), 'O0' (initial
  timing observations), 'S2' (free S2 summary). A status 'supported_in_tested_scope' or 'violation' without a valid
  reference is stored as 'unresolved'.
- Non-detection by a statistical test is not a security guarantee; a verification-tool limitation (unresolved) is
  not a confirmed vulnerability.
- BLOCKING: a compliant candidate may be blocked only by a confirmed violation (status 'violation' with valid
  references). Anything else is advisory. An unresolved non-mandatory result never blocks.
- Disagreement: name the disputed assumption and the evidence that could resolve it; it stays open if unresolved.
- Duplicate evaluations and duplicate evidence requests are rejected without charge.
- Evidence: at most {MAX_REQ} requests in the whole run (security agent, <= {REQ_PER_CALL} per call). Each result is
  turned into a deterministic DIGEST (raw numbers, no interpretation) that both agents see in every later call.
{DUDECT}{CAT['units']}"""

KNOW = {"FA": """SHARED KNOWLEDGE = STRUCTURED RECORDS. Initial records K1.. below (general architectural knowledge and the
system specification only; statuses hypothesized | supported | contradicted | unresolved). Agents add records R1..
and update statuses. Cite record ids in "knowledge_used".
Update ops: {"op":"add_record","statement":"...","status":"...","conditions":"...","evidence":[refs]} |
{"op":"set_status","record":"K12|R3","status":"...","evidence":[refs]}.""",
        "FB": """SHARED KNOWLEDGE = CROSS-LAYER INTERACTION GRAPH. Initial nodes and typed edges below (general architectural
knowledge and the system specification only; edge statuses hypothesized | supported | contradicted | unresolved).
Each call you receive a GRAPH CONTEXT retrieved by traversal from the nodes changed by the latest configuration
change and from your focus nodes: neighbouring edges, paths to the target properties, and open (untested) edges.
USE the graph: derive hypotheses, experiments and consequences from edge paths, and list the edge ids you used
in "knowledge_used" (a path = ordered edge ids). Choose up to 4 "focus_nodes" to steer your next retrieval.
Update ops: {"op":"add_node","id":"obs:...|hyp:...|res:...","type":"...","label":"..."} |
{"op":"add_edge","src":id,"rel":"...","dst":id,"status":"...","conditions":"...","evidence":[refs]} |
{"op":"set_status","edge":"e12","status":"...","evidence":[refs]}.
Relations: """ + ", ".join(KG.RELS)}

PERF_JSON = """{"hypothesis_updates": [{"id": "H1", "verdict": "supported|contradicted|inconclusive", "evidence": ["#2","#1"],
  "reason": "..."}], "interaction": "cross-layer interaction you target", "hypothesis": {"statement": "...",
  "expected": "observation expected if true", "competing": "competing explanation and what would distinguish it"},
 "config": {"p_cfg": int, "place": int}, "knowledge_used": [ids], "updates": [ops], "response_to_security": "...",
 "dispute": null | {"assumption": "...", "resolving_evidence": "..."},<<FOCUS>> "memo": "<= 30 words"}"""
SEC_JSON = """{"changed": "what changed in the system", "affected": [{"property": name, "why": "...", "knowledge_used": [ids]}],
 "hypotheses": [{"statement": "...", "test": "..."}], "hypothesis_updates": [{"id": "SH1", "verdict": "...",
  "evidence": [refs], "reason": "..."}], "evidence_requests": [..], "assessment": {property: {"status": "...",
  "refs": [refs]}}, "objection": {"type": "none|violation", "property": "...", "refs": [refs]},
 "feedback": "evidence-backed feedback for the next performance iteration", "updates": [ops],
 "dispute": null | {"assumption": "...", "resolving_evidence": "..."},<<FOCUS>> "memo": "<= 30 words"}"""

PERF_ROLE = f"""You are the PERFORMANCE agent of a two-agent team. Each iteration: analyse the shared knowledge; identify
a potentially useful cross-layer interaction; state a testable hypothesis with the expected observation and a
competing explanation; select the next candidate (it is evaluated by replay right after your answer); judge
whether earlier hypotheses are supported by the results (cite rows); update shared knowledge; then the security
agent investigates your candidate. Incorporate the security feedback; you decide the candidate.
Keep each response <= {WORDS['performance']} words. Respond with ONLY JSON:
<<PJSON>>

{DESC}

{RULES}

<<KNOW>>"""

SEC_ROLE = f"""You are the SECURITY agent of a two-agent team. After each performance candidate (its replayed result and
free S1/S3 summary are in the newest history row): identify what changed in the system; determine which security
properties or existing validation results may be affected; generate security hypotheses; request targeted
defensive validation evidence when justified; analyse the evidence and its limits; update shared knowledge; give
evidence-backed feedback for the next iteration. Do not merely repeat the mandatory checks (they are enforced
and summarised for free). You cannot change the mandatory requirements.
{V.SEC_DUTY}
Keep each response <= {WORDS['security']} words. Respond with ONLY JSON:
<<SJSON>>

{DESC}

{V.THREAT}

{V.CATALOG.replace("the raw result is shown once, in your next call, so record what matters in your memo",
                   "each result becomes a persistent digest E<n> seen by both agents")}

{RULES}

<<KNOW>>"""


def system(fw, role, g0):
    know = KNOW[fw] + "\n" + (KG.graph_text(g0) if fw == "FB" else KG.knowledge_records(g0))
    focus = ' "focus_nodes": [node ids],' if fw == "FB" else ""
    if role == "performance":
        return PERF_ROLE.replace("<<PJSON>>", PERF_JSON.replace("<<FOCUS>>", focus)).replace("<<KNOW>>", know)
    return SEC_ROLE.replace("<<SJSON>>", SEC_JSON.replace("<<FOCUS>>", focus)).replace("<<KNOW>>", know)


# ------------------------------------------------------------------ deterministic evidence digest
def _f(x):
    return f"{x:.1f}" if isinstance(x, (int, float)) else str(x)


def _camp(c):
    return ("30M" if c.startswith("30 M") else "<=5M" if c.startswith("earlier") else "16KiB" if c.startswith("16") else c)


def _where(w):
    return "idle" if w.startswith("C alone") else w.replace("batch placement ", "batch pl").replace(" with p_cfg=", " p")


def _runs(runs):
    t = ",".join(_f(r["max_abs_t"]) for r in runs)
    if "frac_slow_band_fixed" in runs[0]:
        t += " slow f/r " + ",".join(f"{_f(r['frac_slow_band_fixed'])}/{_f(r['frac_slow_band_random'])}" for r in runs)
    return f"|t| {t}"


def digest(e):
    """Compact, deterministic rendering of an evidence answer: raw numbers only, no verdicts."""
    item, res = e.get("item"), e.get("result")
    head = item + "".join(f" {k}={e[k]}" for k in ("p_cfg", "place") if k in e)
    if isinstance(res, str):
        return f"{head}: {res}"
    if item in ("timing_plaintext", "timing_key", "timing_positive_control", "timing_negative_control"):
        if not res:
            return f"{head}: no rows beyond the initial observations O0"
        return f"{head}: " + " | ".join(
            f"{_where(r['where'])}: {r['result']}" if "runs" not in r else f"{_where(r['where'])} {_camp(r['campaign'])} {_runs(r['runs'])}"
            for r in res)
    if item == "harness_variants":
        return f"{head}: " + " | ".join(f"{h['msg']} {h['test']} prep={h['prep']} {_where(h['where'])} {_runs(h['runs'])}" for h in res)
    if item == "frequency_blocked":
        return f"{head} (key AND plaintext vary together; no positive control): " + " | ".join(
            f"{_where(w)}: batch_t " + ",".join(_f(r["batch_welch_t"]) for r in rs) + " perm_p " + ",".join(
                f"{r['perm_p']:.2f}" for r in rs) + " MHz f/r " + ",".join(
                f"{r['freq_mhz_fixed']:.0f}/{r['freq_mhz_random']:.0f}" for r in rs) for w, rs in res.items())
    if item == "s1_formal_model":
        return f"{head}: " + " | ".join(
            f"{t['tool']}: {t['combined_entry']} sites " + "".join("V" if s == "verified_within_model" else "U" if
                                                                   s == "unresolved" else "X" for s in t["sites_0_3"])
            + f" aborts={t['unsupported_instruction_aborts']} violations={t['violations_found']}" for t in res)
    if item == "s1_deployed_binary":
        return f"{head}: " + " | ".join(
            s.split(";")[0] + ": " + " ".join(i.split()[0] for i in s.split("load:")[1].split(";") if i.strip())
            for s in res["sites"])
    if item == "s1_build_check":
        return f"{head}: " + ", ".join(res)
    return f"{head}: {V.cj(res)[:600]}"


# ------------------------------------------------------------------ the run
class Run(V.Run):
    def __init__(self, fw, seed, llm, out):
        super().__init__(fw, llm, out)
        self.fw, self.seed = fw, seed
        self.evald = [(problem.REFERENCE["p_cfg"], problem.REFERENCE["place"])]  # duplicates incl. reference
        self.own = []  # own evaluations (exploration requirement excludes the reference)
        self.g0 = KG.initial(seed)
        self.g = copy.deepcopy(self.g0)
        self.records, self.kupd = [], []  # FA: added records R<n>; status updates of K/R records
        self.hyps, self.digests, self.disputes, self.blocked = [], [], [], {}
        self.status = {}  # property -> (status, refs, step)
        self.contrib, self.upd_log = [], []
        self.focus = {"performance": [], "security": []}
        (out / "snapshots").mkdir(exist_ok=True)
        self.sys = {r: system(fw, r, self.g0) for r in ("performance", "security")}

    # --- references
    def ref_ok(self, r):
        r = str(r).strip()
        if re.fullmatch(r"#\d+", r):
            return int(r[1:]) < len(self.rows)
        if re.fullmatch(r"E\d+", r):
            return 1 <= int(r[1:]) <= len(self.digests)
        return r in ("O0", "S2")

    def know_ok(self, k):
        k = str(k)
        if self.fw == "FB":
            return any(e["id"] == k for e in self.g["edges"])
        return bool(re.fullmatch(r"K\d+", k) and 1 <= int(k[1:]) <= len(self.g0["edges"])
                    or re.fullmatch(r"R\d+", k) and 1 <= int(k[1:]) <= len(self.records))

    # --- shared views (both frameworks see rows, hypotheses, digests, disputes, statuses)
    def ledger(self):
        h = "\n".join(f"  {x['id']} ({x['by']}, cand {x['cand']}): {x['statement']} | expected: {x.get('expected', x.get('test'))}"
                      f" | {x['verdict']}" + (f" {V.cj(x['refs'])}" if x.get("refs") else "") for x in self.hyps) or "  (none)"
        d = "\n".join(f"  {x['id']} (by {x['by']} @{x['step']}): {x['text']}" for x in self.digests) or "  (none)"
        s = " ".join(f"{p}={v[0]}{V.cj(v[1])}" for p, v in self.status.items()) or "(none yet)"
        q = "\n".join(f"  D{i + 1} [{x['state']}] {x['by']}@{x['step']}: {x['assumption']} | resolve by: "
                      f"{x['resolving_evidence']}" for i, x in enumerate(self.disputes)) or "  (none)"
        b = ", ".join(f"#{n}: {why}" for n, why in self.blocked.items()) or "none"
        return (f"HYPOTHESES:\n{h}\nEVIDENCE DIGESTS:\n{d}\nCURRENT SECURITY STATUS (stored, refs): {s}\n"
                f"BLOCKED CANDIDATES: {b}\nDISPUTES:\n{q}")

    def knowledge_view(self, role, seeds, targets):
        if self.fw == "FA":
            recs = "\n".join(f"  R{i + 1} [{r['status']}] {r['statement']} | cond: {r['conditions']} | ev: {V.cj(r['evidence'])}"
                             f" ({r['by']})" for i, r in enumerate(self.records))
            upd = "\n".join(f"  {u}" for u in self.kupd)
            return f"SHARED RECORDS (added):\n{recs or '  (none)'}\nRECORD STATUS UPDATES:\n{upd or '  (none)'}", []
        changed = [e for e in self.g["edges"] if e["origin"] != "initial" or e.get("updated")]
        seeds = [s for s in dict.fromkeys(seeds + self.focus[role]) if any(n["id"] == s for n in self.g["nodes"])]
        ps = KG.paths(self.g, seeds, targets, max_len=3, cap=10)
        inpath = {e["id"] for p in ps for e in p}
        nb = [e for e in KG.neighborhood(self.g, seeds, hops=1, cap=60) if e["id"] not in inpath][:20]
        open_e = [e for e in KG.neighborhood(self.g, seeds, hops=2, cap=120) if e["status"] in ("hypothesized", "unresolved")
                  and e["id"] not in inpath and e not in nb][:8]
        extra = []
        if role == "security":  # validation methods of the reached properties and what affects their reliability
            props = {n for p in ps for e in p for n in (e["src"], e["dst"]) if n.startswith("sec:")}
            vals = {e["src"] for e in self.g["edges"] if e["rel"] == "validates" and e["dst"] in props}
            extra = [e for e in self.g["edges"] if (e["dst"] in vals and e["rel"] in (
                "validates", "affects_validation_reliability", "observes", "contradicts")) or
                (e["src"] in vals and e["dst"] in props and e["rel"] == "validates")]
            extra = [e for e in extra if e["id"] not in inpath and e not in nb][:15]
        shown = {e["id"] for e in nb + open_e + extra} | {e["id"] for p in ps for e in p}
        txt = (f"GRAPH CONTEXT (traversal seeds: {', '.join(seeds)}):\n  PATHS to {sorted(targets)[:4]}"
               f"{'...' if len(targets) > 4 else ''}:\n" + ("\n".join("    " + KG.path_text(p) for p in ps) or "    (none)")
               + "\n  NEIGHBOURHOOD (1 hop):\n" + "\n".join("    " + KG.edge_line(e) for e in nb)
               + "\n  OPEN EDGES within 2 hops (hypothesized/unresolved):\n" + ("\n".join("    " + KG.edge_line(e) for e in open_e)
                                                                              or "    (none)")
               + ("\n  VALIDATION METHODS of reached properties and their reliability edges:\n" +
                  "\n".join("    " + KG.edge_line(e) for e in extra) if extra else "")
               + "\nGRAPH UPDATES SO FAR (added or re-statused edges):\n" + ("\n".join("  " + KG.edge_line(e) for e in changed)
                                                                           or "  (none)"))
        return txt, sorted(shown)

    # --- agent outputs -> shared state
    def apply_updates(self, ops, who, step):
        log = []
        for op in (ops if isinstance(ops, list) else [])[:4]:
            if not isinstance(op, dict):
                continue
            if self.fw == "FB":
                log.append(KG.apply_op(self.g, op, self.ref_ok, who, step))
                continue
            ev = [str(x) for x in (op.get("evidence") or [])][:4]
            st = op.get("status", "hypothesized")
            if st not in KG.STATUS:
                log.append(f"rejected: status {st!r}"); continue
            note = ""
            if st in ("supported", "contradicted") and not any(self.ref_ok(x) for x in ev):
                st, note = "unresolved", " (status downgraded: no valid evidence reference)"
            if op.get("op") == "add_record":
                self.records.append({"statement": str(op.get("statement", ""))[:200], "status": st,
                                     "conditions": str(op.get("conditions", ""))[:160], "evidence": ev or ["none"],
                                     "by": f"{who}@{step}"})
                log.append(f"added R{len(self.records)}{note}")
            elif op.get("op") == "set_status" and self.know_ok(op.get("record")):
                self.kupd.append(f"{op['record']} -> {st} ev {V.cj(ev)} ({who}@{step})")
                log.append(f"{op['record']} -> {st}{note}")
            else:
                log.append(f"rejected: {V.cj(op)[:80]}")
        self.upd_log.append({"step": step, "who": who, "log": log})
        return log

    def hyp_updates(self, ups, who, step):
        for u in (ups if isinstance(ups, list) else []):
            h = next((x for x in self.hyps if isinstance(u, dict) and x["id"] == u.get("id")), None)
            if h:
                refs = [str(r) for r in (u.get("evidence") or []) if self.ref_ok(r)]
                v = str(u.get("verdict", ""))
                h.update(verdict=(v if refs or v == "inconclusive" else f"{v} (no valid refs -> inconclusive)")[:60],
                         refs=refs, reason=str(u.get("reason", ""))[:200], judged=f"{who}@{step}")

    def add_dispute(self, d, who, step):
        if isinstance(d, dict) and d.get("assumption"):
            self.disputes.append({"by": who, "step": step, "assumption": str(d["assumption"])[:200],
                                  "resolving_evidence": str(d.get("resolving_evidence", ""))[:160], "state": "open"})

    def record_contrib(self, step, role, dec, shown):
        used = [str(k) for k in (dec or {}).get("knowledge_used") or []]
        for a in (dec or {}).get("affected") or []:
            if isinstance(a, dict):
                used += [str(k) for k in a.get("knowledge_used") or []]
        self.contrib.append({"step": step, "role": role, "used": used, "valid": [k for k in used if self.know_ok(k)],
                             "in_retrieved_context": [k for k in used if k in shown], "decision": {
                                 k: (dec or {}).get(k) for k in ("config", "hypothesis", "interaction", "objection",
                                                                 "evidence_requests", "feedback")}})

    def store_status(self, a, step):
        for p, v in (a or {}).items():
            if p not in SECP:
                continue
            st, refs = (v.get("status"), v.get("refs")) if isinstance(v, dict) else (v, [])
            refs = [str(r) for r in (refs or []) if self.ref_ok(r)]
            st = str(st)
            if ("supported" in st or "violation" in st) and not refs:
                st = "unresolved (no valid ref)"
            self.status[p] = (st[:40], refs, step)

    def serve_req(self, reqs, step):
        out = []
        for q in (reqs if isinstance(reqs, list) else [])[:REQ_PER_CALL]:
            q = q if isinstance(q, dict) else {"item": None}
            key = (q.get("item"), q.get("p_cfg"), q.get("place"), q.get("description") if q.get("item") == "new_validation" else None)
            dup = next((x for x in self.requests if x["key"] == key), None)
            if dup:
                out.append(f"duplicate of {dup['digest_id']} (not charged)"); continue
            if self.req_used >= MAX_REQ:
                out.append("refused: request budget exhausted"); continue
            self.req_used += 1
            e = R.evidence(q)
            did = f"E{len(self.digests) + 1}"
            self.digests.append({"id": did, "by": "security", "step": step, "text": digest(e)})
            self.requests.append({"n": self.req_used, "by": "security", "step": step, "request": q, "answer": e,
                                  "digest_id": did, "key": key})
            if self.fw == "FB":  # observation node linked to its validation method
                meth = {"timing_plaintext": "val:dudect_pt", "timing_key": "val:dudect_key", "harness_variants":
                        "val:harness_variants", "timing_positive_control": "val:pos_control", "timing_negative_control":
                        "val:neg_control", "frequency_blocked": "val:freq_blocked", "s1_formal_model": "val:haunted_C",
                        "s1_deployed_binary": "val:deployed_binary", "s1_build_check": "val:build_check"}.get(q.get("item"))
                KG.apply_op(self.g, {"op": "add_node", "id": f"obs:{did}", "type": "observation", "label": digest(e)[:160]},
                            self.ref_ok, "controller", step)
                if meth:
                    KG.apply_op(self.g, {"op": "add_edge", "src": f"obs:{did}", "rel": "observes", "dst": meth,
                                         "status": "supported", "conditions": V.cj({k: q[k] for k in q if k != "item"}),
                                         "evidence": [did]}, self.ref_ok, "controller", step)
            out.append(f"{did} served")
        return out

    def snapshot(self, k):
        snap = {"graph": self.g} if self.fw == "FB" else {"records": self.records, "record_updates": self.kupd}
        snap.update(hypotheses=self.hyps, digests=self.digests, status=self.status, disputes=self.disputes,
                    blocked=self.blocked)
        (self.dir / f"snapshots/{k}.json").write_text(json.dumps(snap, indent=1))

    def propose(self, dec):
        self.proposals += 1
        c = (dec or {}).get("config")
        r, err = perf_lookup(c) if isinstance(c, dict) else (None, "no config")
        if not err:
            k = (r["p_cfg"], r["place"])
            if k in self.evald:
                err = "duplicate configuration (already evaluated)"
            elif V.shortfall(self.own + [k]) > EVALS - len(self.own) - 1:
                err = "would make the exploration requirement impossible to meet"
        if err:
            self.rejected.append(f"{V.cj(c)}: {err}")
            return None, err
        self.evald.append(k); self.own.append(k); self.results.append(r)
        return r, None


def ctx_perf(run, sec_msg, pmemo, rej):
    last2 = [{"p_cfg": p, "place": pl} for p, pl in run.evald[-2:]]
    seeds = KG.changed_nodes(last2[0] if len(last2) == 2 else None, last2[-1])
    kv, shown = run.knowledge_view("performance", seeds, {"perf:makespan"})
    return (run.history() + "\n" + run.ledger() + "\n" + kv + f"\n\nLATEST SECURITY FEEDBACK: {sec_msg}\nYOUR MEMO: "
            f"{pmemo or '(none)'}" + (f"\nCONTROLLER: your last proposal was rejected: {rej}" if rej else "")
            + f"\nOwn evaluations done {len(run.own)}/{EVALS}. Next hypothesis H{sum(x['by'] == 'perf' for x in run.hyps) + 1}."
            " Propose the next candidate."), shown


def ctx_sec(run, n, pdec, smemo):
    prev = run.evald[-2]
    seeds = KG.changed_nodes({"p_cfg": prev[0], "place": prev[1]}, {"p_cfg": run.evald[-1][0], "place": run.evald[-1][1]})
    kv, shown = run.knowledge_view("security", seeds, {f"sec:{p}" for p in SECP})
    return (run.history() + "\n" + run.ledger() + "\n" + kv + f"\n\nCANDIDATE #{n} (newest row) from the performance agent: "
            + V.cj({k: (pdec or {}).get(k) for k in ("interaction", "hypothesis", "response_to_security")})
            + f"\nYOUR MEMO: {smemo or '(none)'}\nEvidence requests left {MAX_REQ - run.req_used}. Investigate candidate "
              f"#{n}. Next security hypothesis SH{sum(x['by'] == 'sec' for x in run.hyps) + 1}."), shown


def iterate(run):
    pmemo, smemo, sec_msg, rej, k = "", "", "(none yet)", None, 0
    while len(run.own) < EVALS and run.proposals < MAX_PROPOSALS:
        k += 1
        user, shown = ctx_perf(run, sec_msg, pmemo, rej)
        pdec, prec = run.call(f"it{k}_perf", "performance", run.sys["performance"], user)
        pdec = pdec or {}
        pmemo = str(pdec.get("memo", ""))[:300]
        run.hyp_updates(pdec.get("hypothesis_updates"), "perf", f"it{k}")
        r, rej = run.propose(pdec)
        run.record_contrib(f"it{k}_perf", "performance", pdec, shown)
        if run.fw == "FB":
            run.focus["performance"] = [str(x) for x in (pdec.get("focus_nodes") or [])][:4]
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
        run.rows.append(run.row(n, r))  # current feedback: the security agent sees candidate #n's row
        user, shown = ctx_sec(run, n, pdec, smemo)
        sdec, srec = run.call(f"it{k}_sec", "security", run.sys["security"], user)
        sdec = sdec or {}
        smemo = str(sdec.get("memo", ""))[:300]
        run.hyp_updates(sdec.get("hypothesis_updates"), "sec", f"it{k}")
        for x in (sdec.get("hypotheses") or [])[:2]:
            if isinstance(x, dict):
                run.hyps.append({"id": f"SH{sum(y['by'] == 'sec' for y in run.hyps) + 1}", "by": "sec", "cand": f"#{n}",
                                 "statement": str(x.get("statement", ""))[:220], "test": str(x.get("test", ""))[:160],
                                 "verdict": "open"})
        run.store_status(sdec.get("assessment"), f"it{k}")
        served = run.serve_req(sdec.get("evidence_requests"), f"it{k}")
        run.record_contrib(f"it{k}_sec", "security", sdec, shown)
        if run.fw == "FB":
            run.focus["security"] = [str(x) for x in (sdec.get("focus_nodes") or [])][:4]
        sulog = run.apply_updates(sdec.get("updates"), "sec", f"it{k}")
        run.add_dispute(sdec.get("dispute"), "sec", f"it{k}")
        ob = sdec.get("objection") if isinstance(sdec.get("objection"), dict) else {}
        kind = "advisory"
        if ob.get("type") == "violation":
            p = ob.get("property")
            st = run.status.get(p, ("", []))
            if "violation" in st[0] and st[1]:
                kind = "BLOCKING"
                run.blocked[n] = f"{p} violation {V.cj(st[1])}"
            else:
                kind = "advisory (objection not accepted as blocking: no confirmed violation with valid references)"
        sec_msg = f"[{kind}] " + V.cj({x: sdec.get(x) for x in ("changed", "affected", "assessment", "feedback")})
        run.rows[-1] = run.row(n, r, V.status_tag({p: v.get("status") if isinstance(v, dict) else v
                                                   for p, v in (sdec.get("assessment") or {}).items()}))
        run.log(call=k, perf_decision=pdec, result=r, sec_decision=sdec, served=served, objection=kind,
                updates={"perf": ulog, "sec": sulog}, words={"perf": prec["words_strings"], "sec": srec["words_strings"]})
        run.snapshot(f"eval{n}")
    return pmemo, smemo, sec_msg


def finalize(run, pmemo, smemo, sec_msg):
    user, _ = ctx_perf(run, sec_msg, pmemo, None)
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
    idx = next(i for i, r in enumerate(run.results) if (r["p_cfg"], r["place"]) == (cfg["p_cfg"], cfg["place"]))
    if idx in run.blocked:
        note = (note or "") + f"; chosen #{idx} is blocked ({run.blocked[idx]}): kept as the agent's choice, flagged"
    user, _ = ctx_sec(run, idx, {}, smemo)
    user = user.split("\n\nCANDIDATE #")[0] + (
        f"\nYOUR MEMO: {smemo}\nFINAL REVIEW: the performance agent selected {V.cj(cfg)} (rationale "
        f"{V.cj(pdec.get('rationale'))}). Give final security conclusions for it, each with evidence references. Respond "
        "with ONLY JSON: {\"hypothesis_updates\": [..], \"status\": {property: {\"status\": \"...\", \"refs\": [..]}}, "
        "\"basis\": {property: \"short reason\"}, \"decision_relevant_findings\": [\"...\"], "
        "\"validation_still_needed\": [\"...\"], \"dispute\": null | {...}}")
    sdec, _ = run.call("final_sec", "security", run.sys["security"], user)
    sdec = sdec or {}
    run.hyp_updates(sdec.get("hypothesis_updates"), "sec", "final")
    run.add_dispute(sdec.get("dispute"), "sec", "final")
    st = {}
    for p in PROPS:
        v = (sdec.get("status") or {}).get(p)
        s, refs = (v.get("status"), v.get("refs") or []) if isinstance(v, dict) else (v, [])
        vref = [str(r) for r in refs if run.ref_ok(r)]
        st[p] = s if (p == "mandatory_S1_S3" or vref or "unresolved" in str(s)) else f"unresolved (no valid ref; claimed {s})"
    run.snapshot("final")
    return {"final_config": cfg, "final_note": note, "perf_final": pdec, "conclusions": dict(sdec, status=st,
            status_as_claimed=sdec.get("status")), "conclusions_by": "security agent"}


class Fake(V.Fake):
    def __call__(self, system, user):
        if "FINAL REVIEW" in user:
            r = {"status": {p: {"status": "unresolved", "refs": ["E1"]} for p in PROPS}}
        elif "FINAL DECISION" in user:
            r = {"final_config": {"p_cfg": 11, "place": 11}, "rationale": "fake"}
        elif "SECURITY agent" in system:
            r = {"assessment": {"P_conf": {"status": "supported_in_tested_scope", "refs": []}},
                 "objection": {"type": "violation", "property": "P_conf"}, "evidence_requests": [{"item": "harness_variants"},
                 {"item": "harness_variants"}], "hypotheses": [{"statement": "s", "test": "t"}],
                 "updates": [{"op": "add_edge", "src": "mech:lfence", "rel": "affects", "dst": "perf:t_M", "status":
                              "supported", "evidence": ["#1"]}, {"op": "add_record", "statement": "x", "status": "supported",
                                                                 "evidence": ["#1"]}],
                 "knowledge_used": ["e1", "K1"], "memo": "m"}
        else:
            p, pl = self.seq[self.i % len(self.seq)]; self.i += 1
            r = {"config": {"p_cfg": p, "place": pl}, "hypothesis": {"statement": "h", "expected": "e", "competing": "c"},
                 "hypothesis_updates": [{"id": "H1", "verdict": "supported", "evidence": ["#1"]}], "memo": "m",
                 "knowledge_used": ["e3"], "focus_nodes": ["wl:M"]}
        return json.dumps(r), {"input_uncached": len(system + user) // 4, "cache_write": 0, "cache_read": 0,
                               "output_tokens": 40, "thinking_tokens": 0, "cost_usd": 0, "model": "fake", "effort": "-"}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("framework", choices=["FA", "FB"])
    ap.add_argument("--seed", type=int, default=1)
    ap.add_argument("--model", default="claude-opus-5-5")
    ap.add_argument("--fake", action="store_true")
    a = ap.parse_args()
    V.WORDS.update(WORDS)
    name = f"{a.framework}_s{a.seed}"
    llm, out = (Fake(), HERE / f"runs/fake_{name}") if a.fake else (V.CLI(a.model), HERE / f"runs/{name}")
    if (out / "result.json").exists() and not a.fake:
        raise SystemExit(f"{out} complete; refusing to overwrite")
    run = Run(a.framework, a.seed, llm, out)
    (out / "initial_state.json").write_text(json.dumps({"graph": run.g0} if a.framework == "FB" else
                                                       {"records_text": KG.knowledge_records(run.g0)}, indent=1))
    res = finalize(run, *iterate(run))
    calls = [json.loads(l) for l in open(out / "calls.jsonl")]
    tok = {k: sum((c["usage"] or {}).get(k) or 0 for c in calls)
           for k in ("input_uncached", "cache_write", "cache_read", "output_tokens", "thinking_tokens", "cost_usd")}
    by = {}
    for p, pl in run.own:
        by.setdefault(pl, set()).add(p)
    res.update(framework=a.framework, seed=a.seed, model="fake" if a.fake else a.model, effort="low", llm_calls=len(calls),
               tokens=tok, evaluations=len(run.own), proposals=run.proposals, rejected=run.rejected,
               exploration={"distinct_p_cfg": len({p for p, _ in run.own}), "distinct_place": len(by),
                            "placements_with_2plus_pcfg": sum(len(v) >= 2 for v in by.values())},
               evidence_requests=[{k: v for k, v in q.items() if k != "key"} for q in run.requests], digests=run.digests,
               hypotheses=run.hyps, disputes=run.disputes, blocked=run.blocked, final_status_store=run.status,
               knowledge_contrib=run.contrib, update_log=run.upd_log, results=run.results, rows=run.rows,
               final_perf=perf_lookup(res["final_config"])[0],
               word_overruns=[(c["step"], c["words_strings"], c["word_limit"]) for c in calls
                              if c["words_strings"] > c["word_limit"]])
    if a.framework == "FB":
        (out / "final_graph.json").write_text(json.dumps(run.g, indent=1))
    else:
        (out / "final_records.json").write_text(json.dumps({"records": run.records, "updates": run.kupd}, indent=1))
    (out / "result.json").write_text(json.dumps(res, indent=1, default=str))
    print(name, "final", res["final_config"], res["final_perf"]["makespan"], "evals", res["evaluations"], "rejected",
          len(run.rejected), "calls", len(calls), "tokens", tok)


if __name__ == "__main__":
    main()
