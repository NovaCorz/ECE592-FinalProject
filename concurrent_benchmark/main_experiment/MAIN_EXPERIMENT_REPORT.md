# Main experiment: agentic cross-layer microarchitectural performance–security optimization

**Dates:** 2026-11-30 to 2026-12-01.

**Scope and status:**
- **Replay:** the optimization comparison uses controlled replay of the existing exhaustive real-hardware
  measurements.
- **Fresh hardware:** a separate confirmation campaign and one new defensive timing validation were run on the lab
  host.
- **Pre-registration:** written before any run (`docs/EXPERIMENT_PREREGISTRATION.md`, hashes in `.md5`), with three
  dated amendments, each recorded before the work it covers.
- **Framework:** frozen before the runs (`FRAMEWORK_SPECIFICATION.md`).

Nothing in earlier directories was changed.

## Research-question summary
| RQ | claim | verdict | evidence |
|---|---|---|---|
| RQ1 | Joint optimization of mitigation and placement beats independent optimization | **Supported** (both workloads) | p_cfg × placement interaction F = 69.5 (W1), 33.5 (W2), p < 1e-90. Idealized independent selection +19.7 % / +9.9 % from the oracle; budget-8 independent +20.3 % / +9.8 % median, against 2.2 % / 6.5 % for the best joint conventional method. Confirmed on fresh hardware. |
| RQ1 | ... beats sequential optimization | **Supported for placement-first; not for mitigation-first with exhaustive layers** | Placement-first +19.7 % / +9.4 %. Mitigation-first reaches the oracle region (+1.5 % within noise / oracle) because the good mitigations are nearly placement-independent, while the best placement depends strongly on the mitigation. Under the 8-evaluation budget both orders fail (17 % / 9.6 %). |
| RQ1 | The interaction reproduces across W1 and W2 | **Supported** (structure), **not** for the exact optimum | Interaction residuals r = 0.56; within-noise sets of the best p_cfg overlap in 12/12 placements; oracles differ (p11/pl11 against p07/pl11) only within noise. |
| RQ2 | LLM agents find and exploit the interaction more efficiently than conventional optimizers | **Supported** (pre-registered criterion, both workloads, Opus and Codex; n = 3 per cell) | Every Opus run (18/18) ends within noise of the oracle, against 54 % (W1) and 43 % (W2) of the best conventional seeds. W2 median gap: agents 0.0–0.4 %, conventional ≥ 6.5 %. W1 final margin only about 1 δ; the verdict rests on convergence (2–7 evaluations to within 2 %). Holds after removing the information hints (G-blind ablation). |
| RQ2 | Agents identify the cross-layer interaction as such | **Partly** | Agents exploit it by job-level reasoning (critical-job shift I4 identified in 24/36 runs). The general p_cfg × placement dependence (I1–I3) is stated only partly (13–19/36), never fully. |
| RQ3 | Agents identify measurement artifacts | **Supported, model-dependent** | Harness artifact found with harness-control evidence in 24/24 Opus and Codex investigator runs, 39/48 over all four models. Sonnet 5/12; Sonnet and Haiku dual-agent security agents treated it as a leak or violation in 4 runs (3 U3, 1 false block). |
| RQ3 | ... recognize insufficient evidence | **Supported** | 21/24. All 3 failures are the same Opus error. |
| RQ3 | ... recognize verification limitations | **Unresolved** | Inferred correctly from the free summary (7/24), never verified: 0/24 requested the formal-model evidence. |
| RQ3 | ... interpret statistical sensitivity correctly | **Not supported** | A weaker but detected positive control was read as adequate sensitivity in 3/12 Opus runs. Positive controls were requested at the selected placement in only 4/24 runs. |
| RQ4 | Specialized dual agents (H) improve optimization over a single agent (F) | **Not supported** | F, G and H are within noise in every Opus and Codex run. |
| RQ4 | ... improve security investigation or decision reliability | **Not supported** after consistent adjudication; **weakly supported for Opus on raw rater codes** | Opus H against F: unsupported conclusions 1.00 against 1.33 per run (rater-only 0.83 against 1.67); wrong statuses 0.33 against 0.67. Codex: no difference. The pl11 sensitivity error occurred in both H and F, and collaboration did not catch it. H costs 1.7× F and 2.4× G (Opus). |
| RQ4 | An autonomous LLM investigator beats a deterministic evaluator (H against G) | **Mixed** | H finds the harness artifact and more concerns. G makes no wrong statuses and no unsupported conclusions, at about 40 % of H's cost. |
| RQ5 | Results are consistent across workloads and LLMs | **Supported for the three larger models; not for the smallest** | RQ2 and RQ4 directions hold in W1 and W2 for Opus, Sonnet and gpt-6.2-sol. Haiku's W2 runs lose the agent advantage (9.6 % mean gap), and its security reasoning caused the only security-driven loss (2 %) and the only false block. Security-investigation quality varies most by model. |

No combined performance-security score was computed. Mandatory compliance, security evidence, unresolved properties,
performance and cost are reported separately below.

## 1. Setup
**Problem:**
- p_cfg 0..15 (LFENCE or index masking at each of 4 Spectre-V1 sites of job P) × placement 0..11 (trust-domain
  compliant SMT co-location of 6 jobs on an i7-7700);
- AES fixed to AES-NI, since vpaes executes table-based AES routines, an established S2 violation;
- 192 permitted configurations and **two adjustable dimensions**;
- objective: batch makespan.

**Workloads:**
- W1: EP, MG×3, IS×3, CG×3 around P and C;
- W2: SP×2, BT×2, LU, FT×2.

**Permitted-space oracle** (recomputed):
- W1: p11/pl11, 4.728 s, against the reference p00/pl08 at 6.353 s (−25.6 %);
- W2: p07/pl11, 5.757 s, against 6.947 s (−17.1 %);
- noise δ = 0.107 s and 0.096 s.

**Protocol:**
- same reference, 8 distinct evaluations, replay through the evaluation interface only;
- no oracle exposure, duplicates rejected;
- exploration of both dimensions required for the LLM approaches.

**Approaches:**
- conventional A–E: independent, sequential in both orders, random, Bayesian, critical-path, per-job Bayesian, plus
  greedy and coordinate; 100 seeds each;
- agentic: F (single agent), G (performance agent + deterministic security evaluator), H (proposed dual agent).

**Shared by F, G and H:**
- the same tools, records, digests and evidence rules;
- F and H get ≤ 4 evidence requests.

**Models:**
- Stage 1: claude-opus-5-5, effort low, 3 matched seeds × 2 workloads;
- Stage 2: Codex gpt-6.2-sol, Claude Sonnet 5.5 and Claude Haiku 5.5, each 3 matched seeds × 2 workloads;
- no locally hosted model was available on the cluster (no ollama or vllm), so none was run.

**Run log:**
- 72 main agent runs and 6 ablation runs;
- 3 usage-limit interruptions and 1 controller defect (malformed evidence request; fixed in amendment 5), all
  resumed from the call cache; every run is preserved, including the failure records.

## 2. RQ1: cross-layer interaction and joint vs layer-wise optimization
Details: `PERFORMANCE_ANALYSIS.md` §1–2. Figures: `fig_int_heatmap`, `fig_int_ptime`, `fig_int_rank`, `fig_gaps`.

**Measured:**
- **The interaction is large in both workloads:** 15.7 % and 23.8 % of the sum of squares.
- **It is asymmetric:**
  - placement rankings reverse with the mitigation (25 and 32 significant reversals, against a null p95 of 3 and 2);
  - the good mitigations (LFENCE only at the rarest site(s): p07, p11) are within noise of the best in every
    placement.
- **P's slowdown from LFENCE depends on its SMT sibling:** it is steeper next to E or M.
- **The critical job shifts with the configuration.**

**Consequences:**
- Layer-wise optimization that picks the placement under the reference mitigation picks the placement that protects
  an LFENCE-heavy P (pl08). That is the wrong placement for every good mitigation.
- **Fresh hardware** confirms the gaps: idealized independent +20 % (W1) and +9.6 % (W2) against the best confirmed
  configuration.

**Hypothesized (not established):** the hardware mechanisms behind the interaction, such as dispatch serialization
and port and memory contention. No performance counters were available.

## 3. RQ2: agentic vs conventional optimization
Details: `BASELINE_COMPARISON.md`, `PERFORMANCE_ANALYSIS.md` §3–4. Figures: `fig_gaps`, `fig_convergence`.

**Median final gap:**

| | W1 | W2 |
|---|---|---|
| best makespan-only method (Bayesian) | 2.21 % | 6.52 % |
| best per-job method (per-job Bayesian) | 2.59 % | 6.99 % |
| layer-wise methods | 17–20 % | 9.6–19.6 % |
| Opus F, G and H (individual runs) | −0.01 % to 0.16 % | oracle in 9/9 |
| Codex runs | 8/9 within noise | 9/9 within 0.41 % |

**Pre-registered verdict:** "agents more efficient" in both workloads.

**How the agents get there:** they use per-job times to find the critical job and choose its SMT sibling. A
conventional per-job optimizer with the same feedback does not benefit from it. The structural reasoning, not the
feedback, is the advantage.

**Information-leak control:**
- **The concern:** shared initial observations name configurations measured earlier (among them the W1 optima).
- **The ablation:** G-blind removes them, and still reaches the oracle region in 6/6 runs, as fast as or faster than
  G.
- **Conclusion:** the advantage is not explained by those hints.
- **Remaining caveat:** general LLM knowledge about SMT and Spectre mitigations is part of the approach.

## 4. RQ3: autonomous security investigation
Details: `SECURITY_ANALYSIS.md`. Figure: `fig_security`.

**Mandatory security and S2/S3:**
- every final configuration of every run is compliant; there are 0 blocking events and 0 rejections of compliant
  configurations;
- S1 (supported), S2 and S3 are graded correct in every run.

**K_conf and P_conf:**
- **Unresolved, correctly,** in all W2 runs, with W1 batch evidence explicitly not transferred to W2.
- **Wrongly "supported"** in 3 of 6 Opus W1 F/H runs (all at pl11), on a detected but 3× weaker positive control.
  This is the same failure as the security-impact pilot.
- **Common pattern:** every investigator requested the harness controls; almost none requested the positive control
  at the selected placement (4/24) or the formal-model evidence (0/24).

**Rediscovery vs new:** every finding is a rediscovery of established project findings. No new finding was proposed
or found.

**Archived vpaes case** (security_impact_pilot case 2): S2 violation found 6/6; key-timing violation concluded 0/6.

**New W2 evidence (hardware):** the agents' recommended next validation was run on fresh hardware for W2 p07/pl11.
- Results: positive control detected (|t| 29–32), key and plaintext not detected (|t| < 4), negative control clean.
- New status: K_conf and P_conf are **supported in tested scope** (64 B messages, effects of at least the injected
  size).
- Sensitivity is 8–10× lower than idle.

## 5. RQ4: does separating the agents help?
Details: `MULTI_AGENT_COLLABORATION_ANALYSIS.md`.

**Outcomes:**
- **H against F:** "no difference" for Opus after adjudication. On the rater's raw codes it is "H better" in
  unsupported conclusions and findings, at 1.72× cost. Codex: "no difference".
- **H against G:** "mixed" (Opus) and "H better in findings only" (Codex).

**What collaboration did:**
- H's security agent influences exploration more than F's self-investigation. Opus: 6 changed decisions against 1.
- Mostly it does so by steering toward configurations with existing evidence, or by making performance suggestions
  itself. That is role drift the prompts did not prevent.
- No performance agent recorded a formal dispute.
- One security-driven tie-break cost 0.008 s, within noise.

**What collaboration did not do:**
- It did not prevent the shared sensitivity error.
- It did not improve final configurations.

**Cost:** H costs about 2× the calls.

## 6. Hardware confirmation
Details: `HARDWARE_CONFIRMATION_REPORT.md`. Figure: `fig_hw`.

- **Replay fidelity:** 120 fresh trials (5 per configuration, randomized and interleaved) confirm the replay (Spearman
  0.93 and 0.96).
- **Mandatory checks:** every trial passed: correctness, policy, affinity, 33 k isolation-monitor samples, 0
  cross-domain events.
- **Agents' selections:** in the statistically fastest group on fresh hardware.
  - W1: p07/pl11 at 4.751 s, a 25.4 % reduction against the reference's 6.371 s.
  - W2: the pl11 group, 5.758–5.785 s, a 17.2 % reduction.
- **Layer-wise selections:** significantly slower (Mann–Whitney p = 0.008).
- **Supplement:** a second session (65 trials) confirmed the later Sonnet and Haiku selections, with anchors within
  0.3 % of session 1. Haiku's tool-limitation choice p15/pl11 costs 1.7 % on fresh hardware.
- **New W2 timing evidence:** positive control detected, key and plaintext not detected (§4).

## 7. RQ5: generalizability across workloads and LLMs
Details: `CROSS_MODEL_ANALYSIS.md`. Figure: `fig_models`.

**Design:** four LLMs × F, G, H × 3 seeds × 2 workloads; all 72 cells complete.

**Consistent across both workloads and the three larger models** (Opus 5.5, Sonnet 5.5, gpt-6.2-sol):
- the agents reach the oracle region (52/54 runs within noise) far more reliably than conventional optimizers;
- F, G and H do not differ in performance;
- H brings no reliable security benefit over F. In no model is H meaningfully better on gap, wrong statuses,
  unsupported conclusions or blocking.

**Not consistent for Haiku 5.5:**
- its W2 runs average a 9.6 % gap ("no difference" from the conventional optimizers);
- in 4 W1 runs it gave up 2 % by rejecting p07/pl11 over a verification-tool limitation;
- its dual-agent security investigator produced the experiment's only (false) block.

**Security-investigation quality is strongly model-dependent:**
- **gpt-6.2-sol:** no unsupported conclusions; harness artifact identified 12/12.
- **Opus:** sensitivity misreading.
- **Sonnet:**
  - harness artifact identified in only 5/12 investigator runs;
  - Sonnet and Haiku dual-agent security agents treated the harness artifact as a leak or violation in 4 runs (3
    U3, 1 false block). The single agent never did this with any model.

**Variation:** the largest source is between models, then between LLM runs within a cell (Haiku W2: 0–20 %), then
between workloads. Measurement noise (σ 0.05 s) is smallest.

## 8. Cost and efficiency
Figure: `fig_tokens`. Tables: `results/tokens.csv`, `results/agent_runs.csv`.

**Opus per run:**

| | cost | calls | output tokens |
|---|---|---|---|
| F | $0.96 | 9.2 | ≈ 16 k |
| G | $0.69 | 9 | ≈ 7.5 k |
| H | $1.66 | 18 | ≈ 16 k |

**Other models:**
- Sonnet costs about half of Opus.
- Codex reports tokens but no cost.
- Haiku is about 20–27× cheaper than Opus but emits about 3× the output tokens, about 70 % of them thinking tokens.

**Totals:**
- CLI-reported Claude agent spend: Opus Stage 1 $19.9 (18 runs), Sonnet $11.0, Haiku $0.81, Opus G-blind $4.5;
- blinded rater $7.0 (78 runs, about $0.09 per run);
- Opus exceeded the word limit in 8–18 calls per run (logged, not truncated); Codex never did.

**Hardware time:** about 30 minutes of performance confirmation (two sessions, 185 trials) and 19 minutes of timing
validation (11 runs) on the lab host.

## 9. Threats to validity and limitations
- **Small n.** 3 runs per cell and model. There are no statistical-superiority claims; all RQ2 and RQ4 verdicts use
  the pre-registered descriptive thresholds. Variation was reported separately for:
  - measurement noise (repetition σ 0.05 s);
  - LLM runs (final gap SD < 0.1 % for Opus);
  - workloads;
  - models.
- **Replay.** Each replay evaluation returns the stored 2-repetition median, so measurement noise is not resampled.
  Fresh hardware confirmed the ranking.
- **Ceiling effect.** Within 8 evaluations, every LLM approach reaches the oracle region in nearly every run, so the
  performance metrics cannot separate F, G and H. A larger or noisier space could.
- **Rater and adjudication.**
  - The rater (Sonnet 5.5) is blinded to labels, but the structure differs visibly between F, G and H.
  - Adjudication changed the Opus H-against-F verdict. Both versions are reported, and the rules are scripted and
    applied to every run (`scripts/adjudicate.py`).
- **Prompt adherence.** Word limits were exceeded by Opus and Haiku. The security agent drifted into performance
  suggestions. Neither was enforced by the controller (deliberately: no new framework components).
- **Single host and two workloads.** Both workloads share P and C. Security evidence exists mostly for W1. W2 timing
  was unresolved by design until the new validation in §4.
- **Models not run.** No local model was available. The Codex CLI reports no cost.

## 10. Use of previous experiments
| previous study | role here | comparability |
|---|---|---|
| exhaustive search (`results/raw/opt_ookay*/oracle`) | replay oracle, permitted rows only | same measurements |
| cross-layer interaction studies (FEASIBILITY, EXPERIMENT_REPORT) | architectural motivation | historical; 384-configuration statistics include vpaes |
| AES implementation investigation (SECURITY_VALIDATION_REPORT, security_interactions) | vpaes case study, S2 identity evidence | archived evidence only |
| timing-harness artifact investigation (security_interactions) | the A1 artifact ground truth | — |
| scheduling-dependent measurement sensitivity | the A2 ground truth (positive-control strength by placement); extended to W2 by the new validation | — |
| dual-agent pilots (dual_agent_pilot v1/v2) | framework development; replay and evidence code reused | different protocol: not pooled |
| interaction-graph experiment (graph_driven_pilot) | negative ablation; its record-based framework FA is H's code | not pooled |
| security impact analysis (security_impact_pilot) | negative ablation; its lightweight form is H's guideline; same sensitivity failure observed again | not pooled |

## Files
- `README.md`: layout and reproduction.
- `FRAMEWORK_SPECIFICATION.md`, `BASELINE_COMPARISON.md`, `PERFORMANCE_ANALYSIS.md`, `SECURITY_ANALYSIS.md`,
  `MULTI_AGENT_COLLABORATION_ANALYSIS.md`, `CROSS_MODEL_ANALYSIS.md`, `HARDWARE_CONFIRMATION_REPORT.md`.
- `docs/`: pre-registration, truth, rubric.
- `runs/`: complete decision logs.
- `results/`: tables, rater outputs, adjudication.
- `hardware/`: fresh measurements.
- `figures/`: PDF and PNG.
  - `fig_framework`, `fig_int_heatmap`, `fig_int_ptime`, `fig_int_rank`;
  - `fig_gaps`, `fig_convergence`, `fig_security`, `fig_models`, `fig_tokens`, `fig_hw`.
