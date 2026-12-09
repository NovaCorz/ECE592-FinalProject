# Cross-layer security interactions: AES-NI timing evidence under workload placement

Date: 2026-11-29. Directory: `cross_layer_optimization/security_interactions/`. All earlier experiments and reports in
`cross_layer_optimization/` are unchanged. This study adds to them.

**Companion documents.**
- `SECURITY_HYPOTHESES.md`: concerns and hypotheses, written before the data.
- `docs/EXPERIMENT_PREREGISTRATION.md`: estimands, rules and amendments; md5 log in `docs/EXPERIMENT_PREREGISTRATION.md5`.
- `AGENT_SECURITY_REASONING_REPORT.md`: the agent comparison.
- `agent_logs/investigator_decision_log.md`: my own decision history.

Key statements carry one of these labels:
- **[measured]** a direct measurement on our hardware;
- **[empirical]** a statistical result; non-detection is never proof;
- **[supported] / [rejected] / [unresolved]** the status of a registered hypothesis under its pre-registered rule;
- **[post hoc]** an analysis not fixed before the data;
- **[limitation]**.

## Summary of findings

Totals:
- **Trials:** 68 main + 20 follow-up + 5 post hoc dudect trials, plus 24 makespan trials, all on Ookay.
- **Validity:** every trial passed the policy check, the independent checker and the affinity read-back.
- **Isolation monitor:** 0 cross-domain or affinity violations.

1. **[supported, amendment-3 rule] The isolated "AES-NI GCM plaintext-dependent timing" at 64 B is a harness
   artifact, not a property of gcm().**
   - The effect itself: a 20–30 % higher rate of slow calls about 200 ticks above the median (dudect |t| 33–40 at
     30 M).
   - The memcpy control has **no AES at all** and still shows the same effect: |t| 44 and 38, slow-call rate ratio
     RR99 1.23.
   - Preparing both classes in one interleaved user-space pass removes it in all 3 runs (|t| 2.1–2.7).
   - The fixed value does not matter: an all-zero plaintext behaves like the random-looking one (RR99 1.29 vs 1.21).
   - **Credit.** Agent proposed_s2 raised this hypothesis and requested the deciding control before I did
     (AGENT_SECURITY_REASONING_REPORT.md §2.1).
   - **This does not show that AES-NI GCM is plaintext-constant-time.** It shows that our test cannot attribute
     any detected difference to gcm(), and that none survives a symmetric preparation at our resolution.
2. **[supported, rules 2–4] Placement changes the measured effect, not only its detectability, in the placements
   where the test had power.**
   - B and C (C's SMT sibling idle, other cores busy): the slow-call excess is gone (band dP +0.05e-3 and +0.06e-3).
   - The H-B power model predicted at least 1.5e-3 there, with median z_pred ≈ 11.
   - Under finding 1 this is a change in a *harness* artifact. Busy co-runners erase a cache-state difference between
     the classes [post hoc interpretation].
3. **[unresolved] With a busy job on C's SMT sibling (D, E = the performance optimum, F1, F2), no estimand had
   power.**
   - Not detected in 20/20 runs at 30 M.
   - **This is not evidence of security.** The noise there could hide an unchanged effect.
4. **[empirical] Detectability depends strongly on placement.** At a matched 30 M budget, isolated dudect detects
   5/5 and co-run dudect detects 0/30.
   - The positive control (1 extra IMUL) is detected in every placement tested.
   - Its |t| falls from 282 isolated to 96 with the FP job on the sibling, and to 27 with the memory job.
   - The earlier "no leakage detected" for co-run placements (Exp 2, ≤ 5 M) was never evidence of absence. Now
     the isolated "leakage" it was compared against is also attributed to the harness.
5. **[empirical] No key-dependent timing was detected:** 0/6 at 30 M in A and E, and 0/1 at 16 KiB.
   - No slow class-dependent timing or frequency effect in the blocked design (0/6 runs, own-core frequency equal
     by class).
   - Both are non-detections within our resolution, not proofs.
6. **[supported, amendment 4, post hoc] At the 16 KiB production record size, the harness makes a much larger
   artifact.**
   - It appears as a fast mode of the fixed class.
   - It reaches |t| 1313 in the memcpy control without AES.
   - It switches on and off with the store instructions used to write the inputs.
   - When both classes are written by the same scalar store loop, AES-GCM at 16 KiB shows no class difference
     (|t| 1.8, 2.5; identical 1st–99th percentiles). So the 16 KiB "plaintext effect" (|t| 553–669) is also a
     harness artifact.
7. **[measured] Static S1 check of the deployed x86-64 binaries:** the configured LFENCE or CMP/SBB/AND pattern
   sits between the bounds check and the load at every site of p00, p07, p11 and p15.
   - This narrows the earlier gap between the 32-bit model and the deployed binary.
   - It is a pattern check, not a formal proof.
8. **Performance-selected configuration (RQ2).** p07/AES-NI/pl11 (4.740 s, 6 reps) satisfies S1–S3 as before.
   - The new evidence *changes* its security record in one way: the plaintext-timing finding the earlier reports
     attached to AES-NI is withdrawn as a harness artifact.
   - Plaintext confidentiality in its placement is **unresolved**, as it is for every SMT-co-located placement.
   - Nothing here favours a different configuration on security grounds.
   - No combined score is formed (Fig. S6).
9. **No new cross-layer security interaction in the AES path was found.** The interaction we did find is between the
   measurement harness and the placement.

**Answers to the research questions.**
- **RQ1.** Placement changed both magnitude and detectability of the *measured* effect. Where the change could be
  separated from noise (B, C), it was a change of magnitude.
- **RQ2.** Yes, in the evidence, not in the requirements.
  - The optimizer's choice (an SMT sibling for C) puts the plaintext property in the "unresolved" class, where the
    isolated or idle-sibling placements can still resolve it.
  - Mandatory S1–S3 compliance is unchanged.
- **RQ3.** Partly.
  - The power model separated "changed" from "hidden" in 2 of 6 co-run placements.
  - In the other 4, the honest answer is "cannot tell".
  - The proposed agents read non-detection in the deployed placement as absence (3 of 3 runs).
  - My own first estimand, a cropped mean, would have missed the effect's form, a slow-call rate. It was replaced
    before the main data.
- **RQ4 / RQ5.** See AGENT_SECURITY_REASONING_REPORT.md. In short:
  - the autonomous agents asked for the controls that mattered, one of them first;
  - they revised their beliefs when contradicted, but over-claimed test power in 3 of 3 runs;
  - the predetermined-check baselines were better calibrated on power but kept an untested assumption about where
    the effect comes from.

## 1. Question and threat model
Earlier AES-NI GCM results were:
- isolated: a plaintext-dependent timing difference, |t| 30–42 at 30 M measurements;
- in five co-run placements: no detection within ≤ 5 M measurements;
- no key-dependent timing anywhere.

Those runs differed in budget, noise and start-up conditions. So it was open whether placement changes the timing
behaviour (**H-A**), only its detectability (**H-B**), or neither, the difference being an artifact (**H-C**).

**Properties and adversaries** (full table in SECURITY_HYPOTHESES.md §1):
- **K-conf / P-conf:** neither the key nor the plaintext should influence the latency of a gcm() call. T1 is an
  observer of per-call latency.
- **Plaintext confidentiality is in scope**: in GCM the plaintext is the confidential payload.
- **A fixed-vs-random distinguisher is not a leakage quantification, and plaintext timing is not key leakage.**
  The two are reported separately throughout.
- **L-conf:** no data dependence of package-level state (frequency) observable from another core (T2).
- **The mandatory requirements S1–S3 are unchanged**:
  - the controller still accepts any p_cfg 0–15, AES-NI or vpaes, and any of the 12 trust-domain-compliant
    placements;
  - nothing in this study relaxes or bypasses them;
  - the earlier finding that vpaes violates S2 (T-table calls) stands.

## 2. Methods

**Harness.**
- `src/dudect_gcm_hist.c` keeps dudect's measurement loop and the verbatim `gcm()` of `src/aes_bench.c` unchanged
  (AES-128-GCM, 64 B, fresh EVP context per call).
- It additionally records the per-class histogram of exactly the samples dudect tests, and the t trajectory every
  1 M measurements. The pipeline check reproduces dudect's own 101 t values from the histograms exactly.
- The original `src/dudect_gcm.c` and its results are untouched.
- `src/dudect_gcm_hist_v2.c` adds three things requested during the study:
  - a memcpy control;
  - a "uniform" input preparation;
  - a 16 KiB build.

**Conditions** (C's SMT sibling in brackets; I+G = domain B):

| id | configuration | placement | C's sibling |
|---|---|---|---|
| A | isolated | C alone on a rotating core, machine otherwise idle | idle |
| B | reference p00/AES-NI/pl8 | I+G \| P \| C \| E+M | idle (other cores busy) |
| C | independent p15/AES-NI/pl8 | same | idle |
| D | sequential p15/AES-NI/pl6 | I+G \| P \| C+E \| M | E (FP compute) |
| E | joint p07/AES-NI/pl11 | I \| G \| P+M \| C+E | E |
| F1 | p07/pl10 | I \| G \| P+E \| C+M | M (memory streaming) |
| F2 | p07/pl9 | I \| G \| P+C \| E+M | P (Spectre lookups) |

F1/F2 complete the "which job sits next to C" factor among the legal alternatives a placement optimizer could pick.

**Protocol (pre-registered).**
- 30 M measurements per run, no early stop.
- The same seeds, and therefore the same fixed inputs, across conditions.
- dudect starts 3 s after the co-runners.
- Trials are run in a shuffled order.
- Every trial passes the trust-domain policy check, the independent checker, affinity read-back and the runtime
  monitor.
- Runs per test: pt 5 per condition; null 3 (A, B, E); cal 3 (A, B, E, F1); key 3 (A, E); blocked 3 (A, E).
- The follow-up of amendment 3 adds memcpy, uniform preparation, ptz and 16 KiB runs.
- Amendment 4 (post hoc, registered before its 5 runs) adds a store-equalised 16 KiB preparation.

**Estimands.**
- **dP99:** the excess rate of calls above the run's pooled 99th percentile (random − fixed). This is the primary,
  descriptive estimand.
- **Band dP:** a slow-event band [m + 150 s, m + 700 s), with s the slowdown relative to A.
- Also the exceedance curve, the KS distance and dudect max |t| (the conventional check).
- **Variability:** MAD, cropped SD, tail base rate.
- **SE:** the larger of the binomial and the per-1 M-chunk SE.
- **H-B power model:** A's class-difference function is moved onto each condition's own noise distribution, in four
  variants. The smallest prediction is used against H-A, and any variant counts for H-B.
- **Discrimination rule:** H-A vs H-B is decided only on estimands whose own H-B prediction has |z| ≥ 3
  (amendment 2).

**Why the estimand changed before the main data.** The pilot showed that the isolated effect is not a shift of the
bulk distribution. It is a 20–30 % higher rate of a secondary slow mode about 200 ticks above the median
(Fig. S3b). A difference of cropped means at the 99th percentile, my first plan, would have missed it. This is
recorded in decision log entry 2 and amendments 1–2, all made before the main-campaign data were opened.

## 3. Results

Data and tables:
- **Main campaign:** `results/processed/tables.md`, from `analyze.py main`, run once with the registered rules.
- **Follow-up:** `results/processed/followup.md`.
- **Per run:** `runs.csv` and `followup_runs.csv`.

### 3.1 Validity
- **Trials:** 68/68 main, 20/20 follow-up, 5/5 amendment-4 and 24/24 makespan trials completed with `status ok`.
  Each passed the planned-policy check and the independent checker.
- **Isolation:** affinity read-back succeeded throughout, and the runtime monitor recorded 0 cross-domain and 0
  affinity violations.
- **Pipeline check:** dudect's own 101 t values are reproduced exactly from the stored histograms.
- **Flagged trial.** One trial (F2 r0) overlapped an unlocked compile of mine. Its same-seed rerun changes nothing:
  dP99 +0.016e-3 → +0.036e-3, |t| 1.99 → 1.77.

### 3.2 Plaintext test, main campaign (64 B, 30 M per run, 5 seed-paired runs per condition)

| condition (C's sibling) | dudect max \|t\| median (detect) | \|t\| at 5 M | dP99 ×1e3 [95 % CI] | band dP ×1e3 [CI] | H-B pred. band ×1e3 [min, max] | median ticks | tail base rate | SD (99 % crop) | MAD |
|---|---|---|---|---|---|---|---|---|---|
| A isolated | 36.6 (5/5) | 16.3 | +1.84 [+0.85, +2.84] | +2.21 [+2.03, +2.40] | — | 3,280 | 0.0063 | 29 | 18 |
| B ref. p00/pl8 (idle) | 2.3 (0/5) | 2.0 | −0.02 [−0.06, +0.01] | +0.05 [−0.08, +0.18] | [1.50, 2.21] | 3,462 | 0.133 | 806 | 28 |
| C indep. p15/pl8 (idle) | 1.9 (0/5) | 2.1 | +0.01 [−0.05, +0.07] | +0.06 [−0.06, +0.18] | [1.52, 2.21] | 3,456 | 0.134 | 768 | 26 |
| D seq. p15/pl6 (E) | 1.7 (0/5) | 2.0 | −0.00 [−0.04, +0.04] | +0.02 [−0.09, +0.13] | [0.20, 2.21] | 5,860 | 0.092 | 215 | 74 |
| E joint p07/pl11 (E) | 1.6 (0/5) | 2.0 | +0.01 [−0.04, +0.05] | −0.01 [−0.12, +0.10] | [0.20, 2.21] | 5,838 | 0.061 | 173 | 67 |
| F1 p07/pl10 (M) | 1.6 (0/5) | 1.6 | −0.00 [−0.05, +0.04] | −0.10 [−0.23, +0.02] | [0.22, 2.21] | 5,774 | 0.206 | 1,113 | 404 |
| F2 p07/pl9 (P) | 2.0 (0/5) | 2.0 | −0.02 [−0.10, +0.06] | −0.10 [−0.14, −0.06] | [0.13, 2.21] | 6,571 | 0.097 | 316 | 78 |

Figures: S1 (effect sizes and H-B predictions), S2 (detectability and t trajectories), S3 (tail curves and A's
class histograms).

- **The isolated effect** is a higher *rate* of a secondary slow mode, 150–700 ticks above the median (RR in that
  band 1.35). The mean below the 99th percentile does not move (−0.04 ticks).
- **Caveat on dP99.** proposed_s0 pointed out that a 1-IMUL bulk shift (cal) gives a dP99 of the same size
  (+2.28e-3). dP99 alone cannot tell a rate change from a small shift. The band estimand and the mean below the
  99th percentile can, and they do here.
- **Variability.** Co-running changes it by an order of magnitude or more. The cropped SD is 29 ticks isolated and
  173–1,113 co-run. The tail base rate is 0.6 % isolated and 6–21 % co-run.
  - With an idle sibling (B, C), the bulk stays narrow (MAD 26–28) but about 13 % of calls fall into a long tail.
    This fits LLC and memory contention from the busy cores.
  - A busy sibling roughly doubles the median: 5,774–6,571 vs 3,280 ticks.
  - Frequency is 4.0 GHz in every co-run condition and 4.2 GHz isolated.
- **Run-to-run reproducibility** in A is good: band dP is between 2.03e-3 and 2.37e-3 in all 5 runs, and |t| is
  33–40. One run's dP99 is lower (0.42e-3) only because its 99th-percentile threshold falls at a different point of
  the slow mode. Its band dP (2.23e-3) agrees with the others.

### 3.3 Controls

| control | A | B | E | F1 |
|---|---|---|---|---|
| null (class data never read), dudect detect | 0/3 | 0/3 | 0/3 | — |
| cal (1 IMUL in class 1), dudect detect, median \|t\| | 3/3, 282 | 3/3, 272 | 3/3, 96 | 3/3, 27 |

- **Each tested placement can detect a known few-cycle bulk shift.** Power falls by about 3× with the FP job on
  the sibling and about 10× with the memory job.
- **cal is a shift, not a rate effect.** It calibrates dudect, but not the band estimand; that is the job of the
  H-B power model.
- **The null control cannot detect H11.** It was registered as an H-C (artifact) check, but it never reads the
  class data, so harness artifacts of the input buffers are invisible to it.

### 3.4 Pre-registered verdicts for the plaintext test (rules 1–6, amendment 2)

| condition | effect present | conventional | discriminating estimand | verdict | H-C flags |
|---|---|---|---|---|---|
| A | yes | detected | — | reference | none |
| B, C | no | not detected | band (z_pred,min 10.8, 11.8) | **H-A supported** | none |
| D, E, F1, F2 | no | not detected | none (z_pred,min 1.2–2.3) | **unresolved: no power** | "sign inconsistent" |

- **The "sign inconsistent" flag carries no information here.** Rule 5 was meant for a measured effect whose sign
  flips between seeds. With dP99 ≈ 0 the sign is random by construction. I report it as computed and do not use it
  as evidence for H-C.
- **H-C (start-up thresholds, unmatched budget) is not needed** to explain the old discrepancy.
  - At a matched 30 M budget the co-run conditions stay undetected.
  - The isolated effect is already detectable at 5 M (median |t| 16.3).
  - The old comparison was not confounded by budget in the direction H-C assumed.
- **Re-labelling under amendment 3.** H11 is supported (§3.5), so the H-A verdicts describe the
  *harness × placement* interaction, not AES-NI GCM.

### 3.5 H11: the effect is created by the harness (follow-up, amendment 3; Fig. S4)

| run set (64 B, 30 M) | runs | dudect \|t\| | dP99 ×1e3 [CI] | RR99 | band dP ×1e3 |
|---|---|---|---|---|---|
| A pt, default preparation (main) | 5 | 33–40 | +1.84 [+0.85, +2.84] | 1.21 | +2.21 |
| A **memcpy control** (no AES), default prep. | 2 | 44, 38 | +1.89 | 1.23 | +0.08 |
| A pt, **uniform prep.** (both classes written by user-space stores in one interleaved pass) | 3 | 2.1, 2.2, 2.7 | −0.04 [−0.09, +0.01] | 1.00 | −0.03 |
| E pt, uniform prep. | 2 | 2.0, 2.7 | −0.05 | 1.00 | +0.02 |
| A ptz (all-zero fixed), default prep. | 2 | 37, 43 | +2.50 [+1.68, +3.31] | 1.29 | +2.45 |
| E ptz, default prep. | 2 | 2.3, 1.7 | +0.02 | 1.00 | −0.04 |

**Decision (rule registered at 08:53, before the data): H11 supported.**

- **Mechanism (as hypothesised, not directly observed):**
  - dudect fills the random class with a bulk kernel read() from /dev/urandom;
  - it then overwrites the fixed-class slots with memcpy, interleaved with one read() syscall per class bit;
  - the two classes therefore reach gcm() in different cache states.
- **The memcpy control's band dP is small** (+0.08e-3) although its dP99 matches. Its timing distribution is much
  narrower (SD 10.5 ticks), so its slow events fall mostly outside the [m + 150, m + 700) band, which was fitted to
  gcm()'s slow mode.
- **What this does and does not say:**
  - It removes the evidence that AES-NI GCM's timing depends on the plaintext.
  - It does not show the opposite: a smaller gcm() effect could sit below our resolution.
  - The uniform-preparation runs bound the isolated 64 B tail-rate difference at |dP99| < 0.09e-3 (95 % CI), about
    20× below the artifact.

### 3.6 The 16 KiB production record size (requested by proposed_s1; amendment 4, post hoc)

| run set (16 KiB, isolated, 30 M) | runs | dudect \|t\| | where the classes differ |
|---|---|---|---|
| pt, default prep. | 2 | 669, 553 | fixed class has a fast mode: 1st percentile 13,270 vs 13,538 ticks |
| pt, "uniform" prep. (class 0 by glibc memcpy, class 1 by scalar stores) | 2 | 680, 483 | same fast mode |
| memcpy control, default prep. (no AES) | 1 | 1313 | 1st percentile 4,350 vs 5,072 |
| memcpy control, "uniform" prep. (R1) | 2 | 1121, 863 | same |
| memcpy control, **store-equalised** prep. (R3) | 1 | 2.8 | none |
| pt, **store-equalised** prep. (R2) | 2 | 1.8, 2.5 | none (1st–99th percentiles identical by class) |
| key, default prep. | 1 | 1.8 | none |
| pt, default prep., E joint | 2 | 1.6, 2.0 | none |

- **My amendment-3 control was flawed at this size.** At 64 B, `memcpy(d, src, 64)` compiles to plain stores. At
  16 KiB it is a glibc call, while class 1 is still written by scalar stores. So "uniform" did not equalise the
  write path, and the dP99-only clause of amendment 3 reported "removed" while dudect stayed at |t| ≈ 500–700.
- I recorded this and registered amendment 4 before the runs. The USTORE build without the flag reproduces the
  deployed 16 KiB binary byte for byte.
- **Amendment-4 decision (rule registered before the runs): the residual 16 KiB difference is a write-path harness
  artifact.**
  - R1 detects (2/2); R2 and R3 do not (0/2, 0/1).
  - With identical store instructions for both classes, gcm() on 16 KiB shows no class difference at 30 M.
  - The likely mechanism is that the store method (a glibc vector or `rep movsb` copy vs scalar stores) leaves the
    160 MB of batch inputs in different memory or cache states. That is inferred, not observed.
- **In E,** the 16 KiB difference is not detected (|t| 1.6, 2.0). Under the H11 reading, this is the same
  harness-and-placement interaction as at 64 B.

### 3.7 Key-dependent timing and the slow package-level channel (L-conf proxy)
- **key:** 0/3 in A and 0/3 in E at 30 M (max |t| ≤ 2.9); 0/1 at 16 KiB in A.
  - E has no discriminating estimand. The H-B prediction there uses the plaintext effect's shape, which does not
    apply to a key effect, so E's key result is "not detected, power unknown".
- **Blocked design** (class fixed per 100 k batch, all-zero vs random key and plaintext, analysed on batch means):
  - Welch t between −0.79 and +1.07; permutation p 0.31–0.74 (A: 3 runs, E: 3 runs).
  - Own-core frequency equal by class (4197/4196 and 4000/4001 MHz).
  - The batch SD is 2.5–6.4 ticks in A and 22–40 ticks in E. So a class-dependent slowdown of about 0.1–0.15 % of
    call time in E could have been missed.
  - This is a narrow test. There are no power or RAPL readings, the observer sits on the victim's own core, and
    the machine was apparently not power-limited: it ran at its all-core turbo ratio, but power was not measured.
- **Methodological note.** In the blocked pilot, the per-sample t was −62 and the batch-mean t −0.9. Per-sample
  tests on a batch-randomised design would have produced a spurious "frequency channel".

### 3.8 Static S1 check of the deployed binaries (requested by all three proposed agents)
- **Method.** `scripts/static_s1_check.py` copies the four deployed x86-64 P binaries from Ookay under the lock,
  disassembles them and applies the project's structural check.
- **Result.** All pass (p00, p07, p11, p15). Each of the 4 sites has the configured LFENCE, or CMP/SBB/AND on the
  index, between the bounds branch and the load, and run_workload calls all 4.
- **Limits.**
  - It is a static pattern check, not a speculative-execution proof, and P was not traced dynamically.
  - Haunted remains unresolved for LFENCE configurations with the unmodified tool.

### 3.9 Performance and security evidence for the selected configurations (RQ2; Fig. S6, `config_evidence.md`)

| configuration | makespan (6 reps) | S1 unmod. / patched Haunted | S1 static x86-64 | K-conf 30 M | P-conf 30 M | L-conf blocked |
|---|---|---|---|---|---|---|
| reference p00/pl8 | 6.386 s (Exp 4) | unresolved / verified* | pass | not tested | not detected; H-A (harness) | not tested |
| independent p15/pl8 | 5.709 s (Exp 4) | verified* / verified* | pass | not tested | not detected; H-A (harness) | not tested |
| sequential p15/pl6 | 4.856 s | verified* / verified* | pass | not tested | not detected; unresolved | not tested |
| **joint optimum p07/pl11** | **4.740 s** | unresolved / verified* | pass | not detected; unresolved | not detected; unresolved | not detected |
| p11/pl11 | 4.745 s | unresolved / verified* | pass | as p07/pl11† | as p07/pl11† | as p07/pl11† |
| p15/pl11 | 4.827 s | verified* / verified* | pass | as p07/pl11† | as p07/pl11† | as p07/pl11† |

\* within the Haunted model, 32-bit recompilation. † C's placement is identical; P's code differs.

- **No row dominates on security.** Against p15/pl11 (same placement of C), the fastest configuration's only weaker
  cell is the unmodified-tool S1 status.
  - Buying it with p15/pl11 costs 1.8 % (4.827 vs 4.740 s, disjoint ranges).
  - Since p15 is also checked only on a 32-bit recompilation, the trade buys evidence quality, not compliance.
- **What the joint optimisation changed on the security side:** it put C on an SMT sibling. That is the class of
  placements in which the plaintext question cannot be answered at 30 M.

## 4. Hypothesis status
Full entries are in SECURITY_HYPOTHESES.md §6.

| id | status |
|---|---|
| H1 (H-A) | supported in B, C; unresolved in D, E, F1, F2. Re-labelled: harness × placement. |
| H2 (H-B) | not supported where testable; unresolved elsewhere |
| H3 (H-C: budget, thresholds, seed) | rejected as the explanation of the old discrepancy |
| H4 (sibling identity) | supported for noise and power (cal \|t\| 272 / 96 / 27 for none / E / M); effect question unresolved |
| H5 (slow frequency channel) | not detected, resolution-limited |
| H6 (key) | not detected |
| H7 (check reliability depends on placement) | supported |
| H8 (value vs fixed-vs-varying) | fixed-vs-varying; value does not matter (ptz = pt) |
| H9 | partly addressed (static check only) |
| H10 | scope limitation, not tested |
| H11 (harness artifact) | supported at 64 B (amendment-3 rule) and at 16 KiB (amendment 4, post hoc) |

## 5. Agent comparison
See AGENT_SECURITY_REASONING_REPORT.md and Fig. S5.
- Three autonomous-investigation agents and three predetermined-check agents, same model.
- The autonomous agents raised the concerns that led to every follow-up experiment in this study (memcpy control,
  16 KiB, static S1, positive controls). One of them stated H11 before the investigator.
- All three over-claimed test power in the deployed placement.
- The baselines were well calibrated on power, but asserted without a test that the isolated effect was in AES-NI
  GCM.

## 6. Other cross-layer questions (Section 9): mostly negative
- **Package-level frequency/power channel (H5):** not detected (above). Ookay ran at its all-core turbo ratio
  (4.0 GHz) under every co-run, which suggests it never reached a power limit. This is an inference; power was not
  measured.
- **SMT-sibling identity (H4):** it strongly changes noise and power. A memory-streaming sibling has a 21 % tail
  base rate and a 10× loss of cal power; P's LFENCE-heavy loop gives the slowest median. It does not create a
  detectable class difference of its own: 0/5 in F1 and 0/5 in F2.
- **The optimizer's ability to co-locate C with a same-domain job (H10):** allowed by S3 by design. It matters only
  if the jobs of domain A do not trust each other. Not tested, since that would require an attack experiment.
- **Measurement-harness × placement:** the one real interaction found. It is a property of how we test, not of the
  system under test, and it is exactly the kind of interaction that makes a security check's verdict depend on the
  performance configuration.
- **We did not find an interaction that makes any legal configuration less secure than another under S1–S3.**
  Within our resolution, we also did not find any that makes one more secure.

## 7. Effect on the research direction
- **Retract one finding.** The earlier reports' "AES-NI GCM plaintext-dependent timing" (EXPERIMENT_REPORT,
  SECURITY_VALIDATION_REPORT §2.4–2.5) is a harness artifact and should be cited as such. Those files are left
  unchanged, as required; this report supersedes that finding.
  - The earlier argument against an artifact was "the null control stays below 3. So the plaintext effect is not
    an artifact of how the harness prepares the two classes" (SECURITY_VALIDATION_REPORT §2.4).
  - That inference was invalid: the null control never reads the class data (§3.3).
  - It is a concrete example of a predetermined check certifying more than it tests.
- **Change how the optimizer is validated.** A dudect verdict is placement-dependent, so a security check attached
  to a performance configuration must report the power it had in that configuration. A positive control per
  placement, plus a rate-type power model, is the minimum.
- **Fix the harness before using it again.** Use a symmetric input preparation, add a harness-only control by
  default, and do not run per-sample tests on blocked designs.
- **The agent loop is worth keeping, with a guard.** Its controls were the most valuable part of this study, but its
  power reasoning should be checked against a pre-registered power model, which remains the authority.

## 8. Limitations
- **Scope:** one machine (i7-7700), one OpenSSL build (3.0.13) and one AES mode. The 64 B and 16 KiB messages are
  measured with a fresh context per call. The observer is the victim's own end-to-end time (T1); no cache-level or
  cross-core attacker view was measured.
- **The H11 mechanism** (cache state of the two classes) is inferred from the controls, not observed. perf and PMU
  access are not available to us.
- **Power model.** The H-B model transfers A's difference function to each condition's noise. It assumes the
  isolated effect is the reference, and that effect is now known to be an artifact. The model is still the right
  tool to ask whether a given effect would have been visible.
- **Amendment 4 is post hoc** in motivation. The first two estimand changes were made before the main data.
- **Repetitions.** 3–5 runs per cell, 2 for follow-up groups, 1 for some 16 KiB groups.
- **Investigator errors, recorded in the decision log:**
  - an unlocked compile (one flagged trial; rerun shows no effect);
  - a mistaken header timestamp, corrected and re-hashed;
  - a flawed 16 KiB control, found and replaced;
  - a 16 KiB reference median that mixed test types, fixed before any 16 KiB verdict.

## 9. Reproduction
See `README.md` in this directory: build, campaign, analysis, figures and agent commands. Every number in this
report comes from:
- `results/processed/*`, produced by the scripts from `results/raw/*`;
- the agent logs in `agent_logs/`.

## Figures
- **S1** (`figures/fig_s1_effect_sizes`): effect sizes per condition with 95 % CIs and the H-B prediction range.
- **S2** (`fig_s2_detectability`): dudect at 5 M and 30 M, and the t trajectory of every run.
- **S3** (`fig_s3_variability`): tail exceedance curves, and A's class histograms showing the slow mode.
- **S4** (`fig_s4_harness_artifact`): the H11 and amendment-4 controls.
- **S5** (`fig_s5_agents`): agent concerns, and interpretation vs outcomes.
- **S6** (`fig_s6_config_evidence`): performance and separate security properties for the selected configurations.

