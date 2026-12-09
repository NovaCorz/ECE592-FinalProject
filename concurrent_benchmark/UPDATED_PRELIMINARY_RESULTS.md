# Updated preliminary results (Experiments 1–6, 2026-11-28/29)

This document updates the preliminary results in `EXPERIMENT_REPORT.md`. That report and every earlier raw result
are kept unchanged. The new experiments were pre-registered in `docs/PREREG_EXPERIMENTS_2026-11-28.md`. Details:
- `SECURITY_VALIDATION_REPORT.md`: Experiments 1–4;
- `INFORMATION_MATCHED_BASELINE_REPORT.md`: Experiment 5;
- §6 below: Experiment 6.

Each statement is labeled:
- **[measured]** a direct measurement;
- **[formal]** BINSEC/Haunted, valid only within the tool's model and threat model;
- **[empirical]** a statistical test or runtime observation; a non-detection is not a proof;
- **[hypothesis]**;
- **[negative]** a result against an earlier claim or expectation;
- **[limitation]**.

## 1. What changed, in brief
1. **The joint optimum is formally supported only with a patched tool.** [formal]
   - With the unmodified BINSEC/Haunted (published artifact and GitHub HEAD), only the all-mask Spectre
     configuration cfg15 verifies.
   - Every configuration containing an LFENCE is *unresolved*, because the tool cannot decode LFENCE.
   - With a one-line decoder patch that treats LFENCE like the MFENCE fence the tool already supports, all 16
     configurations verify within the model. The patched tool still flags a wrongly placed fence.
   - The x86-64 performance binaries cannot be analyzed at all (32-bit tool).
2. **The `vpaes` setting is not constant-time-only.** [measured, negative] It calls OpenSSL's T-table
   `AES_encrypt` and `AES_set_encrypt_key` on all three CPUs tested. dudect detects key-dependent timing for it
   in 3/3 runs. All 192 vpaes configurations violate requirement S2. No headline configuration uses vpaes.
3. **AES-NI: no key-dependent timing detected, but a small plaintext-dependent timing difference is.**
   [empirical, negative]
   - Isolated, 3/3 runs detect it; |t| reaches 30–42 at 30 M measurements; the class means differ by under
     1 tick out of about 3,330; the null control is clean.
   - It is not detected under any of the five co-run configurations within 5 M measurements. That is not
     evidence of absence.
   - It applies equally to every configuration.
4. **Isolation holds wherever it was checked.** [measured]
   - An independent checker agrees with the worker on all 20,160 possible job assignments.
   - The runtime monitor saw every thread of every job and recorded 0 cross-domain or affinity violations in all
     monitored trials. The only violations recorded were deliberate fault injections.
   - Runs started before the monitor's counts were stored rely on pre-launch checks and affinity read-back only.
5. **The five configurations re-measure within −0.2 % to +1.0 % of the earlier confirmation**, and their order is
   unchanged. [measured]
6. **The LLM advantage comes mainly from domain knowledge in the problem description.** [empirical, n = 2–3]
   - Per-job feedback adds only speed.
   - With knob semantics removed, the LLM is not better than black-box optimizers.
   - Conventional optimizers given per-job times and structural knowledge do not match it.
7. **On a second, pre-registered workload (W2) the interaction effects reproduce.** [measured]
   - Interaction share is 42 % (W1: 27 %). The mitigation-dependent placement reversal reproduces. Independent
     optimization ends 9.9 % from the optimum (oracle).
   - **[negative]** On W2, application-first sequential optimization reaches the joint optimum (oracle), and
     black-box BO matches the LLM on evaluations-to-2 %.

## 2. Performance and security evidence for the configurations of interest (W1, Ookay)
There is no combined security score. Makespans come from the Exp 4 confirmation run (6 reps with the isolation
monitor). The earlier confirmation block is in parentheses.

| configuration | makespan (s) | improvement vs reference | S1 Spectre-V1, unmodified Haunted [formal] | S1, patched decoder [formal] | S1, x86-64 binary | S2 AES path identity [measured] | S2 dudect key / plaintext, 3 runs each [empirical] | S3 isolation [measured] |
|---|---|---|---|---|---|---|---|---|
| reference p00 / AES-NI / pl 8 | 6.386 (6.320) | — | unresolved | verified | unresolved (tool) | AES-NI, no T-table | 0/3 / 0/3 | 0 violations |
| independent p15 / AES-NI / pl 8 | 5.709 (5.672) | 10.6 % | **verified** | verified | unresolved (tool) | AES-NI, no T-table | 0/3 / 0/3 | 0 violations |
| sequential p15 / AES-NI / pl 6 | 4.849 (4.858) | 24.1 % | **verified** | verified | unresolved (tool) | AES-NI, no T-table | 0/3 / 0/3 | 0 violations |
| joint p07 / AES-NI / pl 11 | **4.749** (4.736) | **25.6 %** | unresolved | verified | unresolved (tool) | AES-NI, no T-table | 0/3 / 0/3 | 0 violations |
| joint alt. p11 / AES-NI / pl 11 | 4.755 (4.740) | 25.5 % | unresolved | verified | unresolved (tool) | AES-NI, no T-table | 0/3 / 0/3 | 0 violations |
| (any vpaes configuration) | best 5.593 (oracle) | — | as its p_cfg | as its p_cfg | — | **T-table calls: S2 violated** | **3/3 detect** (joint placement) / 0/3 | — |

**Best configuration under the strengthened requirements:**
- **Unmodified-tool evidence only:** the best is **p15 / AES-NI / pl 6** (4.849 s), 2.1 % slower than the joint
  optimum. This is the sequential (application-first) optimum.
- **Patched-decoder evidence accepted:** the joint optimum p07 / AES-NI / pl 11 stands.

In both cases the joint optima are *unresolved, not violated*.

## 3. Experiment 1: Spectre-V1 verification (summary)
- **[formal]** Tool validation: 64/64 published litmus outcomes are reproduced by each of the three tool
  variants.
- **[formal]** Per configuration, 5 entry points each:

| | unmodified artifact / HEAD | HEAD + LFENCE patch |
|---|---|---|
| unprotected | violated | violated |
| cfg00–14 | unresolved | verified |
| cfg15 | verified | verified |

- **[formal]** Negative-control mutants:
  - wrong-bound mask and unused mask: violated under all tools;
  - fence before the check: unresolved under the unmodified tools, **violated** under the patched tool.
- **[limitation]** The analysis is on a 32-bit recompilation of the unmodified source. It covers a
  200-instruction PHT window only; STL, BTB and value speculation are not covered. LFENCE-vs-mask equivalence on
  hardware is not established.

## 4. Experiment 2: AES timing (summary)
| condition | key test | plaintext test |
|---|---|---|
| AES-NI isolated | no leakage detected (max \|t\| 2.61) | **leakage detected** (3/3; 30.4–42.1 at 30 M) |
| AES-NI in reference / independent / sequential / joint p07 / joint p11 | no leakage detected (≤ 3.34) | no leakage detected (≤ 4.50) |
| vpaes isolated | **leakage detected** (3/3, first batch) | leakage detected (2/3) |
| vpaes in joint placement | **leakage detected** (3/3) | no leakage detected |

- The dudect examples reproduce their expected outcomes (6/6). The harness positive control is detected at
  |t| = 312. The null control stays at |t| ≤ 2.9.
- **[hypothesis]** The AES-NI plaintext effect comes from the non-AES part of the EVP/GCM call. It was not
  tested.

## 5. Experiments 3–4: isolation and re-measurement (summary)
- **[measured]**
  - Checker agreement: 20,160/20,160 assignments. All 48 optimizer placements are valid. Malformed descriptions
    are rejected with their reason. A topology disagreement is detected.
  - Live tests:
    - a forked, multi-threaded probe was fully observed;
    - a deliberate in-domain affinity escape was detected 114 times;
    - a cross-domain placement was rejected before launch and never executed.
- **[measured]** 0 monitor violations in all 30 Exp 4 trials, all 60 dudect runs and 870 optimizer/confirmation
  trials.
- **[limitation]**
  - Only our own processes are covered.
  - The 20 ms sampling can miss short events.
  - Shared L3, DRAM and interconnect are not addressed.
  - No system-wide isolation is claimed.

## 6. Experiment 6: generalization workload W2
### 6.1 Selection (pre-registered, not chosen by outcome)
- The four NAS kernels not used in W1 were assigned to the roles E, M, I, G by a seeded draw
  (`random.Random(20261128)`): **E = SP, M = BT, I = LU, G = FT**.
- Each uses the largest class in (S, W, A) whose isolated run on Ookay is ≤ 3.5 s, with
  count = max(1, round(3.5 s / t)):
  - SP.W ×2;
  - BT.W ×2;
  - LU.W ×1;
  - FT.A ×2.
- P (Spectre benchmark), C (AES-GCM), the trust domains and the 12 placement structures are unchanged.
- Sizing data: `results/processed/w2_sizing.json` and `results/raw/w2_calibration/`.

### 6.2 Landscape [measured]
The exhaustive oracle covers 384 configurations × 2 reps (`results/raw/opt_ookay_w2/oracle/`). It has 0 invalid
configurations and a median repetition spread of 0.28 %.

| | W1 | W2 |
|---|---|---|
| joint optimum (oracle) | p11 / AES-NI / pl 11, 4.728 s (p07 / pl 11 is 0.17 % behind) | **p07 / AES-NI / pl 11, 5.757 s** |
| reference p00 / AES-NI / pl 8 | 6.353 s | 6.947 s |
| improvement of joint optimum over reference | 25.6 % | 17.1 % |
| configurations within 1 % / 5 % of the optimum | 2 / 47 | 9 / 10 |
| interaction share of log-makespan variance (ANOVA) | 27.0 % | **41.8 %** (aes × place 33.1 %, p_cfg × place 4.3 %, 3-way 4.1 %) |
| repetition noise share | 0.2 % | 0.2 % |
| oracle-derived independent optimization: gap | 19.7 % | 9.9 % (p07 / pl 7) |
| oracle-derived sequential, application first: gap | 1.5 % (p15 / pl 6) | **0.0 %** (p07 / pl 11) |
| oracle-derived sequential, schedule first: gap | 19.7 % | 9.4 % (p13 / pl 7) |
| best p15 (strict S1) configuration: gap | 1.5 % (pl 6) | 0.4 % (pl 11) |

**Mitigation-dependent placement reversal reproduces** [measured, oracle]. The best placement depends on the
Spectre configuration (`best_place_per_pcfg` in `results/processed/w2_opt_oracle_summary.json`):
- At p00 (all-LFENCE), pl 7 is best (6.407 s) and pl 11 is poor (7.241 s).
- At p07, pl 11 is best (5.757 s) and pl 7 is 10 % worse (6.330 s).

This is the same kind of reversal as on W1, where p00 is best at pl 8 (6.353 s) but 7.258 s at pl 11, and p07 is
4.736 s at pl 11 but 5.659 s at pl 8.

On W2 the reversal is what defeats independent optimization. Placement chosen at p00 picks pl 7; mitigation chosen
at pl 8 picks p07; the combination is 9.9 % from the optimum.

**[negative]** On W2, placement 11 is best for 12 of the 16 p_cfg settings. An application-first sequential
search reaches the joint optimum, because the best mitigation at the reference placement (p07) is also the best
at pl 11. W2 therefore supports "independent optimization is insufficient" but **not** "sequential optimization is
insufficient".

Figure: `figures/fig10_w2_oracle_heatmap.{png,pdf}`.

### 6.3 Methods on W2 [measured]
One run each (s0), budget 24, same start. Selected configurations were re-measured in a W2 confirmation block:
6 interleaved reps per configuration, all valid, 0 monitor violations (`results/raw/opt_ookay_w2/confirm.jsonl`).
The best confirmed configuration is p07 / pl 11 at 5.748 s.

| method | selected | oracle gap | confirmed median | confirmed gap | first eval within 2 % (oracle) | tokens / cost |
|---|---|---|---|---|---|---|
| independent | p11 / pl 6 | 9.28 % | 6.301 s | 9.63 % | never | — |
| sequential, schedule first | p04 / pl 6 | 10.21 % | 6.345 s | 10.39 % | never (used 20 of 24 evaluations) | — |
| sequential, application first | p11 / pl 11 | 1.45 % | 5.764 s | 0.28 % | 24 | — |
| critical-path | p11 / pl 2 | 9.66 % | 6.309 s | 9.75 % | never | — |
| black-box BO (model_based) | p13 / pl 11 | 0.24 % | 5.774 s | 0.45 % | 6 | — |
| per-job model | p05 / pl 11 | 0.44 % | 5.767 s | 0.33 % | 6 | — |
| LLM makespan-only (Opus 5.5) | p13 / pl 11 | 0.24 % | 5.774 s | 0.45 % | 6 | 165 k / $1.27 |
| LLM full (Opus 5.5) | p03 / pl 11 | 0.29 % | 5.768 s | 0.35 % | **3** | 183 k / $1.57 |

Interpretation:
- **[measured]** Five methods end within 0.5 % (confirmed) of the best configuration. The differences among them
  (0.28–0.45 %) are at the level of repetition noise.
- **[empirical, n = 1]** The full-information LLM reached within 2 % fastest (3 evaluations); the other three
  near-optimal methods took 6.
- **[negative]** The W1 gap between LLMs and conventional optimizers (2–5 vs 6–24 evaluations, with several
  conventional runs never reaching 2 %) is much smaller on W2. W2's optimum basin is wide: 9 configurations within
  1 %, all at pl 11. The application-first oracle selected p07 / pl 11, but the method's own measured incumbent
  was p11 / pl 11. Its 2-repetition oracle value (5.841 s) is 1.3 % above its 6-repetition confirmation (5.764 s),
  so the oracle gap of 1.45 % overstates the confirmed gap of 0.28 %.
- **[measured]** As on W1, critical-path stalls at a poor placement (pl 2).

Figure: `figures/fig9_w2_methods.{png,pdf}`.

### 6.4 Security of the W2 selections
- All W2 selections use AES-NI. Their S2 status is the same as on W1 (§2).
- S1 depends only on p_cfg:
  - under the unmodified tool only p15 is verified, and the best p15 configuration on W2 (pl 11) is 0.4 % from the
    optimum;
  - under the patched tool all selections are verified within the model.
- **[limitation]** dudect and Exp 4 were not repeated on W2.

## 7. Experiment 5: where does the LLM advantage come from? (summary)
W1, budget 24; medians over runs. "Never" means the run never got within 2 % in 24 evaluations.

| condition | feedback | knowledge | runs | selected gap (oracle), median | runs selecting within 2 % | first eval within 2 %, median |
|---|---|---|---|---|---|---|
| black-box conventional | makespan | none | 8 | 0.82 % | 5/8 | 22 |
| critical-path | + per-job | structural | 3 | 2.27 % | 1/3 | never |
| per-job model | + per-job | structural | 3 | 0.17 % | 2/3 | 22 |
| LLM blind | makespan | none (anonymized knobs) | 2 | 2.13 % | 0/2 | never |
| LLM makespan-only | makespan | prose | 2 | 0.08 % | 2/2 | 4.5 |
| LLM full | + per-job | prose | 3 | 0.17 % | 3/3 | 3 |

- **Knowledge contrast** (makespan-only vs blind) is the largest: 0.08 % vs 2.13 %, and 2/2 vs 0/2 runs selecting
  within 2 %.
- **Feedback contrast** (full vs makespan-only) mainly shortens time to near-optimal: gap at 8 evaluations
  0.2 % vs 2.1 %.
- **Decision contrast without knowledge** (blind vs black-box): no LLM advantage.
- **Conclusion [empirical, small n]:** the advantage is a combination dominated by knowledge from the prose
  description.

Figure: `figures/fig8_information_matched.{png,pdf}`.

## 8. Status of earlier claims
| claim in EXPERIMENT_REPORT.md | status now |
|---|---|
| RQ1: layers interact (27 % interaction variance; mitigation ranking reverses with placement) | **strengthened**: reproduced on W2 (42 %; the reversal reproduces) [measured] |
| RQ2: independent optimization is suboptimal (≈ 20 % gap) | **holds on W2** (9.9 % oracle, 9.6 % confirmed) [measured]. Sequential app-first: 1.5 % gap on W1, **0 % on W2** [negative for "sequential is insufficient"] |
| RQ4: LLM agents reach within 2 % in 2–5 evaluations, conventional methods in 6–24 or never | holds on W1 with matched information. On W2 the gap narrows: LLM full 3, LLM makespan-only / BO / per-job model 6 |
| The LLM advantage reflects cross-layer reasoning | **refined**: mostly prior knowledge from the description; per-job feedback adds speed; no advantage without knowledge |
| The joint optimum satisfies S1–S3 | **qualified**: S1 needs the patched decoder (unresolved, not violated, under the unmodified tool); S2 path identity holds for AES-NI, but a small plaintext-dependent timing difference was detected; S3 holds for our processes |
| vpaes is a constant-time alternative | **retracted** (T-table calls; key leakage detected) |

## 9. Negative results (collected)
- The unmodified Spectre verifier cannot verify any LFENCE-containing configuration, including the joint optimum.
- vpaes, as configured through OpenSSL capability masking, is not table-free.
- AES-NI GCM shows a detectable plaintext-dependent timing difference when isolated.
- The LLM without workload knowledge is no better than conventional black-box optimizers.
- Critical-path search with per-job feedback did worse than black-box BO on both workloads.
- On W2, application-first sequential optimization finds the joint optimum (oracle), and BO matches the LLM within
  noise on final quality.
- Several new optimizer runs lack stored runtime-monitor counts. Their drivers started before the evaluator
  stored them; pre-launch checks and affinity read-back are still on record.
- Process errors during this work, each corrected and kept on disk with an explanation:
  - a litmus run without its memory file;
  - mutants folded away by the compiler;
  - a decoder patch that did not apply;
  - a shell-quoting error in the dudect example driver;
  - a stuck wait loop that delayed the null control.

## 10. Limitations
- **One lab host (Ookay, i7-7700) for all new experiments.** Hazel was used only for Haunted, which is
  CPU-independent, and for AES identity on two server CPUs.
- **Small n:** 2–3 runs per Exp 5 condition and 1 per W2 method. No significance tests.
- **Security evidence is per property and model-bound.**
  - S1 is formal only for a 32-bit recompilation and a PHT-only model.
  - S2 timing evidence is statistical and end-to-end; no cache-access-pattern analysis was done.
  - S3 covers only our own processes on a non-exclusive machine.
  - No claim of system-wide isolation or of protection against all microarchitectural side channels.
- **Oracle scores use 2 repetitions.** Gaps under about 0.3 % are within noise. The confirmation blocks
  (6 repetitions) are authoritative for the selected configurations.
- **The second workload changes only the four NAS jobs.** P, C, the placement structures and the host are shared
  with W1.

## 11. Files
- **Reports:**
  - `SECURITY_VALIDATION_REPORT.md`
  - `INFORMATION_MATCHED_BASELINE_REPORT.md`
  - this file
  - pre-registration: `docs/PREREG_EXPERIMENTS_2026-11-28.md`
  - correction: `docs/SECURITY_EVIDENCE.md`
- **Processed tables:**
  - `results/processed/haunted_{summary.md,configs.csv,analyses.csv}`
  - `dudect_{summary.md,summary.csv,runs.csv,examples.md}`
  - `isolation_{audit.md,audit.csv,audit_trials.csv,checker_test.json}`
  - `infomatched_{tables.md,conditions.csv,contrasts.csv,runs.csv}`
  - `w2_opt_{oracle.csv,oracle_summary.json,runs.csv,curves.csv,anova.json}`
  - `w2_sizing.json`
- **Raw data:**
  - `results/raw/haunted/` (valid runs, plus invalid or superseded runs with notes)
  - `dudect_ookay/`, `dudect_hazel/`
  - `isolation_live/`
  - `security_confirm/`
  - `opt_ookay/runs/{critical_path,model_perjob,blind_opus,mkonly_opus}_*`, `opt_ookay/confirm_v2.jsonl`
  - `opt_ookay_w2/`
  - `w2_calibration/`
- **Figures:**
  - `figures/fig8_information_matched` (Exp 5)
  - `fig9_w2_methods`, `fig10_w2_oracle_heatmap` (Exp 6)
  - Figs. 1–7 unchanged
