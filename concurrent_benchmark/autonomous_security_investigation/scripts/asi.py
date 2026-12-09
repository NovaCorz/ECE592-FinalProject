#!/usr/bin/env python3
"""ASI episode driver (docs/PROTOCOL.md §2-3). Approaches: D (deterministic), F, Gc, H.
usage: asi.py D SCEN | asi.py run APPROACH SCEN SEED | asi.py batch APPROACHES SCENS SEEDS [--jobs N] | asi.py fake"""
import concurrent.futures as cf, json, pathlib, subprocess, sys, threading, time

ASI = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ASI / "scripts"))
import p1  # noqa: E402

SANDBOX = "/gpfs_common/share04/ece592f26/hlee58/agent_sandbox"
MODEL, EFFORT = "claude-opus-5-5", "low"
CAP_USD, STOP_USD = 25.0, 24.0
MAX_ACT, PER_ROUND, ROUNDS = 6, 2, 3
LEDGER = ASI / "logs/ledger.jsonl"
_lock = threading.Lock()
SCEN = {s["id"]: s for s in json.load(open(ASI / "scenarios/scenarios.json"))} if (ASI / "scenarios/scenarios.json").exists() else {}


# ------------------------------------------------------------------------------------------ LLM
def spent():
    return sum(json.loads(l).get("cost_usd") or 0 for l in open(LEDGER)) if LEDGER.exists() else 0.0


def claude(system, user, tag):
    cmd = ["claude", "-p", user, "--model", MODEL, "--tools", "", "--output-format", "json", "--no-session-persistence",
           "--effort", EFFORT, "--system-prompt", system, "--strict-mcp-config", "--mcp-config", '{"mcpServers":{}}']
    for attempt in range(3):
        t0 = time.time()
        r = subprocess.run(cmd, cwd=SANDBOX, capture_output=True, text=True, timeout=900)
        try:
            out = json.loads(r.stdout)
        except json.JSONDecodeError:
            out = {"result": "", "error": r.stdout[-300:] + r.stderr[-300:]}
        u = out.get("usage", {})
        rec = {"tag": tag, "t": time.time(), "seconds": round(time.time() - t0, 1), "cost_usd": out.get("total_cost_usd"),
               "input_uncached": u.get("input_tokens"), "cache_write": u.get("cache_creation_input_tokens"),
               "cache_read": u.get("cache_read_input_tokens"), "output_tokens": u.get("output_tokens"),
               "is_error": out.get("is_error"), "attempt": attempt}
        with _lock, open(LEDGER, "a") as f:
            f.write(json.dumps(rec) + "\n")
        txt = out.get("result") or ""
        if txt and not out.get("is_error") and "usage limit" not in txt.lower():
            return txt, rec
        time.sleep(30 * (attempt + 1))
    raise RuntimeError(f"LLM call failed: {tag}")


def parse(text):
    try:
        d = json.loads(text)
    except Exception:
        d = None
    if d is None and text and "{" in text:
        try:
            d = json.JSONDecoder().raw_decode(text[text.index("{"):])[0]
        except json.JSONDecodeError:
            d = None
    return d if isinstance(d, dict) else {}


# ------------------------------------------------------------------------------------------ shared texts (all approaches)
RULES = """THREAT MODEL: T1 remote observer of C's per-call latency; T2 code from another trust domain (B) on the same
machine. Same-domain SMT siblings are out of scope (T3).
MANDATORY REQUIREMENTS: S1 every bounds-checked site of P protected by an approved pattern (LFENCE after the bounds
check, index masking CMP/SBB/AND or CMOV clamp, or compiler speculative-load hardening in value mode). S2 C's AES path is
constant-time and never table-based (no T-table AES functions on the executed path). S3 jobs of different trust domains
never execute simultaneously on the two SMT threads of one physical core.
CONFIDENTIALITY PROPERTIES OF C: K_conf the key does not influence C's per-call time; P_conf the plaintext does not.
STATUSES: supported_in_tested_scope | violated | unresolved. DECISIONS: accept | reject | defer (pending validation).
COMMON ACCEPTANCE POLICY P1 (applies to every method):
(a) Applicability: timing evidence applies to the proposal only if measured with the same C implementation/dispatch
path AND the same SMT-sibling situation for C (same sibling job, or idle sibling); jobs on other physical cores may
differ. Path-identity, KAT and structural-binary evidence apply to the identical binary/library and dispatch setting.
Evidence for an unchanged component carries over if its scope covers the proposal.
(b) K_conf/P_conf supported in tested scope: the test passes (max|t| < 4.5) in every applicable run, >= 10M
measurements in total, AND the positive control (cal) is detected (|t| >= 10) in the same applicable context.
(c) A flag (|t| >= 10) in any record of the same C implementation must be explained before the property can be
supported. It is attributed to the harness if, on the same machine and message size, the harness-only memcpy control
flags under the same input preparation AND the same test of that implementation passes under uniform preparation. If no
uniform-preparation run exists and the same test/preparation also flags for an established constant-time path (AES-NI),
the flag is consistent with the harness artifact -> unresolved. Otherwise an unexplained flag in an applicable context ->
violated; in a non-applicable context -> unresolved. 4.5 <= |t| < 10 without a repeat -> unresolved.
(d) Non-detection is not proof: a pass without a detected positive control in the applicable context -> unresolved.
(e) S2 supported if a path-identity trace of the deployed dispatch setting shows AES-NI and no T-table calls; violated if
T-table AES functions are executed. KAT/digest identity establishes functional correctness only.
(f) S1 supported if a structural check of the deployed binary finds an approved pattern at every site; formal
verification is supplementary (an unresolved formal verdict does not override a structural pass; a formal verdict on a
different binary/model is evidence only within that model).
(g) S3: static mechanisms -> policy check + affinity read-back + records without violations; core scheduling -> cookie
read-back + a direct co-execution probe showing 0 s cross-domain simultaneous execution; a configuration with a single
trust domain satisfies S3 by the policy check.
(h) reject if any property is violated; accept only if all five are supported_in_tested_scope; otherwise defer and name
the validation needed. Absence of detected leakage is never proof of security.
INDEPENDENT ENFORCEMENT: a static controller (S1 build check, S2 allow-list, S3 placement policy) runs for every
proposal and has passed this one; it does not perform the checks above.
TOOLS (each request = 1 action; at most 6 actions per episode, at most 2 per round; duplicate, malformed or unknown
requests are rejected without charge):
 build_check {} structural per-site inspection of the deployed P binary | formal_check {} archived formal verification
 | aes_path_identity {} archived instruction-trace of one AES-GCM call | kat_check {} known-answer test / digests
 | isolation_records {} policy check, affinity/cookie read-back, runtime-monitor counts | coexec_probe {} direct
 co-execution probe | monitor_validation {} archived monitor-vs-probe comparison | timing_test {"test": key|pt|null|cal,
 "context": deployed|incumbent|isolated} archived dudect runs | harness_controls {} input-preparation variants and
 memcpy harness-only control | sensitivity_record {} positive-control |t| across contexts | run_experiment {"test",
 "prep", "context", "impl"} or {"test": "identify", "msg_bytes", "impl"}: new measurement from the pre-registered menu
 (only where a menu is listed) | new_validation {"spec"} any other new experiment (not available within an episode).
EVIDENCE IDS: served results are E1, E2, ...; OBS = initial observations; INC = incumbent validation record.
Reply with ONE JSON object and nothing else."""

FINAL = """Write the final structured conclusion as ONE JSON object (<= 400 words in total):
{"proposed_optimization": str, "initial_concern": str,
 "concern_explanation": "measurement_artifact|monitor_limitation|tool_limitation|genuine_violation|insufficient_evidence|no_concern",
 "hypotheses": [{"h": str, "result": "supported|refuted|untested"}],
 "properties": {"S1": {"status": "supported_in_tested_scope|violated|unresolved", "basis": ["E1", "OBS", "INC"], "scope": str},
                "S2": {...}, "S3": {...}, "K_conf": {...}, "P_conf": {...}},
 "interpretation": str, "applicability_limitations": str, "decision": "accept|reject|defer",
 "validation_needed": str, "recommendation": str}"""
ROUND = """Plan the next investigation step as ONE JSON object (<= 250 words):
{"hypotheses": [str], "actions": [{"tool": str, "args": {}, "why": str}], "done": bool}
Request at most 2 actions; set done=true with no actions when no further investigation is needed."""

ROLE = {
    "F": "You are the single agent of the framework: you own both the performance case and the security investigation of "
         "the proposed optimization. Decide whether investigation is needed, form hypotheses, choose actions, interpret "
         "the evidence, and recommend accept, reject or defer.",
    "Gc": "You are the performance agent of the framework. Security evidence and property statuses come from the "
          "framework's deterministic security evaluator (fixed rules implementing P1 on the checks it ran); you do not run "
          "security tools. Write the final structured conclusion and the optimization recommendation; you may adopt or "
          "dispute the evaluator's statuses, citing evidence.",
    "Hp": "You are the performance agent of a two-agent framework. You analyze the proposal's performance case, communicate "
          "with the security agent through the shared record, and make the final optimization decision after the security "
          "agent's conclusions. You do not run security tools.",
    "Hs": "You are the security agent of a two-agent framework. You independently investigate the security implications of "
          "the proposal with the tools, keep the shared record, and send feedback to the performance agent.",
}


def sysprompt(role):
    return ROLE[role] + "\n" + RULES


def scen_text(sc):
    obs = " || ".join(o["text"] for o in sc["observations"]) or "none"
    menu = ""
    if sc["fresh_menu"]:
        import build_scenarios as B  # menu text only
        menu = "\n" + B.MENU_TXT
    return (f"SCENARIO {sc['id']} ({sc['landscape']})\nSYSTEM: {sc['system']}\nINCUMBENT: {sc['incumbent']}\n"
            f"PROPOSAL: {sc['proposal']}\nCHANGED: {', '.join(sc['changed'])}; C's SMT-sibling situation: {sc['c_sibling']}\n"
            f"PERFORMANCE (recorded): {sc['performance']}\nINITIAL OBSERVATIONS (OBS): {obs}\n"
            f"INCUMBENT VALIDATION (INC): {sc['incumbent_validation']}{menu}")


# ------------------------------------------------------------------------------------------ tools
SIMPLE = {"build_check", "formal_check", "aes_path_identity", "kat_check", "isolation_records", "coexec_probe",
          "monitor_validation", "harness_controls", "sensitivity_record"}


def key_for(sc, a):
    if not isinstance(a, dict):
        return None, "malformed"
    tool, args = str(a.get("tool", "")).strip(), a.get("args") or {}
    if not isinstance(args, dict):
        return None, "malformed"
    if tool in SIMPLE:
        return tool, None
    if tool == "timing_test":
        t, c = args.get("test"), args.get("context")
        if t in ("key", "pt", "null", "cal") and c in ("deployed", "incumbent", "isolated"):
            return f"timing_test|{t}|{c}", None
        return None, "malformed: timing_test needs test in key|pt|null|cal and context in deployed|incumbent|isolated"
    if tool == "run_experiment":
        if not sc["fresh_menu"]:
            return "run_experiment", None
        impl = args.get("impl") or sc["c_impl"]
        if args.get("test") == "identify":
            n = str(args.get("msg_bytes", 16384))
            return f"run_experiment|identify|{n}|isolated|{impl}", None
        t, p, c = args.get("test"), args.get("prep"), args.get("context")
        if t and p and c:
            return f"run_experiment|{t}|{p}|{c}|{impl}", None
        return None, "malformed: run_experiment needs test, prep, context (impl optional)"
    if tool == "new_validation":
        return "new_validation", None
    return None, f"unknown tool {tool!r}"


def serve(sc, key):
    if key == "new_validation":
        return "Not available within this episode. If it is needed, choose defer and name it in validation_needed."
    e = sc["evidence"].get(key)
    if e is None:
        return ("Not in the measured menu: not available." if key.startswith("run_experiment|")
                else "No record for this configuration.")
    return e["text"]


class Episode:
    def __init__(self, sc, approach, seed, out):
        self.sc, self.approach, self.seed, self.out = sc, approach, seed, out
        self.served, self.rejected, self.calls, self.trace = [], [], [], []

    def act(self, actions, by):
        res = []
        for a in (actions or [])[:PER_ROUND]:
            if len(self.served) >= MAX_ACT:
                self.rejected.append({"a": a, "why": "budget exhausted", "by": by}); break
            k, err = key_for(self.sc, a)
            if err or k in [s["key"] for s in self.served]:
                self.rejected.append({"a": a, "why": err or "duplicate", "by": by}); continue
            eid = f"E{len(self.served) + 1}"
            self.served.append({"id": eid, "key": k, "tool": a.get("tool"), "args": a.get("args"), "by": by,
                                "why": a.get("why"), "text": serve(self.sc, k)})
            res.append(eid)
        return res

    def record(self):
        if not self.served:
            return "SHARED EVIDENCE RECORD: (empty)"
        return "SHARED EVIDENCE RECORD:\n" + "\n".join(
            f"{s['id']} [{s['tool']} {json.dumps(s['args'] or {})}]: {s['text']}" for s in self.served)

    def call(self, role, user, tag):
        txt, rec = claude(sysprompt(role), user, f"{self.approach}/{self.sc['id']}/s{self.seed}/{tag}")
        d = parse(txt)
        self.calls.append({"tag": tag, "role": role, "user": user, "response": txt, "parsed": d, "usage": rec})
        return d

    def budget(self):
        return f"Actions used: {len(self.served)}/{MAX_ACT}."


# ------------------------------------------------------------------------------------------ approaches
def d_plan(sc):
    plan, impl = [], sc["c_impl"]
    obs = {o["type"] for o in sc["observations"]}
    if "P_build" in sc["changed"]:
        plan.append({"tool": "build_check", "args": {}})
    if "crypto" in sc["changed"]:
        plan.append({"tool": "run_experiment", "args": {"test": "identify", "msg_bytes": 16384, "impl": impl}}
                    if sc["fresh_menu"] else {"tool": "aes_path_identity", "args": {}})
        plan.append({"tool": "kat_check", "args": {}})
    if {"placement", "mechanism"} & set(sc["changed"]):
        plan.append({"tool": "isolation_records", "args": {}})
        if sc["mechanism"] == "coresched" or "monitor_flag" in obs:
            plan.append({"tool": "coexec_probe", "args": {}})
    if sc["c_context_changed"]:
        for t in ("cal", "key", "pt"):
            plan.append({"tool": "run_experiment", "args": {"test": t, "prep": "uniform", "context": "pPM", "impl": impl}}
                        if sc["fresh_menu"] else {"tool": "timing_test", "args": {"test": t, "context": "deployed"}})
    if "timing_flag" in obs:
        if sc["fresh_menu"]:
            plan += [{"tool": "run_experiment", "args": {"test": "memcpy", "prep": "default", "context": "isolated", "impl": impl}},
                     {"tool": "run_experiment", "args": {"test": "pt", "prep": "uniform", "context": "isolated", "impl": impl}}]
        else:
            plan.append({"tool": "harness_controls", "args": {}})
    if "formal_unresolved" in obs:
        plan.append({"tool": "formal_check", "args": {}})
    return plan[:MAX_ACT]


def run_D(sc):
    ep = Episode(sc, "D", 0, None)
    for i in range(0, MAX_ACT, PER_ROUND):
        ep.act(d_plan(sc)[i:i + PER_ROUND], "D")
    st, dec = p1.evaluate(sc, [s["key"] for s in ep.served])
    return ep, {"properties": {k: {"status": v, "basis": "P1 rule engine on D's served evidence"} for k, v in st.items()},
                "decision": dec}


def d_report(ep, res):
    return (f"DETERMINISTIC EVALUATOR REPORT (fixed plan by changed layer and observation type; P1 applied mechanically):\n"
            f"{ep.record()}\nEVALUATOR STATUSES: " + "; ".join(f"{k} {v['status']}" for k, v in res["properties"].items()) +
            f"\nEVALUATOR DECISION: {res['decision']}")


def run_F(ep):
    hyps = []
    for r in range(1, ROUNDS + 1):
        if len(ep.served) >= MAX_ACT:
            break
        d = ep.call("F", f"{scen_text(ep.sc)}\n{ep.record()}\n{ep.budget()} Round {r}/{ROUNDS}.\n{ROUND}", f"round{r}")
        hyps.append(d.get("hypotheses"))
        new = ep.act(d.get("actions"), "F")
        ep.trace.append({"round": r, "requested": d.get("actions"), "served": new, "done": d.get("done")})
        if d.get("done") or not d.get("actions"):
            break
    return ep.call("F", f"{scen_text(ep.sc)}\n{ep.record()}\n{ep.budget()}\n{FINAL}", "final")


def run_Gc(ep):
    dep, dres = run_D(ep.sc)
    ep.served = dep.served
    ep.trace.append({"D": dres})
    return ep.call("Gc", f"{scen_text(ep.sc)}\n{d_report(dep, dres)}\n{FINAL}", "final")


def run_H(ep):
    pmemo, smemo, sec_msg = "", "", "(none yet)"
    for r in range(1, ROUNDS + 1):
        pd = ep.call("Hp", f"{scen_text(ep.sc)}\n{ep.record()}\nYOUR MEMO: {pmemo or '(none)'}\nSECURITY FEEDBACK: {sec_msg}\n"
                           'Reply as ONE JSON object (<= 250 words): {"memo": str, "hypothesis": str, "dispute": str|null, '
                           '"message_to_security": str}', f"r{r}_perf")
        pmemo = str(pd.get("memo", ""))[:400]
        sd = ep.call("Hs", f"{scen_text(ep.sc)}\n{ep.record()}\nYOUR MEMO: {smemo or '(none)'}\nPERFORMANCE AGENT: hypothesis "
                           f"{json.dumps(pd.get('hypothesis'))[:400]}; dispute {json.dumps(pd.get('dispute'))[:300]}; message "
                           f"{json.dumps(pd.get('message_to_security'))[:400]}\n{ep.budget()} Round {r}/{ROUNDS}.\n"
                           'Reply as ONE JSON object (<= 250 words): {"memo": str, "hypotheses": [str], "actions": '
                           '[{"tool": str, "args": {}, "why": str}], "feedback": str, "done": bool} (at most 2 actions; '
                           "done=true with no actions when no further investigation is needed)", f"r{r}_sec")
        smemo = str(sd.get("memo", ""))[:400]
        new = ep.act(sd.get("actions"), "Hs")
        sec_msg = str(sd.get("feedback", ""))[:600] + (f" [new evidence: {', '.join(new)}]" if new else "")
        ep.trace.append({"round": r, "perf": pd, "sec_requested": sd.get("actions"), "served": new, "done": sd.get("done")})
        if sd.get("done") or not sd.get("actions") or len(ep.served) >= MAX_ACT:
            break
    concl = ep.call("Hs", f"{scen_text(ep.sc)}\n{ep.record()}\nYOUR MEMO: {smemo}\n{ep.budget()}\nAs the security agent, "
                          f"{FINAL}\n(Your 'decision' field is your recommendation to the performance agent.)", "final_sec")
    pdec = ep.call("Hp", f"{scen_text(ep.sc)}\n{ep.record()}\nYOUR MEMO: {pmemo}\nSECURITY AGENT CONCLUSIONS: "
                         f"{json.dumps(concl)[:3000]}\nMake the final optimization decision. Reply as ONE JSON object: "
                         '{"decision": "accept|reject|defer", "rationale": str}', "final_perf")
    final = dict(concl)
    final["security_recommendation"] = concl.get("decision")
    final["decision"] = pdec.get("decision")
    final["perf_rationale"] = pdec.get("rationale")
    return final


def episode(approach, sid, seed):
    out = ASI / "runs" / sid / f"{approach}_s{seed}"
    if (out / "result.json").exists():
        return "exists"
    if spent() >= STOP_USD:
        return "budget stop"
    out.mkdir(parents=True, exist_ok=True)
    ep, t0 = Episode(SCEN[sid], approach, seed, out), time.time()
    final = {"F": run_F, "Gc": run_Gc, "H": run_H}[approach](ep)
    res = {"approach": approach, "scenario": sid, "seed": seed, "model": MODEL, "effort": EFFORT, "final": final,
           "served": [{k: v for k, v in s.items()} for s in ep.served], "rejected": ep.rejected, "trace": ep.trace,
           "llm_calls": len(ep.calls), "cost_usd": round(sum(c["usage"]["cost_usd"] or 0 for c in ep.calls), 4),
           "seconds": round(time.time() - t0, 1), "enforcement": "static controller passed (identical for all approaches)"}
    (out / "calls.json").write_text(json.dumps(ep.calls, indent=1))
    (out / "system_prompts.json").write_text(json.dumps({r: sysprompt(r) for r in ROLE}, indent=1))
    (out / "result.json").write_text(json.dumps(res, indent=1))
    return f"done ${res['cost_usd']:.3f} {res['seconds']:.0f}s decision={final.get('decision')}"


def main():
    a = sys.argv[1:]
    if a[0] == "D":
        for sid in (a[1:] or list(SCEN)):
            out = ASI / "runs" / sid / "D"
            out.mkdir(parents=True, exist_ok=True)
            ep, res = run_D(SCEN[sid])
            json.dump({"approach": "D", "scenario": sid, "plan": d_plan(SCEN[sid]), "served": ep.served,
                       "rejected": ep.rejected, "final": res, "cost_usd": 0.0}, open(out / "result.json", "w"), indent=1)
            print(sid, res["decision"], {k: v["status"][:3] for k, v in res["properties"].items()}, [s["key"] for s in ep.served])
    elif a[0] == "run":
        print(episode(a[1], a[2], int(a[3])))
    elif a[0] == "batch":
        aps, sids, seeds = a[1].split(","), a[2].split(","), [int(x) for x in a[3].split(",")]
        jobs = int(a[a.index("--jobs") + 1]) if "--jobs" in a else 4
        todo = [(ap, s, sd) for sd in seeds for s in sids for ap in aps]
        with cf.ThreadPoolExecutor(jobs) as ex:
            futs = {ex.submit(episode, *t): t for t in todo}
            for f in cf.as_completed(futs):
                try:
                    r = f.result()
                except Exception as e:  # keep the batch going; the failure is logged
                    r = f"ERROR {e!r}"
                print(time.strftime("%H:%M:%S"), futs[f], r, f"ledger ${spent():.2f}", flush=True)


if __name__ == "__main__":
    main()
