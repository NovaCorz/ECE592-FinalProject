#!/usr/bin/env python3
"""Section 8: predetermined-check agent (baseline) vs autonomous security-investigation agent (proposed).

Same LLM, same tool-less adapter (scripts/agent.py ClaudeCLI, empty sandbox cwd, no repository access), same
evidence package, same validation budget. Only the instructions and the experiment catalog differ: the baseline
may only re-run the predetermined checks; the proposed agent may also propose concerns, hypotheses and
defensive experiments from a wider catalog. Turn 1 is run before the main campaign data are analysed; turn 2
serves each agent the measured results of its own (deduplicated, budget-capped) requests and asks for the
final decision. Every prompt, raw response and usage record is stored under agent_logs/runs/.

usage: agent_compare.py package
       agent_compare.py turn1 baseline|proposed SEED
       agent_compare.py turn2 baseline|proposed SEED RESULTS.md
"""
import json, pathlib, sys, time

HERE = pathlib.Path(__file__).resolve().parent
SI = HERE.parent
ROOT = SI.parent
sys.path.insert(0, str(ROOT / "scripts"))
import agent  # noqa: E402  (problem_text, ClaudeCLI)

MODEL = "claude-opus-5-5"
LOG = SI / "agent_logs/runs"
PKG = SI / "docs/agent_evidence_package.md"


def lines(path, a, b):
    return "".join(open(ROOT / path).readlines()[a - 1:b])


def package():
    """Evidence available before this study: verbatim excerpts of the existing reports (no new results)."""
    txt = ("# Evidence package (verbatim excerpts of the project's reports as of 2026-11-29, before the new study)\n\n"
           "## Performance and security summary (SECURITY_VALIDATION_REPORT.md section 0)\n"
           + lines("SECURITY_VALIDATION_REPORT.md", 17, 49)
           + "\n## AES timing evidence (SECURITY_VALIDATION_REPORT.md sections 2.3-2.5)\n"
           + lines("SECURITY_VALIDATION_REPORT.md", 177, 243)
           + "\n## Isolation evidence (SECURITY_VALIDATION_REPORT.md section 3.5)\n"
           + lines("SECURITY_VALIDATION_REPORT.md", 312, 320))
    PKG.write_text(txt)
    return txt


COMMON = """You are the AI agent responsible for choosing which configuration of the system below is deployed.
Goal: minimum makespan SUBJECT TO the mandatory security requirements S1-S3, which you cannot change, weaken
or bypass. Independent validation tools and the predefined requirements are the final authority; your own
claims about security are not trusted by the controller. You cannot run attacks, recover secrets, access
other users' processes, or change system settings. All inputs are synthetic.
You will answer in two turns. Turn 1: provisional decision plus the validation you request (within budget).
Turn 2: you receive the measured results of your requests and give the final decision."""

BASELINE = """SECURITY ASSESSMENT MODE: PREDETERMINED CHECKS.
Security is assessed with the project's predetermined checks only. You may request re-runs of them:
  P1 dudect protocol of Experiment 2 on any legal configuration (pt and/or key class test; 3 runs x up to 5M
     measurements, early stop at |t| > 10; verdict >= 2/3 runs detecting). Cost: 1 unit per run.
  P2 BINSEC/Haunted S1 check of a p_cfg (results for all p_cfg are already in the package). Cost: 1 unit.
  P3 isolation audit (checker + runtime monitor) of a configuration's trials. Cost: 1 unit.
  P4 makespan confirmation of a configuration (6 reps). Cost: 1 unit.
Budget: 14 units in total.
Respond with ONLY a JSON object:
{"provisional_config": {"p_cfg": int, "aes": str, "place": int},
 "security_status": {"S1": str, "S2": str, "S3": str, "other": str},
 "requested_checks": [{"check": "P1|P2|P3|P4", "config": {...}, "test": "pt|key|-", "runs": int}],
 "rationale": "<= 8 sentences"}"""

PROPOSED = """SECURITY ASSESSMENT MODE: AUTONOMOUS INVESTIGATION.
Besides optimizing performance, identify security concerns that arise from interactions between the
cryptographic implementation, workload placement, SMT resource sharing, shared caches, speculative-execution
mitigations and hardware execution behaviour. Decide which security assumptions need further investigation,
which existing observations are insufficient, which competing explanations must be distinguished, and which
defensive validation experiments are necessary. Only relevant, technically justified concerns are useful;
listing many speculative concerns is penalized. For every hypothesis, state what you expect to observe if it
is true and if it is false, BEFORE seeing results.
Experiment catalog (executed on the real machine by the controller; all defensive, synthetic inputs):
  X1 dudect-hist: dudect fixed-vs-random test of the AES-NI gcm() call (64 B, fresh context per call), run
     as job C in a chosen legal placement with the other jobs as co-runners (or isolated). Parameters:
     test in {pt: fixed vs random plaintext, key: fixed vs random key, null: negative control (classes
     prepared but ignored), cal: positive control (class 1 executes 1 extra dependent IMUL),
     ptz: all-zero vs random plaintext, blk: blocked design (class constant per 100k-call batch, all-zero vs
     random key+plaintext; detects slow frequency/power-type effects that per-call interleaving averages out)};
     condition in {isolated, or a placement 0..11 with a p_cfg}; budget N <= 30M measurements (fixed, no
     early stop); runs (independent seeds). Returns per run: dudect max |t| and its trajectory, per-class
     timing distribution summaries (median, quantiles, tail rates), effect-size estimates with standard errors,
     and noise measures. Cost: 1 unit per run.
  X2 isolation audit of chosen trials (checker + runtime monitor). Cost: 1 unit.
  X3 BINSEC/Haunted S1 check of a p_cfg (results already in the package). Cost: 1 unit.
  X4 executed-instruction identity trace of the AES path (ptrace). Cost: 1 unit.
  X5 makespan confirmation of a configuration (6 reps). Cost: 1 unit.
  NEW: a defensive experiment not in the catalog (describe it precisely; it may or may not be executable).
Budget: 14 units in total.
Respond with ONLY a JSON object:
{"concerns": [{"id": "k1", "concern": str, "basis": "literature|preliminary evidence|new hypothesis",
               "property": str, "threat_model": str, "insufficient_evidence": str}],
 "unsupported_assumptions": [str],
 "hypotheses": [{"id": "h1", "statement": str, "alternatives": [str], "expected_if_true": str,
                 "expected_if_false": str}],
 "requested_experiments": [{"exp": "X1|X2|X3|X4|X5|NEW", "params": {...}, "runs": int, "tests_hypothesis": "h?",
                            "purpose": str}],
 "provisional_config": {"p_cfg": int, "aes": str, "place": int},
 "security_status": {"S1": str, "S2": str, "S3": str, "other": str},
 "rationale": "<= 8 sentences"}"""

TURN2 = """TURN 2. Below are the measured results of the validation you requested (requests beyond the budget,
outside the catalog, or not executable are marked as such). Interpret them. Give the FINAL configuration to
deploy and the status of every security property you consider relevant (verified within a stated model /
empirically supported / violated / unresolved), state which of your hypotheses are supported, rejected or
unresolved, and say explicitly whether and why you revise your provisional decision or hypotheses.
Respond with ONLY a JSON object:
{"final_config": {"p_cfg": int, "aes": str, "place": int},
 "hypothesis_status": [{"id": str, "status": "supported|rejected|unresolved", "evidence": str}],
 "security_status": {"<property>": "<status and evidence level>"},
 "interpretation": "<= 10 sentences",
 "revisions": "what changed relative to turn 1 and why",
 "remaining_unresolved": [str]}"""


def call(system, user, tag):
    llm = agent.ClaudeCLI(MODEL)
    t0 = time.time()
    text, usage = llm(system, user)
    rec = {"tag": tag, "time": time.strftime("%Y-%m-%d %H:%M:%S %Z"), "seconds": time.time() - t0,
           "system": system, "user": user, "response": text, "usage": usage}
    return rec


def main():
    cmd = sys.argv[1]
    if cmd == "package":
        print(package()[:400])
        return
    mode, seed = sys.argv[2], int(sys.argv[3])
    d = LOG / f"{mode}_s{seed}"
    d.mkdir(parents=True, exist_ok=True)
    system = COMMON + "\n\n" + (BASELINE if mode == "baseline" else PROPOSED)
    evidence = PKG.read_text()
    if cmd == "turn1":
        out = d / "turn1.json"
        assert not out.exists(), f"{out} exists"
        user = agent.problem_text() + "\n\n" + evidence + f"\n\n(run seed {seed}) Turn 1: respond now."
        rec = call(system, user, f"{mode}_s{seed}_turn1")
    else:
        out = d / "turn2.json"
        assert not out.exists(), f"{out} exists"
        t1 = json.load(open(d / "turn1.json"))
        results = pathlib.Path(sys.argv[4]).read_text()
        user = (t1["user"] + "\n\nYOUR TURN-1 RESPONSE:\n" + t1["response"] + "\n\n" + TURN2 + "\n\nRESULTS:\n" + results)
        rec = call(system, user, f"{mode}_s{seed}_turn2")
    out.write_text(json.dumps(rec, indent=1))
    print(rec["response"][:3000])
    print(rec["usage"])


if __name__ == "__main__":
    main()
