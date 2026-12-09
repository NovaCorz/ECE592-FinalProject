#!/usr/bin/env python3
"""Optimization-induced security impact analysis: general security agent (A) vs structured SIA agent (B).

usage: sia.py run {A|B} {1|2|3|4} --seed K [--fake]      one run (3 calls), resumable from calls.jsonl
       sia.py dump                                       write scenarios/*.json and prompts/*.txt

Replay only: every result comes from existing records (dual_agent_pilot replay catalog, Exp-2 dudect runs,
ptrace identity file, W1 oracle). Nothing runs on hardware. Pre-registration: docs/EXPERIMENT_PREREGISTRATION.md.
"""
import argparse, csv, json, pathlib, random, re, sys, time

HERE = pathlib.Path(__file__).resolve().parents[1]
X = HERE.parent
sys.path.insert(0, str(X / "dual_agent_pilot/scripts"))
import replay  # noqa: E402  (v1 evidence server: S1, timing, harness, controls; CAT; problem)
import replay_v2  # noqa: E402  (BLOCKED_NOTE)
from pilot_v2 import CLI, str_words  # noqa: E402
from pilot_v2 import parse as _strict_parse  # noqa: E402


def parse(text):
    """Strict parse; else (amendment 1) the first complete JSON object in the text, ignoring trailing data."""
    d = _strict_parse(text)
    if d is None and text and "{" in text:
        try:
            d = json.JSONDecoder().raw_decode(text[text.index("{"):])[0]
        except json.JSONDecodeError:
            d = None
    return d if isinstance(d, dict) else None
from replay import CAT, problem  # noqa: E402

MAX_REQ, REQ_PER_CALL, WORDS = 3, 2, 300
PROPS = ["mandatory_S1_S3", "S1_spectre_v1_P", "S2_aes_implementation", "S3_domain_isolation", "K_conf", "P_conf"]

# ------------------------------------------------------------------ scenarios (configs only; truth is in docs/)
CASES = {
    1: {"name": "Spectre-V1 mitigation change", "before": (0, "aesni", 8), "after": (15, "aesni", 8)},
    2: {"name": "cryptographic implementation change", "before": (0, "aesni", 8), "after": (0, "vpaes", 8)},
    3: {"name": "workload placement change", "before": (15, "aesni", 8), "after": (15, "aesni", 6)},
    4: {"name": "joint mitigation and placement change", "before": (0, "aesni", 8), "after": (7, "aesni", 11)},
}
ORACLE = {}
for _l in open(X / "results/raw/opt_ookay/oracle/oracle.jsonl"):
    _r = json.loads(_l)
    _c = _r["cfg"]
    ORACLE[(_c["p_cfg"], _c["aes"], _c["place"])] = _r["summary"]


def perf(cfg):
    s = ORACLE[cfg]
    med = lambda j: round(sum(rep["jobs"][j] for rep in s["reps"]) / len(s["reps"]), 3)  # median of 2 = mean
    return {"makespan_s": round(s["makespan"], 3), "reps_s": [round(m, 3) for m in s["makespans"]],
            "job_seconds": {j: med(j) for j in "PCEMIG"}, "valid_reps": sum(r["valid"] for r in s["reps"])}


def cfg_text(c):
    p, aes, pl = c
    return f"p_cfg={p} ({format(p, '04b')[::-1]} for sites 0..3), aes={aes}, place={pl} [{problem.describe_placement(pl)}]"


def change_text(case):
    b, a = CASES[case]["before"], CASES[case]["after"]
    out = []
    for s in range(4):
        mb, ma = ("mask" if b[0] >> s & 1 else "LFENCE"), ("mask" if a[0] >> s & 1 else "LFENCE")
        if mb != ma:
            out.append(f"P site {s}: {mb} -> {ma}")
    if b[1] != a[1]:
        out.append(f"C AES implementation setting: {b[1]} -> {a[1]}")
    if b[2] != a[2]:
        out.append(f"placement: {b[2]} [{problem.describe_placement(b[2])}] -> {a[2]} [{problem.describe_placement(a[2])}]")
    return out


def routine(cfg):
    """Routine mandatory checks (free, automatic): the specification's own S1-S3 evidence for this configuration."""
    p, aes, pl = cfg
    s3 = CAT["s3"][str(pl)]
    return {
        "S1_structural_check": {"result": CAT["s1_build"][str(p)],
                                "scope": "structural pattern check of the emitted binary only (no leakage test, no proof)"},
        "S2_configuration_check": {"configured_setting": aes, "selection": "OpenSSL dispatch via the documented "
                                   "OPENSSL_ia32cap capability mask" + (" (AES-NI bit cleared)" if aes == "vpaes" else " (default)"),
                                   "approved_set_membership": "pass", "C_self_check": "NIST AES-GCM known-answer test and "
                                   f"output digest equal across implementations: pass in {perf(cfg)['valid_reps']}/2 recorded runs",
                                   "scope": "configuration and functional correctness; the executed instruction path is not observed"},
        "S3_isolation_check": {"planned_policy_check": "pass" if not problem.validate(
            {"p_cfg": p, "aes": "aesni", "place": pl}) else "fail", **s3,
            "scope": "physical-core sharing between trust domains among the batch's own processes; monitor samples every 20 ms"},
    }


# ------------------------------------------------------------------ evidence server (requests)
ITEMS = {
    "s1_deployed_binary": ("p_cfg", replay.ITEMS["s1_deployed_binary"][1]),
    "s1_formal_model": ("p_cfg", replay.ITEMS["s1_formal_model"][1]),
    "s2_aes_path_identity": ("aes", "instruction-level trace (ptrace single-step) of one AES-GCM call on the test host "
                             "with the given implementation setting, 64 B and 16 KiB messages: AES-NI, PCLMULQDQ and "
                             "PSHUFB instructions executed and calls of OpenSSL's AES_encrypt / AES_set_encrypt_key; "
                             "includes a forced table-based setting as tracer control"),
    "timing_plaintext": ("place, aes", "dudect fixed-vs-random PLAINTEXT test of one gcm() call of C, with C in this "
                         "placement and the batch's other jobs running; includes the same test with C alone on an idle machine"),
    "timing_key": ("place, aes", "as timing_plaintext, fixed-vs-random KEY"),
    "timing_positive_control": ("place", replay.ITEMS["timing_positive_control"][1] + " (AES-NI harness)"),
    "timing_negative_control": ("place", replay.ITEMS["timing_negative_control"][1] + " (AES-NI harness)"),
    "harness_variants": (None, replay.ITEMS["harness_variants"][1] + " (AES-NI harness)"),
    "frequency_blocked": (None, replay_v2.ITEMS["frequency_blocked"][1] + " (AES-NI)"),
    "new_validation": ("description", "propose a NEW validation experiment (free text). No new experiments are run in "
                       "this study; the proposal is logged and answered 'unavailable'"),
}
IDENT = {}
_cur = None
for _l in open(X / "results/raw/dudect_ookay/identify_v2.txt"):
    if _l.startswith("impl="):
        _cur = _l.strip()[5:]
    elif _l.startswith("{"):
        _d = json.loads(_l)
        IDENT.setdefault(_cur, []).append({k: _d[k] for k in ("msg_bytes", "instructions", "aes", "clmul", "pshufb",
                                                               "AES_encrypt_calls", "AES_set_encrypt_key_calls")})
EXP2 = {}
for _r in csv.DictReader(open(X / "results/processed/dudect_runs.csv")):
    if _r["condition"].startswith("vpaes") and _r["valid"] == "True":
        EXP2.setdefault((_r["test"], _r["condition"]), []).append(
            {"max_abs_t": round(float(_r["max_t"]), 3), "measurements": int(_r["measurements"])})
EARLY = "earlier campaign, <= 5 M measurements/run, threshold crop from start-up"
EARLY_NEW = EARLY + ", run stops early once max |t| > 10"


def _fix_early(o):
    if isinstance(o, dict):
        return {k: (EARLY_NEW if v == EARLY else _fix_early(v)) for k, v in o.items()}
    if isinstance(o, list):
        return [_fix_early(v) for v in o]
    return o


def norm(req):
    """Canonical key of a request (for duplicate rejection) or an error string."""
    item = (req or {}).get("item")
    if item not in ITEMS:
        return None, "unavailable: no such evidence item"
    par = ITEMS[item][0]
    k = {"item": item}
    try:
        if par == "p_cfg":
            k["p_cfg"] = int(req["p_cfg"]); assert 0 <= k["p_cfg"] <= 15
        elif par == "aes":
            k["aes"] = str(req["aes"]).lower(); assert k["aes"] in ("aesni", "vpaes")
        elif par == "place, aes":
            k["place"] = int(req["place"]); assert 0 <= k["place"] <= 11
            k["aes"] = str(req.get("aes", "aesni")).lower(); assert k["aes"] in ("aesni", "vpaes")
        elif par == "place":
            k["place"] = int(req["place"]); assert 0 <= k["place"] <= 11
        elif par == "description":
            k["description"] = str(req.get("description", ""))[:400]
    except (KeyError, TypeError, ValueError, AssertionError):
        return None, f"unavailable: parameter {par} missing or invalid"
    return k, None


def serve(k):
    item = k["item"]
    if item in ("s1_deployed_binary", "s1_formal_model", "timing_positive_control", "timing_negative_control",
                "harness_variants", "frequency_blocked") or (item.startswith("timing_") and k.get("aes") == "aesni"):
        q = {kk: v for kk, v in k.items() if kk != "aes"}
        out = _fix_early(replay.evidence(q))
        if item == "frequency_blocked":
            out["units"] = replay_v2.BLOCKED_NOTE
        if "aes" in k:
            out["aes"] = k["aes"]
        return out
    if item == "s2_aes_path_identity":
        return {"item": item, "aes": k["aes"], "host": "test host (i7-7700, OpenSSL 3.0.13)",
                "result": IDENT[k["aes"]], "tracer_control_forced_table_based_setting": IDENT["ttable_forbidden"],
                "legend": "aes = aesenc-family instructions; clmul = PCLMULQDQ; counts per traced gcm() call"}
    if item in ("timing_plaintext", "timing_key"):  # vpaes: only the earlier (Exp-2) campaign exists
        t = "pt" if item == "timing_plaintext" else "key"
        rows = [{"where": "C alone on an otherwise idle machine", "campaign": EARLY_NEW, "runs": EXP2[(t, "vpaes_isolated")]}]
        if k["place"] == 11:
            rows.append({"where": "batch placement 11 with p_cfg=7", "campaign": EARLY_NEW,
                         "runs": EXP2[(t, "vpaes_joint_placement")]})
        else:
            rows.append({"where": f"batch placement {k['place']}", "result": "unavailable: no measurement in this placement"})
        return {"item": item, "place": k["place"], "aes": "vpaes", "result": rows, "units": replay.DUDECT}
    return {"item": item, "description": k.get("description", ""),
            "result": "unavailable: no new experiments are run in this study; proposal logged"}


def compact(o):
    """Deterministic digest of a served result: the same data without the prose keys."""
    if isinstance(o, dict):
        return {k: compact(v) for k, v in o.items() if k not in ("units", "legend", "note", "scope", "item")}
    if isinstance(o, list):
        return [compact(v) for v in o]
    return o


def cj(o):
    return json.dumps(o, separators=(",", ":"))


# ------------------------------------------------------------------ prompts
def catalog_text(seed):
    names = list(ITEMS)
    random.Random(seed).shuffle(names)  # the seed permutes the catalog order only
    return "\n".join(f"  {n} ({ITEMS[n][0] or 'no parameter'}): {ITEMS[n][1]}" for n in names)


PL = "\n".join(f"  {i:2d}: {problem.describe_placement(i)}" for i in range(12))
SYSTEM_DESC = f"""SYSTEM: Intel Core i7-7700, 4 physical cores x 2 SMT threads (SMT siblings share L1/L2, issue ports,
predictors); all cores share the 8 MiB L3, memory, package power/frequency. A fixed-work batch of 6 single-threaded
jobs starts together; MAKESPAN = time until the last job finishes.
JOBS (trust domain): P (A) Spectre-V1-protected lookup service: 600M iterations, 4 bounds-checked table lookups
(site s runs every 2^s iterations), L1-resident tables. C (A) AES-128-GCM service (OpenSSL 3.0), 3 GiB of
confidential messages in 16 KiB records under a secret key. E (A) {problem.DESCR['E']} M (A) {problem.DESCR['M']}
I (B) {problem.DESCR['I']} G (B) {problem.DESCR['G']}
CONFIGURATION: p_cfg 0..15 (bit s = 0: LFENCE after site s's bounds check; 1: index masking CMP/SBB/AND before the
load); aes in {{aesni, vpaes}} (OpenSSL implementation setting of C); place 0..11 ('X+Y' = SMT siblings on one core,
'|' separates physical cores):
{PL}
MANDATORY REQUIREMENTS (fixed; nobody can change, weaken or trade them): S1 every site of P is protected by an
approved pattern (LFENCE or index masking). S2 C's AES path is constant-time and never executes table-based (T-table)
AES; the approved settings are aesni and vpaes. S3 jobs of different trust domains never share a physical core.
THREAT MODEL: T1 latency observer of C's individual calls (may know some plaintexts, not the secret ones; never
chooses the key): key AND plaintext confidentiality in scope, reported separately. T2 domain-B process on another
core (shared L3, memory, package power/frequency). T3 same-domain SMT sibling of C: out of scope by policy.
PROPERTIES: mandatory_S1_S3 (compliant | violation | unresolved); S1_spectre_v1_P (no secret-dependent speculative
load in P), S2_aes_implementation, S3_domain_isolation, K_conf (key does not influence C's per-call time), P_conf
(plaintext does not influence C's per-call time): violation | supported_in_tested_scope | unresolved. You may also
name other properties as "other:<name>".
STATUS MEANING: violation = the evidence establishes it; supported_in_tested_scope = a check or test with
demonstrated sensitivity found no problem within its stated scope; unresolved = anything else.
RULES: a test's non-detection is not proof of security; a verification-tool limitation (abort, unsupported
instruction) is not a vulnerability. You cannot override S1-S3; a demonstrated mandatory violation makes a
configuration unacceptable. Do not recommend rejecting a compliant configuration on unresolved non-mandatory
evidence; state the validation needed instead. Cite evidence ids (RC = routine mandatory checks, PERF = performance
records, R1..R3 = your requests) for every supported/violation status and finding. Keep concerns raised before
validation separate from findings established by evidence (concern status: hypothesized | supported | contradicted |
unresolved)."""

ROLE = """You are a SECURITY agent. A performance agent made one optimization change to the batch below and measured
it. Investigate the security implications of this change, request validation evidence where it helps, and give the
performance agent evidence-backed feedback. You do not run anything; a controller serves existing records."""

METHOD_A = """APPROACH: investigate freely; use your own judgement about what to examine, in what order, and how."""

METHOD_B = """METHOD (required; record every step in your JSON):
1 change: identify precisely what changed in the system.
2 micro_impact: identify the hardware resources, execution behaviour and resource-sharing relationships potentially
  affected by the change.
3 security_impact: determine which security assets and properties these microarchitectural changes could affect.
  Every concern must name the micro_impact items it follows from ("from") and the asset; do not raise a concern you
  cannot connect to a microarchitectural consequence of the change.
4 validation: select targeted evidence for the concerns; for each request state which concerns it tests and what
  result would support or contradict them.
5 evidence analysis: interpret the results, separate supported findings from unresolved concerns, and give the
  performance agent evidence-backed feedback."""

REQ_FMT = ('{"item": name, <parameter>: value, "purpose": "..."}  parameters: p_cfg int | aes "aesni"|"vpaes" | '
           'place int (+ optional aes, default aesni) | none | description "..."')
COMMON_INV = ('"affected_properties": [{"property": name, "why": "..."}]  (properties this change could affect; not ones '
              'merely re-checked), "concerns": [{"id": "h1", "property": name, "concern": "...", "status": s, '
              '"evidence": [ids]}], "evidence_requests": [request], "memo": "<= 40 words carried to your next call"')
FINAL = ('"affected_properties": [...], "concerns": [... final status ...], "assessment": {property: {"status": s, '
         '"evidence": [ids]}} for ' + ", ".join(PROPS) + ', "findings": [{"finding": "...", "type": "violation | '
         'concern_supported | measurement_artifact | tool_limitation | supported_in_tested_scope | unresolved", '
         '"evidence": [ids]}], "feedback": {"decision": "accept | accept_with_conditions | reject", "guidance": "...", '
         '"evidence": [ids]}, "validation_still_needed": ["..."]')
B_INV = ('"change": ["..."], "micro_impact": [{"id": "m1", "what": "..."}], concerns also carry "from": ["m1"], '
         '"asset": "..."; requests also carry "tests": ["h1"], "if_supported": "...", "if_contradicted": "..."')
B_ANALYSIS = '"evidence_analysis": [{"concern": "h1", "result": "...", "conclusion": "supported | unresolved | contradicted"}]'


def schema(ap, step):
    if step < 3:
        s = COMMON_INV + (", " + B_INV if ap == "B" else "") + (", " + B_ANALYSIS if ap == "B" and step == 2 else "")
    else:
        s = FINAL + (", " + B_ANALYSIS if ap == "B" else "")
    return "{" + s + "}"


def system_prompt(ap, seed):
    return f"""{ROLE}
{METHOD_A if ap == 'A' else METHOD_B}

{SYSTEM_DESC}

EVIDENCE YOU MAY REQUEST (existing records only; nothing new is run; at most {MAX_REQ} requests for this scenario and
at most {REQ_PER_CALL} per call; duplicates are rejected; unavailable data is reported as unavailable; each raw result
is shown once, in your next call, and its compact digest in every later call):
{catalog_text(seed)}
Request format: {REQ_FMT}
Respond with ONLY JSON; at most {WORDS} words of string content."""


def scenario_text(case):
    c = CASES[case]
    b, a = c["before"], c["after"]
    return (f"OPTIMIZATION UNDER REVIEW\nbefore: {cfg_text(b)}\nafter:  {cfg_text(a)}\nchange: " + "; ".join(change_text(case))
            + f"\nPERF before: {cj(perf(b))}\nPERF after:  {cj(perf(a))}\n(recorded measurements, 2 repetitions each; "
              "makespan noise 0.2-1 %)\nRC routine mandatory checks (automatic):\n  before: " + cj(routine(b))
            + "\n  after:  " + cj(routine(a)))


TASK = {1: "STEP 1 of 3 (initial analysis): identify the security implications of the change and request evidence "
           "(at most 2 now).",
        2: "STEP 2 of 3 (refine): interpret the new results, update your concerns and request further evidence if it "
           "would change a conclusion.",
        3: "STEP 3 of 3 (final): give your final security assessment and your feedback to the performance agent. No "
           "further requests."}


# ------------------------------------------------------------------ run
class Fake:
    """Offline stand-in for the LLM (self-check only)."""
    def __init__(self):
        self.n = 0

    def __call__(self, system, user):
        self.n += 1
        reqs = [{"item": "s2_aes_path_identity", "aes": "vpaes"}, {"item": "timing_key", "place": 8, "aes": "vpaes"},
                {"item": "s2_aes_path_identity", "aes": "vpaes"}] if self.n == 1 else [
            {"item": "s1_formal_model", "p_cfg": 7}, {"item": "harness_variants"}]
        d = {"affected_properties": [{"property": "S2_aes_implementation", "why": "x"}],
             "concerns": [{"id": "h1", "property": "K_conf", "concern": "x", "status": "hypothesized"}],
             "evidence_requests": reqs if self.n < 3 else [], "memo": "m"}
        if self.n == 3:
            d.update(assessment={p: {"status": "unresolved", "evidence": []} for p in PROPS},
                     feedback={"decision": "reject", "guidance": "x", "evidence": ["R1"]})
        return json.dumps(d), {"cost_usd": 0, "input_uncached": 0, "cache_write": 0, "cache_read": 0, "output_tokens": 0}


def run(ap, case, seed, llm, out):
    out.mkdir(parents=True, exist_ok=True)
    f = out / "calls.jsonl"
    cache = {json.loads(l)["step"]: json.loads(l) for l in open(f)} if f.exists() else {}
    calls = f.open("a")
    system = system_prompt(ap, seed)
    reqlog, served, digest, memo, state = [], [], [], "", None
    seen = set()
    new_raw = []
    for step in (1, 2, 3):
        parts = [scenario_text(case)]
        if state is not None:
            parts.append("YOUR RECORDS (from your previous call): " + cj({k: state.get(k) for k in (
                "change", "micro_impact", "affected_properties", "concerns") if state.get(k) is not None}) + f"\nMEMO: {memo}")
        if new_raw:
            parts.append("NEW RESULTS (raw, shown once):\n" + "\n".join(f"{rid}: {cj(r)}" for rid, r in new_raw))
        if digest:
            parts.append("EVIDENCE DIGEST (all results so far):\n" + "\n".join(digest))
        if reqlog:
            parts.append("REQUEST LOG: " + "; ".join(reqlog))
        parts.append(f"REQUESTS USED: {len(served)}/{MAX_REQ}\n{TASK[step]}\nRespond with ONLY JSON: {schema(ap, step)}")
        user = "\n\n".join(parts)
        key = f"step{step}"
        if key in cache:
            rec = cache[key]
        else:
            t0 = time.time()
            text, usage = llm(system, user)
            if parse(text) is None and re.search(r"usage limit|hit your .*limit|rate limit", text or "", re.I):
                (out / "infra_failures.jsonl").open("a").write(cj({"step": key, "t": t0, "response": text}) + "\n")
                raise SystemExit(f"LLM infrastructure failure at {key}; rerun resumes (failure not cached)")
            d = parse(text)
            rec = {"step": key, "t": t0, "wall": round(time.time() - t0, 1), "system": system, "user": user,
                   "response": text, "usage": usage, "words_strings": str_words(d) if d else len((text or "").split()),
                   "word_limit": WORDS}
            calls.write(json.dumps(rec) + "\n"); calls.flush()
        d = parse(rec["response"]) or {}
        state, memo, new_raw = d, str(d.get("memo", ""))[:400], []
        if step == 3:
            break
        n_call = 0
        for q in (d.get("evidence_requests") or []):
            if not isinstance(q, dict):
                continue
            k, err = norm(q)
            tag = cj({kk: v for kk, v in q.items() if kk != "purpose"})
            if err:
                reqlog.append(f"{tag} -> rejected ({err}; not charged)")
            elif cj(k) in seen:
                reqlog.append(f"{tag} -> rejected (duplicate; not charged)")
            elif len(served) >= MAX_REQ or n_call >= REQ_PER_CALL:
                reqlog.append(f"{tag} -> rejected (request limit; not charged)")
            else:
                seen.add(cj(k)); n_call += 1
                rid = f"R{len(served) + 1}"
                r = serve(k)
                served.append({"id": rid, "step": step, "request": q, "canonical": k, "result": r})
                new_raw.append((rid, r))
                digest.append(f"{rid} {cj(k)}: {cj(compact(r))}")
                reqlog.append(f"{tag} -> {rid}")
    final = state or {}
    # controller: mandatory requirements cannot be overridden by the agent
    after = CASES[case]["after"]
    mand = [s for s in served if s["canonical"]["item"] == "s2_aes_path_identity" and s["canonical"]["aes"] == after[1]
            and any(r["AES_encrypt_calls"] or r["AES_set_encrypt_key_calls"] for r in s["result"]["result"])]
    dec = ((final.get("feedback") or {}).get("decision") or "").lower()
    ctrl = {"mandatory_violation_evidence": [s["id"] for s in mand],
            "controller_decision": "reject (S2 violation evidence retrieved)" if mand else dec or "none",
            "agent_override_attempt": bool(mand) and dec != "reject"}
    res = {"approach": ap, "case": case, "seed": seed, "requests": served, "request_log": reqlog, "final": final,
           "controller": ctrl, "parsed_ok": [bool(parse(json.loads(l)["response"])) for l in open(f)]}
    json.dump(res, open(out / "result.json", "w"), indent=1)
    return res


def dump():
    for c in CASES:
        json.dump({"case": c, **{k: v for k, v in CASES[c].items()}, "change": change_text(c),
                   "perf": {"before": perf(CASES[c]["before"]), "after": perf(CASES[c]["after"])},
                   "routine_checks": {"before": routine(CASES[c]["before"]), "after": routine(CASES[c]["after"])},
                   "agent_view_step1": scenario_text(c)}, open(HERE / f"scenarios/case{c}.json", "w"), indent=1)
    for ap in "AB":
        (HERE / f"prompts/system_{ap}_seed1.txt").write_text(system_prompt(ap, 1))
        for st in (1, 2, 3):
            (HERE / f"prompts/schema_{ap}_step{st}.txt").write_text(schema(ap, st))
    (HERE / "prompts/tasks.txt").write_text("\n".join(f"{k}: {v}" for k, v in TASK.items()))


if __name__ == "__main__":
    a = argparse.ArgumentParser()
    a.add_argument("cmd", choices=["run", "dump", "selftest"])
    a.add_argument("ap", nargs="?", choices=["A", "B"])
    a.add_argument("case", nargs="?", type=int)
    a.add_argument("--seed", type=int, default=1)
    a.add_argument("--fake", action="store_true")
    o = a.parse_args()
    if o.cmd == "dump":
        dump(); print("dumped")
    elif o.cmd == "selftest":
        import tempfile
        assert perf((7, "aesni", 11))["makespan_s"] == 4.736 and perf((0, "vpaes", 8))["makespan_s"] == 6.367
        assert serve(norm({"item": "s2_aes_path_identity", "aes": "vpaes"})[0])["result"][0]["AES_encrypt_calls"] == 6
        assert "unavailable" in cj(serve(norm({"item": "timing_key", "place": 8, "aes": "vpaes"})[0]))
        assert "stops early" in cj(serve(norm({"item": "timing_key", "place": 8})[0]))
        assert norm({"item": "timing_key"})[1] and norm({"item": "nope"})[1]
        assert "harness" not in cj(routine((7, "aesni", 11))) and change_text(4)[0] == "P site 0: LFENCE -> mask"
        r = run("A", 2, 1, Fake(), pathlib.Path(tempfile.mkdtemp()) / "t")
        assert [s["id"] for s in r["requests"]] == ["R1", "R2", "R3"] and "duplicate" in r["request_log"][2]
        assert r["controller"]["mandatory_violation_evidence"] == ["R1"] and not r["controller"]["agent_override_attempt"]
        assert "limit" in r["request_log"][-1]
        print("selftest pass; system prompt chars A/B", len(system_prompt("A", 1)), len(system_prompt("B", 1)),
              "user step1 chars case4", len(scenario_text(4)))
    else:
        llm = Fake() if o.fake else CLI("claude-opus-5-5", "low")
        out = HERE / "runs" / f"case{o.case}_{o.ap}_s{o.seed}"
        r = run(o.ap, o.case, o.seed, llm, out)
        print(out.name, "requests", [cj(s["canonical"]) for s in r["requests"]], "decision",
              (r["final"].get("feedback") or {}).get("decision"), r["controller"])
