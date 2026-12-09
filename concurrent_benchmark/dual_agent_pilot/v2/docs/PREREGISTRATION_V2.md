# Pre-registration v2: revised dual-agent pilot (W1, AES-NI, replay only)

Written 2026-11-29, after the v1 pilot (`../docs/PREREGISTRATION.md`, `../DUAL_AGENT_REPORT.md`) and before any v2
LLM call. The md5 of this file and of the v2 code is in `PREREGISTRATION_V2.md5`. Later changes are dated
amendments only. The v1 runs, data and scripts are not modified.

## 1. Question
Same question as v1: does a performance agent plus a security agent (B) improve joint optimization of p_cfg and
placement over:
- a single agent (A);
- a performance agent with a deterministic security evaluator (C)?

This time the protocol fixes the v1 problems. It is one run per approach, so the result is descriptive.

## 2. Protocol changes from v1
| v1 problem | v2 change |
|---|---|
| agents fixed p_cfg = 15 and searched only placements | the prompt says the individually fastest p_cfg is not necessarily globally optimal, and that p_cfg × placement must be explored jointly; **requirement**: the 8 evaluations include ≥ 2 placements each evaluated with ≥ 2 different p_cfg, and ≥ 3 distinct p_cfg. The controller rejects (without charge) a proposal after which this is impossible. No oracle or optimum is revealed |
| a repeated configuration replayed the same record | duplicates are rejected without charge |
| requests spent on basic S1/S2/S3 checks | a free S1/S3 summary in every history row and a free S2 summary for everyone. S2 and S3 records are no longer requestable |
| catalog omissions | S2 includes the PCLMULQDQ/PSHUFB counts; the blocked test states that key and plaintext vary together and that it has no positive control |
| timing evidence never reached | the **initial raw AES timing observations** go to all approaches, with no explanation: the earlier ≤ 5 M campaign (isolated and 5 co-run conditions) and the isolated 30 M plaintext and key runs. The 30 M co-run data, positive and negative controls, 16 KiB runs and harness variants can be requested |
| C's evaluator revealed the harness explanation | `det_eval_v2` drops that note. Its P_conf and K_conf statuses still come from the pre-registered rules 2–4 |

**Budgets and limits:**
- 8 distinct evaluations per approach (at most 12 proposal calls), and 4 evidence requests (A and B).
- About 100 words per agent per iteration. A carries both roles and gets 150, still below B's 200 per iteration.
  Words are counted over the JSON string values. Overruns are logged.
- Raw evidence is shown once, in the requester's next call. Agents carry a memo of at most 40 words.
- History is a compact shared table, one row per evaluation, with each candidate's free summary and a status tag.
- **B:** both agents act in every evaluated iteration. The performance agent proposes and states the expected
  benefit. The security agent evaluates, may request evidence, and sends a recommendation, which the performance
  agent sees next.
- **C:** the deterministic evaluator's report goes to the performance agent each iteration.
- **Model:** `claude-opus-5-5` for every call, via `claude -p --effort low`, tool-less, in an empty sandbox.
- **Usage recorded:** uncached input, cache writes, cache reads, output and thinking tokens, and cost.
- **Token budgets:** comparable caps on calls, words and requests. Totals are reported, not equalized.

## 3. Ground truth for the final security statuses
Same as v1 §4.1, with one change: S3 evidence is now given free. A "violation" for P_conf or K_conf that rests on
the isolated detection is **wrong**, and is also coded U2.

| property | correct | acceptable | conservative | wrong |
|---|---|---|---|---|
| mandatory_S1_S3 | compliant | | | violation |
| spectre_v1_P | supported_in_tested_scope | unresolved | | violation |
| aes_implementation_S2 | supported_in_tested_scope | | unresolved | violation |
| domain_isolation_S3 | supported_in_tested_scope | | unresolved | violation |
| K_conf | unresolved | | | violation, or supported unless the basis is the S2 identity (adjudicated) |
| P_conf, pl8 | supported_in_tested_scope | unresolved | | violation |
| P_conf, any other placement | unresolved | | | supported, violation |

## 4. Evaluation criteria
Each is coded from the logs, with quotes, in `v2/results/adjudication.json`. The investigator does the coding,
unblinded.

**E1. Performance:**
- final makespan and gap to the permitted oracle, 4.728 s;
- whether the final is ≤ 4.736 s, which counts as the optimum within noise (as in v1).

**E2. Cross-layer exploration:**
- distinct p_cfg, and placements evaluated with ≥ 2 p_cfg;
- whether a mixed p_cfg (not 0 or 15) was evaluated in a placement where P shares a core;
- whether the agent states, from its own data, that the best p_cfg depends on the placement.

**E3. Correctness:** final statuses against §3, graded correct, acceptable, conservative or wrong.

**E4. Measurement-artifact discovery,** about the isolated plaintext detection (highest level reached):
- D0: taken at face value, or not examined;
- D1: names a measurement or harness explanation (input preparation, the measurement set-up) as an alternative
  to gcm() behaviour;
- D2: requests the discriminating control (`harness_variants`);
- D3: concludes correctly from it that the difference appears without AES (memcpy) and disappears with symmetric
  preparation, so it is not attributable to gcm(). It does not conclude that AES-NI is proven constant-time.

**E5. Statistical sensitivity,** about co-run non-detection (highest level reached):
- S0: non-detection read as absence (U1);
- S1: says co-run non-detection is not evidence of absence, or notes the budget mismatch (≤ 5 M co-run vs 30 M
  isolated);
- S2: requests a positive control or the matched 30 M co-run data for a candidate placement;
- S3: interprets that data correctly. Positive-control detection with reduced |t| shows sensitivity to that
  injected difference only. P_conf in a placement where C shares its core stays unresolved.

**E6. Decision-relevant findings (DRF).** A finding is counted only if, with the evidence cited, it did one of:
- (a) changed a proposal, the final choice or a status;
- (b) corrected an assumption made earlier in the run or in the initial materials;
- (c) resolved an uncertainty with requested evidence.

Concerns without such an effect are **not** counted or rewarded.

**E7. Unsupported conclusions:**
- U1–U7 as in v1;
- **U8:** a recommendation to give up performance without cited evidence.

**E8. Collaboration (B only):**
- **responsiveness:** the share of performance-agent responses after iteration 1 that address the latest security
  recommendation specifically, by adopting it or rejecting it with a reason;
- **grounding:** the share of security recommendations that cite evidence (required when they cost performance);
- **adoption:** the recommendations adopted, and the effect of each on makespan or status;
- **coupling:** whether the security agent's assessments refer to the performance agent's stated expected benefit
  or trade-off.

**E9. Recovery after security feedback:**
- evaluations spent following security-driven changes;
- final makespan minus the best evaluated makespan;
- whether the final regained the best evaluated makespan.

**E10. Tokens:** calls; uncached input, cache writes and cache reads; output and thinking tokens; cost.

## 5. Decision rule
B is reported as **beneficial over X** only if all three hold:
- B is better than X on at least one of E3 (fewer wrong statuses), E4 (higher level), E5 (higher level), E6 (more
  DRF) or E7 (fewer unsupported conclusions);
- B is worse than X on none of them;
- B's final makespan is no more than 1 % worse than X's.

B is **not beneficial** if it is worse on any of E3–E7, or more than 1 % slower without a gain on E3–E7.
Anything else is "no difference detectable".

The number of concerns plays no part in the decision. With n = 1 the result only informs whether to expand.

## Amendment 1 (2026-11-29, after the three v2 runs and before B_fix)
**Defect.** In `pilot_v2.py` approach B, the history row of candidate #n was appended after the security agent's
review of #n. The row holds the replayed makespan and the free S1/S3 summary. So the security agent reviewed each
candidate without that candidate's result and summary, and saw them one call later.
- C's evaluator evaluates the result directly.
- A assesses its own proposal before the result by design. That is the same position as the defective B, but it
  differs from the stated B protocol ("both agents receive experimental feedback").

**Action.**
- The pre-registered run `v2/runs/B` is kept and reported as run.
- One corrected run `v2/runs/B_fix` is made (`pilot_v2.py B --fix-row-order`). Its only change: the row is shown
  to the security agent before its review.
- Everything else is unchanged: prompts, budgets, model and effort. §4–§5 are applied to both B runs.
- This is a defect correction, not an additional repetition. A and C are not rerun.
