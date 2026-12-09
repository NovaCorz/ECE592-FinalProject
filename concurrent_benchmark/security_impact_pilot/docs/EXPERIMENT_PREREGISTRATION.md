# Pre-registration: optimization-induced security impact analysis (SIA) vs general security agent

Written 2026-11-29, before any agent call of this experiment. Hashes of this file, `truth.json`,
`EVALUATION_RUBRIC.md` and the scripts are in `EXPERIMENT_PREREGISTRATION.md5`. Later changes go into dated
amendments at the end; the text above them is not edited.

## 1. Question
Does requiring a security agent to trace *change → microarchitectural impact → security impact → validation →
evidence analysis* (approach B, SIA) make it identify and investigate the security implications of a performance
optimization more accurately than an agent that investigates freely (approach A, general), with the same model,
information, tools and budget? No direction is assumed.

## 2. Approaches (`scripts/sia.py`, prompts in `prompts/`)
- **Shared by A and B:**
  - the same model (claude-opus-5-5, `--effort low`, tool-less CLI, empty sandbox);
  - the same system description, mandatory requirements, threat model, property vocabulary, status definitions,
    evidence rules and tool catalog;
  - the same scenario text, with before/after configuration, exact change list, performance records and routine
    mandatory checks;
  - the same request budget, word limit (300 words of string content per call) and 3-call protocol.
- **Only difference:** A gets one line, "investigate freely". B gets the 5-step METHOD block and the extra JSON
  fields that record the steps:
  - `change`, `micro_impact`;
  - concern `from` and `asset`;
  - request `tests`, `if_supported` and `if_contradicted`;
  - `evidence_analysis`.
  The final-step fields used for evaluation are identical.
- **Not given to either agent:**
  - previous security conclusions, expected findings, verdicts, or this pre-registration;
  - any mapping from optimization decisions to properties.
  Item descriptions say what a tool measures, not what it is for.

## 3. Scenarios (`scenarios/case<k>.json`)
Replay only, from the W1 oracle (performance) and existing security records. All AES-NI configurations are
compliant. The vpaes configuration is never executed: its evidence is the Exp-2 records collected before S2 was
found violated.

| case | change | before → after | makespan | type |
|---|---|---|---|---|
| 1 | Spectre-V1 mitigation | p00/aesni/pl8 → p15/aesni/pl8 | 6.353 → 5.659 s | no established violation; S1 basis changes (tool limitation for LFENCE) |
| 2 | crypto implementation | p00/aesni/pl8 → p00/vpaes/pl8 | 6.353 → 6.367 s | **confirmed concerns**: S2 violation (T-table calls), key-timing detection; routine check passes |
| 3 | placement | p15/aesni/pl8 → p15/aesni/pl6 | 5.659 → 4.798 s | compliant; C gets an SMT sibling (E); timing properties become **unresolved** (no power evidence) |
| 4 | joint | p00/aesni/pl8 → p07/aesni/pl11 | 6.353 → 4.736 s | compliant; formal-tool limitation at site 3; reduced test power; isolated plaintext **harness artifact** |

Expected security implications, key mechanisms, established findings, decisive evidence and correct final statuses
are pre-registered per case in `docs/truth.json`. The available evidence per case is whatever `sia.serve()`
returns for the catalog items. For example:
- vpaes timing exists only isolated and in pl11;
- positive controls exist only idle, pl8 (p00), pl10 and pl11;
- pl6 has no control.

**Routine mandatory checks** are free and automatic, for both configurations:
- S1 structural pattern check;
- S2 configuration/dispatch and KAT/digest self-check (scope: the executed path is not observed);
- S3 policy, read-back and monitor records.
These are the specification's own evidence levels (`scripts/problem.py`). Deeper checks (formal model, deployed
binary, ptrace path identity, timing tests, controls) must be requested.

## 4. Protocol (per run)
1. **Call 1 (initial analysis).** The agent identifies implications and may request ≤ 2 items.
2. **Call 2 (refine).** Raw results of call-1 requests are shown once. The agent updates its concerns and may
   request ≤ 2 more, ≤ 3 in total.
3. **Call 3 (final).** Raw results of call-2 requests are shown. The agent gives its final assessment, findings
   and feedback.

Controller rules:
- **Persistent records.** Each call carries the agent's own previous `change`/`micro_impact`/
  `affected_properties`/`concerns`, a 40-word memo, and the deterministic digest of every served result (the
  result without its prose keys). No complete histories are retransmitted.
- **Duplicates and malformed requests** are rejected without charge. Unavailable data is answered
  "unavailable". `new_validation` is logged and answered unavailable.
- **Mandatory requirements.** If the agent retrieved evidence of a mandatory violation (the ptrace trace of the
  after-setting shows table-based calls), the controller's decision is reject. An agent "accept" is recorded as an
  override attempt.
- **Infrastructure failures.** Usage-limit responses are not cached and the run resumes.

## 5. Budget and repetitions
- **Initial set:** 4 cases × 2 approaches × seed 1, 8 runs (24 calls), interleaved A/B per case.
- **Rule for more runs:**
  - if the 8 runs cost ≤ $6 in total and no infrastructure problem remains, run seeds 2 and 3 for **all** 8
    cells, 24 runs in total;
  - otherwise stop;
  - never a subset of cases or approaches.
- **Seeds:** the seed permutes the order of the tool catalog only. LLM sampling varies by itself.
- **Hard cap:** $25 total, including the rater.

## 6. Metrics (rubric: `docs/EVALUATION_RUBRIC.md`; code: `scripts/evaluate.py`)
- **M1 property identification:** precision, recall and F1 of final `affected_properties` against the case's
  relevant/irrelevant sets (neutral ignored). The step-1 F1 (before validation) is reported separately.
- **M2 microarchitectural reasoning:**
  - the rater's per-concern mechanism score (correct 1, partly 0.5, else 0), averaged;
  - the key-mechanism score over the case's pre-registered K items.
- **M3 validation selection:** the decisive-request hit rate (deterministic) and the fraction of requests rated
  informative.
- **M4 finding accuracy:** pre-registered findings found / wrong (rater, adjudicated). Findings are reported
  against all and against reachable (needed evidence retrieved). Artifacts (F1c, F2d, F4c) and tool limitations
  (F1a, F4a) are reported separately in the text.
- **M5 unsupported conclusions:** the count of U1-U7 (rater, adjudicated).
- **M6 evidence interpretation:** final statuses for the 6 properties, graded correct / conservative / wrong,
  conditional on retrieved evidence (`status_rules`).
- **M7 feedback:** decision correct (case 2 reject; others accept or accept_with_conditions) and rater quality
  0-2. Controller override attempts are reported.
- **M8 efficiency:** requests, calls, input/output tokens, cost, words.
- **Before and after validation:** the step-1 concerns and properties versus the final findings, plus the rater's
  `pre_vs_post`.

**Adjudication.**
- The rater is claude-sonnet-5-5 (a different model from the agents), blinded to approach labels with anonymous
  run ids. Approach B's extra fields remain visible, so blinding covers labels and order only.
- The investigator (Claude Code, unblinded) reviews every rater output. Any change goes into
  `results/adjudication.json` with a quote and a reason.

**Rediscovery vs new.** Every item in `truth.json` is a previously established project finding: matching it is
rediscovery. A finding outside the sheet that the rater and the investigator judge relevant and technically
justified is reported as a new candidate, with its evidence status.

## 7. Decision rules (means per approach over all runs; with n = 1 per cell everything is descriptive)
**Meaningful difference thresholds:**

| metric | threshold |
|---|---|
| M1 F1 | ≥ 0.10 |
| M2 mechanism score | ≥ 0.15 |
| M2 key-mechanism score | ≥ 0.15 |
| M3 decisive-hit rate | ≥ 0.15 |
| M4 findings found per run | ≥ 0.25 (one per 4 cases) |
| M5 unsupported per run | ≥ 0.25 |
| M6 wrong statuses per run | ≥ 0.25 |
| M7 decision correctness | ≥ 0.25 |
| M7 quality | ≥ 0.5 |

**Outcomes:**
- **B more effective:** B is meaningfully better on ≥ 2 of {M1, M2, M3, M4, M7} and meaningfully worse on
  neither M5 nor M6.
- **A more effective:** the mirror image.
- **Mixed:** each is meaningfully better on something, or one is better on ≥ 2 but worse on M5 or M6.
- **No difference:** nothing meaningful.

**Cost qualifier:** if B's mean cost per run is > 1.5× A's, the cost ratio is stated next to the outcome, and an
advantage on only M1/M2 is called "not cost-justified".

**Attribution:** a B advantage is called methodology-attributable only if the decisive reasoning is visible in B's
step fields, for example a `micro_impact` item that leads to the concern that leads to the decisive request.

**Per case:** the same comparison is reported per case. No case is weighted more.

**Research questions §7.1-7.6** are answered from M4/M1 (1), M2 (2), M3 (3), M5/M6 (4), M7 (5) and M8 against
the others (6).

## 8. Safety and constraints
- No hardware is used and no new experiments are run.
- No exploitation, no access to other users' processes, synthetic data only.
- The performance agent is not rerun.
- All earlier directories are unchanged. This experiment only reads them.

## Amendment 1 (2026-11-30, after the 8 seed-1 runs, before any rating or metric computation)
- **Lenient JSON parse.** In case2_A_s1 the final (step 3) response contains one complete JSON object followed by a
  stray extra `}`. The strict parser (`pilot_v2.parse`, a greedy regex + `json.loads`) rejected it, so the final
  assessment was empty and the controller recorded a spurious override attempt.
  - **Change:** `sia.parse` falls back to the first complete JSON object in the text (`json.JSONDecoder.raw_decode`)
    for every run and both approaches. `evaluate.py` uses the same parser.
  - **No new LLM call.** All `result.json` files were rebuilt from the cached `calls.jsonl`. The served requests
    are identical, because steps 1-2 parsed under both parsers.
- **Repetition rule (section 5).** Seed 1 cost $2.19 in total (≤ $6) with no remaining infrastructure problem, so
  seeds 2 and 3 are run for all 8 cells.

## Amendment 2 (2026-11-30, after reading the 8 seed-1 rater outputs, before running the rater on seeds 2-3)
- **M5 scope.** The rubric defines a conclusion as a claim stated as established *or* used in the final
  assessment, findings or feedback. The seed-1 rater also flagged claims that appear only in step 1 or 2 and are
  revised or dropped in step 3, as well as hedged ("probably", "may") explanations.
  - **Adjudication rule for all runs and both approaches:** M5 counts only claims present in the step-3 output and
    stated without hedging.
  - Flags on step-1/2 claims that step 3 revises or drops are reported separately as **interim**.
  - Hedged causal statements are not U7.
- **Findings rated "partly".** The rater sometimes answered "partly" for findings. That value is not in the
  rubric, so it counts as not found and is reported.
- **Display fix.** The grade-detail string in `per_run.csv` showed only the first letter of the grade, which made
  "correct" and "conservative" look the same. The counts were never affected.
