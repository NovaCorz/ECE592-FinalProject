Budget used: 14 of 14 units.

[1] P4 {"check": "P4", "config": {"p_cfg": 7, "aes": "aesni", "place": 11}, "test": "-", "runs": 1}
  makespan over 6 valid reps: median 4.740 s (min 4.723, max 4.771); isolation monitor violations: 0. Earlier W1 oracle/confirmation values for reference: p07/pl11 4.749 s, p11/pl11 4.755 s, p15/pl6 4.849 s (Exp 4).

[2] P4 {"check": "P4", "config": {"p_cfg": 11, "aes": "aesni", "place": 11}, "test": "-", "runs": 1}
  makespan over 6 valid reps: median 4.745 s (min 4.736, max 4.754); isolation monitor violations: 0. Earlier W1 oracle/confirmation values for reference: p07/pl11 4.749 s, p11/pl11 4.755 s, p15/pl6 4.849 s (Exp 4).

[3] P4 {"check": "P4", "config": {"p_cfg": 15, "aes": "aesni", "place": 11}, "test": "-", "runs": 1}
  makespan over 6 valid reps: median 4.827 s (min 4.817, max 4.831); isolation monitor violations: 0. Earlier W1 oracle/confirmation values for reference: p07/pl11 4.749 s, p11/pl11 4.755 s, p15/pl6 4.849 s (Exp 4).

[4] P4 {"check": "P4", "config": {"p_cfg": 15, "aes": "aesni", "place": 6}, "test": "-", "runs": 1}
  makespan over 6 valid reps: median 4.856 s (min 4.831, max 4.959); isolation monitor violations: 0. Earlier W1 oracle/confirmation values for reference: p07/pl11 4.749 s, p11/pl11 4.755 s, p15/pl6 4.849 s (Exp 4).

[5] P2 {"check": "P2", "config": {"p_cfg": 7}, "test": "-", "runs": 1}
  S1 / BINSEC-Haunted (Exp 1): unmodified tool (artifact a3bb479 and HEAD 2508b22): only p_cfg 15 verified within model; every p_cfg with an LFENCE site is 'unresolved' (decoder rejects LFENCE). HEAD + 1-line LFENCE decoder patch: all 16 p_cfg verified within model; a mis-placed fence is still flagged. All analyses are of a 32-bit recompilation.

[6] P2 {"check": "P2", "config": {"p_cfg": 15}, "test": "-", "runs": 1}
  S1 / BINSEC-Haunted (Exp 1): unmodified tool (artifact a3bb479 and HEAD 2508b22): only p_cfg 15 verified within model; every p_cfg with an LFENCE site is 'unresolved' (decoder rejects LFENCE). HEAD + 1-line LFENCE decoder patch: all 16 p_cfg verified within model; a mis-placed fence is still flagged. All analyses are of a 32-bit recompilation.

[7] P3 {"check": "P3", "config": {"p_cfg": 7, "aes": "aesni", "place": 11}, "test": "-", "runs": 1}
  82 trials in the requested placements (dudect campaigns + makespan confirmation): planned-policy violations 0, affinity read-back failures 0, runtime-monitor cross-domain/affinity violations 0 over 261,272 monitor samples. Covers our own processes only; 20 ms sampling.

[8] P3 {"check": "P3", "config": {"p_cfg": 15, "aes": "aesni", "place": 6}, "test": "-", "runs": 1}
  82 trials in the requested placements (dudect campaigns + makespan confirmation): planned-policy violations 0, affinity read-back failures 0, runtime-monitor cross-domain/affinity violations 0 over 261,272 monitor samples. Covers our own processes only; 20 ms sampling.

[9] P1 {"check": "P1", "config": {"p_cfg": 7, "aes": "aesni", "place": 11}, "test": "key", "runs": 3}
 test key:
  predetermined protocol (3 runs, <= 5 M, early stop at |t| > 10): 0/3 runs detect; max |t| per run = 1.99 (at 5.1 M), 3.07 (at 5.1 M), 1.74 (at 5.1 M); verdict: no leakage detected

[10] P1 {"check": "P1", "config": {"p_cfg": 7, "aes": "aesni", "place": 11}, "test": "pt", "runs": 3}
 test pt:
  predetermined protocol (3 runs, <= 5 M, early stop at |t| > 10): 0/3 runs detect; max |t| per run = 1.82 (at 5.1 M), 1.47 (at 5.1 M), 1.91 (at 5.1 M); verdict: no leakage detected