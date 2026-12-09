References: 64 B A median 3280.4 ticks (main campaign); 16 KiB A median 13994.0 ticks.
Main-campaign A pt dP99 95% CI: [+0.85, +2.84] x1e-3.

| msg | test | prep | condition | runs (valid) | dP99 x1e3 [95% CI] | RR99 | z99 per run | band dP x1e3 [CI] | band RR | band z per run | dudect max|t| per run | median ticks | tail base | SD (99% crop) | monitor viol. |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| 16 KiB | key | default | A_isolated | 1 (1) | +0.01 [+nan, +nan] | 1.001 | [0.1] | +0.03 [+nan, +nan] | 1.001 | [0.3] | [1.8] | 12,788 | 0.0450 | 825.4 | 0 |
| 16 KiB | memcpy | default | A_isolated | 1 (1) | +0.58 [+nan, +nan] | 1.060 | [11.7] | +5.33 [+nan, +nan] | 1.027 | [19.4] | [1312.9] | 5,364 | 0.1948 | 513.8 | 0 |
| 16 KiB | memcpy | uniform | A_isolated | 2 (2) | +0.48 [-0.38, +1.35] | 1.050 | [11.2, 13.7] | +6.33 [+2.17, +10.48] | 1.034 | [29.7, 35.7] | [1121.2, 862.9] | 5,388 | 0.1850 | 543.9 | 0 |
| 16 KiB | memcpy | ustore | A_isolated | 1 (1) | -0.02 [+nan, +nan] | 0.998 | [-0.4] | -0.08 [+nan, +nan] | 0.999 | [-0.6] | [2.8] | 5,306 | 0.1656 | 520.2 | 0 |
| 16 KiB | pt | default | A_isolated | 2 (2) | +0.06 [-0.98, +1.10] | 1.006 | [3.6, -0.4] | +2.63 [-16.38, +21.63] | 1.006 | [5.7, 22.7] | [668.7, 552.7] | 13,994 | 0.4488 | 398.4 | 0 |
| 16 KiB | pt | default | E_joint | 2 (2) | -0.01 [-0.18, +0.17] | 1.000 | [-0.3, 0.2] | +0.06 [-0.61, +0.74] | 1.000 | [0.6, 0.1] | [1.6, 2.0] | 24,359 | 0.1856 | 1644.6 | 0 |
| 16 KiB | pt | uniform | A_isolated | 2 (2) | +0.02 [-0.09, +0.12] | 1.002 | [0.2, 0.7] | +1.27 [-15.72, +18.25] | 1.003 | [-0.3, 14.3] | [679.9, 482.7] | 13,991 | 0.4513 | 391.7 | 0 |
| 16 KiB | pt | ustore | A_isolated | 2 (2) | -0.01 [-0.12, +0.10] | 0.999 | [-0.0, -0.5] | +0.05 [-0.16, +0.26] | 1.000 | [0.3, 0.1] | [1.8, 2.5] | 13,995 | 0.4611 | 412.6 | 0 |
| 64 B | memcpy | default | A_isolated | 2 (2) | +1.89 [-3.05, +6.84] | 1.228 | [48.9, 38.0] | +0.08 [+0.04, +0.12] | 1.068 | [3.5, 3.8] | [44.4, 37.7] | 2,660 | 0.0014 | 10.5 | 0 |
| 64 B | pt | default | F2_sibling_P (rerun) | 1 (1) | +0.04 [+nan, +nan] | 1.004 | [0.8] | -0.01 [+nan, +nan] | 1.000 | [-0.1] | [1.8] | 6,550 | 0.0979 | 315.7 | 0 |
| 64 B | pt | uniform | A_isolated | 3 (3) | -0.04 [-0.09, +0.01] | 0.996 | [-1.3, -1.3, -0.3] | -0.03 [-0.04, -0.02] | 0.997 | [-0.8, -0.8, -0.7] | [2.1, 2.2, 2.7] | 3,277 | 0.0090 | 28.9 | 0 |
| 64 B | pt | uniform | E_joint | 2 (2) | -0.05 [-0.18, +0.09] | 0.995 | [-1.0, -1.4] | +0.02 [-2.09, +2.14] | 1.000 | [1.8, -1.3] | [2.0, 2.7] | 5,837 | 0.0615 | 172.2 | 0 |
| 64 B | ptz | default | A_isolated | 2 (2) | +2.50 [+1.68, +3.31] | 1.286 | [67.1, 68.1] | +2.45 [+1.47, +3.43] | 1.411 | [75.9, 75.1] | [37.5, 42.8] | 3,277 | 0.0060 | 28.5 | 0 |
| 64 B | ptz | default | E_joint | 2 (2) | +0.02 [-0.13, +0.17] | 1.002 | [0.2, 0.8] | -0.04 [-0.92, +0.85] | 0.999 | [-1.2, 0.4] | [2.3, 1.7] | 5,844 | 0.0611 | 163.0 | 0 |

**H11 decision (64 B, amendment 3 rule): H11 supported (memcpy control shows the effect; uniform preparation removes it).**

16 KiB replication: default-prep pt z99 [3.6, -0.4], dudect [668.7, 552.7]; uniform-prep pt z99 [0.2, 0.7], dudect [679.9, 482.7] -> uniform removes the 16 KiB effect: True.

**Amendment 4 decision [post hoc] (16 KiB): residual 16 KiB difference is a write-path harness artifact (R1 detects, R2 and R3 do not).** dudect |t|: R1 [1121.2, 862.9], R2 [1.8, 2.5], R3 [2.8].

F2 r0 sensitivity: original (perturbed by the unlocked compile) dP99 +0.016e-3, band -0.115e-3, dudect 1.99; same-seed rerun dP99 +0.036e-3, band -0.014e-3, dudect 1.77.
