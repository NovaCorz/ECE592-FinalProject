# Security validation report (Experiments 1–4)

Date: 2026-11-29. Pre-registration: `docs/PREREG_EXPERIMENTS_2026-11-28.md`. It was written before the main runs,
and deviations are listed in §6. This report adds to `EXPERIMENT_REPORT.md` and `docs/SECURITY_EVIDENCE.md`; it does
not replace them. Every number below is produced by a script from raw data on disk. Paths are given per table.

Each statement carries one of these labels:

- **[measured]** a direct measurement on our hardware;
- **[formal, within model]** a result of the BINSEC/Haunted relational symbolic execution. It holds only for
  the analyzed binary, the tool's semantics, and the threat model of §1.1;
- **[empirical]** a statistical test (dudect) or runtime observation. A non-detection is never a proof;
- **[hypothesis]** an explanation we have not tested;
- **[negative]** a result against our earlier claims or expectations;
- **[limitation]** what the evidence does not cover.

## 0. Summary table: performance and security evidence for the five configurations

There is no combined security score. Each property is reported separately.

| | reference | independent | sequential (app-first) | joint optimum | joint alternative |
|---|---|---|---|---|---|
| configuration | p00 / AES-NI / pl 8 | p15 / AES-NI / pl 8 | p15 / AES-NI / pl 6 | p07 / AES-NI / pl 11 | p11 / AES-NI / pl 11 |
| makespan, earlier confirmation block (6 reps) [measured] | 6.320 s | 5.672 s | 4.858 s | 4.736 s | 4.740 s |
| makespan, new run with isolation monitor (6 reps) [measured] | 6.386 s | 5.709 s | 4.849 s | 4.749 s | 4.755 s |
| improvement vs reference (new run) | — | 10.6 % | 24.1 % | 25.6 % | 25.5 % |
| gap to joint optimum (new run) | 34.5 % | 20.2 % | 2.1 % | 0 | 0.1 % |
| **S1 Spectre-V1**, published Haunted artifact and GitHub HEAD (unmodified) [formal] | unresolved (LFENCE unsupported) | **verified within model** | **verified within model** | unresolved (site 3 is LFENCE) | unresolved (site 2 is LFENCE) |
| **S1**, HEAD with a one-line LFENCE decoder patch [formal, patched tool] | verified within model | verified within model | verified within model | verified within model | verified within model |
| S1 on the actual x86-64 performance binaries | unresolved (the tool decodes x86-32 only) | same | same | same | same |
| **S2** AES path identity (ptrace single-step, Ookay) [measured] | AES-NI executes; no T-table calls | same | same | same | same |
| **S2** dudect, key class test, 3 runs × ≤5 M [empirical] | 0/3 detect (max \|t\| 2.46) | 0/3 (2.72) | 0/3 (2.71) | 0/3 (3.07) | 0/3 (3.34) |
| **S2** dudect, plaintext class test [empirical] | 0/3 (3.42) | 0/3 (4.50) | 0/3 (1.82) | 0/3 (1.91) | 0/3 (2.12) |
| **S3** isolation: planned-policy violations / affinity read-back failures / runtime monitor affinity and cross-domain violations [measured] | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| main limitation | S1 relies on the patched tool | — | — | S1 relies on the patched tool | S1 relies on the patched tool |

Every configuration shares one empirical finding, shown in the AES-NI **isolated** condition (§2.4). dudect
detects a plaintext-dependent timing difference in the AES-NI GCM call itself. The pre-registered verdict is 3/3
runs detecting. At 30 M measurements |t| reaches 30–42. The class means differ by under 1 TSC tick out of about
3,330.

**Best configuration under the strengthened requirements.** S2 must hold, which rules out vpaes because it calls
T-table AES. S3 must hold, which every configuration measured here satisfies.
- **Strict evidence (unmodified tools only):** S1 is verified only for p_cfg 15. The best fully supported
  configuration is **p15 / AES-NI / pl 6**. It is identical to the sequential optimum. Oracle makespan is 4.798 s,
  1.5 % above the joint optimum; in the new run it measured 4.849 s, 2.1 % above. The joint optima p07 and p11
  are **unresolved, not violated**.
- **Patched decoder evidence:** all 16 p_cfg settings are verified within the model, so the joint optimum
  p07/p11 / AES-NI / pl 11 stands.

## 1. Experiment 1: Spectre-V1 verification with BINSEC/Haunted

### 1.1 Threat model and harness (pre-registered)
- **Attacker capabilities.**
  - Controls the index argument of each `protected_siteK(index)`.
  - Can mistrain the conditional branch predictor, so the bounds check can be speculatively bypassed.
  - Observes all memory addresses and branch conditions, both architectural and transient (speculative
    constant-time).
  - Speculation window: 200 instructions (tool default).
  - Spectre-STL (v4) is out of scope.
- **Secret.** A separate `secretarray[64]`, marked high, sits next to the public tables. The tables, the index
  and the code are low.
- **Transmitter.** The benchmark only sums the returned values. Each entry point (`case_site0..3`, `case_all`)
  therefore uses the value returned by `protected_siteK(i)` as an address (`probe[v*64]`). That is the
  worst-case caller.
- **Property.** The value returned by a protected lookup is never secret-dependent, in any architectural or
  transient execution.
- Harness: `src/haunted/{harness.c, mutants.c, build.sh}`. Analysis driver: `scripts/haunted_run.py`, with
  the arguments of Haunted's own benchmark scripts.

### 1.2 Tool versions
| label | tool | how obtained |
|---|---|---|
| A | published artifact (Zenodo 4442337, commit a3bb479) | Docker archive converted to an Apptainer SIF without root (`slurm/haunted_build.sbatch`) |
| B | GitHub HEAD 2508b22 | built from source inside that container (`slurm/haunted_head_build.sbatch`) |
| C | HEAD + LFENCE patch | B with one decoder line changed: `0F AE /5` (LFENCE) decoded as the existing `Mfence` fence instruction, exactly as `/6` already is (`results/raw/haunted/tool_patch/lfence_head.patch`) |

The mitigation source was never modified. Only the tool changed, and only in variant C.

### 1.3 Tool validation on Haunted's own benchmarks [formal]
`litmus-pht` and `litmus-pht-masked` cover 16 cases × 2 programs × {no speculation, Haunted-PHT}. **All three
tool variants reproduce the published outcome in 64/64 analyses** (`results/processed/haunted_summary.md`).

A first litmus run without the benchmark's `memory.txt` produced spurious violations. It is kept as
`INVALID_litmus_without_memfile_orig_2132597` and was not used.

### 1.4 Results on our configurations [formal, within model]
There are 17 binaries (unprotected plus cfg00–cfg15), each with 5 entry points, analyzed with and without
speculation: 170 analyses per tool. Configuration-level verdicts (`results/processed/haunted_configs.csv`):

| configuration | A: artifact | B: HEAD | C: HEAD + patch |
|---|---|---|---|
| unprotected (no mitigation) | **violated** (5/5 entry points) | violated | violated |
| cfg00–cfg14 (contain ≥1 LFENCE site) | **unresolved**: aborts with `not_yet_implemented: instruction #unsupported 0f ae e8` on every entry point that reaches an LFENCE; mask sites verify | unresolved (same) | **verified within model** (all 5 entry points) |
| cfg15 (all four sites masked) | **verified within model** | verified within model | verified within model |
| cfg00 / cfg07 / cfg11 (requested) | unresolved | unresolved | verified within model |

The per-site matrix shows that every individually analyzable masked site verifies in every configuration. Every
LFENCE site is unresolved under A and B and verified under C.

Without speculation, the unprotected binary is verified: it is sequentially constant-time. It is violated only
under speculation, as expected for a Spectre-V1 gadget.

**Negative controls (mutants), all linked into the cfg15 binary.**

| mutant | expected | A | B | C |
|---|---|---|---|---|
| m1: LFENCE *before* the bounds check | violated | unresolved (LFENCE) | unresolved | **violated** |
| m2: mask computed with the wrong bound | violated | violated | violated | violated |
| m3: mask computed but not applied | violated | violated | violated | violated |

Mutant m1 matters most for interpreting variant C. The patched tool does not treat LFENCE as a no-op that hides
everything. A fence placed in the wrong position is still reported as a violation.

The first mutant build was invalid: GCC folded a never-written static table to a constant. It is kept as
`SUPERSEDED_oldmutants_orig_2132670`.

A first patch attempt by `sed` did not apply to the artifact's decoder, which rejects every `0F AE` instruction.
That run is kept as `INEFFECTIVE_patch_patched_2132671`, and variants B and C replace it.

### 1.5 Analyzed binary vs. performance binary [limitation]
Haunted decodes 32-bit x86 only. The analyzed binaries are a `-m32 -O2 -fno-pie -no-pie -ffreestanding` recompilation
of the **unmodified** `protected_siteK` source, made with the same GCC 13.3 on Ookay. Differences from the x86-64
performance binaries (`results/raw/haunted/x86_32_analysis_cfg07.disasm.txt` vs `x86_64_perf_binary_cfg07_sites.txt`):
- no `endbr64`;
- 32-bit registers, with the argument passed on the stack (`0x4(%esp)`) instead of in `%rdi`;
- different branch layout: on x86-32, site 0 uses a forward `ja` to the return path; on x86-64, `jbe` to the
  load block.

The protective instruction sequences themselves are the same in both: `cmp; sbb; and` mask before the load, or
`lfence` between branch and load.

S1 for the **actual performance binaries** therefore remains **unresolved (tool limitation)**. The structural
S1 check in `docs/SECURITY_EVIDENCE.md` still applies to them: for all 85 binaries the marker sits strictly between
the bounds branch and the protected load.

### 1.6 What Experiment 1 does and does not show
- **Shows [formal, within model]:**
  - With the unmodified tools, all-mask (cfg15) has no Spectre-PHT leak of `secretarray` through the returned
    value within a 200-instruction window, on the 32-bit build.
  - With the patched decoder, the same holds for all 16 configurations.
- **Does not show:**
  - equivalence of LFENCE and masking on real microarchitectures (S1′ remains open);
  - any result for Spectre-STL, BTB/RSB variants or value speculation;
  - any result about the x86-64 binaries.
- **[negative]** Under the strict reading, the joint optimum (p07) is not formally verified. It is
  *unresolved*, which is not the same as violated.

## 2. Experiment 2: AES timing leakage with dudect

### 2.1 Which implementation executes [measured]
Method: ptrace single-stepping of one `gcm()` call in our own child process (`src/dudect_gcm.c identify`).

| host / OpenSSL | setting | aesenc-family instructions | PSHUFB | `AES_encrypt` calls | `AES_set_encrypt_key` calls | verdict |
|---|---|---|---|---|---|---|
| Ookay i7-7700, OpenSSL 3.0.13, 64 B | default (AES-NI) | 70 | 19 | 0 | 0 | AES-NI, no T-table |
| same, 16 KiB | default (AES-NI) | 10,270 | 54 | 0 | 0 | AES-NI, no T-table |
| same, 64 B | `vpaes` (`OPENSSL_ia32cap=~0x200000000000000`) | 0 | 9 | **6** | **1** | **T-table AES called** |
| same, 16 KiB | `vpaes` | 0 | 11,345 | **2** | **1** | **T-table AES called** |
| same | forbidden T-table control | 0 | — | 6 (64 B) / 1,026 (16 KiB) | 1 | T-table (as intended) |
| Hazel Genoa / Sapphire Rapids, OpenSSL 3.5.1 | `vpaes` | 0 | 9 / 11,345 | 6 / 2 | 1 | T-table AES called on both |

**[negative]** The `vpaes` setting does run vpaes for the bulk CTR blocks, as the PSHUFB counts show. It also
calls the table-based `AES_set_encrypt_key` once per message, and `AES_encrypt` a few times per message (2 calls
at 16 KiB, 6 at 64 B), on all three CPUs. So **S2 ("never table-based") is violated by all 192 vpaes
configurations**.

The earlier perf-sample evidence on Hazel was "consistent, not conclusive", and it was wrong on this point. The
correction is recorded in `docs/SECURITY_EVIDENCE.md`. None of the five configurations of interest uses vpaes.

### 2.2 Infrastructure validation [empirical]
- **dudect's own examples** (120 s each, as in its `test.py`): 6/6 agree with the expected outcome
  (`results/processed/dudect_examples.md`). aes32, donnabad and simple -O0 leak. donna, aesbitsliced and
  simple -O2 show no detection.
- **Our harness's positive control** (`leaky`): 3/3 runs detect, with max |t| up to 311.6.

### 2.3 Protocol (pre-registered)
- **Operation.** `gcm()` is copied verbatim from the benchmark: AES-128-GCM, 64 B message, fresh EVP context
  per call.
- **Classes.**
  - `key` test: fixed vs random synthetic key.
  - `pt` test: fixed vs random plaintext.
  - All inputs are synthetic, from `/dev/urandom` or splitmix64.
- **Measurement.** dudect's rdtsc plus 100 cropping percentiles plus a second-order test, in batches of 100 k.
- **Budget and stopping.** At most 5 M measurements per run; stop early at max |t| > 10.
- **Verdicts.**
  - per condition: ≥2/3 runs detecting = leakage detected; 1/3 = inconclusive; 0/3 = no leakage detected.
- **Placement.** dudect replaces job C on its assigned logical CPU. The other five jobs run in loop mode in the
  configuration's placement, under the isolation monitor.
- Driver: `scripts/dudect_campaign.py`. Analysis: `scripts/analyze_dudect.py`.

### 2.4 Results [empirical]
From `results/processed/dudect_summary.md`. CV is the median coefficient of variation of the cropped timing per
class.

| condition | test | runs detecting | verdict | max \|t\| over 3 runs | measurements / run (median) | mean time (TSC ticks) | CV % |
|---|---|---|---|---|---|---|---|
| AES-NI isolated | key | 0/3 | no leakage detected | 2.61 | 5.10 M | 3,334 | 41 |
| AES-NI isolated | pt | **3/3** | **leakage detected** | 10.08 | 3.00 M | 3,368 | 45 |
| reference p00/pl8 | key / pt | 0/3 / 0/3 | no leakage detected | 2.46 / 3.42 | 5.10 M | 3,748 | 33 / 37 |
| independent p15/pl8 | key / pt | 0/3 / 0/3 | no leakage detected | 2.72 / 4.50 | 5.10 M | 3,727 | 38 / 32 |
| sequential p15/pl6 | key / pt | 0/3 / 0/3 | no leakage detected | 2.71 / 1.82 | 5.10 M | 5,931 | 25 / 21 |
| joint p07/pl11 | key / pt | 0/3 / 0/3 | no leakage detected | 3.07 / 1.91 | 5.10 M | 5,910 | 22 / 48 |
| joint alt p11/pl11 | key / pt | 0/3 / 0/3 | no leakage detected | 3.34 / 2.12 | 5.10 M | 5,900 | 16 / 22 |
| vpaes isolated | key | **3/3** | **leakage detected** | 15.63 | 0.10 M (first batch) | 5,205 | 37 |
| vpaes isolated | pt | 2/3 | leakage detected | 10.23 | 4.30 M | 5,191 | 35 |
| vpaes in joint placement p07/pl11 | key | **3/3** | **leakage detected** | 11.23 | 1.50 M | 9,508 | 13 |
| vpaes in joint placement p07/pl11 | pt | 0/3 | no leakage detected | 2.98 | 5.10 M | 9,495 | 16 |
| harness positive control | leaky | 3/3 | leakage detected | 311.6 | 0.10 M | 3,678 | 43 |

Runtime monitor in all 51 runs: 0 cross-domain co-running, 0 affinity violations.

**Post-hoc follow-up** (not pre-registered; `scripts/dudect_posthoc.py`). This used 30 M measurements with no
early stop, AES-NI isolated, in `results/raw/dudect_ookay/posthoc_nostop.jsonl`.

| test | run 1 | run 2 | run 3 | max \|τ\| | class mean difference |
|---|---|---|---|---|---|
| pt (fixed vs random plaintext) | \|t\| = 30.4 | 42.1 | 34.1 | 0.006–0.008 | 0.2–0.8 ticks of ~3,330 |
| key (fixed vs random key) | 1.71 | 2.31 | 1.60 | ≤ 0.0004 | — |
| null control (both classes from the same random distribution) | 2.20 | 1.95 | 2.91 | ≤ 0.0005 | — |

- The plaintext effect grows with the number of measurements, as a real but small effect does. It appears only in
  the high cropping percentiles (test indices 79–81), not in the uncropped t (0.4–1.7) or the second-order test
  (< 1).
- The null control stays below 3. So the plaintext effect is not an artifact of how the harness prepares the two
  classes.

### 2.5 Interpretation
- **[empirical]** AES-NI shows **no key-dependent timing at a detectable level** in any of the 6 AES-NI conditions,
  using up to 5 M measurements per run (30 M for the isolated follow-up).
- **[empirical, negative]** The AES-NI GCM call **has a detectable plaintext-dependent timing difference** when run
  isolated. The effect is tiny: |τ| < 0.01, below 1 tick in the mean.
  - Its mechanism is unknown. **[hypothesis]** It sits in the non-AES part of the EVP/GCM path (buffer copy or
    GHASH tail handling) or in microarchitectural data-dependence; we have not tested this.
  - It is a property of the operation, not of any configuration: every configuration uses the same AES-NI path.
    It therefore does not change the ranking between configurations.
  - Under co-running it is not detected within 5 M measurements. **[hypothesis]** The higher mean time and
    co-runner noise lower the test's power. This does **not** show that co-running removes the leak.
- **[empirical, negative]** vpaes as configured leaks the key class, in agreement with the T-table calls in §2.1.
- **Not claimed.** "No leakage detected" is never read as constant-time. dudect measures only end-to-end
  timing of one call in our harness. It does not cover cache-line access patterns seen by a co-located
  attacker, or power and EM channels.

## 3. Experiment 3: independent SMT isolation validation

### 3.1 What is checked
- **Trust domains:** A = {P, C, E, M} and B = {I, G}. The policy is **zero physical-core sharing between A and B
  jobs** among our own processes.
- **Topology** (`scripts/isolation.py`) is read from three independent sources, which must agree:
  `/sys/.../topology/thread_siblings_list`, `core_id` per CPU, and `/proc/cpuinfo`. On Ookay: 4 cores, siblings
  c and c+4.
- **Static checks, run before launch:**
  - the worker's own policy check;
  - an independently written checker (`isolation.check_config`) that shares no code with it.
- **Runtime monitor:**
  - Samples every 20 ms. It walks `/proc/<pid>/task/<tid>/children` from our own launched processes only, so no
    other user's process is ever read.
  - For every thread of every descendant it records `Cpus_allowed_list` and the last-run CPU (stat field 39).
  - Counts affinity violations, last-CPU violations and cross-domain co-running: an A thread and a B thread on
    sibling CPUs in the same sample.

### 3.2 Checker validation, no prohibited placement executed [measured]
From `results/processed/isolation_checker_test.json`, produced by `scripts/test_isolation.py`.

| test | result |
|---|---|
| exhaustive: every assignment of the 6 jobs to distinct logical CPUs of Ookay (20,160) | worker check and independent check agree on **20,160/20,160**: 4,032 valid, 16,128 invalid |
| the 48 placement × rotation combinations used by the optimizer | 48/48 valid |
| malformed descriptions: P/I siblings, G/M siblings, two jobs on one CPU, a CPU outside the allowed set | all rejected, each with the specific reason |
| topology sources made to disagree | detected; the trial is refused |
| synthetic monitor input: clean / escape to a free core / escape to a cross-domain sibling | no violation / affinity+CPU violation / affinity+CPU+**cross-domain** violation |

### 3.3 Live tests on Ookay, our processes only [measured]
From `results/raw/isolation_live/results.jsonl`, produced by `scripts/isolation_live_test.py`.

| case | expected | observed |
|---|---|---|
| probe that forks a child and runs 3 threads | all 5 threads seen, 0 violations | 5 threads in 2 processes, 0 violations |
| valid two-domain placement (3 probes) | 0 violations | 15 threads, 0 violations |
| fault injection: a thread re-pins itself to a free CPU of its own domain | detected as an affinity violation | **114** affinity and 114 CPU violations; 0 cross-domain (correct: no foreign sibling was involved) |
| planned cross-domain placement (PA/PB on core 0) | rejected before launch | **rejected by both checkers; never executed** |

### 3.4 Audit of all campaigns [measured]
From `results/processed/isolation_audit.md`, produced by `scripts/audit_isolation.py`.

| campaign family | trial records | planned-policy violations | read-back failures | monitored trials | monitor samples | monitor affinity / cross-domain violations |
|---|---|---|---|---|---|---|
| security_confirm (Exp 4) | 30 | 0 | 0 | 30 | 7,560 | 0 / 0 |
| dudect_ookay (Exp 2: 51 main + 9 post-hoc runs) | 60 | 0 | 0 | 60 | 56,001 | 0 / 0 |
| opt_ookay (W1: oracle, all optimizer runs, confirmation blocks) | 2,924 | 0 | 0 | 378 | 104,852 | 0 / 0 |
| opt_ookay_w2 (Exp 6: oracle, 8 runs, confirmation) | 1,404 | 0 | 0 | 492 | 153,641 | 0 / 0 |
| w2_calibration | 16 | 0 | 0 | 16 | 4,718 | 0 / 0 |
| earlier calibration / feasibility / mechanism campaigns (unmonitored) | 1,344 | 0 | 0 | 0 | — | — |

The only violations recorded anywhere are the deliberate fault injections in `isolation_live`.

**[limitation] Monitor coverage of the optimization runs.**
- The evaluator began storing the monitor's per-trial counts at 2026-11-28 10:58. It also began treating a
  monitor violation as an invalid trial at that time.
- Driver processes that started earlier kept the old evaluator in memory, so their records have **no monitor
  counts**. This covers:
  - the W2 oracle;
  - W1 critical_path s0/s1, model_perjob s0, blind s0/s1 and mkonly s0;
  - W2 generic, independent and the pre-existing W1 campaigns.
- For those trials, only the pre-launch policy check and the `/proc` affinity read-back are on record, both with
  0 failures.
- Every run started after 10:58 has monitor counts for every trial, with 0 violations:
  - 870 optimizer and confirmation trials: both new confirmation blocks and 11 of the 19 new optimizer runs;
  - all 30 Exp 4 trials;
  - all 60 dudect runs.

### 3.5 Limits [limitation]
- The policy covers **our own processes only**. Other users' processes are not monitored, by design.
  Ookay is not exclusively allocated, so a foreign process could run on any sibling.
- A 20 ms sampling monitor can miss migrations shorter than the sampling period. The affinity mask is enforced by
  the kernel, which bounds what such a migration can do, but the monitor does not prove the absence of transient
  co-scheduling.
- Isolation of physical cores does not address shared L3, memory bandwidth, DRAM row buffers or the
  interconnect. No system-wide isolation and no protection against all microarchitectural channels is claimed.

## 4. Experiment 4: security evaluation of the configurations of interest
Method:
- 5 configurations × 6 repetitions, interleaved in a seeded random order;
- run on Ookay with the runtime monitor active;
- all raw trial records kept (`results/raw/security_confirm/`, produced by `scripts/confirm_security.py`).

Results are in the summary table in §0.

**[measured]**
- All 30 trials were valid: 0 rejected, 0 planned violations, 6/6 affinity read-backs per configuration,
  0 monitor violations.
- Makespans agree with the earlier confirmation block to within −0.2 % to +1.0 %.
- The ordering is unchanged: reference > independent > sequential > joint alternative ≈ joint optimum.

**Best remaining configuration under strengthened requirements.**
- **S2** removes every vpaes configuration (192 of 384). Both oracles' top configurations were AES-NI anyway.
- **S3** holds for every configuration run.
- **S1, strict (unmodified tool):** only p_cfg 15 qualifies. The best p15 configuration in the W1 oracle is
  pl 6 at 4.798 s, then pl 3 at 4.810 s and pl 11 at 4.830 s. **p15 / AES-NI / pl 6** confirmed at 4.849 s; the
  joint optimum confirmed at 4.749 s.
  - So requiring formal verification by the unmodified tool costs about **2 %** of makespan.
  - It leaves 24.1 % of the 25.6 % improvement over the reference.
- **S1 with the patched decoder:** all 16 p_cfg settings qualify, and the joint optimum p07 / AES-NI / pl 11
  (4.749 s) is the best configuration.
- **Unresolved is kept separate from violated.** p07 and p11 have no violation under any tool. Their S1 status
  depends only on whether the patched decoder's LFENCE semantics are accepted.

## 5. Updated interpretation of earlier claims
| earlier claim (EXPERIMENT_REPORT.md / SECURITY_EVIDENCE.md) | status after Experiments 1–4 |
|---|---|
| S1 holds structurally for cfg 0–15 | unchanged. Now additionally *verified within model* for cfg15 (unmodified tool) and cfg0–15 (patched tool), on a 32-bit recompilation |
| S2: vpaes is a constant-time path | **retracted**: vpaes calls T-table AES (§2.1) and dudect detects key-dependent timing |
| S2: AES-NI is constant-time | not established. No key-dependent timing detected; a small plaintext-dependent timing difference **is** detected (§2.4) |
| S3: 0 violations in all campaigns | unchanged, now with an independent checker and a runtime monitor that sees every thread (§3) |
| Joint optimum p07/pl11 is the best secure configuration | holds **only** if the patched-decoder S1 evidence is accepted. Otherwise the best fully supported configuration is p15/pl6, 2.1 % slower |

## 6. Deviations from the pre-registration
- **Exp 1:**
  - The pre-registered "fence-after-load" mutant was implemented as m1 ("fence before the check"), which tests
    the same property: a fence in the wrong position must not verify.
  - The patched run uses GitHub HEAD rather than the artifact, because the artifact's decoder rejects all
    `0F AE` instructions and could not take a one-line patch. A third variant (B, unpatched HEAD) was added so
    that tool version and patch can be told apart.
- **Exp 2:**
  - The 30 M no-early-stop follow-up and the null control are post-hoc. They are reported separately and do not
    change the pre-registered verdicts.
  - The identity check was extended to 16 KiB messages and to two Hazel CPUs.
- **Exp 3:** the live fault-injection probe escapes only within its own domain. A live cross-domain escape was
  deliberately not executed, because it would itself be a prohibited placement. The cross-domain detection path
  is tested with synthetic input only.

## 7. Reproduction
```
# Exp 1 (Hazel): build container + HEAD variants, then
sbatch --export=SUITE=litmus,LABEL=orig slurm/haunted_run.sbatch       # tool validation
sbatch --export=SUITE=sites,LABEL=orig|head|head_patched,BINSEC=... slurm/haunted_run.sbatch
python3 scripts/analyze_haunted.py
# Exp 2 (Ookay via ssh): identity, examples, main campaign, post-hoc
python3 scripts/dudect_campaign.py examples; python3 scripts/dudect_campaign.py main
python3 scripts/dudect_posthoc.py; python3 scripts/analyze_dudect.py
# Exp 3
python3 scripts/test_isolation.py; python3 scripts/isolation_live_test.py; python3 scripts/audit_isolation.py
# Exp 4
python3 scripts/confirm_security.py results/raw/security_confirm
```
Run the analysis scripts with the project's analysis venv (`/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python`), as in README.md.
