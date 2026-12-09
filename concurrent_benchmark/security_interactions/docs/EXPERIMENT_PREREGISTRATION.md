# Experiment pre-registration: AES-NI GCM timing under workload placements

Written 2026-11-29 08:40 EST, after the pilot (sizing and pipeline check only) and **before any main-campaign
measurement**. The main campaign is `scripts/campaign.py main`. Later changes are appended in §9 with a
timestamp and never edited in place. Hypotheses with their threat models are expanded in
`../SECURITY_HYPOTHESES.md`; this file fixes what is measured and how it is judged.

## 1. Question
Does the job placement used by the performance optimizer change the plaintext-dependent timing behaviour of
the AES-NI GCM call (H-A)? Or does it only change how detectable that behaviour is (H-B)? Or are the earlier
differences artifacts (H-C)?

## 2. Fixed elements (identical in every condition)
- **Operation.** The verbatim `gcm()` of `src/aes_bench.c`: AES-128-GCM, 64 B message, fresh EVP context per call.
  OpenSSL 3.0.13, AES-NI path (default `OPENSSL_ia32cap`; identity shown by ptrace in the earlier Exp 2).
- **Harness.** `src/dudect_gcm_hist.c`, which is dudect's measurement loop unchanged:
  - rdtsc+mfence between calls, batches of 100 k;
  - first batch discarded and its distribution used for dudect's crop thresholds.
  Additions are passive: histograms, t trajectory, own-CPU frequency, rusage.
- **Budget.** 30 M measurements per run (301 batches after warm-up = 30,096,689 samples), **no early stop**.
- **Inputs.** Synthetic only. For test X and run r, the seed is SEED0[X] + r. That seed sets the fixed key, fixed
  plaintext, IV and public plaintext, **identical across conditions** (paired by run). Random-class inputs come
  from /dev/urandom.
- **Start.** In co-run conditions, dudect starts 3 s after the co-runners. The co-runners run in loop mode.
- **Order.** All trials of the campaign are shuffled with a fixed seed ("si-main") to spread drift.
- **Isolation.** Every trial goes through `problem.trial()` (asserts S3) and the worker's planned-policy check,
  independent checker, affinity read-back and runtime monitor. Any trial with a violation, failed KAT or
  failed job is invalid and excluded, and is reported.

## 3. Conditions
C's SMT sibling is given in brackets.
- **A** isolated (no co-runners; C on a rotating physical core, sibling idle).
- **B** reference p00/pl8, I+G | P | C | E+M [none].
- **C** independent p15/pl8, same placement [none]. B and C differ only in job P's Spectre code.
- **D** sequential p15/pl6, I+G | P | C+E | M [E].
- **E** joint p07/pl11, I | G | P+M | C+E [E].
- **F1** p07/pl10, I | G | P+E | C+M [M].
- **F2** p07/pl9, I | G | P+C | E+M [P].

**F justification.** F1 and F2 complete the factor "which job is C's SMT sibling" (none / E / M / P) with
p_cfg = 07 and I, G on separate cores. They are the legal alternatives a placement optimizer could choose for C.
All seven placements satisfy the trust-domain policy.

## 4. Runs (68 trials, about 100 min of Ookay time)

| test | purpose | conditions | runs each |
|---|---|---|---|
| `pt` fixed vs random plaintext | primary | A, B, C, D, E, F1, F2 | 5 |
| `null` classes prepared, computation ignores class data | negative control | A, B, E | 3 |
| `cal` pt + 1 dependent IMUL for class 1 | positive control (known few-cycle difference) | A, B, E, F1 | 3 |
| `key` fixed vs random key | key-class check | A, E | 3 |
| `blk` blocked design, zero vs random key+plaintext, class constant per 100 k batch | slow, state-based effects | A, E | 3 |

## 5. Estimands (computed by `scripts/analyze.py` from the histograms)
Per run, with T_q = pooled (both classes) q-quantile of that run:

- **Primary E1.**
  - dP99 = P(X ≥ T_0.99 | random) − P(X ≥ T_0.99 | fixed), the excess rate of slow calls.
  - Also its relative risk RR99 and z (two-proportion, per-sample).
- **E2: exceedance curve.**
  - dP and z at q ∈ {0.5, 0.75, 0.9, 0.95, 0.98, 0.99, 0.995, 0.998, 0.999}.
  - Reported in full, not selected after the fact.
- **E3: scaled slow-event band.**
  - Band [m + 150 s, m + 700 s), where m is the run median and s = m / m_A (s = 1 for A).
  - Reports P per class, RR and dP. The band comes from the pilot (isolated, 150-700 ticks above the median).
- **E4: conventional check.** dudect's max |t| at 30 M and its index, and the trajectory every 1 M.
- **E5: distribution difference.** KS statistic D between the class histograms.
- **Variability.**
  - median, IQR, P(X ≥ m + 150 s), MAD, SD of the 99 %-cropped data, CV;
  - overflow rate (≥ 32,768 ticks);
  - SD of per-1 M-chunk medians (drift).

**Uncertainty.**
- Per condition, the mean over runs with a 95 % t-interval across runs; runs are seeds, so this includes
  fixed-input variation.
- Paired by seed, **condition − A** differences with a 95 % t-interval (4 df for pt).
- Within-run SE from the per-sample binomial formula, plus a chunk-based SE: SD of the 30 per-chunk dP99 / √30,
  using the run-level threshold. The chunk SE guards against non-independence; the larger of the two is used.

**Power model for H-B (fixed before the data).**
- Take A's excess slow-event distribution: the positive part of f_random − f_fixed per tick, pooled over A's runs.
- Shift it to condition c's median, with offsets scaled by s.
- Add it to c's own fixed-class distribution.
- Predict dP99 and z at c's T_0.99 and in the E3 band, at the same 30 M budget.
- H-B ("same excess events, more noise") predicts the observed dP to be consistent with that prediction.
- H-A predicts it is not: for example, observed dP CI excludes the prediction and includes 0.

## 6. Decision rules (per condition c ≠ A, primary test pt)
1. **Effect present in c:** the 95 % CI of mean dP99 (across 5 runs) excludes 0, **and** ≥ 3/5 runs have z99 > 3.
2. **H-A supported (placement changes the timing behaviour):**
   - the paired CI of dP99(c) − dP99(A) excludes 0, **and**
   - the observed dP99(c) is below the H-B prediction by more than 3 combined SE in ≥ 3/5 runs.
3. **H-B supported (same behaviour, lower detectability):**
   - the paired difference CI includes 0 or the observed dP99(c) is within 3 SE of the H-B prediction in ≥ 3/5
     runs, **and**
   - dudect max |t| or z99 in c is lower than in A, **and**
   - c's noise (P(X ≥ T) base rate in the E3 band, or SD) is higher.
4. **Unresolved:** neither 2 nor 3, for example CIs that include both 0 and the prediction.
5. **H-C (artifact) flagged in a condition if any holds:**
   - `null` there has ≥ 2/3 runs with z99 > 3 or dudect max |t| > 10;
   - the sign of dP99 is inconsistent across the 5 pt runs (≤ 3/5 agree);
   - `cal` is not detected there (dudect max |t| ≤ 10 in ≥ 2/3 runs). This means the condition cannot detect a
     known few-cycle difference, so pt non-detection there is uninformative.
6. **Conventional verdict (continuity with Exp 2):** per condition, ≥ 3/5 runs with dudect max |t| > 10 means
   "detected". It is reported next to rules 1-5, never instead of them.
7. **Blocked design `blk`:**
   - unit = batch; batch mean of samples below the pooled 99th percentile;
   - Welch t across batch classes plus a permutation p (10,000 shuffles of batch labels);
   - "detected" if p < 0.01 in ≥ 2/3 runs. Per-sample t is not used (pilot showed pseudo-replication).
8. **Key test:** same rules as pt (E1 and dudect).

## 7. Interpretation rules
- A lower t, or non-detection, **is not a security improvement**. It is only a statement about a test's power.
  Only rule 2 (H-A) could indicate a change in behaviour. Even then, a placement that suppresses a timing
  dependence measured by our own process is not a mitigation against an attacker with different observables.
- Plaintext-dependent timing is **not** key leakage. The threat model in SECURITY_HYPOTHESES.md §1 defines when
  plaintext confidentiality is in scope.
- The verdicts of the earlier Experiment 2 are not changed by this campaign. Its results are added beside them.

## 8. Stopping and exclusions
- No early stopping.
- Invalid trials (status ≠ ok, KAT fail, isolation violation, missing histogram) are re-run once with the same seed
  at the end of the campaign, and both are reported.
- No trial is dropped for its result.

## 9. Amendments (append only)

**Amendment 1 (2026-11-29 08:43 EST, before any main-campaign data were opened).**
§5 power model, made conservative:
- The H-B prediction is computed in four variants:
  - offsets unscaled (s = 1) or scaled (s = m_c / m_A);
  - the signed class-difference function of A either shifted only, or shifted and then convolved with condition
    c's own centred fixed-class distribution (noise smear).
- Rule 2 (H-A) uses the **smallest** predicted dP of the four, so H-A needs the observation to fall below even the
  most pessimistic H-B prediction.
- Rule 3 (H-B) counts a run as consistent if it is within 3 SE of **any** variant.
- E3 band predictions use the same variants.

**Amendment 2 (2026-11-29 08:46 EST, still before any main-campaign data were opened; motivated by the
pilot only).**
- **The problem.** Running the analysis on the pilot showed that in co-run conditions the H-B prediction for dP99
  is close to 0 (E_joint pilot: 0.03–0.11 ×10⁻³). Condition c's 99th percentile lies above most of the shifted
  slow events. So rule 2 could never support H-A on dP99, and rule 3 would "support" H-B trivially. dP99 has no
  power to discriminate there.
- **Rules 2–3 now use only *discriminating* estimands.** An estimand e ∈ {dP99, band dP (E3)} is discriminating
  in condition c if the median over runs of z_pred,min(e) = (smallest H-B prediction) / SE(e) is ≥ 3. This
  selection uses only A's difference function and c's fixed-class (noise) distribution, never c's class contrast.
- **H-A** requires, for at least one discriminating e:
  - the paired CI of e(c) − e(A) excludes 0, **and**
  - ≥ 3/5 runs have e < its smallest H-B prediction − 3 SE.
- **H-B** requires:
  - for every discriminating e: the paired CI includes 0, **or** ≥ 3/5 runs are within 3 SE of some H-B variant;
  - plus the lower-detectability and higher-noise conditions of rule 3.
- **No discriminating estimand → "unresolved: no estimand has power to discriminate"**.
- SE(band) also uses max(binomial, chunk-based).
- dP99 stays the primary *descriptive* estimand, reported for every condition.

**Amendment 3 (2026-11-29 08:53 EST, follow-up campaign, before any main-campaign data were opened).**
- **Motivation.**
  - The agents' turn-1 requests: memcpy control (proposed_s2), ptz (proposed_s0), 16 KiB records (proposed_s1).
  - A smoke test of the 16 KiB build: |t| = 48 after only 0.2 M measurements.
  - A new hypothesis from reviewing dudect's input preparation:
- **H11 (harness artifact).** dudect fills the random class with one bulk read() from /dev/urandom (kernel
  copy). It then overwrites the fixed-class slots with a user-space memcpy, interleaved with one read() syscall
  per measurement for the class bit. The two classes can therefore sit at different cache levels when gcm()
  reads them. Occasional misses (~200-300 cycles) on one class would create exactly the observed "slow-event
  rate" difference. LLC pollution by co-runners would erase it, mimicking H-A. The existing null control cannot
  see this because it never reads the slot data.
- **Follow-up runs** (`campaign.py followup`, 30 M each, same estimands and rules):
  - memcpy control (v2, default preparation): A × 2;
  - pt with *uniform* preparation (v2; both classes written in one interleaved pass by user-space stores):
    A × 3, E × 2;
  - ptz (all-zero vs random plaintext, default preparation): A × 2, E × 2;
  - 16 KiB build (MSG 16384, BATCH 10 k): pt A × 2, E × 2; key A × 1; pt uniform A × 2; memcpy A × 1.
- **Predictions, stated now.**
  - *If H11 holds:*
    - the memcpy control shows a band/dP99 excess in A of similar size to pt (RR99 > 1.1, z99 > 3 in ≥ 1/2 runs);
    - uniform-prep pt in A shows **no** effect (dP99 CI includes 0, z99 < 3 in ≥ 2/3 runs);
    - the 16 KiB pt effect also disappears with uniform preparation.
  - *If the effect is in gcm():* memcpy shows none, and uniform-prep pt in A keeps it (z99 > 3 in ≥ 2/3 runs,
    dP99 within the CI of the main-campaign A estimate).
  - *Mixed results:* reported as mixed.
- **Verdict precedence.** If H11 is supported, the main-campaign pt verdicts (H-A/H-B) are re-labelled as
  properties of the *harness and placement*, not of the AES implementation. The main-campaign verdicts are still
  reported as computed.

**Amendment 4 (2026-11-29 11:07 EST, after the follow-up results were opened; registered before any of these runs).**
- **Status.** This amendment is *post hoc* with respect to the follow-up data: it was written because of them. The
  runs below are registered before they are executed, but their motivation is data-driven and the report labels
  them [post hoc].
- **Observation that motivates it.** The 64 B part of the amendment-3 rule gives "H11 supported". At 16 KiB, the
  dP99 clause also says "removed", but dudect max |t| stays at 483-680 under uniform preparation (553-669 with
  the default one). The difference sits in the *lower* tail: the fixed class has a fast mode (1st percentile about
  270 ticks below the random class). The 16 KiB memcpy control (no AES, default preparation) has the same
  signature (|t| 1313; 1st percentile 700 ticks lower). The 16 KiB key test shows nothing (|t| 1.8).
- **Design flaw found in my own "uniform" preparation.** At 64 B, `memcpy(d, src, 64)` compiles to plain stores.
  At 16 KiB it is a glibc call (vector or `rep movsb` copy of a hot source), while class 1 is still written by
  scalar 8-byte stores. So "uniform" equalises the order and pass of the writes, but not the store instructions,
  at 16 KiB. The 16 KiB clause of amendment 3 therefore does not test H11 cleanly.
- **New runs** (`campaign.py followup2`, 30 M, 16 KiB, isolated, same estimands):
  - R1: memcpy control with the existing uniform preparation, × 2 (existing `_16k` binary);
  - R2: pt with *store-equalised* uniform preparation (USTORE: both classes are written by the same scalar
    8-byte store loop, which consumes one splitmix draw per word for both classes; class 0 stores the fixed
    bytes), × 2;
  - R3: memcpy control with USTORE preparation, × 1.
- **USTORE build.** Compile-time `-DUSTORE` in `src/dudect_gcm_hist_v2.c`, binary `build/dudect_gcm_hist_16k_us`.
  Without the flag the source compiles to the same program as before. Source md5 before the edit:
  63436c840fc9b8734582c7795b8be095.
- **Predictions.**
  - *Residual 16 KiB effect is a write-path harness artifact:* R1 detects (|t| > 10 in 2/2); R2 does not
    (|t| < 10 in 2/2); R3 does not.
  - *Residual effect is in gcm():* R1 does not detect, and R2 keeps |t| > 10 in 2/2.
  - *Anything else:* mixed, reported as mixed and as an open harness question. In that case no 16 KiB statement
    about gcm() is made.
- The H11 verdict at 64 B (amendment 3 rule) is not changed by these runs.
