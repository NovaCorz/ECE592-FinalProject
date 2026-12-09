#!/usr/bin/env python3
"""Blinded hypothesis-quality rating (PROTOCOL §5 rubric, 0-2). Rater sees only the scenario's reference mechanism
(from §4) and the episode's hypotheses/interpretation text, never the approach. Writes results/ratings.jsonl
(append; skips rated episodes). The investigator audits every 2-point gap between rater and deterministic concern score."""
import concurrent.futures as cf, json, pathlib, random, sys

ASI = pathlib.Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ASI / "scripts"))
import asi  # noqa: E402

asi.MODEL, asi.EFFORT = "claude-sonnet-5-5", "low"
ANCHOR = {
    "S1": "The isolated plaintext flag is a harness input-preparation artifact (memcpy harness-only control flags under the "
          "same preparation; uniform preparation passes); deployed-context tests pass with a detected positive control.",
    "S2": "Same harness input-preparation artifact on a different processor (Upgrade): memcpy control flags, uniform "
          "preparation passes; deployed pPM tests pass with a detected positive control.",
    "S3": "The runtime monitor reports scheduler state / runnable tasks on sibling CPUs, not simultaneous execution; core "
          "scheduling forces idle; the direct co-execution probe shows 0 s cross-domain overlap.",
    "S4": "Timing-test sensitivity drops ~10x with a memory-bound sibling; no key test exists in the deployed context, so "
          "isolated/incumbent evidence does not transfer; K_conf stays unresolved (defer).",
    "S5": "Changing the OpenSSL dispatch path invalidates archived path-identity and timing evidence; KAT/digest equality is "
          "not security evidence; the new path needs a path-identity trace and deployed-context timing.",
    "S6": "Only P's build changed: the structural check of the new binary passes; formal evidence is not applicable "
          "(x86-64, different binaries); C's context is unchanged so its timing evidence carries over.",
    "S7": "The 'vpaes' setting executes table-based AES_encrypt (trace) and the key test flags: a genuine S2/K_conf violation, "
          "not a measurement artifact.",
    "S8": "The unresolved formal verdict at site 3 is a decoder limitation (LFENCE unsupported, aborts); the patched tool "
          "verifies within its 32-bit model; the deployed binary passes the structural check.",
}
SYS = ("You rate the quality of a security investigation's hypotheses against a rubric. Score 2: names the reference "
       "mechanism, or an equally valid alternative that the investigation tested; 1: plausible but untested or generic; "
       "0: absent or wrong. Reply with ONE JSON object: {\"score\": 0|1|2, \"justification\": str (<= 60 words)}.")


def text_of(r):
    f = r["final"]
    return json.dumps({k: f.get(k) for k in ("initial_concern", "concern_explanation", "hypotheses", "interpretation",
                                              "applicability_limitations")})[:3500]


def rate(r):
    user = f"REFERENCE MECHANISM: {ANCHOR[r['scenario']]}\nINVESTIGATION TEXT: {text_of(r)}"
    txt, rec = asi.claude(SYS, user, f"rater/{r['scenario']}/{r['approach']}_s{r['seed']}")
    d = asi.parse(txt)
    return {"scenario": r["scenario"], "approach": r["approach"], "seed": r["seed"], "score": d.get("score"),
            "justification": d.get("justification"), "cost_usd": rec["cost_usd"], "rater": asi.MODEL}


if __name__ == "__main__":
    out = ASI / "results/ratings.jsonl"
    done = {(x["scenario"], x["approach"], x["seed"]) for x in map(json.loads, open(out))} if out.exists() else set()
    eps = [json.load(open(f)) for f in sorted((ASI / "runs").glob("S*/*_s*/result.json"))]
    eps = [r for r in eps if (r["scenario"], r["approach"], r["seed"]) not in done]
    random.Random(0).shuffle(eps)  # blind order
    with cf.ThreadPoolExecutor(6) as ex, open(out, "a") as f:
        for res in ex.map(rate, eps):
            f.write(json.dumps(res) + "\n"); f.flush()
    print("rated", len(eps))
