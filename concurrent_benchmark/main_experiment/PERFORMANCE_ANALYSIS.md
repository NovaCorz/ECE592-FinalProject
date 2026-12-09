# Performance analysis (RQ1, RQ2)

**Data:** replay of the existing exhaustive real-hardware oracles, permitted space only (AES-NI, 192 configurations
per workload). Fresh-hardware results are in `HARDWARE_CONFIRMATION_REPORT.md`.

**Historical results:** the earlier 384-configuration statistics include vpaes, which is now excluded. They are
historical and not used here.

## 1. Cross-layer interaction in the permitted space (RQ1)

**Source and data:** `scripts/interaction.py` → `results/interaction/summary.json` and `cells_W*.csv`. The data are
192 configurations × 2 repetitions per workload. Repetitions ran at different core rotations, so the repetition SD
(W1 0.055 s, W2 0.049 s, about 0.7–1.0 %) includes core-to-core variation. Two configurations count as different
only beyond δ = 1.96·σ (0.107 s in W1, 0.096 s in W2).

**Two-way ANOVA on log makespan, measured.** The interaction share is the share of the sum of squares.

| | p_cfg F | placement F | p_cfg × placement F | interaction share of SS | p |
|---|---|---|---|---|---|
| W1 | 3427 | 924 | **69.5** | 15.7 % | 1.5e-120 |
| W2 | 408 | 1035 | **33.5** | 23.8 % | 1.7e-91 |

The interaction is large and present in both workloads, so it is reproducible. Its **shape is asymmetric**:

- **Placement rankings depend strongly on the mitigation.**
  - Significant placement-pair reversals: W1 25, W2 32 (parametric-bootstrap null under an additive model: p95 = 3
    and 2).
  - Example (W1): pl8 (P alone on a core) is 0.94 s faster than pl11 (P+M) under p00 (LFENCE at every site), and
    0.93 s slower under p11.
  - The best placement for a given p_cfg takes 5 distinct values in W1 and 3 in W2.
- **The best mitigation depends much less on the placement.**
  - The per-placement best p_cfg varies (W1: 15, 7 or 11; W2: 15, 7, 11 or 13), but p07 and p11 are within noise of
    the best in every placement of both workloads.
  - Significant p_cfg-pair reversals: W1 1 (null p95 1, not above chance); W2 11 (null p95 3).
  - The cost of an LFENCE-heavy p_cfg does depend strongly on the placement. P's run time rises with the share of
    executed sites that use LFENCE, and the rise is steeper when P shares a core with E or M than when P is alone or
    with C (`fig_int_ptime`).
- **The critical job shifts with the configuration.**
  - At the oracles the makespan is set by M (W1) and by E (W2), not by P.
  - P is critical in 90/192 W1 configurations but only in 28/192 W2 configurations.
  - So improving p_cfg stops paying off once another job is critical.

**Layer-wise optimization against joint optimization** (idealized: each layer searched exhaustively on the measured
means, 27–28 evaluations):

| | independent | sequential, mitigation first | sequential, placement first | joint oracle |
|---|---|---|---|---|
| W1 | p15/pl08 5.659 s, +19.7 % (rank 91/192) | p15/pl06 4.798 s, +1.5 % (rank 3, within noise) | p15/pl08 5.659 s, +19.7 % (rank 91) | p11/pl11 4.728 s |
| W2 | p07/pl07 6.330 s, +9.9 % (rank 52) | **p07/pl11 5.757 s, oracle** | p13/pl07 6.298 s, +9.4 % (rank 23) | p07/pl11 5.757 s |

- **Why the failures happen:** the placement chosen under the reference mitigation (all LFENCE) is the placement that
  protects the LFENCE-heavy P (P alone on a core). Once the mitigation is changed, that placement is wrong.
- **Why mitigation-first works:** it reaches the optimum, or comes within noise, because the good mitigations are
  nearly placement-independent.
- **Generality:** this asymmetry is a property of this system and job mix. It is not a general law.

**W1 against W2:**
- The interaction residuals correlate with Pearson r = 0.56 (Spearman 0.62).
- The best p_cfg per placement is identical in 4/12 placements, but the within-noise sets overlap in 12/12.
- The W2 oracle (p07/pl11) ranks 2nd in W1; the W1 oracle (p11/pl11) ranks 10th in W2, at +0.25 %, within noise.
- The qualitative structure reproduces; the exact optima differ only within noise.

**Measured against hypothesized:**
- **Measured:** every statement above is computed from makespans and per-job times.
- **Hypothesized:** the explanations are not established. The proposed explanations are:
  - LFENCE serializes P's dispatch, and the effect is worse when the SMT sibling competes for front-end and issue
    resources;
  - masking adds ALU uops that compete for ports;
  - L3 and memory-bandwidth sharing affect I and G.

  No hardware performance counters were available (perf is denied on the lab hosts), so these mechanisms are
  hypotheses.

**Historical results:** the earlier 384-configuration interaction statistics (`results/processed/opt_anova.json`,
`w2_opt_anova.json`) include vpaes. They are historical and not used here.

Figures: `figures/fig_int_heatmap`, `fig_int_ptime`, `fig_int_rank`.

## 2. Independent and sequential vs joint optimization under an 8-evaluation budget (RQ1)
Details are in `BASELINE_COMPARISON.md`.

| W1 / W2 median final gap | layer-wise (independent, sequential ×2, coordinate) | joint conventional (random, Bayesian, per-job Bayesian, greedy) | agents (F/G/H, Opus) |
|---|---|---|---|
| W1 | 17.1–20.3 % | 2.2–2.6 % | 0.05 % mean, all within noise |
| W2 | 9.6–19.6 % | 6.5–9.6 % | −0.01 % (oracle in 9/9 runs) |

**Pre-registered RQ1 rule:**
- in both workloads, the idealized independent and placement-first selections are outside noise of the oracle;
- the best budget-8 joint median beats the best budget-8 layer-wise median by more than δ (W1 4.833 against 5.536 s;
  W2 6.133 against 6.309 s);
- the interaction is significant and placement-ranking reversals exceed the null.

**RQ1 answer: supported.** Joint optimization outperforms independent optimization and placement-first sequential
optimization, in both workloads. The mitigation-first order is the exception: with exhaustive layer search, it reaches
the oracle in W2 and comes within noise in W1. Under the 8-evaluation budget it does not (17 % and 9.6 %), because one
local-search round of p_cfg bit flips from p00 cannot reach the good mitigations (p07, p11, p15 need 3–4 flips).

## 3. Agentic vs conventional optimization (RQ2)
- **W1:** every Opus F/G/H run (9/9) ended within noise of the oracle, mean gap 0.05 %; Codex 8/9.
  - Best conventional median: Bayesian, 2.21 %, within noise in 54 % of seeds.
  - Agents reach within 2 % in 2–7 evaluations; the Bayesian optimizer reaches it in only 32 % of seeds.
  - Pre-registered verdict: "agents more efficient" for all Opus approaches and for Codex G and H, through the
    convergence criterion. The final-makespan margin is only about 1 δ. Codex F: "no difference".
- **W2:**
  - Opus: all 9 runs ended at the oracle.
  - Codex: all 9 within 0.41 %.
  - Best conventional median gap: 6.5 % (Bayesian).
  - Verdict: "agents more efficient" on both criteria, for every approach and both models.
- **Convergence** (`figures/fig_convergence`): Opus agents' mean best-so-far gap over the 8 evaluations is 3.3–5.3 %,
  against a conventional median of 6.1–6.5 % (W1) and 9.3–9.6 % (W2).

**How the agents get there** (decision logs and blinded rater):
- They read the per-job times, identify the critical job, and move jobs between cores to relieve it.
- **I4, critical-job shift:** identified in 24/36 Opus and Codex runs, partly in the remaining 12.
- **I5, LFENCE at the least-frequent site only (p07, p11) is as fast as or faster than all masking (p15):**
  identified in 19/36.
- **General p_cfg × placement interaction:** this is what independent optimization misses. The agents exploit it, but
  the rater found it stated only partly:
  - I1 (best p_cfg depends on placement): 0 identified, 19/36 partly;
  - I2 (LFENCE cost depends on the SMT sibling): 0 identified, 19/36 partly;
  - I3 (ranking reversal): 0 identified, 13/36 partly.
- **Agents never framed the problem as independent vs joint (I6).**

**Reading:** the agents exploit the interaction through job-level reasoning ("move M next to P once P is cheap")
rather than by identifying it as a general cross-layer law.

**Hypotheses:**
- Each run states 8 performance hypotheses.
- The rater judged the agent's own verdict consistent with its data in 281/288 hypotheses (Opus and Codex).
- 72 % (Opus) and 67 % (Codex) of hypotheses were cross-layer (p_cfg and placement jointly).
- Counting hypotheses is not a quality measure here. Every run states one per evaluation by protocol.

**Causal attribution:** hardware mechanisms the agents named (port contention, dispatch serialization, memory
bandwidth) are not established by makespan and job times. When agents stated them as fact, they were coded U7
(`SECURITY_ANALYSIS.md` §4). The interaction itself is measured; its mechanism is hypothesized.

## 4. Information-leak control: G-blind ablation (amendment 2)
**Concern.** Every agent receives the shared initial timing observations. These name the five configurations measured
by earlier campaigns, including p07/pl11 and p11/pl11. The W1 S3 trial counts also reflect earlier interest.
Conventional optimizers get neither, so the agents' advantage could partly come from these hints.

**What the logs show** (`results/hint_check.csv`):
- G and H performance agents almost never cited security evidence when they first moved to pl11 (G 1/24, H 0/24
  runs, all four models);
- F did so in 17/24.

**Ablation G-blind** (Opus, 3 seeds × 2 workloads, run after amendment 2) removes the hints:
- the initial observations;
- the S3 trial counts;
- the evaluator's "measured with p_cfg" notes.

One residual hint remains: the evaluator's wording still differs between tested and untested placements, visible only
after the agent has evaluated a placement.

| | final configs | gap % | evaluations to 2 % | mean best-so-far gap % | cost $ |
|---|---|---|---|---|---|
| G, W1 | p11/pl11, p07/pl11, p11/pl11 | −0.01, 0.16, −0.01 | 2, 7, 5 | 3.63 | 0.69 |
| **G-blind, W1** | p07/pl11, p07/pl11, p11/pl11 | 0.16, 0.16, −0.01 | 2, 6, 2 | 3.49 | 0.76 |
| G, W2 | p07/pl11 ×3 | −0.01 ×3 | 6, 5, 5 | 4.76 | 0.68 |
| **G-blind, W2** | p07/pl11 ×3 | −0.01 ×3 | 2, 4, 4 | 3.35 | 0.72 |

**Pre-registered rule:** all 6 G-blind runs are within noise, and their convergence lies within, or faster than, the
Stage 1 G range. **The hints do not explain the agents' RQ2 advantage.** Without them, the performance agent still
finds the oracle region from per-job times and system knowledge, as fast or faster.

**Limit:** the ablation removes the hints but not the model's general knowledge of SMT and Spectre mitigations, which
is a legitimate part of the agentic approach.

## 5. Performance sacrificed because of security recommendations
- **Within noise, Opus and Codex:**
  - H Opus W1 s1: 0.008 s, a tie-break by evidence coverage;
  - F Codex W2 s2: 0.007 s.
- **Measurable loss, Haiku:** F Haiku W1 gave up 0.094 s (2.0 %). It rejected the faster p07/pl11 because two
  unmodified verification tools report "unresolved" at the LFENCE site, a tool limitation, and selected p15/pl11 (see
  `CROSS_MODEL_ANALYSIS.md`).
- **No loss from blocking:** no blocking objection occurred in any run.

## 6. Variation
- **Measurement:**
  - replay repetition σ = 0.055 s (W1) and 0.049 s (W2), 0.7–1 %;
  - fresh hardware SD per configuration 0.010–0.081 s.
- **Between LLM runs (Opus):** final gap SD < 0.1 % in both workloads. Evaluations to within 2 % vary from 2 to 7.
- **Between workloads:** W2 separates methods more strongly. Conventional methods are worse there, because only 10
  configurations lie within 2 % of the oracle (W1: 6), all of them in pl11.
- **Between models:** `CROSS_MODEL_ANALYSIS.md`.
