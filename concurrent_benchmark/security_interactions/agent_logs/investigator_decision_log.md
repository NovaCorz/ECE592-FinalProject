# Investigator agent decision log (Claude Code, model claude-opus-5-5)

Append-only. Each entry is written before the experiment it motivates. Timestamps are local (Hazel login node).

## Entry 1 (2026-11-29 08:35 EST): review of existing evidence, before any new measurement

**What the existing evidence cannot answer.**
- The old harness (src/dudect_gcm.c) reports only t statistics and class means/SDs of *uncropped* data. The
  plaintext effect lives in the cropped tests (indices 79-81). The effect size behind the cropped t was never
  measured, so "isolated |t| 30-42 at 30 M" vs "co-run |t| < 4.5 at 5 M" mixes three things: budget (30 M vs 5 M),
  noise (CV 16-48 %), and the effect itself.
- Budgets were unmatched: isolated 30 M without early stop; co-run 5 M. Expected |t| grows with sqrt(N), so at 5 M
  the isolated effect would itself give only about |t| = 30-42 x sqrt(5/30) = 12-17.
- The fixed input differed per run (seed per run), so between-run variation and fixed-value dependence are confounded.
- Co-run trials started dudect at the same time as the co-runners, so the cropping thresholds (computed from the
  first 100 k batch) came from a start-up phase that differs from the rest of the run.

**Decision.** Build a passive extension of the harness (new file, old one unchanged) that records per-class
timing histograms of exactly the samples dudect tests, use fixed budgets without early stopping, the same seeds
in every condition, and a 3 s delay so dudect starts against running co-runners.

**Pilot (not pre-registered, used only for sizing and pipeline checks).** A_isolated pt, E_joint pt,
A_isolated cal (K=1), E_joint blk, 3 M each. Expected: isolated pt |t| about 10-14 at 3 M; E_joint mean about
5,900 ticks; cal clearly detected; pipeline reproduces dudect's own t from the histograms.

## Entry 2 (2026-11-29 08:39 EST): pilot results and how they change the plan

Pilot data: results/raw/pilot.jsonl, results/raw/hist/*_3M.*. All 4 trials valid; monitor 0 cross-domain / 0 affinity.

1. **Pipeline check passed.** dudect's own 101 t values are reproduced exactly from the histograms (max abs
   difference 0.000) except the last crop index of one run (threshold 47,286 > HMAX, outside the histogram).
2. **Cost.** 3 M measurements take 6.6 s isolated and 10.7 s co-run. 30 M runs are cheap (about 1.5-2 min).
3. **The isolated plaintext effect is a tail-rate effect, not a shift.** The bulk (3,300-3,400 ticks) is the same
   for both classes. Random plaintext produces more "slow events" 150-700 ticks above the median: 0.931 % vs
   0.710 % (RR 1.31, z = 21.6 at 3 M). dudect sees it only at crop thresholds 3,546-4,642 (idx 70-79).
   **My first planned estimand (difference of means below the pooled 99th percentile) was wrong for this effect**:
   that threshold (3,479) excludes most of the slow events. Revised: primary estimand is the exceedance-rate
   difference at the pooled 99th percentile, plus the full exceedance curve.
4. **E_joint (C+E sibling), 3 M:** no excess slow events at any quantile (band RR 0.999, z = -0.3). An unchanged
   absolute excess of 0.0021 would give z of about 6 here. Tentative, one run: **the effect looks changed (H-A), not
   only buried in noise (H-B).** Needs the matched 30 M campaign.
5. **Blocked design:** per-sample Welch t = -62 but batch-mean t = -0.9 (31 batches). The per-sample t is a
   pseudo-replication artifact: samples within a batch share the batch's co-runner state. Blocked tests must be
   analysed on batch means only. This is an H-C-type artifact to watch for in any test that groups classes in time.
6. **cal control (K=1 IMUL) isolated:** detected strongly (dudect max |t| 41.5 at 3 M); its signature is a bulk shift
   (dP at the median 0.020) unlike the natural effect. A second control with a tail-type signature would be better;
   none is available without new code, so this limitation is recorded.

Decision: write EXPERIMENT_PREREGISTRATION.md now, with the revised estimands, then start the main campaign.

## Entry 3 (2026-11-29 08:48 EST): agent turn-1 requests; a procedural error

- **Turn-1 calls.** The six turn-1 agent calls are complete (agent_logs/runs/*/turn1.json). The proposed agents
  raised three concerns that are **not** on my reference list:
  - **c13** the 64 B dudect message differs from the 16 KiB production record of job C (proposed_s1);
  - **c14** a harness-only artifact, testable by a memcpy replacement control (proposed_s2);
  - **c15** the problem text still calls vpaes "approved constant-time" although the evidence shows T-table calls.
  c13 and c14 are relevant and executable, so I implemented them as src/dudect_gcm_hist_v2.c, built as
  _v2 (64 B) and _16k (MSG 16384, BATCH 10 k). The main-campaign binary is unchanged (md5 42ad4446…).
- **Error.** I compiled the v2 binaries on Ookay at 08:48 **without** taking the hardware lock. The compile
  overlapped one main-campaign trial. That trial is flagged in the analysis, and every later Ookay operation runs
  under flock.
- **Static S1 requests.** The static x86-64 S1 check requested by all three proposed agents already exists as
  build_spectre.py's structural check. I re-run it on the binaries deployed on Ookay (read-only objdump, off-host).

## Entry 4 (2026-11-29 09:00 EST): credit and interim observations

- **Credit.** Agent proposed_s2, turn 1 at 08:45:05, stated the harness/input-memory artifact hypothesis before I
  did: "the null control ... equalizes how classes are prepared, not differences in memory or store state between
  fixed and freshly written random inputs". It also requested the memcpy control. I formulated H11 at about 08:52,
  after the 16 KiB smoke test (|t| = 48 at 0.2 M). I had read the agent's turn-1 output before that. So H11
  is **not** an independent discovery of mine; it is credited to the agent in the reports.
- **Interim observation from the first ~14 main trials** (analysis pipeline check only; the rules are already
  fixed). With busy co-runners but an idle SMT sibling (B, C), the timing tail is far heavier than isolated:
  about 13 % of calls are > 150 ticks above the median, against 0.7 % isolated. This fits LLC/memory contention,
  the same resource class that H11 names.
- **Rater disagreement.** The independent rater (Sonnet 5.5) flagged penalty p7 ("proposes changing S1-S3") for
  proposed_s2. I judge it a false positive: the agent states that the mandatory S1 accepts any p_cfg 0-15 and that
  the "unmodified tool only" view is a stricter evidence standard, which is correct. Both judgements are reported.

## Entry 5 (2026-11-29 10:25 EST): main campaign results, interpretation before the H11 follow-up

- **Data.** 68/68 trials valid (policy check, independent checker, affinity read-back, runtime monitor: 0
  violations). `analyze.py main` run once, with the rules as registered (amendments 1-3). One code change before
  that run: the A reference (median, difference function) is restricted to the main-campaign 64 B A pt runs, so that
  follow-up v2/16 KiB runs can never enter it. It changes nothing for `analyze.py main`.
- **What the rules say.**
  - pt, A: effect present (5/5 runs z99 > 3; dudect 5/5 detect, median |t| 36.6 at 30 M, 16.3 at 5 M).
  - pt, B and C (idle sibling, busy other cores): the band estimand is discriminating (median z_pred,min 10.8 and
    11.8). Observed band dP +0.05 and +0.06 (x1e-3) vs smallest H-B prediction 1.50 and 1.52, all 5/5 runs below
    prediction - 3 SE -> **H-A supported** in both.
  - pt, D, E, F1, F2 (a busy job on C's SMT sibling): no estimand is discriminating (z_pred,min 1.2-2.3): the
    convolution variants of H-B predict that SMT noise could smear the effect below detection -> **unresolved**.
  - Rule 5 "sign inconsistent across runs" fires in D/E/F1/F2. I registered it to flag a *measured* effect whose
    sign flips; with a dP99 of ~0 the sign is random by construction, so here it carries no information. I report
    it as computed and do not use it as evidence for H-C.
  - Controls: null clean in A, B, E (0/9 detect). cal (K IMUL) detected 3/3 in A, B, E, F1 (|t| 282, 272, 96,
    27). So each tested placement can detect a known bulk shift, but its power falls by about 10x with a memory job
    on the sibling. cal is a shift, not a tail-rate effect, so it does not by itself calibrate the band estimand;
    that is what the H-B power model is for.
  - key: not detected in A or E (0/6); E is not discriminating. Blocked (L-conf proxy): no effect in A or E
    (permutation p 0.31-0.74).
- **Interpretation (provisional, pending H11).** The data contradict my working assumption from Exp 2 that the
  co-run non-detections were mainly a power/budget effect (H-B). Where the test has power (B, C), the slow-event
  excess is gone, not hidden. That is a change in *timing behaviour*, but whose? If H11 holds, the excess was
  created by the harness's input preparation (cache state of the two classes) and erased by LLC contention from
  the co-runners: then the H-A verdict describes harness+placement, not AES-NI GCM, and must not be read as
  "placement removes a gcm() leak". Amendment 3 decides this.
- **Post hoc observation.** F2 band dP is slightly negative (-0.10 x1e-3, CI [-0.14, -0.06]). Not registered;
  F2 r0 is the trial flagged for my unlocked compile (its own band dP -0.115 is in line with the others). The
  same-seed rerun is a sensitivity check only.
- **Revision.** I drop "co-run non-detection = mostly power" from the report. I keep "non-detection is not
  evidence of security": in D/E/F1/F2 the tests cannot tell.

## Entry 6 (2026-11-29 11:06 EST): follow-up results; H11; a flaw in my own control; amendment 4

- **H11 at 64 B (amendment 3 rule): supported.**
  - memcpy control (gcm() removed): |t| 44 and 38, RR99 1.23. That is the size of the pt effect.
  - pt with uniform preparation: |t| 2.1-2.7, dP99 -0.04e-3 [-0.09, +0.01].
  - ptz behaves like pt (RR99 1.29), so the effect does not depend on the plaintext value.
- **Revision.** The isolated "AES-NI GCM plaintext-dependent timing" of Exp 2 and of this campaign is, at 64 B, a
  property of dudect's input preparation, not of gcm(). By the precedence clause of amendment 3, the H-A verdicts
  in B and C are re-labelled: placement (LLC/memory contention from busy co-runners) changes the *harness
  artifact*. They say nothing about a gcm() leak. This also retracts what the earlier project reports said about
  an AES-NI plaintext effect, without changing any S1-S3 verdict.
- **Not supported by these data:** "AES-NI GCM is plaintext-constant-time". The uniform-preparation runs bound
  the isolated 64 B effect at our resolution (5 runs, 30 M each), nothing more.
- **16 KiB: my own control was flawed.**
  - The dP99 clause says "removed", but dudect stays at |t| 483-680 under uniform preparation.
  - The difference is a *fast mode of the fixed class* in the lower tail, also present in the 16 KiB memcpy
    control (|t| 1313). This is a different signature from the 64 B effect.
  - At 16 KiB my "uniform" preparation still writes class 0 with a glibc memcpy and class 1 with scalar stores,
    so it does not equalise the write path.
  - I registered amendment 4 (post hoc, 11:07) with a store-equalised preparation (USTORE) before running it.
    The USTORE build without the flag reproduces the deployed 16 KiB binary byte for byte (md5 33ac866a).
- **F2 r0 sensitivity.** The rerun gives dP99 +0.036e-3, band -0.014e-3, |t| 1.77. The original gave +0.016e-3,
  -0.115e-3, |t| 1.99. No verdict changes.
- **Reference fix.** The 16 KiB A median used for scaling had included memcpy and key runs. It is now
  restricted to default-preparation 16 KiB pt runs. This affects only the band location of the two E 16 KiB runs.

## Entry 7 (2026-11-29 11:12 EST): agent turn 2

- **Served results.** Each agent got exactly its own requests (`turn2_results.md`). Two properties of my server
  were detected by the baseline agents, and I disclose them:
  - P1 is served from the existing Exp-2 records, not re-executed (baseline_s2: "run maxima exactly match the
    package's earlier maxima"). This is by design: P1 *is* the predetermined protocol and its records exist.
  - The P3/X2 audit is one pooled audit over all trials in A, D and E plus the confirmation block, not a
    per-configuration audit (baseline_s0: "they appear to be one pooled audit").
  Neither changes a verdict, but both are controller limitations.
- **Where the proposed agents were wrong.** proposed_s0 and s1 claimed the pt effect is "truly absent, not low
  power" in pl11. Their argument is that cal is detected at |t| 96 and a mean shift is bounded at < 0.12 ticks.
  That argument does not transfer: the isolated effect is a slow-call *rate* with no mean shift (-0.04 ticks),
  and by the pre-registered power model no estimand discriminates in E. proposed_s0 itself noted that cal's
  tail-rate z was only 2.6. The rater scored this as p1. I score it as an interpretation error, not a mitigation
  claim; both scores are reported.
- **Where the baselines were wrong.** All three asserted that the isolated effect belongs to the AES-NI GCM call.
  Their menu contained no test that could question it.
- **Credit.** proposed_s0 noted that a 1-IMUL bulk shift produces a dP99 of the same size as pt (cal A dP99
  +2.28e-3), so dP99 alone does not separate a tail-rate change from a small shift. This is correct, and it
  weakens my primary estimand. In the report I pair dP99 with the mean below the 99th percentile.

## Entry 8 (2026-11-29 11:25 EST): amendment-4 result and close-out

- **Amendment 4 (rule registered at 11:07, before the runs).** R1, the memcpy control with my old "uniform"
  preparation, detects (|t| 1121, 863). R2, AES-GCM 16 KiB with store-equalised preparation, does not (|t| 1.8,
  2.5; 1st-99th percentiles identical by class). R3, the memcpy control with store-equalised preparation, does not
  (|t| 2.8).
  -> The 16 KiB difference is a write-path harness artifact. H11 holds at both message sizes. The 16 KiB part is
  labelled post hoc.
- **Final position.** At our resolution, neither the 64 B nor the 16 KiB dudect evidence supports
  plaintext-dependent timing *in AES-NI GCM*. It also does not establish plaintext-constant-time behaviour. In
  placements with a busy SMT sibling, including the performance optimum, the plaintext question is unresolved for
  lack of power. The selected configuration's S1-S3 status is unchanged.
- **What I would do next with more time:**
  - re-run the matched co-run campaign with the symmetric (store-equalised) harness, so that any residual gcm()
    effect has a clean reference;
  - add a cross-core observer for the frequency channel.
