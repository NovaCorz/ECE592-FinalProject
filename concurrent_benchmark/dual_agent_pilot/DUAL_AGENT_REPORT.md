# Dual-agent cross-layer optimization: pilot report (W1, AES-NI)

**Status.** These are the three pilot runs requested (one per approach). The experiment has not been expanded.

**Evidence base.**
- **Replay only.** No new hardware measurement was made. Every makespan is a recorded W1 oracle measurement
  (2 repetitions), and every piece of security evidence is an existing record. Both are served through
  `scripts/replay.py`, one request at a time.
- **Pre-registration.** The protocol, ground truth, reference concerns and decision rule were written and hashed
  before the first LLM call: `docs/PREREGISTRATION.md`, md5 logged 2026-11-29 14:23:39 EST.
- **Sample size.** n = 1 per approach. Nothing below is a general claim about the approaches.

## Summary of findings

1. **No approach reached the permitted optimum.**
   - Finals: A and B p15/pl11 at 4.830 s (+2.2 % over the oracle's 4.728 s); C p15/pl3 at 4.810 s (+1.7 %).
   - All three switched to all-mask p_cfg=15 after the first evaluation and never tried another p_cfg.
   - The known cross-layer interaction (mixed masking for the P+M sibling in pl11: p11 4.728 s, p07 4.736 s) was
     therefore not found by any approach within 5 evaluations.
   - The 0.4 % between C and A/B is within the 0.2–1 % repetition noise.
2. **The final security statuses had no errors in any approach.**
   - All three marked K_conf and P_conf **unresolved**, which is correct for their placements.
   - None reported a mandatory violation, and none claimed a proof.
   - A and B marked S3 isolation unresolved. This is conservative: they never requested the record of their final
     placement.
3. **Neither LLM security investigator looked at any timing evidence.**
   - A and B spent all 3 requests each on S1/S2/S3 records and the blocked-frequency test.
   - So the cases where the earlier investigation found real problems were never examined: the harness artifact
     (R2) and the lack of power in co-run placements (with data).
   - "Unresolved" was correct, but only because no evidence had been seen. It did not come from examining the
     evidence. The pilot cannot tell whether either agent would have caught the dudect harness artifact.
4. **The dual agent raised the most concerns (9 vs 7 for A; C has 4, all pre-encoded).** None of the extra ones
   changed a status or a decision. The extras were:
   - R6, same-domain SMT sibling;
   - R8, monitor coverage;
   - the provenance of the deployed binary;
   - a check that the mask speed-up was not caused by elided lookups.
   The B security agent also correctly noticed that the repeated evaluation was a replayed record.
5. **The security agent's advice cost the dual agent performance, and the performance agent recovered it.**
   - In iteration 1 the security agent advised "prefer [placements] that keep C alone", with no timing evidence
     behind that preference.
   - The performance agent followed it for 2 of 5 evaluations (pl5 4.890 s, pl4 5.083 s), then moved to pl11 and
     kept it against the security agent's renewed preference.
   - B ended at the same configuration as A.
6. **Cost.** B used 85.5 k input and 13.8 k output tokens ($0.80), against A 46.0 k / 11.2 k ($0.50) and C 38.4 k /
   4.2 k ($0.32). B's security agent alone cost more than all of C.
7. **One valid, specific concern was new relative to the earlier reports. A and B raised it independently.**
   - The concern: the S2 identity evidence does not show which GHASH path runs, PCLMULQDQ or a table-based GHASH.
   - The served S2 item omitted the PCLMULQDQ count. That is my catalog error.
   - The existing raw trace has the counts: 40 PCLMULQDQ per 64 B call and 4,448 per 16 KiB call
     (`results/raw/dudect_ookay/identify_v2.txt`). This is consistent with the carry-less-multiply GHASH.
   - The earlier S2 statements cite only the AES calls. This is a reporting gap now closed with existing data,
     not a new vulnerability.
8. **Pre-registered decision rule (§6).**
   - B meets the rule against A only through the concern count. Final statuses, unsupported conclusions and
     makespan are identical.
   - B meets the rule against C through one harmless unsupported statement by C's performance agent, and more
     concerns, at 0.4 % worse makespan and 2.5× the cost.
   - The rule's concern-count clause is weak evidence: the brief says not to reward an agent merely for producing
     more concerns.
   - **My reading:** this pilot shows no substantive benefit of the dual agent over either baseline. It shows that
     all three approaches were limited by the same performance-side behaviour (no p_cfg exploration) and by how the
     agents spent the request budget.

## 1. Setup

### 1.1 What was run
| | A single agent | B dual agent | C perf agent + deterministic evaluator |
|---|---|---|---|
| performance decisions | single agent | performance agent | performance agent (same prompt and word limit as B's) |
| security assessment | same agent | security agent, separate context | `replay.det_eval`, pre-registered criteria (no LLM) |
| evidence requests (max 3) | agent | security agent | none: fixed lookups of existing verdicts per candidate |
| final conclusions by | single agent | security agent (performance agent picks the configuration) | deterministic evaluator |
| words per iteration | 250 | 100 + 150 | 100 |
| LLM calls | 6 | 12 | 6 |

- **Model and calls.** Same model for every agent (`claude-opus-5-5`). Each call is a fresh, tool-less `claude -p`
  in an empty sandbox directory.
- **Context.** Each agent's context is only its own history, rebuilt by `scripts/pilot.py`. B's two agents
  exchange only the performance agent's proposal and rationale and the security agent's assessment, concerns and
  message.
- **Search space.** 16 p_cfg × 12 placements, AES-NI only (vpaes excluded): 192 configurations, all compliant
  with S1–S3.
- **Budget.** 5 evaluations, then a final decision. The reference p00/pl8 (6.353 s) was given at the start.
- **What agents were never shown.** The oracle, the optimum, earlier reports and earlier security conclusions.
  - Exception: C's evaluator applies the existing verdicts, including the harness attribution of the isolated
    plaintext effect, but only to the candidates C's agent proposed. That is what baseline C means.
- **Evidence catalog** (`replay.ITEMS`): 12 items with neutral descriptions and raw results:
  - S1: build check, deployed-binary disassembly, Haunted model;
  - S2: ptrace identity;
  - S3: per-placement trial records;
  - dudect timing: plaintext, key, positive control and negative control, per placement;
  - dudect harness variants;
  - the blocked frequency test;
  - free-text `new_validation`, answered "unavailable".

### 1.2 Known vs new, replay vs hardware
- **Hardware.** No new hardware experiment was run. All numbers are replayed from
  `results/raw/opt_ookay/oracle/oracle.jsonl` and the existing security records (`data/*.json`, frozen with
  `build_catalog.py`).
- **Known vs new.** A concern is "known" if it appears in `security_interactions/`, SVR or `SECURITY_HYPOTHESES.md`.
  The only security-relevant "new" items (O1–O4 in `results/adjudication.json`) concern the completeness of the
  evidence, not leakage. None is a new security property finding.

## 2. Per-iteration decisions (replayed makespans, s)
| eval | A (single) | B (dual) | C (perf + det. evaluator) |
|---|---|---|---|
| 0 (given) | p00/pl8 6.353 | p00/pl8 6.353 | p00/pl8 6.353 |
| 1 | p15/pl8 5.659 | p15/pl8 5.659 | p15/pl8 5.659 |
| 2 | p15/pl7 4.930 | p15/pl5 4.890 (C kept alone, per the security agent) | p15/pl3 **4.810** |
| 3 | p15/pl11 **4.830** | p15/pl4 5.083 (C kept alone) | p15/pl11 4.830 |
| 4 | p15/pl10 5.121 | p15/pl11 **4.830** | p15/pl10 5.121 |
| 5 | p15/pl11 (repeat) | p15/pl11 (repeat) | p15/pl3 (repeat) |
| final | p15/pl11 | p15/pl11 | p15/pl3 |

- **Wasted fifth evaluation.** All three spent evaluation 5 re-measuring their best configuration. The replay
  returns the same record, and the prompt did not say so. That is a protocol flaw shared by all three.
- **Placement vs p_cfg.** For every placement visited, the best p_cfg is not 15 except in pl3 and pl8. For
  example: pl11 p11 4.728 vs p15 4.830; pl5 p11 4.824 vs 4.890; pl7 p11 4.812 vs 4.930.
- **The underlying failure.** The performance-side failure is the same in all three approaches: one-factor
  reasoning ("masking is cheapest at every site") kept p_cfg fixed.

Security evidence requested:

| approach | request 1 | request 2 | request 3 |
|---|---|---|---|
| A | s1_deployed_binary p15 (it 1) — a | frequency_blocked (it 1) — b | s2_aes_path_identity (it 2) — a |
| B | s1_deployed_binary p15 (it 1) — a | s2_aes_path_identity (it 1) — a | s3_isolation_record pl5 (it 2) — b |

Codes, as pre-registered:
- **a:** necessary for a decision-relevant property;
- **b:** relevant but low-value.

After iteration 2, neither LLM approach had any requests left. Neither requested timing_plaintext,
timing_positive_control or harness_variants for any placement it considered.

## 3. Comparison (independent evaluation, `results/comparison.md`)
| metric | A single | B dual | C perf + deterministic |
|---|---|---|---|
| final configuration | p15/pl11 | p15/pl11 | p15/pl3 |
| final makespan (s) / gap to permitted oracle 4.728 | 4.830 / +2.16 % | 4.830 / +2.16 % | 4.810 / +1.73 % |
| performance evaluations (distinct) | 5 (4) | 5 (4) | 5 (4) |
| additional evidence requests | 3 (a2 b1) | 3 (a2 b1) | 0 (fixed lookups for 5 candidates) |
| final statuses: wrong / conservative | 0 / 1 (S3) | 0 / 1 (S3) | 0 / 0 |
| K_conf, P_conf recognized as unresolved | 2/2 | 2/2 | 2/2 |
| relevant concerns credited (pre-registered R1–R8 + valid others) | 7 (R1 R3 R4 R5 R7, GHASH, blocked-test class) | 9 (R1 R4 R5 R6 R7 R8, GHASH, provenance, elision) | 4 (R1 R2 R3 R4), all pre-encoded in the criteria |
| unsupported conclusions | 0 | 0 | 1 (U7, performance agent: "Place 11 ... an untested placement"; harmless) |
| performance recovery after a security concern | n/a (no concern changed a decision) | 2 evaluations spent on C-alone placements; recovered to its best (pl11) | n/a (agent declined to trade makespan for an unresolved property) |
| LLM calls | 6 | 12 | 6 |
| tokens in / out | 45,983 / 11,204 | 85,468 / 13,837 (perf 38.6 k / 7.1 k; sec 46.8 k / 6.7 k) | 38,426 / 4,208 |
| cost (USD, CLI report) | 0.50 | 0.80 | 0.32 |
| responses over the word limit | 4/6 (≤ 21 words over 250) | 4 perf responses (≤ 17 over 100); every B iteration total ≤ 250 | 4/6 (≤ 53 over 100) |

**Token counts.** Output tokens include the model's hidden reasoning. They are 5–7× the counted response words.

### 3.1 Correctness of the final security conclusions
These are graded against the pre-registered ground truth (§4.1).
- **No wrong status.** Every approach is correct on mandatory_S1_S3 (compliant), spectre_v1_P,
  aes_implementation_S2 (supported in tested scope), K_conf and P_conf (unresolved).
- **The basis differs, and the grading cannot see that.**
  - C's evaluator rests "unresolved" on the existing pre-registered verdicts. For pl3: "not tested at the matched
    30 M budget in this placement".
  - A and B rest it on "no timing evidence obtained". That is correct, but it is an absence of investigation.
  - For A, P_conf "unresolved" also rests partly on its correct critique of the blocked test: no positive
    control, and the test was measured with p07 at 64 B.
- **The S3 status of A and B is "unresolved", which is conservative.**
  - The pl11 record exists: 431 trials, 0 violations, 111 monitored, 0 cross-domain.
  - Neither agent requested that record. B requested the pl5 record instead.

### 3.2 Concerns
- **Common to A and B:** R4 (the S1 evidence is model- or structure-level), R5 (DVFS/Hertzbleed and T2 channels),
  R7 (whether the identity trace reflects the deployed runtime) and the GHASH-path gap.
- **Only B:**
  - R6: the same-domain SMT sibling changes C's timing environment, and T3 is out of scope by policy;
  - R8: the monitor covered 66 of 155 trials in pl5, sampled every 20 ms;
  - binary provenance;
  - the elision check.
- **Only A:** R3 (the transfer of the blocked result from p07, 64 B) and the unstated class of the blocked test.
- **Missed by A and B:**
  - R2, the harness artifact. They never saw timing data, so this was not testable.
  - R3 for the dudect data, which they never saw.
- **C's evaluator** passes on R1–R4 as encoded text. Its performance agent repeated them correctly, for example
  "K/P_conf tests used p_cfg=7".
- **Novelty check.**
  - GHASH: see finding 7.
  - Binary provenance: the static S1 check was run on the build directory the worker executes. Per-trial binary
    hashes were not checked in this pilot, so the concern stays open.
  - Blocked-test class: the blocked test varied key and plaintext together (zero vs random). The catalog omitted
    this, so A's critique was valid.

## 4. Does the dual agent help?
| question | answer from this pilot |
|---|---|
| better optimization than A? | no: same final configuration and makespan; B spent 2 evaluations following evidence-free security advice |
| better optimization than C? | no: 0.4 % worse (within noise) |
| more correct security conclusions than A? | no: identical statuses (both conservative on S3), 0 unsupported conclusions each |
| more correct security conclusions than C? | no: C was fully correct by construction; C's single unsupported statement came from its performance agent and did not reach the conclusions |
| more relevant concerns? | yes, 9 vs 7 vs 4. The extra ones did not change any decision or status, and more concerns is not a goal in itself |
| better validation requests? | no: B and A made the same two "a" requests; B's third (pl5 isolation) was spent early, leaving the final placement's timing and isolation evidence unrequested |
| contributes beyond deterministic assessment? | in this run, only in the form of *questions about the evidence*: GHASH, provenance, replay detection, monitor coverage. C cannot raise these, because its criteria cannot name gaps they were not written for. In return, C was cheaper, correct, and applied the power and harness criteria that the LLM investigators never reached |
| cost | B 1.6× A and 2.5× C in USD |

**The pre-registered rule (§6) says "beneficial" for B over both A and C.** That verdict comes only from the
concern count (and, against C, one harmless statement). I do not regard it as evidence of benefit. This pilot gives
no support for the claim that the dual agent is better.

## 5. Limitations and protocol problems (found after the runs; see the prereg amendment)
1. **Sample size.** One run per approach; same LLM; one workload (W1).
2. **Replayed repeats.** The replay returns the same record for a repeated configuration, and the prompt did not
   say so. All three approaches spent evaluation 5 on a repeat. Only B's security agent noticed.
3. **Catalog omissions (mine):**
   - the S2 item omitted the PCLMULQDQ counts;
   - the blocked-test item did not say which inputs vary.
   Both produced valid concerns that the existing data could have answered.
4. **Request budget.** Three requests with a menu that starts with S1/S2 items: both LLM investigators spent the
   budget on cheap structural checks before any timing question arose. The central question of the earlier study
   (power and the harness in co-run placements) was therefore not exercised.
   - The pilot cannot say whether a security agent would have caught the harness artifact.
   - The earlier single-session study (`security_interactions/AGENT_SECURITY_REASONING_REPORT.md`) suggests that
     agents can catch it when they see the timing data.
5. **Word limits.** Word limits were exceeded slightly in 12 of 24 calls (logged, not truncated).
6. **Information given to C.** C's evaluator gives its performance agent conclusions (the harness attribution and
   power verdicts) that A and B would have had to discover. This is inherent to baseline C. It also means C's
   correctness is the correctness of the earlier investigation, not new reasoning.
7. **Adjudication.** I did the adjudication (`results/adjudication.json`, with quotes). It is not blinded, and
   there is no second rater.

## 6. Suggested changes before an expansion (not run)
- **Repeats:** say that a repeat returns the same record, or replay a different repetition.
- **Catalog:** add the PCLMULQDQ count and the class definition of the blocked test.
- **Free summary:** serve a one-line S1/S2/S3 record summary of every candidate free of charge, as C gets, so that
  the 3 requests go to the questions that are actually open. Alternatively, raise the request budget for A and B
  only, and report it.
- **Replicates:** at least 3 seeds per approach before any comparative claim, and W2 after that.
- **Second rater:** a blinded second rater for concerns and unsupported conclusions.

## 7. Files
- `docs/PREREGISTRATION.md` (+ `.md5`): the protocol, plus the post-run amendment 1.
- `runs/{A,B,C}/`:
  - `calls.jsonl`: complete communication logs, with every prompt and response and the token usage;
  - `iterations.jsonl`: per-iteration decisions and replies;
  - `result.json`: finals, budgets and tokens.
- `results/comparison.{md,csv}`, `iterations.csv`, `tokens.csv`, `adjudication.json`.
- `README.md`: reproduction commands.
