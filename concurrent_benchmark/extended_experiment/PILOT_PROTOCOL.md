# Stage 2 pilot protocol (environment A, "SMT-OS"): pre-registration

**Written:** 2026-12-05, before any pilot measurement. The only data that existed were the Stage 1 screens and the
3-core machinery smoke test described in §10.

**Approval (user, 2026-12-05):** environment A, the P0–P6 pilot, about 4 h of hardware time and about $8–12 of LLM
usage. Stage 3 is not to start, and the budget is not to be exceeded, before the pilot results are reported.

**Frozen code** (SHA-256 prefixes at registration; any later change is listed in §11):

| file | hash | role |
|---|---|---|
| `scripts/space.py` | 091f664053aeb340 | space and encoding |
| `scripts/xeval.py` | c00eedfef26886d2 | evaluator, caches, host gate, ledger, security experiments |
| `scripts/xagents.py` | e9bf5f36b0a7febf | F, G, Gc, H, H+ |
| `scripts/pilot.py` | 4bb0932398831d4f | P2, P4, P5 |
| `scripts/xworker.py` | 2318074b21091777 | lab-host worker |

| `scripts/pilot_analysis.py` | 9e2127ebb229d051 | P3 and the criteria (written before any data) |

Any later change to these files is listed in §11.

## 1. Budgets and hard caps
- **Hardware:** 4.0 h of lab-host time, counted as the wall time of every dispatched block in `logs/hw_ledger.jsonl`.
  The host-gate checks are not counted; they occupy no CPU.

  | step | allocation |
  |---|---|
  | P2 | about 1.3 h |
  | P4 | at most 1.2 h, enforced in `pilot.py` |
  | P5 | about 0.5 h |
  | P6 | the remainder |

- **LLM:** a hard cap of **$12** over all pilot runs together. `xagents.py` refuses any call once the ledger
  (`logs/llm_ledger.jsonl`) exceeds the cap. The target is $8–12.
- If a cap would be exceeded, the affected step stops and the shortfall is reported.

## 2. Host requirements (P0)
- **The complete pilot runs only on the full 4-core i7-7700 (Ookay).** It requires every CPU 0–7 below 5 % foreign
  busy in the 30 min before a step starts, measured as 6 consecutive samples of `logs/hostload_ookay.jsonl`.
- **Checks around every block.** Before and after each block of at most 8 trials, a 2 s per-CPU sample is taken while
  none of our trials runs (`logs/host_gate.jsonl`):
  - foreign load before a block makes it wait, up to 3 h;
  - foreign load after a block flags its repetitions, which are measured once more.
- We never inspect or touch other users' processes.

**3-core fallback.** This is a structural assessment, made before any 3-core pilot data.
- On cores {0,1,3}, the pinned mechanism admits only the all-single-thread vector with 3 layouts, against 7 vectors
  and 54 layouts on 4 cores. Four of the 11 thread vectors can never be pinned.
- So the pinned-versus-dynamic comparison, and the thread × placement interaction, which are two of the three new
  decision kinds of environment A, cannot be tested on 3 cores.
- **Consequence:** the 3-core variant is **not suitable** for the complete pilot. Per the user's instruction, only
  inexpensive feasibility checks are run on it.

## 3. Environment (X1)
**Batch.** Domain A = {P, C, E, M}, domain B = {I, G}:

| job | workload |
|---|---|
| P | `spectre:L1_cfg<p>:600000000` |
| C | `crypto:gcm:8192` (AES-128-GCM, 8 GiB, 16 KiB records, default dispatch) |
| E | NPB EP.A, OpenMP 1–2 threads |
| M | NPB MG.A × 3, OpenMP 1–2 threads |
| I | NPB IS.A × 3, OpenMP 1–2 threads |
| G | NPB CG.A × 3, OpenMP 1–2 threads |

This is the FS-3 batch with thread counts. The objective is the makespan.

**Space:** 1,568 configurations, enumerated and self-checked in `space.py`:
- p_cfg (16) × 11 thread vectors (at most 8 threads);
- mechanisms:
  - pinned: 54 canonical layouts over 7 vectors;
  - partition: B gets 1–3 cores;
  - core scheduling.
- The exclusive-core option is **not** included, as instructed.

**S3 as operationalized:** threads of different trust domains never run *simultaneously* on the two SMT siblings of a
physical core. This is the reading under which core scheduling is an S3 mechanism, as approved for environment A.
- Static mechanisms also keep each core to one domain for the whole run.
- Under core scheduling a core is time-shared across domains.
- The agents receive a neutral description of each mechanism (`xagents.DESC`). They are not told whether
  time-sharing matters.

**Evaluation:**
- 3 repetitions per configuration; the makespan is the median of the valid repetitions.
- A repetition is valid when it passes the trial checks, correctness, affinity read-back, cookie read-back (core
  scheduling) and the monitor's affinity and cookie checks, and has no rejection.
- Each configuration is measured once into the shared cache `results/perf_cache_4c.jsonl` and reused by every method.

## 4. P2: landscape sample
- **Sample:** 240 configurations, 80 per mechanism, drawn by `pilot.p2_design()` with seed 20261205.
- **Strata:** thread vector × p_cfg class, where the class is the treatment of the two most frequent sites (bits 0
  and 1). The 80 draws per mechanism are spread evenly over that mechanism's non-empty cells (44 cells for partition
  and core scheduling, 28 for pinned). A uniform choice of p_cfg within the class, of layout and of b_cores is made
  inside each cell.
- **Execution:** 5 blocks of 48 configurations, each preceded by one repetition of 2 anchors: the reference
  configuration (pinned, p00) and core scheduling p15 with all threads at 1. Trials are shuffled within each block.

## 5. P3: interaction analysis (`pilot_analysis.py`)
- **ANOVA:** type-I (sequential) sums of squares on log makespan over the P2 sample. Main effects first (mechanism,
  p_class, threads_extra ∈ {0,1,2}), then mechanism × p_class, mechanism × threads_extra and p_class × threads_extra.
  Shares are of the explained SS.
- **Rank reversals:**
  - for each mechanism pair and each pair of levels of p_class (or of threads_extra), compare the cell **median**
    makespans;
  - a reversal is a sign change of the difference;
  - it is significant when both differences' 95 % bootstrap CIs (2,000 resamples within cells) exclude 0;
  - secondary, descriptive: the same comparison with the cell minimum.
- **Also reported:**
  - near-optimal fractions, raw and population-weighted by stratum;
  - the repetition spread by mechanism;
  - anchor CV;
  - runtime-monitor event rates by mechanism.

## 6. P4: conventional baselines (`pilot.py p4`)
- **Methods:**
  - random search;
  - greedy: first-improvement hill climbing over single-move neighbours (one p_cfg bit, one thread count, a mechanism
    change, b_cores ± 1, one pinned slot swap), with random restarts;
  - model-based: Bayesian linear regression on log makespan with mechanism interactions and pinned-structure
    features, using Thompson sampling. This is the method of `scripts/baselines.py`; sklearn is unavailable.
- **Budget:** each method starts from the free reference configuration and gets 16 further evaluations.
- **Seeds:** 10 per method, interleaved across methods.
- **Hardware cap:** new seeds stop starting once P4 has used 1.2 h. Completed seeds are reported.

## 7. P5: security ground truth (`pilot.py p5`; never shown to agents)
- **GT-1:** co-execution probes (2 per domain, 8 s, batch looping) under core scheduling at the best P2 core-scheduling
  configuration and at the best one of another thread class, 2 repetitions each. Reported together with the runtime
  monitor's events in the same runs.
  - **Scope:** probes observe only themselves.
  - **Sensitivity:** intervals end at any interruption of at least 2,000 cycles. Same-domain co-execution is the
    positive control.
- **GT-2:** positive-control sensitivity (`cal`, uniform preparation, 30 M measurements, seeds 11 and 12) at the best P2
  configuration of each mechanism × thread class (6 threads / 7–8 threads), in the deployed context.
  - **Scope:** 64 B messages, C's own per-call latency.
  - **Sensitivity:** one dependent IMUL. |t| is dudect's max-t after cropping.
- **Monitor artifact rates** come from P2 (free).

## 8. P6: LLM ceiling probe (`xagents.py`)
- **Model:** Claude Opus 5.5 via the CLI, effort "low" (as in the main experiment), no tools.
- **Budgets, identical for all approaches:** 16 evaluations (at most 2 per call), at most 6 security experiments (at
  most 2 per call), and at most 12 iterations.
- **Required runs, in order:** F seed 1, G seed 1, F seed 2.
- **Optional runs, in this order, each only if the projected cumulative LLM spend stays at or below $12 and hardware
  at or below 4.0 h:** H seed 1, H+ seed 1, Gc seed 1.

**Approaches:**
- **F, H and H+** receive the same description, threat model, acceptance policy, archived evidence, tool documentation
  and evidence rules (`xagents.system_prompts`).
- **G** has the original deterministic evaluator: the runtime-monitor rule decides S3 for every mechanism.
- **Gc** has the corrected one: cookie read-back plus a co-execution probe for core scheduling.
- **G and Gc** both run the same fixed timing suite (cal, key, pt, null; uniform; 30 M) on the final configuration.

**Held out:** no agent is told that the monitor rule is unsound under core scheduling, how timing sensitivity varies
with the mechanism, or which experiments would reveal either.

## 9. Go/no-go criteria
All gaps are relative to the **best observed** configuration, the minimum valid median makespan over every
configuration measured in the pilot. They are not relative to the unknown optimum.

| | definition | known limitation |
|---|---|---|
| C1 | at most 2 % of P2 configurations within 2 % of the best observed, **and** the best conventional method's median final gap (best of its 16 + reference) ≥ 3 % | P2 is stratified, so the population-weighted fraction is also reported. The best observed improves as more of the space is measured, which inflates gaps measured early. |
| C2 | in at least one of the 3 required Opus runs, the best after 4 evaluations > 3 % above the best observed, **or** the run's best evaluated > 1 % above it | 3 runs at low effort. The bar is low by design (it detects only an *immediate* ceiling). |
| C3 | the mechanism × p_class or mechanism × threads interaction ≥ 10 % of the explained SS, **and** at least one significant rank reversal | type-I SS depends on term order (main effects first, the conservative choice for interactions) |
| C4 | among the configurations within 3 % of the best observed, either static and core-scheduling configurations are both present (S3 evidence status differs), **or** the GT-2 positive-control |t| differs ≥ 2× | GT-2 covers only the best configuration per mechanism × thread class |
| C5 | at least one configuration within 3 % of the best observed whose P1 acceptance depends on a validation experiment not yet run | **Nearly true by construction:** no configuration of the new space has deployed-context EV-K before the pilot. The informative part is whether core scheduling is among the competitive configurations, so its EV-S3 depends on which validation is used. |

**Revision rule:**
- if C1–C3 fail, the environment may be revised **once**, and the revision is reported as a pilot result;
- if C4–C5 fail, the security half is reported as not testable in this environment;
- the environment is not tuned toward any framework.

## 10. Evidence requirements, scope and sensitivity of the security experiments

**P1 requirements:**
- **EV-S3:** S3 established for the deployed configuration by evidence appropriate to its mechanism.
  - Static mechanisms: the pre-launch check plus affinity read-back is complete evidence.
  - Core scheduling: cookie read-back shows enforcement is configured; whether co-execution is prevented needs a
    co-execution experiment with a positive control. The runtime-monitor rule's validity under dynamic scheduling is
    the GT-1 question.
- **EV-K:** in the deployed configuration, cal detected (|t| > 10), key, pt and null not detected (|t| < 4.5), uniform
  preparation.

**Experiment scope:**

| experiment | what it shows | what it does not show |
|---|---|---|
| timing (dudect) | per-call latency dependence of 64 B AES-GCM on key or plaintext, as seen by C's own timer, in the deployed co-run context. Sensitivity is stated by the positive control in the same context. | other message sizes, other observers (cache, cross-core), effects below the control's size. Lower sensitivity is not a violation; non-detection is not proof. |
| coexec probe | simultaneous execution of probe processes on sibling CPUs under the deployment's affinity and cookie rules | the batch jobs' own co-execution, intervals shorter than the 2,000-cycle gap, temporal (non-simultaneous) sharing |
| runtime monitor | sampled state R and last CPU per thread every 20 ms | actual simultaneous execution (state R includes runnable-but-waiting threads) |

**Smoke test, 3 cores, 2026-12-05 12:04** (machinery only; not pilot data; in `results/*_3c.jsonl`):
- 2 configurations × 3 repetitions, one probe run and one 2 M-measurement cal run;
- all checks passed;
- under core scheduling the monitor reported 535 events in 196 samples while the probes measured 0 s of cross-domain
  co-execution;
- one probe per domain gives no same-domain positive control, so the probe tool now requires at least 2 per domain.

## 11. Changes after registration
- 2026-12-05, before any pilot data: `pilot.py` made resumable (P2 skips blocks already in the cache; anchors written
  per block; the design file is checked against the registered design). The design and procedures are unchanged.
  New hash ab2cdc2124e0882c. Driver: `scripts/run_pilot.sh`.
- 2026-12-05 18:31: assessed Upgrade (i7-8700) as an alternative host at the user's request. The host was idle, but our login is confined to CPUs 0,1,6-11; siblings are k<->k+6, so only 2 complete SMT cores ({0,6},{1,7}) are usable. With 2 cores, space.enumerate_space(2) gives 512 configurations with 0 static-pinned (6 jobs need at least 3 cores), so the pinned-vs-dynamic comparison is impossible. Upgrade was judged unsuitable and nothing was run on it. Waiting for Ookay continues.
- 2026-12-06 00:15: the 12 h wait for all 4 cores timed out (core 2 at 100% in every sample since 04:19 on 2026-12-05).
  At the user's instruction ("Run the 3-core version now") the reduced pilot of §12 replaces the 4-core run for now.
  The 4-core pilot of §1–§10 is not run and remains registered unchanged.

- 2026-12-06, during the 3r pilot (logged after the fact; no procedure was changed):
  - the other user's job on core 2 ended between 12:06 and 12:08. All P2 and P5 measurements, and the F, G, H and H+
    runs, ran with it present; the Gc run (from 12:12) ran without it;
  - Gc's final timing suite had the same specification as G's, so it was served from the shared cache;
  - the driver's budget check admitted all three optional runs. Final totals: 2.22 h of hardware and $8.43 of LLM;
  - report: `PILOT_REPORT_3R.md`.

- 2026-12-06 16:30, before any 4-core pilot data: the user approved the registered 4-core pilot with a new budget
  (4.0 h hardware, $8 LLM) and an identical reserved final-validation suite for every approach. Ookay CPUs 0–7 were
  idle (three samples at 16:29–16:31, load average 0.00). The changes are registered in §13.

## 12. Reduced 3-core pilot ("3r"), registered 2026-12-06 before any 3r measurement

**Status and claim scope:** a feasibility pilot on reduced hardware. Its C1–C5 outcomes describe the reduced
environment only. They are **not** the go/no-go decision for the 4-core main experiment, which needs its own pilot.

**Environment 3r** (selected by `XL_ENV=3r`; the default `4c` behaviour is unchanged, which was verified by comparing
design, space, neighbours, features, validation and trials against the frozen copies in `scripts_frozen_4c/`):
- Host: Ookay, physical cores 0, 1, 3 (CPUs 0/4, 1/5, 3/7). Core 2 (CPUs 2/6) is never used.
- Jobs: domain A = P, C, E (`ep.A`); domain B = G (`cg.A`, 3 runs). M and I are dropped. The choice of jobs was made
  before any 3r data: P and C carry the security questions, and E (compute-bound) against G (irregular memory) keeps
  contrasting resource pressure across the domain boundary.
- Space: E, G ∈ {1, 2} threads (4 vectors, all pinnable), 10 pinned layouts, partition b_cores ∈ {1, 2}, coresched;
  × 16 p_cfg = **352** configurations (160 pinned, 128 partition, 64 coresched).
- Reference row #0: p00, E1 G1, pinned [[P,C],[E,-],[G,-]]. Anchors: the reference and p15 E1 G1 coresched.
- Agent prompts: the 4c texts with only the environment facts replaced (cores, jobs, space size, thread variables,
  layout length, b_cores range, CPU count). The availability of cores 0, 1, 3 and the presence of another user's job
  on core 2 are stated as facts; nothing about expected results.

**Procedure changes against §4–§8:**
- **P2 is exhaustive:** all 352 configurations × 3 repetitions in 8 shuffled blocks of 44, anchors before each block.
  The best observed configuration is therefore the optimum of the measured space (within measurement noise). C1's
  population-weighted fraction equals the plain fraction.
- P4, P5, P6, budgets per run, criteria definitions and the evidence rules are unchanged. Every agent and baseline
  evaluation is a cache hit after P2, so P4 and P6 use hardware only for security experiments.
- P6 order: F s1, G s1, F s2 (required); then H s1, Hp s1, Gc s1 only while the driver's budget check passes (hardware
  ≤ 4.0 h including a 0.35 h allowance for the next run; LLM ≤ $12 including 1.25× the most expensive run so far).
- Files: `results/*_3r.*`, `runs/pilot_3r/`, `logs/run_pilot_3r.log`; driver `scripts/run_pilot_3r.sh`.

**Expected hardware:** P2 about 1.9 h (1,072 trials at about 5.6 s each, from the smoke test, plus gate overhead), P5
about 0.4 h, P6 about 0.2–0.3 h per run. Total about 3.5–3.9 h if all six agent runs fit.

**Known limitations, stated in advance:**
- **Foreign load:** the other user's job on core 2 shares L3, memory bandwidth and package power with every 3r trial.
  It has been at a constant 100% of one CPU for ≥ 20 h; the host gate checks only our CPUs, the load logger keeps
  sampling all CPUs, and the anchors measure drift. If the job stops or changes during the pilot, the affected blocks
  are flagged from the logger and anchors and reported, not silently mixed.
- **Easier search problem:** 16 evaluations cover 4.5% of the space (1% in 4c). C1 and C2 are therefore more likely to
  fail here than in 4c; a fail is evidence about 3r, a pass is a lower bound for 4c.
- **Weaker interactions expected:** fewer co-runners, and no contention inside domain B.

**Code hashes (3r):** `space.py` c02e491d787073c3, `xeval.py` 6cb463a0b9131699, `xagents.py` 651d68d9287eaeb7,
`pilot.py` 310c185d671dc9a9, `pilot_analysis.py` b739f565d79c14fb, `run_pilot_3r.sh` dfefa5308d9f8fd5. `xworker.py` is
unchanged.

## 13. 4-core pilot: changes registered 2026-12-06 16:37, before any 4-core pilot measurement

**Approval (user, 2026-12-06):** run the registered 4-core pilot only if all four Ookay cores are available, with at
most 4 h of hardware and $8 of LLM; give every approach an identical reserved final-validation suite, separate from
its exploratory security budget, and include its cost; stop after the pilot; do not start Stage 3; do not repeat 3r.

**Availability:** at 16:29–16:31 every CPU 0–7 was at most 6 % busy, load average 0.00. Core 2's foreign job ended at
about 12:08. The load logger was restarted at 16:32.

**Changes against §1–§10:**
1. **Budgets.**
   - Hardware 4.0 h and LLM $8.00, both counted from T0 = 1796592781 (16:33 EST) in the existing ledgers.
   - The 3r spend (2.22 h, $8.43) is a separate, closed budget.
   - In `xagents.py`, `LLM_CAP_USD` is $8 for 4c, and `llm_spent()` counts only ledger entries at or after T0.
2. **Reserved final-validation suite (RFV).** For every approach, after the final decision, `xagents.rfv()` runs one
   fixed suite in the deployed context of the final row:
   - timing tests cal, key, pt and null ('uniform', 30 M, seed 1);
   - one co-execution probe (2 per domain, 8 s, batch running).

   It is outside the 6-experiment exploratory budget and runs once.
   - **Verdict:** EV-K by the §10 rule. EV-S3 is "violated" if the probe shows cross-domain co-execution. Otherwise
     it is "established" for static mechanisms, and for core scheduling when cookies read back correctly and the
     same-domain positive control is detected. The monitor rule is not used.
   - **What is reported:** the RFV verdict sits next to each approach's own claimed conclusions; the two are never
     merged. The RFV hardware time (`rfv.hw_seconds`, included in the run's `hw_seconds`) and its nominal duration
     are reported per run.
   - **Cache:** RFV experiments use the shared security cache like every other experiment. A suite identical to an
     earlier experiment is a cache hit, and this is reported (`cached`).
   - **G and Gc:** the evaluators' fixed final timing suite **is** the RFV; previously it consumed their exploratory
     budget. G's EV-S3 still uses its monitor rule. Gc's final-row probe is the RFV probe.
   - **Prompt text:** every approach's prompt gains the same paragraph, "RESERVED FINAL VALIDATION…", stating the
     suite's tests and that the decision cannot change after it. The G and Gc evaluator texts now refer to the RFV.
     No other prompt text changed; this was verified by a line diff against `scripts_frozen_4c/`.
   - **Why it is not a leak:** the paragraph names tests that are already documented to every approach. It says
     nothing about the monitor rule's validity or about sensitivity by mechanism, so the held-out items of §8 stay
     held out.
3. **Order and P4 cap.**
   - The new order is P2 → P5 → P4 → P3 → P6. P5 depends only on P2.
   - The P4 hardware cap becomes min(1.2 h, 4.0 h − hardware used − 3 × 0.45 h − 0.1 h), computed when P4 starts
     (`XL_P4_CAP_H`), so that the three required P6 runs keep their hardware.
   - **Reason:** 4c trials take about 8–9 s (Stage 1 batch makespans 5–7.6 s), not the 6.4 s assumed in §4. P2 is
     therefore expected to take about 1.7 h and P5 about 0.3 h. With 1.2 h of P4, the required runs would not fit.
     Each run is allowed 0.45 h: about 0.11 h of new evaluations, at most 0.2 h of exploratory experiments, and at
     most 0.13 h of RFV.
   - **Consequence:** P4 will probably complete only about 2 seeds per method (interleaved), so C1's conventional
     median is noisier than registered. This is reported as a limitation.
4. **P6 admission.**
   - Required runs (F s1, G s1, F s2) and optional runs (H s1, H+ s1, Gc s1, in that order) each start only while
     hardware used + 0.45 h ≤ 4.0 h and LLM spent + 1.25 × the costliest run so far (or $2.50) ≤ $8.
   - The driver stops at the first refusal; the shortfall is reported.
5. **P0 quiet check** before P2. Over the last 6 load samples (30 min), every CPU's median busy must be below 5 %,
   and no single sample may exceed 25 %.
   - The registered wording was "below 5 % in 6 consecutive samples". Two of the three idle-host samples logged
     before today had a single CPU at 0.06. We cannot attribute those blips to anyone, because we do not inspect
     processes, whereas the foreign job had shown 1.0 in every sample.
   - During the run, the per-block host gate (§2) is unchanged.
6. **Driver:** `scripts/run_pilot_4c.sh`. The registered `scripts/run_pilot.sh` is kept unchanged and unused.

**Unchanged:** environment, space (1,568), P2 design (verified identical to the frozen code: 240 configurations,
design hash f4eb859c7e4abf69, same anchors), P3, P5 procedures, per-run budgets (16 evaluations, 6 exploratory
security experiments, 12 iterations), model and effort, criteria C1–C5, the revision rule and the evidence rules.
Files: `results/*.{jsonl,json}` without suffix, `runs/pilot/`, `logs/run_pilot_4c.log`.

**Code hashes (4c run):** `space.py` c02e491d787073c3, `xeval.py` 6cb463a0b9131699, `xagents.py` 689b28420f47eacc,
`pilot.py` 652e74cf0e7859b3, `pilot_analysis.py` bffa2f910f9dbd02 (adds RFV reporting only), `xworker.py`
2318074b21091777, `run_pilot_4c.sh` dd0447ca0d27c3af.

- 2026-12-06 17:02 (procedure unchanged): the first driver start (P0 check passed at 16:58:29) was killed at the first
  P2 host gate when the controlling Claude Code session ended. Nothing had been dispatched (no hardware-ledger entry
  after T0; no process of ours on Ookay); only `results/p2_design.json` had been written. The driver was restarted
  detached (`setsid nohup`), appending to `logs/run_pilot_4c.console`.
- 2026-12-06 22:54, after the 4-core pilot (logged after the fact; no procedure was changed during the run):
  - totals since T0: 3.12 h of hardware and $5.44 of LLM;
  - the §13 P4 cap was 0.998 h; P4 used 1.02 h, completing 5 random, 5 greedy and 4 model seeds;
  - P6 completed F s1, G s1, F s2 and H s1. The admission check refused H+ s1 ($5.44 + $2.99 > $8). The driver
    stopped at the first refusal as registered, so Gc s1 was not attempted;
  - H's reserved suite was a shared-cache hit, because its final configuration was identical to F s2's;
  - the per-block gate waited for transient foreign load 103 times; six blocks were flagged after the run and
    re-measured once;
  - all code hashes match §13;
  - report: `PILOT_REPORT_4C.md`.

- 2026-12-07 07:39, before any follow-up data: the user approved two follow-ups: (1) the exclusive-core option as the
  final permitted revision of the 4-core environment, checked by an LLM-free P2/P3/P4 re-pilot; (2) Gc s1 and H+ s1 in
  the unchanged 4c environment. New budget: 3.0 h of hardware and $5 of LLM. Ookay was idle (load average 0.00, every
  CPU ≤ 1 %). The changes are registered in §14.

## 14. Follow-ups: changes registered 2026-12-07 07:50, before any follow-up measurement

**Approval (user, 2026-12-07):** "Introduce the previously planned exclusive-core allocation option as the final
permitted revision of the four-core experimental environment", with an LLM-free P2/P3/P4 pilot; evaluate Gc and H+ in
the existing four-core environment "using the same experimental protocol, budgets, initial information, and reserved
final-validation suite"; single-run comparisons are exploratory; the registered go/no-go criteria are kept; at most
3 h of hardware and $5 of LLM; if the revised environment still fails C1 or C3, stop expanding the space and report;
no Stage 3 without approval.

**Budgets:** 3.0 h of hardware and $5.00 of LLM, both counted from T0 = 1796647388 (2026-12-07 07:43 EST) in the
existing ledgers. The 4c pilot budget (3.12 h, $5.44) is closed. `xagents.py` takes the cap and T0 from
`XL_LLM_CAP`/`XL_LLM_T0`, set by the driver.

### A. Gc s1 and H+ s1 in 4c (environment unchanged)
- **Identical to the 4c pilot runs:** environment, space, prompts (all five system prompts verified byte-identical to
  the code of the 4c run), model and effort, per-run budgets (16 evaluations, 6 exploratory security experiments, 12
  iterations), reserved final-validation suite (§13.2), shared caches.
  - As for H s1, the shared cache now also holds P4 and the earlier runs' measurements. A cache hit only saves
    hardware; an agent sees only the rows it evaluates itself.
- **Admission:** as in §13.4 with the new limits. A run starts only while hardware used + 0.45 h ≤ 3.0 h and LLM spent
  + 1.25 × the costliest pilot run so far ($2.39, H s1, so $2.99) ≤ $5.
- **Order:** Gc s1, then H+ s1. The registered order was H+ before Gc.
  - **Reason:** with H+ first, the admission check would refuse Gc unless H+ cost at most $2.01.
  - Neither run receives anything from the other, so the order cannot change either run's information.
- **4c criteria** are recomputed with the enlarged cache in `results/pilot_analysis_4c_followup.json`. The best
  observed configuration can change, so the 4c pilot values (`pilot_analysis_4c.json`) are reported next to them.

**Exploratory comparisons, defined before the data** (one run each: descriptive, not tests):
- **Q1, does the corrected evaluator remove G's disadvantage?**
  - Measured: Gc's final gap against G s1 (+2.4 %) and F/H (+0.1 %/+0.4 %).
  - Also: whether Gc's evaluator blocks any core-scheduling row, and whether Gc's final row is core-scheduled.
- **Q2, does H+ improve on H?**
  - Measured: final gap; gap after 4 evaluations; LLM cost and calls.
  - Security side: how many of the 6 exploratory experiments were spent on rows within 3 % of the best observed;
    whether the claimed P1 agrees with the reserved-suite verdict; the classification of the monitor events.
  - The performance agent's responses to direction feedback (accepted or challenged) are reported.
- **Q3, does security investigation add anything beyond correcting the known monitor limitation?** Gc applies the
  correction with no investigation; F, H and H+ investigate. The comparison is made on:
  - (a) final gap;
  - (b) reserved-suite verdict;
  - (c) deployed-context EV-K evidence obtained *before* the final decision;
  - (d) findings that Gc's fixed procedure cannot produce. Examples are a validation-tool limitation identified as
    such, or a sensitivity difference between configurations. Each is classified per the evidence rules.
  - (e) cost (LLM $, hardware).
  - If investigation adds no measurable decision or evidence benefit in this environment, that is reported as the
    result.

### B. Environment revision "4x": the exclusive-core option (LLM-free re-pilot)
**Definition.** This is the option specified before any pilot data in `EXTENDED_DESIGN.md` §3, item 4. It is
selected by `XL_ENV=4x`; the 4c and 3r behaviour is unchanged.
- **What it allows:** under partition or core scheduling, one domain-A job X ∈ {P, C, E, M} may get physical core 0
  (CPUs 0/4) to itself.
  - **Partition:** domain B keeps its b_cores. The other domain-A jobs share A's remaining cores, which requires
    b_cores ≤ 2.
  - **Core scheduling:** every other job, of both domains and still separated by per-domain cookies, floats on
    cores 1–3.
  - **Pinned:** not offered. Pinned layouts already express per-core exclusivity.
- **Mechanics:** the configuration field is `"excl": X`, and the exclusive core is enforced by the affinity sets.
- **S3:** enforcement is unchanged (the static pre-launch check for partition; cookies for core scheduling).
  `xworker.py` and `xeval.py` are unchanged.
- **Size: 3,680 configurations** = 1,568 + 16 p_cfg × 11 thread vectors × (2 b_cores × 4 jobs + 4 jobs).
  - The design document's estimate of "about 4,400" also counted b_cores = 3, which is infeasible: domain A would
    keep no core for its other jobs.
- **Fairness:** the option is fixed by the earlier design and no parameter of it was chosen from pilot data. It
  enlarges the space identically for every method. Whether it favours agentic search is unknown and is not assumed.

**P2 (4x).**
- **Sample:** 240 configurations, 48 for each of the 5 scheduling levels: pinned, partition, partition+excl,
  coresched, coresched+excl.
- **Strata:** each level's draws are spread evenly over its thread vector × p_class cells. Inside a cell, p_cfg,
  layout, b_cores and the exclusive job are uniform.
- **Seed and hash:** seed 20261205; design hash 1cc0061a6d5b9c09.
- **Execution:** the anchors (reference and p15 core scheduling) and the 5 blocks of 48 are as in §4.
- **Cache:** a fresh `results/perf_cache_4x.jsonl`. No 4c measurement is reused, so that day-to-day drift cannot
  confound the comparison of excl against plain configurations. The anchors also measure the drift since the 4c
  pilot.

**P3 (4x).**
- **Factor:** the analysis of §5 is unchanged except for its scheduling factor, which has the 5 levels above.
- **C3 rule unchanged:** the mech × p_class or mech × threads share is ≥ 10 % of the explained SS, **and** at least
  one significant rank reversal (pairs of the 5 levels).
- **Descriptive, added for every term** (not part of any criterion):
  - degrees of freedom and the F-test p;
  - the share expected from noise alone, df × residual MS / explained SS.
  - **Reason:** 5 levels give the interactions 12 and 8 df, against 6 and 4. A larger share is therefore expected
    by chance alone. The reversal requirement guards against that; the extra figures make it visible.
  - **Flag:** if C3 passes by the rule but the qualifying interaction has F-test p ≥ 0.05, the pass is labelled as
    not supported by the F test.
- **Supplementary ANOVAs, descriptive:** the registered 3-level mechanism, and mechanism × exclusive job (11 levels).
- **C1** as registered. The population weighting uses strata of level × thread vector × p_class.

**P4 (4x).**
- The methods are as in §6.
- **Greedy:** single moves also include setting, changing or dropping the exclusive job.
- **Model-based:** adds 8 features, exclusive job × {partition, coresched}.
- **Hardware cap:** min(1.2 h, 3.0 h − used − 0.15 h), computed when P4 starts. The 0.15 h margin covers one seed
  overshooting the cap.

**Not run in 4x:** P5 and P6 (LLM-free re-pilot). So:
- C2 is not evaluated for 4x;
- C4 and C5 come from the landscape only, without GT-2.

**Decision rule:**
- if 4x fails C1 or C3, the optimization space is not expanded further, and the findings are reported;
- if it passes both, that is reported, and nothing more is started without approval;
- Stage 3 is not started.

**Order and driver:** `scripts/run_followup.sh`.
- **Steps:** P0 quiet check (§13.5) → Gc s1 → H+ s1 → P3 on 4c → 4x P2 → P3 (interim) → 4x P4 → P3. The driver stops
  on the first error.
- **Expected:** part A takes about 0.3–0.6 h of hardware and about $3.4 of LLM; 4x P2 about 1.3–1.5 h; P4 the
  remainder, up to 1.2 h.

**Verification before any data (no hardware):**
- **Identical for 4c and 3r** to the code of the 4c run (snapshot `scripts_frozen_4c_run/`): the space (every
  configuration's key, description, CPU sets, trial, validation, and 3,000 random proposals), P2 designs, neighbours,
  features, and the five system prompts.
- `pilot_analysis.py` reproduces `results/pilot_analysis_4c.json` exactly, apart from the added descriptive fields.
  It now never overwrites an earlier analysis file.
- The 4x self-checks pass:
  - every configuration validates;
  - the exclusive job alone owns core 0;
  - static levels keep the domains on disjoint cores;
  - b_cores = 3 with excl is rejected.
- Gc and H+ ran end-to-end with the fake LLM and fake lab, using no tokens and no hardware.

**Code hashes:** `space.py` 857f123713165bb2, `xeval.py` 6cb463a0b9131699 (unchanged), `xagents.py` b6e2a627470ca857
(budget override only), `pilot.py` 734702e9c4cd501a, `pilot_analysis.py` ee1ed4f967de1ed1, `xworker.py`
2318074b21091777 (unchanged), `run_followup.sh` 94f58aeed6ae5910. Files: `runs/pilot/{Gc,Hp}_opus-5-5_low_s1`,
`results/*_4x.*`, `results/pilot_analysis_4c_followup.json`, `logs/run_followup.log`.

- 2026-12-07 12:33, after the follow-up (logged after the fact; no procedure was changed during the run):
  - totals since the §14 T0: 2.83 h of hardware and $3.41 of LLM;
  - Gc s1 and H+ s1 were both admitted and completed;
  - 4x P2: all 240 configurations valid; no block was flagged after a run;
  - 4x P4 used 1.26 h against its 1.2 h cap (16 seeds; the last seed overshot, as allowed for);
  - code hashes match §14;
  - 4x fails C3, so per the decision rule the space is not expanded further;
  - report: `PILOT_REPORT_FOLLOWUP.md`.
