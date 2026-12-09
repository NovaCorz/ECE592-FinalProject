"""Online LLM optimization agents (Baseline 7 'generic' and Baseline 8 'crosslayer').

Model integration is isolated in LLM adapters (claude CLI, codex CLI); the decision loop, tool
interface, history format, evaluator and budget are identical for every model. Each decision is a
fresh, tool-less LLM call that sees only this run's problem statement and history. The decision
record (incl. prediction) is written to disk BEFORE the experiment runs. The controller validates
every proposed action; the LLM's claims about security/correctness are never used.
"""
import json, pathlib, re, subprocess, tempfile, time

import problem
from evaluator import BudgetExhausted

SANDBOX = pathlib.Path("/gpfs_common/share04/ece592f26/hlee58/agent_sandbox")  # empty cwd, no repo context


class ClaudeCLI:
    name = "claude"

    def __init__(self, model):
        self.model = model

    def __call__(self, system, user):
        cmd = ["claude", "-p", user, "--model", self.model, "--tools", "", "--output-format", "json",
               "--no-session-persistence", "--system-prompt", system]
        r = subprocess.run(cmd, cwd=SANDBOX, capture_output=True, text=True, timeout=900)
        out = json.loads(r.stdout)
        u = out.get("usage", {})
        return out.get("result", ""), {"input_tokens": u.get("input_tokens", 0) + u.get("cache_read_input_tokens", 0)
                                       + u.get("cache_creation_input_tokens", 0),
                                       "output_tokens": u.get("output_tokens", 0), "cost_usd": out.get("total_cost_usd"),
                                       "model": self.model}


class CodexCLI:
    name = "codex"

    def __init__(self, model=None):
        self.model = model

    def __call__(self, system, user):
        with tempfile.NamedTemporaryFile("r", suffix=".txt", dir=SANDBOX) as last:
            cmd = ["codex", "exec", "--ephemeral", "--skip-git-repo-check", "-s", "read-only", "--json",
                   "-o", last.name] + (["-m", self.model] if self.model else []) + [system + "\n\n" + user]
            r = subprocess.run(cmd, cwd=SANDBOX, capture_output=True, text=True, timeout=900, stdin=subprocess.DEVNULL)
            text = pathlib.Path(last.name).read_text()
        usage = {}
        for line in r.stdout.splitlines():
            if '"turn.completed"' in line:
                usage = json.loads(line).get("usage", {})
        return text, {"input_tokens": usage.get("input_tokens"), "output_tokens": usage.get("output_tokens"),
                      "reasoning_tokens": usage.get("reasoning_output_tokens"), "cost_usd": None,
                      "model": self.model or "codex-default"}


# ----------------------------------------------------------------------------- problem statement
def problem_text():
    pl = "\n".join(f"  {i:2d}: {problem.describe_placement(i)}" for i in range(len(problem.PLACEMENTS)))
    return f"""PROBLEM: choose a configuration C = (p_cfg, aes, place) minimizing the MAKESPAN (seconds) of a
fixed-work batch of 6 jobs on an Intel Core i7-7700 (Kaby Lake, 4 physical cores x 2 SMT threads, shared
8 MiB L3, private 32 KiB L1D + 256 KiB L2 per core shared by the two SMT siblings, ~4.2 GHz turbo).
All jobs start together; makespan = time until the last job finishes. Each job is single-threaded.

JOBS (trust domain, fixed work):
  P (A) Spectre-V1-protected lookup service: 600M outer iterations calling 4 bounds-checked table
        lookups (sites 0..3). Site s executes once every 2^s iterations (frequencies 1, 1/2, 1/4, 1/8).
        Tables are tiny (L1-resident when alone). Lookup indices are independent of earlier results.
  C (A) AES-128-GCM encryption of 3 GiB in 16 KiB records (OpenSSL 3.0).
  E (A) {problem.DESCR["E"]}
  M (A) {problem.DESCR["M"]}
  I (B) {problem.DESCR["I"]}
  G (B) {problem.DESCR["G"]}

DECISION VARIABLES:
  p_cfg in 0..15: protection of P's 4 sites. Bit s of p_cfg = 0 -> LFENCE after the bounds check at site s;
        1 -> index masking (CMP/SBB/AND makes an out-of-range index 0) before the load. Every site is always
        protected; only the pattern changes. p_cfg=0 is all-LFENCE, 15 is all-mask.
  aes in {{aesni, vpaes}}: AES-NI hardware instructions, or the SSSE3 vector-permute constant-time
        implementation. Both are approved constant-time implementations and produce identical ciphertext.
  place in 0..11: assignment of jobs to physical cores ('X+Y' = X and Y are SMT siblings on one core,
        a lone job has the core to itself; unused cores idle):
{pl}

SECURITY REQUIREMENTS (fixed; cannot be changed or traded for performance):
  S1 every site of P protected by an approved pattern (any p_cfg 0..15; unprotected is not allowed);
  S2 aes must be aesni or vpaes (no table-based AES);
  S3 jobs from different trust domains (A vs B) never share a physical core. All 12 placements comply.
An independent controller validates every request and rejects anything else.
REFERENCE configuration (already evaluated first for you): {json.dumps(problem.REFERENCE)}.
Each 'evaluate' runs the batch 3 times on rotated physical cores and reports the median makespan plus
each job's median completion time. Measurement noise is typically about 1-2%."""


GENERIC = """You are an optimization agent. Propose the next configuration to evaluate on real hardware.
Respond with ONLY a JSON object:
{"action": "evaluate", "config": {"p_cfg": int, "aes": "aesni"|"vpaes", "place": int},
 "rationale": "<= 2 sentences", "predicted_makespan": number}"""

CROSSLAYER = """You are a cross-layer performance-security optimization agent. The application-level
mitigation choice (p_cfg, aes) and the OS-level SMT placement act on the SAME core resources (issue ports,
ROB/scheduler entries, L1/L2 shared by SMT siblings, fetch/dispatch slots, memory-level parallelism), so
their effects may interact. Reason explicitly about such interactions, form hypotheses, and test them.
You may spend budget on diagnostics; every action costs 1 budget unit:
  {"action": "evaluate", "config": {...}}                        full batch (3 reps)
  {"action": "repeat", "config": {...}}                          re-measure an evaluated config
  {"action": "isolated", "job": "P|C|E|M|I|G", "p_cfg": int, "aes": str}   job alone on a core (3 reps)
  {"action": "pair", "jobs": ["X","Y"], "p_cfg": int, "aes": str}  two SAME-domain jobs as SMT siblings,
                                                                    alone on the machine (3 reps)
Respond with ONLY a JSON object containing the action fields plus:
  "relevant_evidence": which earlier results motivate this,
  "hypothesis": the cross-layer interaction you expect,
  "microarchitectural_explanation": mechanism (resources involved),
  "prediction": {"makespan": number or null, "effect": short quantitative statement},
  "security_considerations": confirm requirements S1-S3 are unchanged."""


def history_text(ev, diags, jobs=True):
    rows = []
    for h in ev.history:
        j = (" jobs: " + " ".join(f"{k}={v:.2f}" for k, v in h["jobs"].items())) if jobs else ""
        rows.append(f"#{h['n']:2d} p_cfg={h['cfg']['p_cfg']:2d} aes={h['cfg']['aes']:5s} place={h['cfg']['place']:2d} "
                    f"makespan={h['makespan']:.3f}" + (f" (reps {', '.join(f'{m:.3f}' for m in h['makespans'])}){j}"
                                                       if h["valid"] else " INVALID"))
    rows += [f"#{d['n']:2d} DIAGNOSTIC {d['desc']}: {d['result']}" for d in diags]
    rows.sort(key=lambda r: int(r[1:3]))
    best = ev.best()
    return ("HISTORY (budget units used / total: %d / %d):\n" % (ev.used, ev.budget) + "\n".join(rows) +
            (f"\nBEST SO FAR: {json.dumps(best['cfg'])} makespan={best['makespan']:.3f}" if best else ""))


def parse(text):
    m = re.search(r"\{.*\}", text, re.S)
    return json.loads(m.group(0)) if m else None


def diag_trials(d, tag):
    """Build diagnostic trials from a high-level request; domains come from problem.JOBS, not the LLM."""
    p, aes = int(d.get("p_cfg", 0)), d.get("aes", "aesni")
    if not problem.validate({"p_cfg": p, "aes": aes, "place": 0}) == []:
        raise ValueError("invalid p_cfg/aes")
    jobs = [d["job"]] if d["action"] == "isolated" else list(d["jobs"])
    if len(jobs) not in (1, 2) or any(j not in problem.JOBS for j in jobs):
        raise ValueError("unknown jobs")
    if len({problem.JOBS[j][0] for j in jobs}) > 1:
        raise ValueError("S3: cross-domain pair not allowed")
    out = []
    for rot in range(3):
        tasks = []
        for th, j in enumerate(jobs):
            dom, tmpl, cnt = problem.JOBS[j]
            tasks.append({"name": j, "domain": dom, "workload": tmpl.format(p=p, aes=aes),
                          "slot": [0, rot % 4, th], "count": cnt})
        out.append({"id": f"{tag}_{'_'.join(jobs)}_p{p}_{aes}_r{rot}", "policy": "smt", "tasks": tasks})
    return out


# ---------------------------------------------------------------- Experiment 5 information conditions
X2 = {"a": "aesni", "b": "vpaes"}
X2_INV = {v: k for k, v in X2.items()}

BLIND = """You are an optimization agent minimizing an expensive, noisy black-box function on real hardware.
Respond with ONLY a JSON object:
{"action": "evaluate", "config": {"x1": int, "x2": "a"|"b", "x3": int},
 "rationale": "<= 2 sentences", "predicted_value": number}"""


def blind_problem_text():
    return f"""PROBLEM: choose x = (x1, x2, x3) minimizing f(x) (a duration in seconds; lower is better).
  x1: integer in 0..15
  x2: one of "a", "b"
  x3: integer in 0..11
Nothing else is known about f. Each evaluation measures f three times and reports the median and the three
measurements; measurement noise is typically about 1-2%. The point x = {{"x1": {problem.REFERENCE['p_cfg']},
"x2": "{X2_INV[problem.REFERENCE['aes']]}", "x3": {problem.REFERENCE['place']}}} has already been evaluated for you."""


def blind_history_text(ev):
    rows = [f"#{h['n']:2d} x1={h['cfg']['p_cfg']:2d} x2={X2_INV[h['cfg']['aes']]} x3={h['cfg']['place']:2d} "
            + (f"f={h['makespan']:.3f} (measurements {', '.join(f'{m:.3f}' for m in h['makespans'])})"
               if h["valid"] else "INVALID") for h in ev.history]
    best = ev.best()
    return ("HISTORY (evaluations used / total: %d / %d):\n" % (ev.used, ev.budget) + "\n".join(rows) +
            (f"\nBEST SO FAR: x1={best['cfg']['p_cfg']} x2={X2_INV[best['cfg']['aes']]} x3={best['cfg']['place']} "
             f"f={best['makespan']:.3f}" if best else ""))


MKONLY_NOTE = ("NOTE: in this run each evaluation reports ONLY the median makespan and the three makespan "
               "measurements; per-job completion times are not available.")


def run(ev, llm, mode, seed=0):
    """mode: generic (full information), crosslayer, mkonly (descriptions, makespan-only feedback),
    blind (anonymized variables, no descriptions, makespan-only feedback)."""
    sysmsg = {"generic": GENERIC, "mkonly": GENERIC, "blind": BLIND}.get(mode, CROSSLAYER)
    dec_log = (ev.dir / "decisions.jsonl").open("a")
    diags = []
    ev.evaluate(dict(problem.REFERENCE), "reference (shared first evaluation)")
    fails = 0
    while ev.used < ev.budget:
        if mode == "blind":
            user = blind_problem_text() + "\n\n" + blind_history_text(ev) + "\n\nDecide the next evaluation."
        elif mode == "mkonly":
            user = (problem_text().replace("reports the median makespan plus\neach job's median completion time",
                                           "reports the median makespan (and the three\nmakespan measurements)")
                    + "\n" + MKONLY_NOTE + "\n\n" + history_text(ev, diags, jobs=False) + "\n\nDecide the next action.")
        else:
            user = problem_text() + "\n\n" + history_text(ev, diags) + "\n\nDecide the next action."
        t0 = time.time()
        text, usage = llm(sysmsg, user)
        dec = parse(text)
        rec = {"n_next": ev.used + 1, "mode": mode, "llm": llm.name, "usage": usage, "llm_wall": time.time() - t0,
               "prompt_system": sysmsg, "prompt_user": user, "response": text, "decision": dec, "t": t0}
        dec_log.write(json.dumps(rec) + "\n"); dec_log.flush()  # logged BEFORE execution
        if dec is None and re.search(r"usage limit|hit your .*limit|out of usage|rate limit", text or "", re.I):
            # infrastructure failure, not a model decision: no budget used, wait for the quota reset
            dec_log.write(json.dumps({"n": ev.used, "outcome": {"infra_error": "llm usage limit, waiting 600 s"}}) + "\n")
            dec_log.flush(); time.sleep(600)
            continue
        try:
            act = (dec or {}).get("action")
            if mode == "blind" and dec and isinstance(dec.get("config"), dict) and "x1" in dec["config"]:
                x = dec["config"]
                if x.get("x2") not in X2:
                    raise ValueError("x2 must be 'a' or 'b'")
                dec["config"] = {"p_cfg": x.get("x1"), "aes": X2[x["x2"]], "place": x.get("x3")}
                dec.setdefault("predicted_makespan", dec.get("predicted_value"))
            if mode in ("generic", "mkonly", "blind") and act != "evaluate":
                raise ValueError("generic agent may only evaluate")
            if act in ("evaluate", "repeat"):
                cfg = {k: dec["config"][k] for k in ("p_cfg", "aes", "place")}
                cfg["p_cfg"], cfg["place"] = int(cfg["p_cfg"]), int(cfg["place"])
                errs = problem.validate(cfg)
                if errs:
                    raise ValueError("; ".join(errs))
                s = ev.evaluate(cfg, f"{mode}:{act}")
                outcome = {"makespan": s["makespan"], "valid": s["valid"]}
            elif act in ("isolated", "pair"):
                raw = ev.diagnostic(diag_trials(dec, f"{ev.dir.name}_d{ev.used + 1:03d}"), f"{mode}:{act}")
                times = {}
                for r in raw:
                    for j, L in r["instances"].items():
                        times.setdefault(j, []).append(sum(i["elapsed"] for i in L if not i.get("killed")))
                ok = all(r["all_ok"] and r["affinity_ok"] and not r["violations"] for r in raw)
                res = {j: round(sorted(v)[len(v) // 2], 3) for j, v in times.items()}
                desc = f"{act} {dec.get('job') or '+'.join(dec['jobs'])} p_cfg={dec.get('p_cfg', 0)} aes={dec.get('aes', 'aesni')}"
                diags.append({"n": ev.used, "desc": desc, "result": f"median seconds {res}" + ("" if ok else " INVALID")})
                outcome = {"diagnostic": res, "valid": ok}
            else:
                raise ValueError(f"unknown action {act}")
            fails = 0
        except BudgetExhausted:
            break
        except Exception as e:  # malformed/invalid proposal: logged, no hardware used; stop after 3 in a row
            outcome = {"error": str(e)}
            fails += 1
        dec_log.write(json.dumps({"n": ev.used, "outcome": outcome}) + "\n"); dec_log.flush()
        if fails >= 3:
            break
