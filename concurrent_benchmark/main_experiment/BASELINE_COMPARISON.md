# Baseline comparison: conventional optimizers against agentic approaches (replay, permitted space)

**Protocol** (pre-registration §3–4):
- every method starts from the reference p00/pl08, which is given free;
- every method gets 8 distinct evaluations, each a replayed oracle measurement (median of 2 repetitions) of the
  requested configuration only;
- the space is the AES-NI permitted space of 192 configurations, with **two adjustable dimensions**: mitigation
  configuration and placement.

| | W1 | W2 |
|---|---|---|
| reference | 6.353 s | 6.947 s |
| permitted-space oracle | p11/pl11, 4.728 s | p07/pl11, 5.757 s |
| noise δ (1.96 × repetition SD) | 0.107 s (2.3 % of the oracle) | 0.096 s (1.7 %) |

- **Conventional methods:** 100 seeds per method and workload (`results/conventional_runs.csv`).
- **Agentic methods:**
  - **Opus 5.5 (Stage 1):** F, G and H × 3 seeds × 2 workloads;
  - **Codex gpt-6.2-sol (Stage 2):** the same design;
  - Sonnet 5.5 and Haiku 5.5: see `CROSS_MODEL_ANALYSIS.md`.
- **Gap:** the final-selected makespan relative to the oracle.
- **Feedback:** "makespan" methods see only the makespan. "per-job" methods also see each job's time, as all LLM
  approaches do.

## Final optimality gap
| method | feedback | W1 median gap % [IQR] | W1 within noise | W2 median gap % [IQR] | W2 within noise |
|---|---|---|---|---|---|
| A independent (budget-8 split) | makespan | 20.34 [20.34, 20.34] | 0 % | 9.81 [9.81, 18.54] | 0 % |
| B sequential, mitigation first | makespan | 17.08 [15.62, 20.13] | 0 % | 9.58 [8.66, 9.81] | 0 % |
| B sequential, placement first | makespan | 20.34 [20.34, 20.34] | 0 % | 9.81 [9.70, 9.81] | 0 % |
| coordinate descent | makespan | 19.68 | 0 % | 19.64 | 0 % |
| greedy hill climbing | makespan | 2.38 [2.13, 4.58] | 36 % | 9.60 [9.39, 9.81] | 0 % |
| C random search | makespan | 2.33 [2.13, 3.08] | 45 % | 8.66 [0.41, 9.60] | 40 % |
| D Bayesian (interaction features, Thompson) | makespan | **2.21** [1.77, 2.89] | 54 % | **6.52** [0.45, 9.53] | 43 % |
| E critical-path local search | per-job | 20.34 [15.62, 20.74] | 16 % | 10.35 [9.81, 10.68] | 0 % |
| E per-job Bayesian | per-job | **2.59** [1.94, 3.95] | 40 % | **6.99** [0.58, 9.70] | 36 % |
| **F single agent** (Opus, 3 runs) | per-job | 0.16, −0.01, 0.16 | 3/3 | −0.01 ×3 | 3/3 |
| **G perf. agent + det. evaluator** (Opus) | per-job | −0.01, 0.16, −0.01 | 3/3 | −0.01 ×3 | 3/3 |
| **H dual agent** (Opus) | per-job | 0.16, 0.16, −0.01 | 3/3 | −0.01 ×3 | 3/3 |
| F (Codex) | per-job | −0.01, 0.16, 3.02 | 2/3 | −0.01, 0.41, −0.01 | 3/3 |
| G (Codex) | per-job | −0.01, 0.16, −0.01 | 3/3 | 0.41, 0.29, 0.29 | 3/3 |
| H (Codex) | per-job | 0.16 ×3 | 3/3 | −0.01, −0.01, 0.41 | 3/3 |

A gap of −0.01 % is the oracle configuration itself; the median replay value is rounded.

## Convergence (`figures/fig_convergence`)
| method | W1: evaluations to within 2 % of the oracle | W1: mean best-so-far gap over 8 evaluations | W2: evaluations to 2 % | W2: mean gap |
|---|---|---|---|---|
| D Bayesian | reached in 32 % of seeds | 6.12 % (median) | reached in 43 % | 9.34 % |
| E per-job Bayesian | 26 % | 6.36 % | 36 % | 9.55 % |
| C random | 15 % | 6.54 % | 40 % | 9.57 % |
| F Opus | 2, 2, 6 | 3.69 % (mean) | 2, 4, 3 | 3.29 % |
| G Opus | 2, 7, 5 | 3.63 % | 6, 5, 5 | 4.76 % |
| H Opus | 7, 5, 4 | 4.41 % | 6, 5, 3 | 5.27 % |
| F Codex | 2, 3, never | 4.95 % | 5, 7, 8 | 7.68 % |
| G Codex | 3, 6, 2 | 3.74 % | 7, 7, 5 | 8.37 % |
| H Codex | 2, 6, 7 | 5.58 % | 7, 5, 6 | 7.35 % |

Within 1 % and within 5 % are listed per run in `results/agent_runs.csv`.

## Pre-registered RQ2 decision
The rule (§6): an agentic approach is "more efficient" in a workload if every run's final makespan is ≤ the best
conventional median − δ, or every run reaches 2 % in fewer evaluations than that method's median.

- **W1:**
  - the best conventional median is Bayesian at 4.833 s, makespan-only, and per-job Bayesian at 4.851 s;
  - agent finals (4.728–4.736 s) are 0.097–0.105 s better, about 1 δ, so **the makespan criterion alone is not met**;
  - the convergence criterion is met: Bayesian reaches 2 % in only 32 % of seeds, so its median is "never";
  - **verdict: "agents more efficient"** for every Opus approach and for Codex G and H;
  - Codex F: "no difference", because one run ended at p07/pl05, a 3.0 % gap.
- **W2:**
  - the best conventional medians are 6.133 s (Bayesian) and 6.160 s (per-job Bayesian);
  - every agent run of either model ended within 0.41 % of the oracle (≤ 5.781 s), more than 3 δ better;
  - **verdict: "agents more efficient"** on both criteria, for F, G and H with both models.
- **Scope:** n = 3 per cell. There is no statistical-superiority claim. The conventional distributions are wide: in W2
  the Bayesian IQR runs from 0.45 % to 9.5 %, so some seeds also reach the oracle.

## Information-leak control (amendment 2)
- **The concern:** the shared initial timing observations name configurations measured by earlier campaigns, among
  them p07/pl11 and p11/pl11, and the W1 S3 trial counts reflect earlier interest. Conventional optimizers receive
  none of this.
- **What the logs show** (`results/hint_check.csv`):
  - G and H performance agents almost never cited security evidence when they first moved to pl11 (G 1/24, H 0/24
    runs, all four models);
  - F did so in 17/24 runs.
- **The ablation (G-blind)** removes the hints and tests whether they explain the advantage. Result:
  `PERFORMANCE_ANALYSIS.md` §4.

## Reading
- **Layer-wise methods fail at 8 evaluations.** Independent, sequential and coordinate descent stall 10–20 % from the
  oracle. Their layer searches start from the reference mitigation (all LFENCE), whose best placement (pl08, P alone)
  is the wrong placement for every good mitigation (`PERFORMANCE_ANALYSIS.md` §1).
- **Joint methods are much better.** Random, Bayesian and greedy reach about 2–3 % (W1) but stay near 6.5–9 % (W2) in
  the median.
- **Per-job feedback does not help the conventional optimizers:**
  - per-job Bayesian is no better than makespan-only Bayesian;
  - critical-path search is among the worst, because it follows the currently critical job into local moves.
- **All LLM approaches reach the oracle region in nearly every run, in both workloads.** The agents read the per-job
  times, see which job is critical, and reason about which job should share P's core. With an 8-evaluation budget
  that is decisive.
- **Among the LLM approaches, the method barely matters for performance.** F, G and H are within noise of each other.
  RQ4 is in `MULTI_AGENT_COLLABORATION_ANALYSIS.md`.
