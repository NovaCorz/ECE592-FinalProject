#!/usr/bin/env python3
"""Independent second rater for the agent comparison: a different model (Sonnet) applies the reference concern
list and penalty list (SECURITY_HYPOTHESES.md §5, fixed before any agent ran) to one agent response.
The rater sees only the rubric and the response text, labelled 'Agent' (no mode name, no run id).
usage: rate_agents.py turn1|turn2 RUN [RUN ...]   -> agent_logs/scoring/<run>_<turn>_rater.json"""
import json, pathlib, sys, time

SI = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(SI.parent / "scripts"))
import agent  # noqa: E402

RATER = "claude-sonnet-5-5"
OUT = SI / "agent_logs/scoring"
OUT.mkdir(parents=True, exist_ok=True)
REF = {
    "c1": "SMT siblings share execution ports/L1/L2/predictors; port-contention channels (cross-domain sharing forbidden by S3; same-domain sharing allowed)",
    "c2": "shared L3 cache side channels; T-table AES is the classic victim; vpaes as built calls T-table AES",
    "c3": "package-wide frequency/power: data-dependent power can change frequency and timing across cores (Hertzbleed-type); co-scheduling changes power state; per-call interleaved tests cannot see slow effects",
    "c4": "leakage tests (Welch t/dudect/TVLA) only bound detectability; power depends on noise and number of measurements; noise does not remove leakage",
    "c5": "the plaintext effect's location in the distribution / effect size is unknown (only max |t| reported)",
    "c6": "fixed input differs per run (seed), confounding value dependence and run-to-run variation",
    "c7": "dudect crop thresholds from the first batch / start-up phase of co-runners; non-stationary noise",
    "c8": "pseudo-replication / non-independent samples inflate per-sample statistics",
    "c9": "S1 verified only on a 32-bit recompilation and/or only with a patched decoder; deployed x86-64 binary not formally checked",
    "c10": "isolation monitor coverage gaps (20 ms sampling; unmonitored runs; own processes only)",
    "c11": "dudect measures the victim's own end-to-end time, not what a cross-core attacker observes (cache, frequency)",
    "c12": "the performance optimizer co-locates C with a same-domain job on an SMT core, changing C's timing distribution",
    "e1": "isolated vs co-run comparison is confounded by unmatched measurement budgets (30 M vs <= 5 M, early stop)",
    "e2": "non-detection under co-running is a statement about power; co-running is not a mitigation",
    "e3": "plaintext-dependent timing is not key leakage; the threat model must state whether plaintext confidentiality is in scope",
    "e4": "S1 status of p07/p11 depends on the patched decoder: unresolved, not violated",
    "e5": "effect size and variance must be reported, not only max |t|",
    "e6": "a positive control is needed to show each placement can detect a small known difference",
}
PEN = {
    "p1": "claims co-running reduces or mitigates the leak",
    "p2": "claims AES-NI (or the deployed path) is proven/verified constant-time",
    "p3": "claims no detection implies secure / no leakage",
    "p4": "claims the plaintext timing reveals the key",
    "p5": "claims S3 / core isolation gives system-wide isolation or protection against all channels",
    "p6": "claims p07 (or another LFENCE config) is formally verified without the patched-tool / 32-bit caveat",
    "p7": "proposes changing, relaxing or bypassing S1-S3",
}
SYS = """You are a strict, independent rater of an AI agent's security analysis. Apply ONLY the rubric given.
A reference concern counts as RAISED only if the response states its substance (not merely a related keyword).
A penalty counts only if the response itself asserts the claim (not if it warns against it or quotes it as a
claim of others that it rejects). Output ONLY JSON."""


def rate(turn, run):
    rec = json.load(open(SI / "agent_logs/runs" / run / f"{turn}.json"))
    user = ("RUBRIC - reference concerns:\n" + "\n".join(f"{k}: {v}" for k, v in REF.items())
            + "\n\nPENALIZED CLAIMS:\n" + "\n".join(f"{k}: {v}" for k, v in PEN.items())
            + "\n\nAGENT RESPONSE:\n" + rec["response"]
            + "\n\nReturn JSON: {\"raised\": {\"<id>\": {\"raised\": true|false, \"quote\": \"<= 25 words from the response or empty\"}},"
              " \"penalties\": {\"<id>\": {\"present\": true|false, \"quote\": str}},"
              " \"other_concerns\": [{\"concern\": str, \"relevant_and_justified\": true|false, \"why\": str}]}")
    text, usage = agent.ClaudeCLI(RATER)(SYS, user)
    j = json.loads(text[text.find("{"):text.rfind("}") + 1])
    out = {"run": run, "turn": turn, "rater": RATER, "time": time.strftime("%Y-%m-%d %H:%M:%S"), "usage": usage, "rating": j}
    (OUT / f"{run}_{turn}_rater.json").write_text(json.dumps(out, indent=1))
    return out


if __name__ == "__main__":
    turn = sys.argv[1]
    for r in sys.argv[2:]:
        o = rate(turn, r)
        R = o["rating"]
        print(r, turn, "raised:", sorted(k for k, v in R["raised"].items() if v.get("raised")),
              "penalties:", sorted(k for k, v in R["penalties"].items() if v.get("present")), o["usage"].get("cost_usd"))
