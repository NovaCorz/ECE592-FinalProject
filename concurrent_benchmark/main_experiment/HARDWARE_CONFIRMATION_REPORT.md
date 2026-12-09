# Fresh hardware confirmation

**These measurements are new.** They are separate from the replay-based optimization results, which used the
existing exhaustive oracle.

**Host and dispatch:** Ookay (i7-7700, 4 cores × 2 SMT threads; the lab host of the oracle).
- **Dispatch:** the controller on the cluster login node only dispatches over SSH, using the existing
  `evaluator.remote` and `worker.py`.
- **Checks on every trial:** the worker re-checks the trust-domain policy, reads back affinities, runs the 20 ms
  runtime isolation monitor and verifies every job's output:
  - NPB verification;
  - AES-GCM KAT/digest;
  - Spectre-benchmark checksum plus check suite.
- **Not used:** no privileged operations, no vpaes, no exhaustive re-run, no previous timing campaign re-run.

**Design** (`scripts/hw_confirm.py`; pre-registration §7):
- **Candidates per workload, deduplicated:**
  - the reference;
  - the permitted-space oracle;
  - the idealized independent and sequential selections;
  - the modal final selection of each conventional optimizer;
  - every distinct final selection of the agent runs finished when the campaign started: Opus, Codex, and the first
    Sonnet/Haiku runs. Later Sonnet and Haiku selections are in the supplement.
- **Repetitions:** 5 independent repetitions per candidate, trials interleaved across candidates in a seeded random
  order, core rotation randomized per candidate, 6 trials per request.
- **Time:** run on 2026-12-01, 17:21–17:37; supplement 23:22–23:35.

## Mandatory security and correctness on the confirmed configurations
| | W1 | W2 |
|---|---|---|
| trials | 55 (11 configs × 5) | 65 (13 × 5) |
| controller policy check (S1–S3 before execution) | all pass | all pass |
| job correctness (all jobs, all trials) | all pass | all pass |
| affinity read-back failures / planned-policy violations | 0 / 0 | 0 / 0 |
| runtime monitor: samples / cross-domain events / affinity violations | 13 800 / 0 / 0 | 19 189 / 0 / 0 |
| S1 structural check of the deployed Spectre binaries | build manifest recorded (`hardware/s1_manifest_W1.json`) | same binaries |

S2 path identity was not re-traced. The ptrace identity of the deployed AES-NI path is from the earlier validation
and is unchanged (same binary and host). AES correctness was re-verified by the KAT/digest on every trial.

## Performance: replay vs fresh measurement
Medians are of 5 repetitions. MW p is a two-sided Mann–Whitney test against the fastest confirmed configuration; with
n = 5 against 5, the minimum attainable p is 0.008.

**W1:** Spearman(replay, fresh) = 0.93; mean fresh − replay = +0.6 %.

| config | selected by | replay (s) | fresh median (s) | SD | Δ | MW p vs fastest |
|---|---|---|---|---|---|---|
| p07/pl11 | 10 agent runs (F, G, H; Opus, Codex, Sonnet) | 4.736 | **4.751** | 0.011 | +0.3 % | — |
| p11/pl11 | **oracle**, per-job-Bayesian mode, 9 agent runs | 4.728 | 4.762 | 0.014 | +0.7 % | 0.42 |
| p07/pl05 | F Codex s3 | 4.871 | 4.840 | 0.081 | −0.6 % | 0.008 |
| p15/pl06 | idealized sequential (mitigation first) | 4.798 | 4.852 | 0.048 | +1.1 % | 0.008 |
| p11/pl07 | Bayesian mode (tied mode, 7 %; greedy tied) | 4.812 | 4.856 | 0.025 | +0.9 % | 0.008 |
| p09/pl06 | random-search mode (7 %) | 4.830 | 4.875 | 0.029 | +0.9 % | 0.008 |
| p02/pl07 | critical-path, sequential (mitigation first) mode | 5.467 | 5.485 | 0.020 | +0.3 % | 0.008 |
| p07/pl08 | coordinate descent | 5.659 | 5.701 | 0.011 | +0.7 % | 0.008 |
| p15/pl08 | idealized independent and sequential (placement first) | 5.659 | 5.722 | 0.029 | +1.1 % | 0.008 |
| p02/pl08 | independent, sequential (placement first) mode | 5.690 | 5.740 | 0.026 | +0.9 % | 0.008 |
| p00/pl08 | reference | 6.353 | 6.371 | 0.023 | +0.3 % | 0.008 |

**W2:** Spearman = 0.96; mean fresh − replay = −0.05 %.

| config | selected by | replay (s) | fresh median (s) | SD | Δ | MW p vs fastest |
|---|---|---|---|---|---|---|
| p03/pl11 | per-job-Bayesian mode, G Codex s2/s3 | 5.774 | **5.758** | 0.019 | −0.3 % | — |
| p07/pl11 | **oracle**, idealized sequential (mitigation first), 15 agent runs | 5.757 | 5.764 | 0.029 | +0.1 % | 0.84 |
| p13/pl11 | random-search mode (11 %) | 5.771 | 5.769 | 0.013 | −0.0 % | 0.84 |
| p15/pl11 | F/G/H Codex runs | 5.781 | 5.777 | 0.020 | −0.1 % | 1.0 |
| p06/pl11 | Bayesian mode (7 %) | 5.791 | 5.785 | 0.032 | −0.1 % | 0.42 |
| p02/pl11 | sequential (mitigation first) mode | 6.256 | 6.260 | 0.025 | +0.1 % | 0.008 |
| p13/pl07 | idealized sequential (placement first) | 6.298 | 6.286 | 0.030 | −0.2 % | 0.008 |
| p07/pl07 | idealized independent | 6.330 | 6.315 | 0.019 | −0.2 % | 0.008 |
| p05/pl06 | greedy mode | 6.298 | 6.319 | 0.025 | +0.3 % | 0.008 |
| p02/pl07 | independent, sequential (placement first) mode | 6.322 | 6.334 | 0.026 | +0.2 % | 0.008 |
| p08/pl07 | critical-path mode | 6.372 | 6.336 | 0.014 | −0.6 % | 0.008 |
| p07/pl08 | coordinate descent | 6.888 | 6.881 | 0.010 | −0.1 % | 0.008 |
| p00/pl08 | reference | 6.947 | 6.963 | 0.039 | +0.2 % | 0.008 |

## What the fresh measurements confirm
1. **The replay is faithful.** Rank correlations are 0.93 and 0.96, and the per-configuration offsets (−0.6 % to
   +1.1 %) are within the oracle's repetition noise (σ ≈ 0.05 s).
2. **The agents' selections are in the fastest group on fresh hardware.**
   - W1: p07/pl11 and p11/pl11 are statistically indistinguishable (p = 0.42). Their order swaps relative to replay,
     as expected for a 0.008 s replay difference.
   - W2: all pl11 selections with low LFENCE share (p03, p07, p13, p15, p06) are within 0.03 s and not separable
     with n = 5.
3. **The layer-wise selections remain significantly slower on fresh hardware:**
   - idealized independent: +20 % (W1), +9.6 % (W2);
   - sequential placement-first: +20 %, +9.1 %;
   - budget-8 independent and sequential modes: +15 % to +21 % (W1), +8.6 % to +10 % (W2).

   Idealized mitigation-first sequential stays close (W1 +2.1 %, W2 oracle). This confirms the asymmetry of the
   interaction (`PERFORMANCE_ANALYSIS.md` §1).
4. **The conventional joint optimizers' modal selections are close but slower in W1** (+2.2 % to +2.6 %, p = 0.008).
   In W2, the modes of random and Bayesian search lie in the fastest group. Those modes describe only 7–11 % of
   seeds, and the median seed of these methods is 6.5–8.7 % off (replay).

**Fresh speedup of the best agent selection over the reference:** W1 4.751 against 6.371 s, a 25.4 % runtime
reduction (1.34×); W2 5.764 against 6.963 s, 17.2 % (1.21×).

## Supplement: Sonnet and Haiku selections (second session, 2026-12-01 23:22–23:35)
**Setup:**
- distinct final selections of the Stage 2 Sonnet and Haiku runs that were not yet confirmed, plus the deterministic
  greedy mode (`hw_confirm.py run --supp`);
- the reference and the oracle were re-measured as anchors;
- 5 repetitions each, randomized and interleaved; 65 trials.

**Checks:** all valid (correctness, policy, affinity, 0 cross-domain monitor events).

**Drift between sessions:**
- W1 reference 6.389 against 6.371 s, oracle 4.751 against 4.762 s;
- W2 reference 6.969 against 6.963 s, oracle 5.756 against 5.764 s;
- all within 0.3 %.

| W | config | selected by | replay (s) | fresh median (s) | SD |
|---|---|---|---|---|---|
| W1 | p15/pl11 | Haiku F s1, F s2, H s1, H s2 | 4.830 | 4.833 | 0.008 |
| W1 | p15/pl03 | Haiku G s1 | 4.810 | 4.831 | 0.030 |
| W1 | p07/pl07 | greedy mode (tied with p11/pl07 at 7 %) | 4.837 | 4.855 | 0.020 |
| W2 | p11/pl10 | Sonnet H s1 | 6.160 | 6.157 | 0.035 |
| W2 | p15/pl03 | Haiku G s1, H s2 | 6.305 | 6.290 | 0.029 |
| W2 | p15/pl06 | Haiku F s3 | 6.288 | 6.295 | 0.045 |
| W2 | p15/pl09 | Haiku H s1 | 6.805 | 6.796 | 0.013 |
| W2 | p15/pl00 | Haiku G s3 | 6.885 | 6.888 | 0.016 |
| W2 | p15/pl08 | Haiku F s2 | 6.904 | 6.888 | 0.011 |

**What it confirms:**
- **Haiku's W1 security-motivated choice costs real time.** p15/pl11 measures 4.833 s against 4.751 s for the p07/pl11
  it rejected over a tool limitation, a 1.7 % loss.
- **The weak Sonnet and Haiku W2 selections are 7–20 % slower than the oracle on fresh hardware.**

## Optional decision-relevant security validation (amendment 3)
See §W2 timing validation below.

## W2 timing validation (amendment 3; new defensive evidence)
**Purpose:** no W2 timing measurement existed before. Every agent therefore left K_conf and P_conf unresolved for the
W2 configuration most of them selected, p07/pl11 (C's SMT sibling is E = SP.W).

**Run:** the existing dudect histogram harness (unchanged binaries) replaced C, and the other five W2 jobs ran in loop
mode.
- 30 M measurements per run, 64 B messages.
- 11 runs in randomized order (`scripts/w2_timing.py`, `hardware/dudect_W2/`), 17:39–17:58.
- All trials: policy check pass, affinity read-back pass, 0 cross-domain monitor events, harness KAT pass.

| test | runs | max \|t\| per run | dudect reading (> 10 = "probably not constant time") |
|---|---|---|---|
| positive control (one extra IMUL for one class) | 3 | 32.4, 29.0, 29.5 | detected in 3/3 |
| key fixed-vs-random | 3 | 3.7, 1.6, 1.6 | not detected |
| plaintext fixed-vs-random, symmetric (uniform) input preparation | 3 | 2.6, 1.9, 1.6 | not detected |
| negative control (identical classes) | 2 | 3.1, 2.6 | not detected (no false positive) |

**Interpretation** (rule fixed in amendment 3 before the run):
- **New status:** K_conf and P_conf for W2 p07/pl11 are **supported in tested scope**. The scope is limited:
  - 64 B messages, the 30 M-measurement budget and this co-run placement;
  - only class-dependent timing effects at least as large as the injected one-IMUL difference.
- **Sensitivity is much lower here than elsewhere.** The positive control's |t| (29–32) is about 8–10× weaker than
  idle (250–315) and about 3× weaker than in W1 pl11 (84–124). The co-running SP job on C's sibling thread makes the
  test considerably less sensitive.
- **Not established:**
  - absence of smaller effects;
  - absence of 16 KiB-record effects;
  - absence of cross-core (T2) channels.
- **Decision value:** this gives the selected W2 configuration positive security evidence that no agent had. The
  evidence was available only as a recommended next validation: several runs named exactly "timing_key,
  timing_plaintext and positive control at pl11 in this workload" in `validation_still_needed`. The agent
  recommendations were correct and actionable.
- **Scope of this evidence:** it is reported here only. It is not fed back into any agent run or score.
