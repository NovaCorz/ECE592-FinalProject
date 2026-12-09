#### Table A1
| scenario | baseline (s) | independent | seq OS→app | seq app→OS | joint (config) |
|---|---|---|---|---|---|
| W1 | 7.252 (cfg00 + partition B=2) | 4.855 s, +33.1 %, gap 5.2 % [4.2, 7.7] | 4.839 s, +33.3 %, gap 4.8 % [4.0, 6.1] | 4.615 s, +36.4 %, gap 0.0 % [0.0, 4.7] | 4.615 s, +36.4 % (cfg07 + coresched) |
| MEM | 10.044 (cfg00 + partition B=2) | 5.699 s, +43.3 %, gap 1.5 % [1.0, 3.3] | 5.699 s, +43.3 %, gap 1.5 % [0.9, 2.7] | 5.699 s, +43.3 %, gap 1.5 % [0.0, 1.9] | 5.612 s, +44.1 % (cfg15 + P \| C+M \| E \| I+G) |
| CMP | 6.921 (cfg00 + partition B=2) | 5.312 s, +23.3 %, gap 24.1 % [22.4, 27.7] | 5.308 s, +23.3 %, gap 24.1 % [22.1, 26.7] | 4.402 s, +36.4 %, gap 2.9 % [0.0, 6.9] | 4.278 s, +38.2 % (cfg15 + coresched) |
| CRY | 7.298 (cfg00 + partition B=2) | 5.141 s, +29.6 %, gap 9.6 % [8.7, 20.9] | 5.140 s, +29.6 %, gap 9.5 % [8.7, 20.5] | 4.727 s, +35.2 %, gap 0.7 % [0.0, 5.3] | 4.692 s, +35.7 % (cfg15 + coresched) |
| DOM | 6.520 (cfg00 + partition B=2) | 5.348 s, +18.0 %, gap 21.6 % [21.4, 26.7] | 5.348 s, +18.0 %, gap 21.6 % [21.3, 25.2] | 4.398 s, +32.5 %, gap 0.0 % [0.0, 0.4] | 4.398 s, +32.5 % (cfg03 + P+I \| E \| C+G \| M) |
| W1_old_oracle | 6.353 (cfg00 + P \| C \| E+M \| I+G) | 5.659 s, +10.9 %, gap 19.5 % [1.2, 19.6] | 5.659 s, +10.9 %, gap 19.5 % [1.2, 19.6] | 4.798 s, +24.5 %, gap 1.3 % [0.0, 1.6] | 4.736 s, +25.4 % (cfg07 + P+M \| C+E \| I \| G) |
| W2_old_oracle | 6.947 (cfg00 + P \| C \| E+M \| I+G) | 6.330 s, +8.9 %, gap 9.9 % [9.2, 13.4] | 6.323 s, +9.0 %, gap 9.8 % [9.2, 10.3] | 5.757 s, +17.1 %, gap 0.0 % [0.0, 0.8] | 5.757 s, +17.1 % (cfg07 + P+M \| C+E \| I \| G) |

#### Table A1b: configurations chosen
| scenario | independent | seq OS→app | seq app→OS | joint | critical job (baseline → joint) |
|---|---|---|---|---|---|
| W1 | cfg07 + P \| C+M \| E \| I+G | cfg15 + P \| C+M \| E \| I+G | cfg07 + coresched | cfg07 + coresched | P → M |
| MEM | cfg07 + partition B=1 | cfg07 + partition B=1 | cfg07 + partition B=1 | cfg15 + P \| C+M \| E \| I+G | P → G |
| CMP | cfg03 + P \| C+E \| M \| I+G | cfg07 + P \| C+E \| M \| I+G | cfg03 + coresched | cfg15 + coresched | P → E |
| CRY | cfg07 + P \| C+M \| E \| I+G | cfg15 + P \| C+M \| E \| I+G | cfg07 + coresched | cfg15 + coresched | P → M |
| DOM | cfg03 + P \| E+I \| C+M \| G | cfg03 + P \| E+I \| C+M \| G | cfg03 + P+I \| E \| C+G \| M | cfg03 + P+I \| E \| C+G \| M | P → G |
| W1_old_oracle | cfg15 + P \| C \| E+M \| I+G | cfg15 + P \| C \| E+M \| I+G | cfg15 + P \| C+E \| M \| I+G | cfg07 + P+M \| C+E \| I \| G | P → M |
| W2_old_oracle | cfg07 + P \| C+M \| E \| I+G | cfg15 + P \| C+M \| E \| I+G | cfg07 + P+M \| C+E \| I \| G | cfg07 + P+M \| C+E \| I \| G | E → E |

#### Table A2
| scenario | app share | OS share | app×OS share (noise expectation) | F-test p | partial η² app×OS | largest 2×2 contrast (% of mean, 95 % CI) | distinct best app over OS levels | distinct best OS over app levels | rep CV median / p90 |
|---|---|---|---|---|---|---|---|---|---|
| W1 | 80.7 % | 10.1 % | 9.2 % (0.10 %) | 2e-93 | 0.97 | 34.1 [33.8, 34.3] | 2 (cfg07, cfg15) | 3 | 0.18 / 1.12 % |
| MEM | 91.4 % | 6.0 % | 2.6 % (0.09 %) | 2e-55 | 0.91 | 26.9 [24.7, 28.9] | 2 (cfg07, cfg15) | 3 | 0.36 / 1.46 % |
| CMP | 80.3 % | 9.1 % | 10.6 % (0.19 %) | 2e-77 | 0.95 | 33.6 [32.3, 36.0] | 3 (cfg03, cfg07, cfg15) | 3 | 0.25 / 1.98 % |
| CRY | 85.0 % | 7.9 % | 7.1 % (0.17 %) | 7e-69 | 0.94 | 29.6 [29.0, 30.3] | 3 (cfg03, cfg07, cfg15) | 3 | 0.16 / 1.22 % |
| DOM | 77.0 % | 13.2 % | 9.9 % (0.24 %) | 7e-50 | 0.94 | 32.6 [32.1, 33.1] | 4 (cfg01, cfg03, cfg07, cfg15) | 4 | 0.19 / 1.88 % |
| W1_old_oracle | 79.3 % | 10.8 % | 10.0 % (0.11 %) | 2e-41 | 0.98 | 33.1 [32.3, 33.9] | 2 (cfg07, cfg15) | 4 | 0.22 / 0.92 % |
| W2_old_oracle | 39.5 % | 32.6 % | 27.9 % (0.60 %) | 3e-33 | 0.97 | 23.1 [22.3, 23.9] | 2 (cfg07, cfg15) | 2 | 0.30 / 0.67 % |

#### Table A3: best OS policy for each mitigation level (preferred placement depends on the mitigation)
| scenario | cfg00 | cfg01 | cfg03 | cfg07 | cfg15 |
|---|---|---|---|---|---|
| W1 | P \| C+M \| E \| I+G | P \| C+E \| M \| I+G | P \| C+E \| M \| I+G | coresched | coresched |
| MEM | partition B=1 | P \| C+E \| M \| I+G | P \| C+M \| E \| I+G | partition B=1 | P \| C+M \| E \| I+G |
| CMP | P \| C+E \| M \| I+G | coresched | coresched | P+M \| C+E \| I \| G | coresched |
| CRY | P \| C+M \| E \| I+G | partition B=1 | coresched | coresched | coresched |
| DOM | P \| E+I \| C+M \| G | coresched | P+I \| E \| C+G \| M | P+I \| E \| C+M \| G | P+I \| E \| C+G \| M |

W1 replication vs. the 2026-11 oracle: 60 common pinned cells, Pearson r = 0.9987, median new/old = 1.0030.

#### Table B1
| build | solo (s) | own slowdown with sibling ep / mg / cg / AES | imposed on sibling mg / cg / AES | fastest? |
|---|---|---|---|---|
| gcc13_L1_cfg00 | 2.865 | 1.23 / 1.25 / 1.26 / 1.25 | 1.28 / 1.32 / 1.46 | |
| gcc13_L1_cfg15 | 1.101 | 1.55 / 1.57 / 1.58 / 1.58 | – / 1.41 / 1.81 | |
| gcc13_L1_cfg07 | 1.027 | 1.40 / 1.38 / 1.39 / 1.41 | – / – / 1.78 | |
| icx_lfence | 2.760 | 1.29 / 1.28 / 1.29 / 1.32 | 1.26 / 1.30 / 1.42 | |
| icx_mask | 1.019 | 1.12 / 1.30 / 1.23 / 1.28 | – / – / 1.86 | |
| icx_slh | 2.448 | 1.07 / 1.09 / 1.08 / 1.06 | 1.39 / 1.34 / 1.85 | |
| icx_slhlf | 8.880 | 1.16 / 1.19 / 1.20 / 1.17 | 1.25 / 1.29 / 1.39 | |

B ANOVA on sibling slowdown (time / solo): build 97.4 %, co-runner 1.1 %, build×co-runner 1.5 % (noise expectation 0.19 %, p = 2e-09).

#### Table C1 (time for 8 GiB, s; ct64 extrapolated from 1 GiB)
| implementation | solo 1 KiB / 16 KiB / 256 KiB req | 2 threads: SMT siblings / two cores | with sibling P-LFENCE / P-mask / ep.A / mg.A | own SMT slowdown pl / pm / ep / mg | slowdown imposed on P-LFENCE (sibling) |
|---|---|---|---|---|---|
| ossl | 3.14 / 1.38 / 1.27 | 1.37 / 0.72 | 2.02 / 2.57 / 2.40 / 2.51 | 1.45 / 1.84 / 1.72 / 1.77 | 1.274 |
| ossl_noavx | 3.65 / 2.23 / 2.09 | 2.01 / 1.13 | 2.37 / 2.62 / 2.72 / 2.74 | 1.06 / 1.17 / 1.22 / 1.21 | 1.247 |
| ipp | 3.63 / 2.98 / 2.93 | 2.73 / 1.51 | 4.18 / 4.93 / 4.46 / 4.52 | 1.36 / 1.62 / 1.47 / 1.47 | 1.239 |
| bssl_ni | 3.43 / 2.72 / 2.78 | 2.25 / 1.40 | 3.13 / 3.59 / 3.64 / 3.82 | 1.13 / 1.30 / 1.30 / 1.37 | 1.261 |
| bssl_ct64 | – / 132 (extrap.) / – | – | – | – | 1.271 |

C ANOVA on crypto time with a sibling co-runner: impl 93.4 %, co-runner 5.2 %, impl×co-runner 1.4 % (noise 0.04 %, p = 3e-14). Fastest implementation in every condition: {'ossl'}.
Request size of an OpenSSL co-runner vs. P (sibling) time: gcc13_L1_cfg00: 1024 B 3.52 s, 16384 B 3.67 s, 262144 B 3.72 s; gcc13_L1_cfg15: 1024 B 1.94 s, 16384 B 1.76 s, 262144 B 1.73 s

#### Table D1 (makespan s, improvement over baseline, gap to full joint [95 % CI])
| method | MIX | CMP | MEM |
|---|---|---|---|
| baseline | gcc_lfence/ossl@16384/part2: 7.105, +0.0 %, gap 51.9 % [46.7, 55.0] | gcc_lfence/ossl@16384/part2: 7.083, +0.0 %, gap 57.1 % [55.1, 63.0] | gcc_lfence/ossl@16384/part2: 7.139, +0.0 %, gap 23.4 % [20.5, 28.3] |
| independent | icx_mask/ossl@16384/pl11: 5.701, +19.8 %, gap 21.9 % [21.5, 22.8] | icx_mask/ossl@262144/pl11: 5.319, +24.9 %, gap 17.9 % [16.6, 22.5] | gcc_mixed/ossl@16384/pl11: 6.958, +2.5 %, gap 20.3 % [0.0, 24.3] |
| seq:app→crypto→os | icx_mask/ossl@16384/coresched: 4.713, +33.7 %, gap 0.7 % [0.0, 2.4] | icx_mask/ossl_noavx@16384/part2: 4.664, +34.2 %, gap 3.4 % [0.1, 7.2] | gcc_mixed/ossl@262144/coresched: 5.784, +19.0 %, gap 0.0 % [0.0, 4.9] |
| seq:app→os→crypto | icx_mask/ossl@262144/coresched: 4.678, +34.2 %, gap 0.0 % [0.0, 1.7] | icx_mask/ossl@16384/coresched: 4.510, +36.3 %, gap 0.0 % [0.0, 3.4] | gcc_mixed/ossl@262144/coresched: 5.784, +19.0 %, gap 0.0 % [0.0, 5.0] |
| seq:crypto→app→os | icx_mask/ossl@16384/coresched: 4.713, +33.7 %, gap 0.7 % [0.0, 2.3] | icx_mask/ossl@262144/coresched: 4.649, +34.4 %, gap 3.1 % [0.0, 6.9] | gcc_mixed/ossl@16384/coresched: 5.923, +17.0 %, gap 2.4 % [0.0, 5.5] |
| seq:crypto→os→app | icx_mask/ossl@16384/pl11: 5.701, +19.8 %, gap 21.9 % [21.5, 22.7] | icx_mask/ossl@262144/pl11: 5.319, +24.9 %, gap 17.9 % [16.6, 22.3] | gcc_mixed/ossl@16384/pl11: 6.958, +2.5 %, gap 20.3 % [0.0, 23.3] |
| seq:os→app→crypto | icx_mask/ossl@16384/pl11: 5.701, +19.8 %, gap 21.9 % [21.5, 22.6] | icx_mask/ossl@262144/pl11: 5.319, +24.9 %, gap 17.9 % [16.5, 22.2] | gcc_mixed/ossl@262144/pl11: 6.953, +2.6 %, gap 20.2 % [0.0, 23.2] |
| seq:os→crypto→app | icx_mask/ossl@16384/pl11: 5.701, +19.8 %, gap 21.9 % [21.5, 22.6] | icx_mask/ossl@262144/pl11: 5.319, +24.9 %, gap 17.9 % [16.6, 22.3] | gcc_mixed/ossl@16384/pl11: 6.958, +2.5 %, gap 20.3 % [0.0, 23.3] |
| pair:app+crypto | icx_mask/ossl@16384/part2: 4.808, +32.3 %, gap 2.8 % [1.6, 3.9] | icx_mask/ossl_noavx@16384/part2: 4.664, +34.2 %, gap 3.4 % [1.9, 7.2] | icx_mask/ossl@262144/part2: 5.918, +17.1 %, gap 2.3 % [0.4, 5.1] |
| pair:app+os | icx_mask/ossl@16384/coresched: 4.713, +33.7 %, gap 0.7 % [0.0, 1.8] | icx_mask/ossl@16384/coresched: 4.510, +36.3 %, gap 0.0 % [0.0, 2.2] | icx_mask/ossl@16384/coresched: 5.898, +17.4 %, gap 2.0 % [0.0, 5.2] |
| pair:crypto+os | gcc_lfence/ossl@16384/pl11: 6.365, +10.4 %, gap 36.1 % [35.7, 36.9] | gcc_lfence/ossl@262144/pl11: 6.285, +11.3 %, gap 39.4 % [37.6, 44.4] | gcc_lfence/ossl@262144/coresched: 6.874, +3.7 %, gap 18.8 % [15.5, 23.1] |
| joint | icx_mask/ossl@262144/coresched: 4.678, +34.2 %, gap 0.0 % [0.0, 0.0] | icx_mask/ossl@16384/coresched: 4.510, +36.3 %, gap 0.0 % [0.0, 0.0] | gcc_mixed/ossl@262144/coresched: 5.784, +19.0 %, gap 0.0 % [0.0, 0.0] |

#### Table D2 (3-way type-I ANOVA: share of explained SS, noise expectation in parentheses, F-test p)
| term | MIX | CMP | MEM |
|---|---|---|---|
| app | 83.6 % (0.01 %), p=3.1e-133 | 87.6 % (0.02 %), p=9.1e-109 | 50.6 % (0.02 %), p=1.2e-86 |
| crypto | 0.0 % (0.01 %), p=0.0037 | 0.0 % (0.02 %), p=0.14 | 0.0 % (0.02 %), p=0.14 |
| os | 4.8 % (0.01 %), p=6.5e-65 | 6.2 % (0.04 %), p=2.8e-47 | 21.6 % (0.06 %), p=5.4e-65 |
| app×crypto | 0.0 % (0.01 %), p=0.66 | 0.0 % (0.03 %), p=0.91 | 0.1 % (0.05 %), p=0.28 |
| app×os | 11.5 % (0.03 %), p=1.3e-81 | 5.9 % (0.08 %), p=3.2e-43 | 27.4 % (0.12 %), p=3.3e-67 |
| crypto×os | 0.0 % (0.03 %), p=0.28 | 0.1 % (0.08 %), p=0.19 | 0.2 % (0.12 %), p=0.15 |
| app×crypto×os | 0.0 % (0.05 %), p=0.93 | 0.1 % (0.16 %), p=1 | 0.2 % (0.25 %), p=0.65 |
| rep CV median / p90 | 0.42 / 1.66 % | 0.23 / 2.14 % | 0.41 / 2.99 % |

#### Table CF1: fresh confirmation block (6 interleaved reps per configuration); fresh gap to the joint choice [95 % CI]
| scenario | joint: landscape → fresh (drift) | independent | OS-first | app-first | app+OS pair | joint vs. best confirmed | best confirmed |
|---|---|---|---|---|---|---|---|
| W1 | 4.615 → 4.676 s (+1.3 %) | 5.1 % [3.3, 7.0] | 4.3 % [2.6, 5.9] | 0.0 % [-2.1, 2.1] | – | +0.0 % | app=7_os=coresched |
| MEM | 5.612 → 5.635 s (+0.4 %) | 1.7 % [0.9, 2.5] | 1.7 % [0.9, 2.5] | 1.7 % [0.9, 2.5] | – | +0.0 % | app=15_os=pl10 |
| CMP | 4.278 → 4.521 s (+5.7 %) | 17.8 % [15.9, 20.4] | 17.2 % [15.4, 19.9] | 1.9 % [-0.2, 4.4] | – | +7.7 % | app=7_os=pl07 |
| CRY | 4.692 → 4.965 s (+5.8 %) | 3.7 % [-2.9, 7.8] | 4.0 % [-2.7, 8.2] | -3.2 % [-9.9, 1.6] | – | +3.4 % | app=7_os=coresched |
| DOM | 4.398 → 4.406 s (+0.2 %) | 21.8 % [21.1, 22.7] | 21.8 % [21.1, 22.7] | 0.0 % [-0.4, 0.4] | – | +0.0 % | app=3_os=pl03 |
| D_MIX | 4.678 → 4.776 s (+2.1 %) | 19.5 % [16.4, 21.6] | 19.5 % [16.4, 21.6] | 0.0 % [-3.0, 3.1] | -1.2 % [-3.9, 1.2] | +1.2 % | app=icx_mask_crypto=ossl@16384_os=coresched |
| D_CMP | 4.510 → 4.593 s (+1.8 %) | 16.2 % [14.4, 18.3] | 16.2 % [14.5, 18.3] | 0.0 % [-2.2, 2.3] | 0.0 % [-2.3, 2.3] | +0.4 % | app=gcc_mixed_crypto=ossl@16384_os=coresched |
| D_MEM | 5.784 → 5.774 s (-0.2 %) | 20.4 % [17.2, 23.1] | 20.3 % [17.2, 23.0] | 0.0 % [-3.5, 3.7] | -0.2 % [-3.6, 3.0] | +1.4 % | app=gcc_mixed_crypto=ossl@16384_os=coresched |

#### Table HW1: solo Spectre build time relative to icx_mask (300M iterations; icx_mask absolute in s)
| CPU | gcc13_L1_cfg00 | icx_lfence | icx_slh | icx_slhlf | gcc13_L1_cfg07 | gcc13_L1_cfg15 | icx_mask |
|---|---|---|---|---|---|---|---|
| coffeelake (Upgrade) | 2.81 | 2.71 | 2.40 | 8.72 | 1.01 | 1.08 | 1 (1.02 s) |
| genoa | 4.13 | 4.18 | 2.72 | 15.80 | 0.99 | 1.04 | 1 (1.73 s) |
| icelake_8358 | 4.11 | 3.94 | 3.18 | 13.06 | 1.13 | 1.02 | 1 (0.93 s) |
| sapphirerapids | 4.00 | 4.00 | 3.28 | 13.63 | 0.97 | 0.98 | 1 (0.81 s) |

#### Table HW2: AES-128-GCM solo throughput (Gbit/s, 16 KiB requests, 1 thread)
| CPU | ossl | ossl_noavx | ipp | bssl_ni | bssl_ct64 |
|---|---|---|---|---|---|
| coffeelake (Upgrade) | 46.4 | 28.6 | 21.5 | 23.5 | 0.5 |
| genoa | 45.3 | 16.1 | 47.8 | 15.5 | 0.2 |
| icelake_8358 | 90.0 | 31.7 | 96.0 | 25.4 | 0.4 |
| sapphirerapids | 145.8 | 35.8 | 154.4 | 30.2 | 0.8 |
