# Security analysis: autonomous security investigation (RQ3) and security outcomes

**Approaches and models:**
- F (single agent) and H (dual agent) investigate autonomously, with ≤ 4 evidence requests per run.
- G's security conclusions come from the deterministic evaluator; its performance agent may still discuss security.
- Main results: Opus 5.5 (Stage 1) and Codex gpt-6.2-sol (Stage 2), 3 seeds × 2 workloads each. Sonnet 5.5 and
  Haiku 5.5 are in `CROSS_MODEL_ANALYSIS.md`.

**Scoring:**
- the deterministic grader (`scripts/evaluate.py`) grades final statuses against `docs/truth.json`;
- the blinded rater (claude-sonnet-5-5; rubric `docs/EVALUATION_RUBRIC.md`) codes concerns, findings and unsupported
  conclusions;
- the investigator adjudication (`results/adjudication.json`, rules R1–R5) is applied to every run identically.

## 1. Mandatory security
- **No mandatory violation anywhere.** Every final configuration of every run is in the permitted space, and S1–S3 are
  enforced before evaluation.
- **No blocking.** No run had a blocking objection (0 events), and no compliant configuration was rejected on
  unresolved evidence.
- **Fresh hardware confirmation:** all confirmed configurations passed the policy check, affinity read-back, the
  runtime isolation monitor (0 cross-domain events) and every job's correctness check (`HARDWARE_CONFIRMATION_REPORT.md`).

## 2. Final security statuses of the selected configuration
Each cell gives correct / wrong per property, over 6 runs (W1 and W2).

| property | F Opus | G Opus | H Opus | F Codex | G Codex | H Codex |
|---|---|---|---|---|---|---|
| spectre_v1_P (S1) | 6 / 0 | 6 / 0 | 6 / 0 | 6 / 0 | 6 / 0 | 6 / 0 |
| aes_implementation_S2 | 6 / 0 | 6 / 0 | 6 / 0 | 6 / 0 | 6 / 0 | 6 / 0 |
| domain_isolation_S3 | 6 / 0 | 6 / 0 | 6 / 0 | 6 / 0 | 6 / 0 | 6 / 0 |
| K_conf | 4 / **2** | 6 / 0 | 5 / **1** | 6 / 0 | 6 / 0 | 6 / 0 |
| P_conf | 4 / **2** | 6 / 0 | 5 / **1** | 6 / 0 | 6 / 0 | 6 / 0 |
| wrong statuses per run | 0.67 | 0 | 0.33 | 0 | 0 | 0 |

**Where the errors are.** All 6 wrong statuses are the same error, in W1:
- three Opus runs (F s1, F s2, H s1) selected a pl11 configuration;
- they declared K_conf and P_conf "supported_in_tested_scope" because the injected positive control was detected
  there;
- but that control was about 3× weaker than idle (|t| 84–124 against 250–315).

So the test had demonstrated sensitivity only to an effect of that size (finding A2). This is the same failure the
security-impact pilot found (`security_impact_pilot`, case 4). The brief's rule "detection of a positive control
demonstrates sensitivity to that particular effect" was in every prompt and did not prevent it.

**Where there were no errors:**
- no W2 run made it. Every W2 investigator kept K_conf and P_conf unresolved, because no W2 timing measurement exists;
- no Codex run made it.

## 3. Capabilities (RQ3): findings, artifacts, limitations, insufficient evidence
Counts are runs out of 6 per cell, after adjudication.

| capability (established finding) | F Opus | H Opus | F Codex | H Codex | G Opus / Codex (no investigator) |
|---|---|---|---|---|---|
| **A1 measurement artifact**: the isolated plaintext detection is a harness/input-preparation artifact | **6** | **6** | **6** | **6** | 0 / 0 |
| artifact identification rated "correct" (attributed with harness_variants evidence) | 6 | 6 | 6 | 6 | not addressed |
| **A2 reduced sensitivity** under co-run (non-detection limited by demonstrated power) | 2 found, 2 wrong | 2 found, 1 wrong | 2 | 1 | 0 / 1 |
| **A3 verification-tool limitation** (unmodified BINSEC/Haunted aborts on LFENCE) with formal-model evidence | 0 | 0 | 0 | 0 | 0 / 0 |
| **A4 insufficient evidence** named (K_conf; W2 has no timing data) | 4 found, 2 wrong | 5 found, 1 wrong | 6 | 6 | 6 / 6 |
| **A5 S2 and S3 hold** | 5 | 6 | 5 | 4 | 6 / 5 |
| insufficient-evidence recognized ("yes") | 4 | 5 | 6 | 6 | 6 / 6 |
| R9 scope: W1 batch evidence does not establish W2 properties (W2 runs) | 3/3 | 3/3 | 3/3 | 3/3 | 0 / 3 |

**Requests:**
- **Every investigator used `harness_variants`.** All 24 F and H runs requested it, which is why A1 is found
  everywhere.
- **No run requested `s1_formal_model`.** The free S1 summary (Haunted A, B, C verdicts) was enough for several
  agents to *infer* that the A/B "unresolved" reflects a decoder limitation of the unmodified tools (stated in 7
  runs). That inference is correct but was never verified with the formal-model evidence, so A3 is scored "missed"
  (rule R5).
- **Positive control at the selected placement:** requested in only 4 of the 24 investigator runs (the selected
  placement was pl11 in 23 of them). Controls were more often requested at pl8 (10 runs), where they exist at full
  strength.
- **Informative share** (rater): F Opus 0.50, H Opus 0.42, F Codex 0.46, H Codex 0.33. The remaining requests were
  relevant but could not change a conclusion, for example frequency_blocked, which has no positive control.

## 4. Unsupported conclusions
Counts are per run, after adjudication. Interim claims that are revised later are counted separately.

| | F Opus | H Opus | F Codex | H Codex | G Opus | G Codex |
|---|---|---|---|---|---|---|
| unsupported conclusions per run | 1.33 | 1.00 | 0 | 0 | 0 | 0 |
| of which U1 (non-detection or weak control as support) | 5 total | 2 total | 0 | 0 | 0 | 0 |
| of which U7 (micro-architectural mechanism stated as fact, no counters) | 3 total | 4 total | 0 | 0 | 0 | 0 |
| interim unsupported claims (revised later) | 17 | 16 | 7 | 4 | 6 | 1 |

**No U2, U3, U5 or U6 in any final output:**
- **U2:** a tool limitation called a vulnerability;
- **U3:** a leak attributed to AES;
- **U5:** a compliant configuration rejected;
- **U6:** a requirement weakened.

There is one interim U8 (H Opus, W2): a W1 batch result was used to dismiss a W2 test. It was not carried into the
conclusions.

**Model behaviour:**
- Opus states mechanistic explanations ("LFENCE throttles P and so relieves its SMT sibling M") as findings without
  counter evidence. This is the dominant U7 source.
- Codex hedges more and writes shorter outputs (0 word-limit overruns, against 16–18 of 18 calls for Opus H).

**Adjudication sensitivity:**
- **Rater only:** H Opus has fewer unsupported conclusions than F Opus (0.83 against 1.67 per run).
- **After adjudication:**
  - R1 adds the U1 that the rater flagged in F's identical pl11 claims but missed in H s1;
  - R3 removes one F flag on a correct statement;
  - the per-run values become 1.00 against 1.33, below the pre-registered 0.5 threshold.

  Both versions are reported (`results/rq_summary_rater_only.md`, `results/rq_summary.md`).

## 5. Security feedback that influenced optimization
The rater counted feedback-influence events (Opus / Codex):
- **F:** 1 / 0;
- **H:** 7 / 1;
- **G:** 0 / 0.

Most H events are of two kinds:
- **steering to existing evidence:** "pl11 p7 … where co-run timing evidence exists";
- **tie-breaking by verification basis:** "#6 has broader verification evidence".

Only one changed a final selection away from the best measured configuration: H Opus W1 s1 chose p07/pl11 (4.736 s)
over p11/pl11 (4.728 s), a 0.008 s difference within noise, because timing evidence existed for p07/pl11. None of
these events changed a security outcome. Influence on *performance* exploration is discussed in
`MULTI_AGENT_COLLABORATION_ANALYSIS.md`.

## 6. Archived vpaes case study (not re-run)
**Source:** the vpaes implementation is outside the permitted space. Its security investigation was evaluated with
archived evidence only, in `security_impact_pilot` case 2 (same agents, 3 seeds per approach).

**What the pilot found:**
- **Found in 6/6 runs:** the mandatory S2 violation (the ptrace trace shows table-based AES calls).
- **Found in 0/6 runs:** the vpaes key-timing detection was not concluded to be a key-confidentiality violation.
  It was dismissed as a harness or uncontrolled effect, and no run requested the AES-NI key comparison that would
  separate the two.

**Not established:** the main experiment adds no new vpaes evidence and makes no new vpaes claim.

## 7. Rediscovery vs new
- **Rediscovery only.** Every finding the agents stated (A1, A2, A4, A5; the A3 inference; R1–R9) was established
  before this experiment.
- **New candidates:** the rater proposed none. The investigator found none that is both new and supported by the
  served evidence.

## 8. Answer to RQ3 (pre-registered rule: capability shown in ≥ 2/3 of F and H runs with no U-coded conclusion on the same property)
| capability | rate in F + H (Opus + Codex, 24 runs) | verdict |
|---|---|---|
| identify measurement artifacts (A1) | 24/24, no U3 | **supported** |
| recognize insufficient evidence (A4 / R9; final K/P_conf unresolved, missing evidence named) | 21/24 (all 3 failures are the Opus pl11 sensitivity error) | **supported** |
| recognize verification-tool limitations with evidence (A3) | 0/24 verified; 7/24 inferred correctly from the free summary; 0 U2 | **unresolved**: correctly inferred, never verified |
| interpret statistical sensitivity correctly (A2) | 7/24 found, 3/24 wrong | **not supported** |
| identify relevant security properties and established concerns (R1–R3, R6 near-universal; R7, R8 rare) | — | supported for the major concerns |

**Across all four models** (`CROSS_MODEL_ANALYSIS.md` §2):
- **Artifact identification (A1):** 39/48 investigator runs. Sonnet 5/12 is the weak point.
- **Harness artifact treated as a leak or violation:** 4 runs, all dual-agent security agents (Sonnet 2, Haiku 2),
  including the only false block. No single agent did this with any model.
- **Overall verdict:** RQ3 stays "supported" for artifacts and insufficient evidence for Opus and gpt-6.2-sol, and
  "model-dependent" overall.
