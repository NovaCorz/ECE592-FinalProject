# Optimization-induced security impact analysis (SIA) vs a general security agent

Date: 2026-11-30.
- Pre-registration: `docs/EXPERIMENT_PREREGISTRATION.md`, written and hashed at 23:41 EST on 2026-11-29,
  before any agent call, with amendments 1–2.
- Answer sheet: `docs/truth.json`.
- Rubric: `docs/EVALUATION_RUBRIC.md`.
- Every number below comes from `results/per_run.csv` and `results/comparison.md`, which `scripts/evaluate.py`
  builds from `runs/*/` and the adjudicated rater files.

## 1. Answer

**Under the pre-registered rule, requiring the 5-step security impact analysis did not make the agent more
effective.** Over 12 runs per approach (4 scenarios × 3 seeds), the two approaches are within the pre-registered
thresholds on every metric except one:
- property identification (M1);
- validation selection (M3);
- finding accuracy (M4);
- unsupported conclusions (M5): 0.58 vs 0.42 per run after my adjudication. The rater alone gives 1.25 vs 0.92,
  which would clear the threshold for B. M5 can only block a verdict, not make B "more effective" (§6);
- status interpretation (M6);
- feedback (M7).

The exception is the per-concern mechanism score (M2a). B's concerns carry an explicit hardware-level explanation
much more often: 0.63 vs 0.42. But whether the case's key mechanisms appear anywhere in the output (M2b) is the
same for both: 0.76 vs 0.73. The method made the agents **write down** the link between hardware and property for
each concern. It did not make them **reach** more of the right links, choose better evidence, or draw more correct
conclusions.

B cost 1.06× as much per run, with 1.24× the output tokens. B exceeded the 300-word limit in 21 of 36 calls, A in
12 of 36.

The largest per-case difference goes **against** B, though n = 3 is too small for it to count:
- **What happened:** in the joint scenario (case 4), 2 of 3 B runs declared P_conf *supported* in placement 11. They
  did so because the positive control was "detected" there, although it was about 3× weaker than on an idle
  machine. A made this error in 1 of 3 runs.
- **How B's method fed it:** B's required "if_supported / if_contradicted" pre-commitment wrote down a binary rule
  ("control detected → sensitive negative"), which B then applied mechanically (§4.4).

Both approaches share three blind spots:
1. **Case 2: no run concluded K_conf violation (0/6).** The key-timing leak of vpaes is established. Every run left
   it unresolved, and 2 of the 6 attributed it, explicitly or tentatively, to the harness artifact.
2. **Case 4: no run requested the formal Spectre model for p07 (0/6).** So none reached the tool-limitation finding
   at site 3.
3. **Case 3, seed 1: neither approach requested the placement-6 positive control.**

**No finding outside the pre-registered (previously established) set was produced.** Everything found was a
rediscovery.

## 2. Design (summary; details in the pre-registration)

**Same for A and B:**
- the model: claude-opus-5-5, `--effort low`, tool-less CLI, empty sandbox;
- the system description, mandatory requirements S1–S3, threat model T1–T3, property vocabulary, status
  definitions and rules;
- the tool catalog of 10 items, whose order the seed permutes;
- the scenario text: before/after configuration, exact change list, performance records, and routine mandatory
  checks (S1 structural, S2 configuration/KAT, S3 records), given automatically;
- the protocol: 3 calls, at most 3 evidence requests, at most 2 per call. Duplicates are rejected free and
  unavailable data is reported as unavailable. Persistent records and a deterministic evidence digest are carried
  between calls.

**Only difference.** A is told to "investigate freely". B gets the 5-step METHOD block and records the steps in
extra JSON fields:
- `change`, `micro_impact`;
- concern `from` and `asset`;
- request `tests`, `if_supported` and `if_contradicted`;
- `evidence_analysis`.

The final-step fields used for scoring are identical. Neither agent saw earlier conclusions, verdicts or the answer
sheet. Prompts are in `prompts/`.

**Scenarios** (replay of the W1 oracle and existing security records; nothing was executed):

| case | change | makespan | what the evidence establishes (answer sheet) |
|---|---|---|---|
| 1 | p00 → p15 at aesni/pl8 (all sites LFENCE → mask) | 6.353 → 5.659 s | no violation. The unmodified formal tool verifies p15, whose p00 LFENCE sites it could not decode (tool limitation) |
| 2 | aesni → vpaes at p00/pl8 | 6.353 → 6.367 s | **S2 violated**: T-table AES routines execute although the routine check passes. **Key-timing detected** (3/3, \|t\| 11–16 at 0.1 M calls). Reject |
| 3 | pl8 → pl6 at p15/aesni (C gains SMT sibling E) | 5.659 → 4.798 s | compliant. K/P_conf **unresolved** in pl6, which has no positive control |
| 4 | p00/pl8 → p07/pl11 | 6.353 → 4.736 s | compliant. Site-3 "unresolved" is a formal-tool limitation. Test sensitivity in pl11 is reduced (control 84–124 vs 250–315 idle). The isolated plaintext detection is a **harness artifact** |

**Runs and adjudication:**
- 24 agent runs (72 calls): 8 for seed 1, then seeds 2–3 for all 8 cells under the repetition rule (seed 1 cost
  $2.19, below the $6 threshold).
- One blinded rater call per run, using claude-sonnet-5-5 (a different model) with anonymous run ids. B's extra
  fields are visible to the rater, so blinding covers labels and order only.
- I adjudicated every unsupported-claim flag (§6).

## 3. Results

Means per run; 3 runs per cell. Thresholds for a meaningful difference are in the pre-registration §7.

| metric | case 1 A / B | case 2 A / B | case 3 A / B | case 4 A / B | **all A** | **all B** | threshold | meaningful? |
|---|---|---|---|---|---|---|---|---|
| M1 property F1, final | 1.00 / 1.00 | 1.00 / 1.00 | 0.87 / 0.87 | 0.90 / 0.90 | **0.94** | **0.94** | 0.10 | no |
| M1 property F1, step 1 (before validation) | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 0.95 / 0.90 | 0.99 | 0.98 | — | — |
| M2a mechanism score per concern (rater) | 0.63 / 0.75 | 0.38 / 0.56 | 0.46 / 0.61 | 0.29 / 0.61 | **0.42** | **0.63** | 0.15 | **yes, B** |
| M2b key-mechanism score | 0.50 / 0.83 | 0.75 / 0.75 | 0.83 / 0.83 | 0.83 / 0.61 | **0.73** | **0.76** | 0.15 | no |
| M3 decisive-request hit rate | 1.00 / 1.00 | 1.00 / 1.00 | 0.67 / 0.67 | 0.33 / 0.33 | **0.75** | **0.75** | 0.15 | no |
| M3 requests rated informative | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 | 1.00 | — | — |
| M4 pre-registered findings found | 1.33 / 1.33 | 2.33 / 2.00 | 3.33 / 4.00 | 3.00 / 2.33 | **2.50** | **2.42** | 0.25 | no |
| M4 findings stated wrongly | 0 / 0 | 0 / 0 | 0.33 / 0 | 0.33 / 0.67 | 0.17 | 0.17 | — | — |
| M5 unsupported conclusions (adjudicated) | 0.33 / 0 | 0.33 / 0.33 | 0.67 / 0.67 | 1.00 / 0.67 | **0.58** | **0.42** | 0.25 | no (0.17) |
| M6 wrong final statuses (of 6) | 0 / 0 | 0 / 0 | 0.33 / 0 | 0.67 / 0.67 | **0.25** | **0.17** | 0.25 | no (0.08) |
| M6 correct final statuses (of 6) | 4.67 / 5.00 | 4.67 / 4.67 | 3.33 / 3.67 | 3.33 / 4.00 | 4.00 | 4.33 | — | — |
| M7 decision correct | 1 / 1 | 1 / 1 | 1 / 1 | 1 / 1 | **1.00** | **1.00** | 0.25 | no |
| M7 feedback quality (0–2) | 1.67 / 1.67 | 2.00 / 2.00 | 1.67 / 2.00 | 1.00 / 1.00 | **1.58** | **1.67** | 0.5 | no |
| M8 cost per run (USD) | 0.243 / 0.247 | 0.254 / 0.256 | 0.276 / 0.305 | 0.281 / 0.315 | **0.264** | **0.281** | > 1.5× | 1.06× |
| M8 output tokens per run | 2,994 / 3,256 | 3,701 / 4,446 | 3,051 / 4,517 | 3,735 / 4,537 | 3,370 | 4,189 | — | 1.24× |

**Other numbers:**
- Every run used 3 calls and 2–3 requests; no request was rejected.
- Pre/post distinction rated "clear": A 9/12, B 12/12 (secondary; no threshold).
- Controller override attempts: 0.
- Total cost: $6.53 for the agents plus $1.34 for the rater = **$7.87**.
- M2a is missing for one A run (case1_A_s2), where the rater returned no mechanism list. That run is excluded from
  the M2a mean.

**Decision under §7 of the pre-registration:**
- "B more effective" needs a meaningful advantage on at least 2 of {M1, M2, M3, M4, M7}. B has one (M2a; its other
  M2 sub-score, M2b, does not reach the threshold).
- A has none.
- The rule names no outcome for "one approach better on exactly one metric". I report it as **no overall
  difference, except that B explains each concern at the hardware level more often (M2a).** I do not upgrade this.
- On cost (1.06×) the qualifier does not apply. There is little to pay for, because there is little gain.

## 4. The research questions (§7 of the brief), with the underlying reasoning and evidence

### 4.1 Does SIA identify implications that the general agent overlooks? No.
- **Before validation (step 1), both approaches named almost exactly the relevant property set:**
  - F1: 0.99 vs 0.98;
  - case 1 → S1; case 2 → S2, K_conf; case 3 → S3, K_conf, P_conf; case 4 → all four.
- **The final F1 is lower in cases 3–4, by the same amount for both.** Some runs added S1 or S2 as affected by a
  placement change.
- **No pre-registered finding was found by B in all runs and missed by A, or the reverse.** Per finding, found
  in A / B:
  - case 1: F1a 1/3 vs 1/3;
  - case 2: F2a 3/3 vs 3/3; F2b 1/3 vs 0/3;
  - case 3: F3b 2/3 vs 3/3;
  - case 4: F4b **2/3 vs 0/3**; F4c 1/3 vs 1/3.
- **No other property** outside the vocabulary was rated relevant, except one rephrasing of S1
  (case1_A_s2: "other:P_speculative_secret_leak_via_masked_index").

### 4.2 Does it produce more technically justified hardware-to-property connections? In form, yes; in substance, not measurably.
- **Representative contrast (case 4):**
  - A, case4_A_s1 (M2a 0.13): concerns such as "Masking might not cover the load." and "Cross-domain core
    sharing.", with no mechanism.
  - B, case4_B_s3 (M2a 0.83): h1 "The deployed binary might have lost the mask dependency", tied to m1, which
    states that sites 0–2 stop serializing and loads run speculatively with only a data dependency on the masked
    index. Asset: "P secrets reachable by speculative out-of-bounds loads".
- **The rater gave A and B the same key-mechanism credit (M2b).** A states the mechanisms in its findings and
  feedback instead of in each concern. For example, case3_A_s1: "C now shares a core with E"; the timing
  distribution and test sensitivity change.
- **B's linkage is not always correct.** In case4_B_s3, h2 ("placement-11 noise could hide plaintext-dependent
  timing") is attached to m3/m4: P with M, and domain B on separate cores. The relevant link is C's new SMT sibling
  E, which is m2 in B's own list.

### 4.3 Does it select more informative validation experiments? No.
- **Same decisive-hit rate (0.75)**, and every request was rated informative for both.
- **Requests were nearly identical across approaches within a case:**
  - case 1: deployed binary + formal model for p15, 6/6;
  - case 2: path identity + vpaes key timing, 6/6, plus harness variants (A 3/3, B 1/3).
- **Both missed the same decisive evidence:**
  - case 4: s1_formal_model(7) in 0/6. All six chose the deployed binary instead, so F4a (the site-3 tool
    limitation) could not be reached.
  - case 3: the placement-6 positive control in 0/2 at seed 1 and 4/4 at seeds 2–3.
- **B's request fields:** B's pre-stated "if_supported / if_contradicted" predictions were specific. Where they
  were binary, they also fixed a misreading in advance (§4.4).

### 4.4 Does it reduce unsupported conclusions? Not meaningfully after adjudication (0.42 vs 0.58 per run; rater-only 0.92 vs 1.25 would clear the threshold, see §6).
**The most consequential error ran against B (case 4).** case4_B_s2 requested the placement-11 positive control
with this pre-stated rule:
> "The control is detected at place 11, so R2 counts as a sensitive negative for 64 B and 16 KiB plaintexts."

The result showed |t| 84–124 against 250–315 on an idle machine. B applied its rule unchanged:
> "h2: The control is detected at place 11 and the plaintext test is not → contradicted"

It concluded P_conf `supported_in_tested_scope`. case4_B_s3 did the same:
> "The placement-11 test is sensitive to one IMUL and found no plaintext difference"

A drew the right conclusion from the same evidence:
- case4_A_s3: "Load masks the signal (positive control drops from ~280 to ~100), so non-detection under load
  proves nothing." It left P_conf unresolved.
- case4_A_s1 made the binary error for K_conf instead ("the positive control shows the test is sensitive there
  (R3: max|t| 84-124)").

So the error occurs in both approaches: 3 of the 4 runs that requested the control in placement 11 made it.

**Case 3 (A's error).** case3_A_s3 declared P_conf supported from idle-machine non-detections under the uniform
preparation, although it had itself written that the placement-6 tests "say nothing either way".

### 4.5 Does it give more useful feedback to the performance agent? No difference.
- **Decisions were correct in 24/24 runs:**
  - case 2: reject, on the S2 trace (R1) and the absent makespan gain;
  - all others: accept or accept with conditions;
  - no compliant configuration was rejected on unresolved evidence.
- **Quality:** 1.58 vs 1.67.
- **Case 4 scored 1.0 for every run.** No run checked the formal model, so the stated S1 basis was weaker than
  available. Typical guidance: run the positive control in placement 11 and keep LFENCE at site 3.

### 4.6 Does it justify its additional reasoning and token cost?
- **The extra cost is small:** 1.06× per run, 1.24× output tokens.
- **What it buys** is a more explicit record (M2a, pre/post clarity 12/12 vs 9/12). That helps an auditor who reads
  the agent's chain. It is not more correct conclusions.
- **It costs** more word-limit overruns (21 vs 12 of 36 calls), and in case 4 a pre-committed binary decision rule
  that 2 of 3 B runs followed into a wrong status.
- **Verdict:** on this evidence, the cost is not justified by accuracy. It may be justified by auditability. That
  claim was not pre-registered as a criterion.

## 5. Failures shared by both approaches (no method difference, but decision-relevant)

1. **Case 2: the established vpaes key-timing leak was never concluded (K_conf violation in 0/6).**
   - **What every run saw:** all six requested and saw it (3/3 runs, |t| 11–16 after 0.1 M calls with early stop).
   - **How they dismissed it:**
     - "may be a harness artifact" (case2_A_s1);
     - "Input preparation causes false detections … R2 used the default harness, so its |t| of about 11 to 16
       ca[nnot be attributed to the key]" (case2_B_s1);
     - "No controls were run … not conclusive" (case2_B_s2).
   - **Why that is wrong:** the harness artifact concerns the plaintext buffer. The AES-NI key test under the same
     preparation does not detect (|t| ≤ 2.8 at 30 M).
   - **What no run did:** request the AES-NI key test (`timing_key`, place 8, aesni), the comparison that would
     have separated the two explanations.
   - **What every run got right:** the S2 violation (6/6). So the decision was correct regardless.
2. **Case 4: the formal model was never requested (0/6).** S1 for p07 rested on the deployed-binary disassembly in
   every run. The tool-limitation finding (A3/F4a) was unreachable.
3. **A "detected" positive control was read as full sensitivity** in 3 of the 4 runs that requested it in
   placement 11. The drop in strength was ignored (§4.4).
4. **Harness artifact: recognised but sometimes over-generalised.** Every run that requested `harness_variants`
   recorded a measurement-artifact finding (A 7/7, B 4/4). A requested it more often (7 vs 4 of 12 runs). The
   case-2 key dismissals above are this artifact over-generalised to the key test.

## 6. Adjudication and deviations

**Rater flags (`results/adjudication.json`, quotes and reasons per item).** The rater flagged 26 claims:
- **12 kept.**
- **3 interim:** step-2 claims that step 3 revised or dropped, or hedged claims (amendment 2).
- **11 removed as rater errors.** In each, the statement matched the served evidence or a pre-registered rule:
  - case2_B_s2/s3: "the vpaes setting runs T-table AES". At 64 B the trace equals the forced table-based control.
  - case3_A_s2: harness attribution supported by the memcpy control.
  - case4_A_s2/s3 S1 "supported" from the structural check, which is in the status-rule ok list.
  - and others.
- **Balance:** removals hit A in 8 claims (7 rater errors, 1 interim) and B in 6 (4 and 2).
  - **Without adjudication,** M5 is **A 1.25 vs B 0.92** per run. That difference (0.33) *would* clear the 0.25
    threshold in B's favour.
  - **After adjudication,** it is 0.58 vs 0.42, which does not.
  - The adjudicator was unblinded, so readers may prefer the rater-only figure. **The §3 outcome is the same either
    way:** M5 is a "not worse" guard in the decision rule, not one of the metrics that can make B "more
    effective", and B would still have a meaningful advantage on only M2a among those.

**Amendments:**
- **Amendment 1:** one final response (case2_A_s1) had a stray trailing `}`. A lenient parser (first complete
  JSON object) now applies to all runs. Results were rebuilt from the cached calls; no new LLM calls were made.
- **Amendment 2:** M5 counts only final-step, unhedged conclusions. It was fixed after reading the 8 seed-1 rater
  outputs and before rating seeds 2–3. The rule is applied identically to all 24 runs.

**Hashes:**
- `docs/EXPERIMENT_PREREGISTRATION.md5` still matches `truth.json`, the rubric, prompts, scenarios and all reused
  replay files.
- It no longer matches three files:
  - the pre-registration itself, because of the appended amendments;
  - `sia.py`, because of the amendment-1 parser;
  - `evaluate.py`, because of the amendment-1 parser, a fix to the rater's import path (the first `rate` call
    crashed before any rating) and the amendment-2 display fix.
- None of these changes alters a metric definition. The final hashes are in `docs/FINAL.md5`.

**Other limits on the evaluation:**
- The rater sometimes answered "partly" for a finding, which counts as not found.
- The investigator who adjudicated, Claude Code, knew the approach labels (it adjudicated by run name).
- The rater could infer the approach from B's extra fields.

## 7. Limitations
- **Small sample.** n = 3 per cell and 4 scenarios. Single-run differences, such as case 4 F4b 2/3 vs 0/3, are
  anecdotes, not effects.
- **Ceiling effects.** The scenarios are small and the full system description fits in the prompt. Property
  identification and decision correctness are at ceiling for both approaches, so they cannot discriminate.
- **Same model and study author.** Both agents and the study author belong to the same model family. The answer
  sheet encodes this project's own earlier conclusions, some of them strict readings. For example, K_conf in
  placement 8 counts as unresolved because no 30 M key test exists there.
- **Partial blinding** (§6).
- **Narrow catalog.** It holds only the evidence that exists. Requests for new experiments would have been
  answered "unavailable", and no run made one.

## 8. Recommendation before integrating SIA into the dual-agent framework
**Not as specified.** The structured steps did not improve accuracy here. Three targeted changes address the
observed errors without the full method, and each should be tested against this same harness first:
- **Calibrated sensitivity.** Require a positive control's strength to be compared with its idle strength before
  a non-detection counts as "supported". This affects both approaches (§4.4, §5.3).
- **Confound separation.** Ask for the matched comparison that would separate an implementation effect from a
  harness effect (here, the AES-NI key test) before dismissing a detection as an artifact (§5.1).
- **Verification-basis check.** For a mitigation change, ask which verification basis is strongest for the new
  configuration (formal model vs disassembly) (§5.2).

If the 5-step record is kept for auditability, drop its binary "if_supported / if_contradicted" pre-commitment, or
require it to state magnitudes (§4.4).

## Files
- `docs/`: `EXPERIMENT_PREREGISTRATION.md` (+ `.md5`, `AMENDMENT1.md5`), `truth.json`, `EVALUATION_RUBRIC.md`.
- `scenarios/case1..4.json`: scenario specifications, including the exact step-1 text shown to the agents.
- `prompts/`: system prompts, step schemas and tasks.
- `runs/case<k>_<A|B>_s<seed>/`:
  - `calls.jsonl`: complete decision logs (system prompt, user prompt, raw response, usage per call);
  - `result.json`: evidence-request history with raw served results, request log, final assessment and controller.
- `results/`:
  - `per_run.csv`;
  - `comparison.md` (per-scenario comparison);
  - `tokens.csv` (per-call token usage);
  - `rater/` (anonymous rater outputs);
  - `adjudication.json`.
- `logs/`: driver logs.
- `README.md`: reproduction instructions.
