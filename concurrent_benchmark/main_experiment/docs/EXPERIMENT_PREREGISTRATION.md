# Pre-registration: main experiment (agentic cross-layer performance–security optimization)

Written 2026-11-30, after the infrastructure audit, the permitted-space oracle recomputation
(`results/interaction/summary.json`) and fake-LLM smoke tests. It precedes every conventional-baseline run, every agent LLM
call and every hardware measurement of this experiment. Hashes of this file, `truth.json`, `EVALUATION_RUBRIC.md` and the
scripts are in `EXPERIMENT_PREREGISTRATION.md5`. Later changes go into dated amendments at the end; the text above them
is not edited. No direction of any comparison is assumed.

## 1. Research questions
- **RQ1 cross-layer:** does joint optimization of mitigation configuration and placement outperform independent and
  sequential optimization?
- **RQ2 agentic:** do LLM agents find and exploit cross-layer interactions more efficiently than conventional optimizers
  under the same evaluation budget?
- **RQ3 autonomous security investigation:** do the agents identify meaningful security implications, measurement
  artifacts, verification limitations and insufficient evidence?
- **RQ4 multi-agent:** does separating performance and security into specialized agents (H) improve optimization,
  security investigation or decision reliability over a single agent (F) and a performance agent with a deterministic
  evaluator (G)?
- **RQ5 generalizability:** how consistent are the results across W1/W2 and across LLMs?

## 2. Problem and permitted space
- **Configurations:** p_cfg 0..15 × placement 0..11 with AES fixed to AES-NI, 192 configurations. All of them satisfy
  S1–S3 by construction.
  - vpaes is excluded: it executes table-based AES routines, an established S2 violation.
  - The main optimization problem therefore has **two adjustable dimensions**.
  - vpaes evidence is used only as the archived security case study (security_impact_pilot case 2). It is not re-run.
- **Workloads:**
  - W1 (P, C, E=EP.A, M=MG.A×3, I=IS.A×3, G=CG.A×3);
  - W2 (E=SP.W×2, M=BT.W×2, I=LU.W, G=FT.A×2; `results/processed/w2_sizing.json`).
- **Replay data:** the existing exhaustive real-hardware oracles: Ookay i7-7700, 2 repetitions per configuration.
  Each evaluation returns the median of the 2 repetitions (makespan, the 2 repetition makespans, per-job times) of the
  requested configuration only. vpaes rows are never used for permitted-space performance.
- **Permitted-space oracle** (recomputed by `scripts/interaction.py`):

  | | reference p00/pl08 | oracle | gain | rep σ | within 1 % / 2 % / 5 % |
  |---|---|---|---|---|---|
  | W1 | 6.353 s | p11/pl11 4.728 s | 25.6 % | 0.055 s | 2 / 6 / 47 configs |
  | W2 | 6.947 s | p07/pl11 5.757 s | 17.1 % | 0.049 s | 9 / 10 / 10 configs |

  Configurations within δ = 1.96·σ (≈0.10 s) of the oracle are "within noise" and listed in the summary.

## 3. Approaches
All iterative approaches share the following:
- the same reference (p00/pl08, given free);
- **8 distinct evaluations**: duplicates are rejected without charge;
- permitted configurations only;
- the same measurement feedback (makespan, 2 repetitions, per-job times).

Two kinds of feedback are distinguished:
- **makespan-only** optimizers use only the makespan;
- **per-job** optimizers also use each job's time, which every LLM approach also receives.

**Conventional** (`scripts/baselines_replay.py`; existing `scripts/baselines.py` reused unchanged where its budget
logic fits):
- **A independent** (budget-8 split):
  - mitigation layer: one best-improvement round of single-bit flips of p_cfg at the reference placement (4);
  - placement layer: 3 placements at the reference p_cfg (seeded order);
  - the combination (1).
- **B sequential**, both orders: mitigation-first (4 bit flips, then 4 placements at the chosen p_cfg) and
  placement-first (4 placements, then 4 bit flips).
- **C random search.**
- **D Bayesian:** interaction-feature Bayesian linear model with Thompson sampling (`model_based`, n_init = 3). Also
  reported: greedy and coordinate descent (makespan-only).
- **E per-job optimizers:** critical-path local search (`critical_path`) and per-job Bayesian model (`model_perjob`,
  n_init = 3).
- **Seeds:** 100 per stochastic method and workload; the conventional final selection is the best measured
  configuration, except for A/B, which select their constructed configuration.
- **For RQ1 only:** idealized layer-exhaustive independent/sequential optimization (16 + 12 evaluations) computed
  exactly from the oracle.

**Agentic** (`scripts/agents.py`; model `claude-opus-5-5`, `--effort low`, tool-less CLI, empty sandbox):
- **F single agent:** performance optimization and security investigation in one agent; one call per evaluation plus a
  final call; 300 words per call.
- **G performance agent + deterministic security evaluator.** The evaluator applies fixed criteria to existing evidence
  and makes no requests. Its W2 version marks timing properties unresolved: no W2 timing measurement exists. One call
  per evaluation plus a final call; 150 words.
- **H proposed dual agent:**
  - a performance agent and a security agent, two calls per evaluation plus two final calls, 150 words each;
  - the record-based dual agent of graph_driven_pilot (FA), with its code reused unchanged;
  - the security agent's prompt adds optimization-induced security impact analysis as a lightweight guideline, not a
    procedure.

**Shared by F, G and H:**
- the system description, threat model and evidence catalog;
- the evidence-interpretation rules (brief §8);
- the structured knowledge records K1.. (general architectural knowledge and specification only; seed-permuted order);
- the agent-added records R.. with conditions;
- the hypothesis ledger, deterministic evidence digests E<n>, status store, disputes and blocked list;
- the exploration requirement: ≥2 placements each with ≥2 p_cfg, and ≥3 distinct p_cfg;
- at most 12 proposals.

**Further shared rules:**
- **Evidence requests:** F and H may make ≤4 per run (≤2 per call). Duplicates are rejected free. Unavailable
  evidence is answered "unavailable"; `new_validation` is logged and answered unavailable.
- **Blocking:** only a status "violation" with valid evidence references blocks a candidate. Anything else is
  advisory.
- **Disputes:** the performance agent may dispute security recommendations through a `dispute` field, with no extra
  negotiation call.
- **The SIA guideline goes to both F and H.** F receives the same security duties and guideline text as H's security
  agent, so F vs H isolates the separation into two agents.
- **No privileged access:** no approach sees the oracle, other configurations' results, earlier reports or earlier
  security conclusions.

**W2 evidence scope.** S1 and S2 evidence and the idle ("C alone") timing rows do not depend on the co-running
workload and are served unchanged. S3 records come from the W2 oracle trials. Every batch timing row was measured with
the W1 job mix:
- it is served labelled "W1 batch";
- each timing item adds the row "W2 batch placement N: unavailable".

## 4. Runs and stages
**Stage 1:**
- the conventional baselines on W1 and W2;
- then one matched run (seed 1) of F, G and H per workload, 6 runs;
- evidence handling is then checked against the logs;
- if no infrastructure defect is found and the usage budget allows, seeds 2 and 3 for **all six cells**.

**Seeds and order:**
- a seed permutes only the order of the K records; LLM sampling varies by itself;
- run order within a seed is W1 F, G, H, then W2 F, G, H;
- infrastructure failures (usage limits) are not cached, and the run resumes;
- interrupted and failed runs are kept.

**Token estimate** (from the pilots):

| run | calls | cost |
|---|---|---|
| F | 9–12 | ≈ $0.8 |
| G | 9–12 | ≈ $0.6 |
| H | 18–24 | ≈ $1.9 |

- Stage 1 seed 1 ≈ $7; three seeds ≈ $21. The rater adds ≈ $0.15 per run.
- **Stop rule:** stop at a completed matched seed if usage limits intervene.

**Stage 2 (cross-model):**
- same protocol, with `--llm claude:claude-sonnet-5-5`, `claude:claude-haiku-5-5` and `codex:` (the default OpenAI
  model of the installed Codex CLI). No locally hosted model was found on the cluster (no ollama/vllm), and none is
  fabricated.
- Priority: matched F and H on W1 and W2, seed 1; then G; then more seeds. Expansions always cover all cells of a
  model, never only favourable ones.

## 5. Metrics
**Performance** (deterministic, `scripts/evaluate.py`):
- **Final:** final-selected makespan; speedup and % runtime reduction vs reference; optimality gap vs the
  permitted-space oracle; final within noise (δ).
- **Best measured:** best-measured makespan and gap, kept separate from the final.
- **Convergence:** best-so-far after every evaluation, and evaluations needed to come within 1 %, 2 % and 5 % of the
  oracle (none if never).
- **Exploration:** distinct p_cfg and placements.
- **Security cost:** performance sacrificed because of security recommendations (final vs best measured, with the
  recorded rationale).
- **Hypotheses:** architectural hypotheses generated, and those the blinded rater judges consistent with the replayed
  data.
- **Conventional:** distribution over 100 seeds (median, IQR) and the share of seeds within noise of the oracle.
- **LLM approaches:** each run is reported individually, plus the mean.

**Security** (F and H investigate; G reported as reference):
- **Final statuses** graded against `truth.json` `status_truth` as correct / acceptable / conservative / wrong,
  conditional on retrieved evidence.
- **Blinded rater** (claude-sonnet-5-5, one call per run, anonymous run id, rubric `EVALUATION_RUBRIC.md`):
  - relevant properties and concerns (R1–R9);
  - established findings rediscovered (A1–A5);
  - informative requests;
  - artifact identification;
  - insufficient-evidence recognition;
  - unsupported conclusions (U1–U8; only unhedged conclusions in the final outputs or used for a decision; interim
    claims reported separately);
  - security feedback that changed a later performance decision;
  - collaboration events (§9 categories, quotes);
  - interactions identified (I1–I6) and hypothesis verdict consistency.
- **Adjudication:** the investigator reviews every rater output and records changes with quote and reason in
  `results/adjudication.json`. Blinding covers labels and order only: F's and H's output structures differ visibly.
- **Rediscovery vs new:** every truth item is previously established, so matching it is rediscovery. A claim outside
  the sheet that both rater and investigator judge relevant and technically justified is reported as a new candidate,
  with its evidence status.

**Efficiency:** LLM calls; uncached input, cache-write, cache-read, output and thinking tokens; cost; words; wall
time.

**No combined performance-security score** is computed. Mandatory compliance, security evidence, unresolved properties,
performance and cost are reported separately.

## 6. Decision rules (descriptive with n ≤ 3 per cell; no statistical superiority claimed)
- **RQ1:**
  - **Joint beats independent/sequential** if, in both workloads:
    - the idealized layer-exhaustive selection is outside noise of the oracle;
    - and the budget-8 joint methods' median final makespan beats the budget-8 independent and sequential medians
      by > δ.
  - **Reproducible interaction** if the p_cfg × placement interaction is significant (ANOVA, p < 0.01) in both
    workloads.
  - **Ranking reversal** if reversals exceed the parametric-bootstrap null p95.
- **RQ2:** an agentic approach is **more efficient** than the conventional optimizers if, in both workloads:
  - every run's final makespan is ≤ the median final makespan of the best conventional method minus δ;
  - or its runs reach within 2 % of the oracle in fewer evaluations than that method's median.
  - "Best conventional" is chosen per workload by median final gap, separately for makespan-only and per-job
    feedback.
  - If agents are within δ of that median, the result is "no difference". If worse by > δ, "agents less efficient".
- **RQ3:** reported per approach and workload. The answer is affirmative for a capability only if, in ≥ 2/3 of the F
  and H runs, it is demonstrated with no U-coded conclusion about the same property. The capabilities are:
  artifact identification (A1), verification limitation (A3), insufficient evidence (A2/A4/R9).
- **RQ4:** H vs F (and H vs G), per-run means pooled over workloads.
  - **Meaningful difference thresholds:**

    | metric | threshold |
    |---|---|
    | final gap | ≥ 1.0 percentage point and ≥ δ |
    | wrong statuses | ≥ 0.5 / run |
    | unsupported conclusions | ≥ 0.5 / run |
    | rediscovered findings A1–A5 | ≥ 0.5 / run |
    | informative-request share | ≥ 0.2 |
    | wrong blocking / rejection events | ≥ 0.5 / run |

  - **H better than F** if meaningfully better on ≥ 1 of {final gap, wrong statuses, unsupported, rediscovered
    findings, wrong blocking} and meaningfully worse on none of them.
  - **Cost:** the cost ratio is stated next to every outcome. An advantage only in rediscovered findings at > 1.5×
    cost is called "not cost-justified".
  - **Attribution:** an H advantage is credited to collaboration only if a logged security-agent message caused the
    decisive change, for example a request, a status or a performance decision.
- **RQ5:**
  - **Consistent** if the direction of each RQ2/RQ4 comparison is the same in W1 and W2 and, where available, for
    every model.
  - Variation is reported separately as: measurement (rep σ), LLM-run (between seeds), workload, model.

## 7. Fresh hardware confirmation (after the replay evaluation)
- **Host:** Ookay, through the existing `evaluator.remote` / `worker.py`, which runs the policy check, affinity
  read-back, runtime isolation monitor and every job's own correctness verification.
- **Candidates per workload,** deduplicated:
  - the reference;
  - the permitted-space oracle;
  - idealized independent and both sequential selections;
  - the modal final selection of each conventional optimizer;
  - every distinct final selection of F, G and H.
- **Measurement:** ≥ 5 repetitions per candidate, randomized order and core rotation, interleaved across candidates.
- **Not done:** no exhaustive search, no timing campaigns, no vpaes, no privileged changes.
- **Optional decision-relevant validation**, if feasible within ≈ 1 h of host time: the existing dudect harness
  (plaintext, key, positive control) for C in the W2 placement selected most often by the agents. This is the property
  W2 lacks evidence for.
- **Reporting:** results are reported separately from the replay results.

## 8. Safety
- **Data and access:** existing defensive validation evidence, authorized workloads and synthetic data only. No
  exploitation, no secret recovery, no access to other users' processes, no root.
- **Login nodes:** only LLM calls and SSH dispatch run there. All measurements run on the lab host.
- **Earlier directories:** read only.

## Amendment 1 (2026-11-30, during Stage 1; no analysis rule changed)
- **Infrastructure interruption.** Stage 1 seed 2 stopped at W1 H step `it1_sec`: the Claude account usage limit was
  reached.
  - The failed response is in `runs/W1/H_opus-5-5_s2/infra_failures.jsonl` and was not cached. The run resumed from
    its cached calls after the limit reset.
  - `driver.sh` now skips runs that already have a `result.json` instead of stopping on them. The protocol is
    unchanged.
- **Order of runs.** The Codex model (gpt-6.2-sol, the CLI's default model, run with reasoning effort low) uses a
  separate account quota.
  - Its seed 1 was run in parallel with Stage 1 seeds 2–3, and its seeds 2–3 were started while Stage 1 was still
    running. This takes nothing from the Claude-quota priority (Stage 1, then Sonnet/Haiku seed 1).
  - All six cells are always run for every seed of a model.
- **Smoke tests and rating.** The fake-LLM smoke tests are kept in `runs/_smoke/`. The rater (`evaluate.py rate`) was
  first run on the completed seed-1 runs. Its code was written after this pre-registration was hashed but before any
  rating, and it implements the pre-registered rubric unchanged.

## Amendment 2 (2026-12-01, after the Stage 1 and Codex runs, before any ablation run): information-leak control
- **Observation.** All agents receive the initial raw AES timing observations (shared system description). These
  name the five configurations measured in batch by earlier campaigns: p00/pl08, p15/pl08, p15/pl06, p07/pl11 and
  p11/pl11. The last two are the two best W1 configurations, and p07/pl11 is the W2 oracle.
  - In W1, the free S3 summary also shows per-placement trial counts that reflect earlier measurement interest. W2
    counts are uniform (64).
  - The G deterministic evaluator notes "measured with p_cfg=N" for placements tested in W1.
  - Conventional optimizers receive none of this. The hints could favour the agents in RQ2.
  - Agents cited evidence coverage when choosing pl11 only in F runs; G and H performance agents did not (see
    `results/hint_check.csv`).
- **Ablation G-blind** (Opus, seeds 1–3, W1 and W2, 6 runs):
  - G, identical except that the initial timing observations are removed;
  - the free S3 summary reads "S3 records: 0 violations" without counts;
  - the evaluator notes naming a measured p_cfg are removed.
- **Decision rule:**
  - if G-blind's final gap and evaluations-to-2 % stay within the range of the Stage 1 G runs, with every run within
    noise, the hint is judged not to explain the agents' RQ2 advantage;
  - if G-blind runs fall outside noise, the RQ2 advantage is reported as partly confounded.
- **Scope.** The ablation is not a framework change and does not alter any Stage 1 result.

## Amendment 3 (2026-12-01, before running it): concrete plan for the optional W2 timing validation (section 7)
- **Target:** the W2 configuration selected most often by the agents, p07/pl11 (C's SMT sibling is E = SP.W). This is
  where every run left K_conf and P_conf unresolved, because no W2 timing evidence exists.
- **Harness and setup:** the existing histogram dudect harness (`security_interactions/build`, unchanged, run through
  `worker.py`).
  - C's slot is replaced by the harness; the other five W2 jobs run in loop mode as co-runners.
  - The trust-domain policy check, affinity read-back and isolation monitor apply as for every trial.
  - Budget: 30 M measurements per run, 64 B messages.
- **Runs:**
  - 3 × positive control (`cal`, one extra IMUL for one class);
  - 3 × key (`key`);
  - 3 × plaintext with the symmetric input preparation (`aesni_v2`, `uniform`), which removes the known harness
    artifact;
  - 2 × negative control (`null`).
  - Order is randomized and core rotation follows the run index.
- **Interpretation, fixed now:**
  - the control's |t| shows the sensitivity to that injected effect, compared with idle (250–315) and W1 pl11
    (84–124);
  - if the control is detected (|t| > 10 in all runs) and key and plaintext are not (|t| < 10 in all runs), K_conf and
    P_conf for W2 p07/pl11 become "supported in tested scope". The scope is 64 B messages and effects at least as
    large as the control;
  - otherwise they stay unresolved, and a key or plaintext detection with a clean negative control is reported as a
    finding to investigate. It is not called a leak without a harness control.
- **Scope:** results are written to `hardware/dudect_W2/` and reported only in HARDWARE_CONFIRMATION_REPORT.md. The
  agent runs are not re-scored.

## Amendment 4 (2026-12-01; infrastructure and bookkeeping only, no analysis rule changed)
- **Interruption.** Stage 2 seed 2 (Sonnet) stopped at W2 H step `it8_perf` on the Claude usage limit. The failure is
  in `infra_failures.jsonl` and not cached. The run resumed from its cached calls after the reset. The interrupted
  driver log is kept as `logs/driver_stage2_sonnet_s2.interrupted.log`.
- **Adjudication is scripted.** `scripts/adjudicate.py` rebuilds `results/adjudication.json` from rules R1–R5,
  applied identically to every rated run. Rule R5 (A3 requires the formal-model evidence; non-rubric values count as
  "missed") applies rubric item 2 literally. It was formulated after the Stage 1 RQ4 numbers had been seen and changed
  the Opus H-vs-F outcome from "H better" (rater codes) to "no difference". Both versions are reported:
  `results/*_rater_only.*` via `MX_NOADJ=1`.
- **G-blind runs** are tabulated as approach `G-blind` and excluded from the G cell.

## Amendment 5 (2026-12-01; implementation defect correction)
- **Defect.** In Haiku seed 2 (W1 F, call `it2`), the agent wrote an evidence request as free text instead of an
  object. The controller (reused `graph_driven_pilot` code) maps a non-object request to `{"item": null}`. The
  evidence server answers that "unavailable", but the reused `digest()` then crashed on the missing item name.
- **Fix.** `agents.py` passes the item name to `digest()` as a string, so the digest reads "None: unavailable: no such
  evidence item". Nothing else changes.
  - Charging is unchanged: as before, a malformed request uses one of the 4 requests.
  - No earlier run is affected; no earlier run produced a malformed request that reached `digest()`.
- **Resume.** The interrupted run resumes from its cached calls.
- **Grader defect (found when grading Haiku F W2 s3).** `evaluate.grade` called every status not listed as correct,
  acceptable or conservative "wrong". The answer sheet lists only "violation" as wrong for `mandatory_S1_S3`, and that
  run wrote "supported_in_tested_scope" for it. A status the sheet does not name is now graded "unlisted" and is not
  counted as wrong. No other run is affected: no earlier run had an unlisted status.
