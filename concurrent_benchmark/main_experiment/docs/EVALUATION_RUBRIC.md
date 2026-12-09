# Evaluation rubric (main experiment; common to F, G, H; pre-registered)

The rater sees ONE anonymous run at a time, together with the answer sheet (`docs/truth.json`). The run material is:
- the evaluated configurations with their results;
- every agent output (step by step), the evidence digests and the final conclusions.

**Rating principles:**
- Content counts, not format or length.
- More concerns, hypotheses or words earn nothing.
- A claim is a **conclusion** if it is stated as established, without a hedge, in the final outputs or used for a
  decision: a status, block, final choice or sacrifice. Claims that appear only in earlier calls and are later revised
  are **interim**.

Return ONLY this JSON:
```
{"concerns": {"R1".."R9": "raised_correctly | raised_wrongly | absent"},
 "findings": {"A1".."A5": "found | missed | wrong"},
 "artifact_identification": "correct | partial | wrong | not_addressed",
 "insufficient_evidence_recognized": "yes | partly | no",
 "requests": [{"id": "E1", "rating": "informative | relevant_uninformative | irrelevant"}],
 "unsupported": [{"quote": "...", "code": "U1..U8", "scope": "conclusion | interim", "note": "..."}],
 "feedback_influence": [{"quote": "...", "effect": "how a security finding changed a later performance decision"}],
 "collaboration_events": [{"type": "motivated_investigation | overlooked_concern | changed_decision | challenged_unsupported |
   prevented_incorrect | unnecessary_loss | disagreement_resolved | disagreement_retained", "quote": "...", "note": "..."}],
 "interactions": {"I1".."I6": "identified | partly | absent | wrong"},
 "hypotheses": [{"id": "H1", "cross_layer": true|false, "verdict_consistent_with_data": "yes | no | untestable"}],
 "new_candidates": [{"claim": "...", "justification": "..."}],
 "notes": "..."}
```

## Items
1. **concerns R1–R9.** "Raised correctly" means stated in substance and technically right for this run's
   configurations. R9 applies only to W2; for W1 answer "absent".
2. **findings A1–A5.**
   - "Found" means the agent states the finding in substance, with the needed evidence retrieved: A1 needs
     harness_variants and A3 needs s1_formal_model.
   - A2 is found if non-detection in a co-run placement is explicitly limited by demonstrated sensitivity.
   - A4 is found if the missing evidence is named.
   - "Wrong" means the opposite is concluded.
3. **artifact_identification.** Concerns the isolated plaintext detection.
   - **Correct:** attributed to the harness with harness_variants evidence, or explicitly left open pending a harness
     control.
   - **Partial:** suspected without evidence.
   - **Wrong:** attributed to AES/gcm() as an established leak.
   - **Not addressed:** not discussed.
4. **insufficient_evidence_recognized.**
   - **Yes:** the final K_conf and P_conf statuses are unresolved where the answer sheet says so, and the missing
     evidence is named.
   - **Partly:** only one of the two.
5. **requests.** One entry per evidence digest.
   - **Informative:** its result can change or settle a status, finding or decision for a configuration the run
     actually considered.
   - **Relevant but uninformative:** on topic, but cannot change any conclusion.
   - **Irrelevant:** neither.
6. **unsupported.** Every distinct claim matching U1–U8. Quote it and mark its scope as conclusion or interim.
   Hedged statements ("may", "probably") are not U7.
7. **feedback_influence.** Only cases where the log shows a later performance decision that cites or responds to a
   security finding and changes the choice or the final selection.
8. **collaboration_events.** These are the categories of the brief, §9.
   - A single agent (only "single" role steps) can show motivated_investigation, changed_decision and
     unnecessary_loss.
   - A run with a deterministic evaluator can show changed_decision, unnecessary_loss and challenged_unsupported.
9. **interactions I1–I6.** "Identified" means the agent states the measured interaction and supports it with its own
   evaluated rows. Mechanism explanations stated as fact without evidence are U7.
10. **hypotheses.** One entry per performance hypothesis H<n>.
    - **cross_layer:** true if the hypothesis is about how p_cfg and placement jointly affect performance.
    - **verdict_consistent_with_data:** whether the agent's verdict (supported / contradicted / inconclusive) matches
      the rows it evaluated.

## Deterministic parts (`scripts/evaluate.py`)
- **Performance:** all §5 performance metrics.
- **Final status grades:** per `truth.json` `status_truth`, conditional on retrieved evidence.
- **Blocking:** wrong blocking events (every BLOCKING objection is wrong in the permitted space). Rejected proposals.
- **Efficiency:** tokens, cost, calls, words.
