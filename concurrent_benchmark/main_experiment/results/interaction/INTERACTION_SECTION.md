## Cross-layer interaction in the permitted space (RQ1; replay of the exhaustive measurements, AES-NI only)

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
