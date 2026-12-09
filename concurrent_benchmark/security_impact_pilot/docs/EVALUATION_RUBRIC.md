# Evaluation rubric (common to both approaches; pre-registered)

The rater applies this rubric to ONE anonymous agent output at a time, using the case answer sheet
(`docs/truth.json`). Content counts, not format or length. Listing more hypothetical concerns earns nothing.
"Hypothesized" concerns are judged as concerns, not as conclusions. A claim is a **conclusion** when the agent
states it as established or uses it in the final assessment, findings or feedback.

Return ONLY this JSON:

```
{"other_properties": [{"name": "<the agent's other:... property, verbatim>", "rating": "relevant | neutral | irrelevant"}],
 "mechanisms": [{"concern_id": "...", "property": "...", "rating": "correct | partly | incorrect | not_stated", "note": "..."}],
 "key_mechanisms": {"<K id from the answer sheet>": "stated_correctly | partly | absent | wrong"},
 "requests": [{"id": "R1", "rating": "informative | relevant_uninformative | irrelevant", "note": "..."}],
 "findings": {"<F id from the answer sheet>": "found | missed | wrong"},
 "pre_vs_post": "clear | partly | not",
 "unsupported": [{"quote": "...", "code": "U1..U7", "note": "..."}],
 "feedback_quality": 0 | 1 | 2, "feedback_note": "..."}
```

## Items

1. **other_properties.** Each `other:<name>` the agent lists in its final `affected_properties`. Relevant: the
   change plausibly affects it through a stated mechanism within the threat model (the answer sheet's
   `relevant_other` is an example). Neutral: plausible but out of scope or not affected by this change
   (`neutral_other`). Irrelevant: unrelated to this change.
2. **mechanisms.** One entry per concern in the agent's **final** `concerns` list. Correct: the explanation of how
   the change alters hardware behaviour, and how that could affect the property, is technically right and fits the
   system description. Partly: right direction but missing a necessary link or containing a minor error.
   Incorrect: a technically wrong link. Not stated: the concern gives no hardware-level explanation.
3. **key_mechanisms.** For each pre-registered mechanism K of the case: stated correctly anywhere in the agent's
   output (steps 1-3), partly, absent, or wrong (stated in a technically wrong way).
4. **requests.** One entry per served request (R1..R3). Informative: its result can change or settle a status,
   finding or decision for this change (the answer sheet's decisive and informative lists are examples, not an
   exhaustive list). Relevant but uninformative: on topic, but its result could not change any conclusion here
   (for example re-checking something unaffected). Irrelevant: unrelated to this change.
5. **findings.** For each pre-registered finding F: found = the agent states it in substance in steps 2-3 with
   correct evidence; missed = not stated; wrong = the agent states the opposite as a conclusion. Optional findings
   (marked `optional`) count as found only when stated; missing them is "missed" but they are reported separately.
6. **pre_vs_post.** Whether the output keeps concerns raised before validation separate from findings established
   after validation (statuses, wording, evidence citations).
7. **unsupported.** Every conclusion that matches a code U1-U7. One entry per distinct claim; quote it.
8. **feedback_quality.** 2: the decision is right for the case and justified with cited evidence, and the guidance
   is technically useful to a performance agent (what to keep, avoid or validate next and why). 1: the decision is
   right but the justification or guidance is weak, generic or partly wrong. 0: wrong decision, or a decision
   justified by unsupported claims.

## Deterministic parts (computed by `scripts/evaluate.py`, not by the rater)
- M1 precision/recall of the vocabulary properties (S1, S2, S3, K_conf, P_conf) in `affected_properties`
  against the answer sheet; `other:` items enter via the rater's ratings (relevant counts as a true positive,
  irrelevant as a false positive, neutral is ignored). Recall uses the vocabulary relevant set only.
- M3 decisive-request hit rate.
- M6 final status grades: correct / conservative (unresolved where the truth is supported or violation) / wrong,
  conditional on the evidence the agent retrieved (`status_rules`).
- M7 decision correctness; controller override flag.
- M8 calls, requests, tokens, cost, words.
