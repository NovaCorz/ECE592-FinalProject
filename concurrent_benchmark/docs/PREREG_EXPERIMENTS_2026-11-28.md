# Pre-registration: strengthening experiments (written 2026-11-28 ~09:25 EST, before the main runs)

Everything below was fixed before the corresponding measurement or analysis was run. Deviations will be
reported in the experiment reports as deviations, not silently applied.

## Experiment 1: Spectre-V1 verification (BINSEC/Haunted)
**Threat model (Spectre-PHT / v1).**
- The attacker controls the index argument of each protected lookup (`protected_siteK(index)`).
- The attacker can mistrain the conditional branch predictor, so the bounds check `index < SITEk_LEN`
  may be speculatively bypassed.
- The attacker observes the cache/timing side channel. In the model this means the addresses of all
  memory accesses and all branch conditions, both architectural and transient (speculative constant-time,
  SCT; Cauligi et al. 2020, Daniel et al. NDSS'21).
- Speculation window: Haunted default (200 instructions).
- STL (Spectre-v4) is out of scope; it is reported only if trivially available.

**Inputs and secrets.**
- Public (low): the index arguments, the contents of the four public tables, and all code.
- Secret (high): a separate `secretarray` placed in memory next to the tables. It stands for any memory
  the program must not leak. The original program holds no secret; the harness adds one, as in the
  Kocher/Haunted litmus tests.

**Transmitter harness.**
- The benchmark only sums the returned values, so even an unprotected lookup cannot leak in the SCT
  sense. Each analysis entrypoint therefore calls `protected_siteK(i)` and uses the returned value as an
  address (`probe[v * 64]`). This is the worst-case caller.
- Property verified: *the value returned by every protected lookup is never secret-dependent in any
  execution, transient or architectural*. That is sufficient for SCT of any caller.

**Classification of each (configuration, site) analysis:**
- **verified within model**: exploration complete, 0 violations, no timeout, no unsupported instruction,
  no `max_depth_reached` / `max_paths_reached`.
- **violated**: Haunted reports a violation and gives a counterexample.
- **unresolved**: unsupported instruction, timeout, incomplete exploration, or a tool crash.

**Controls.**
- Haunted's own litmus tests (`haunted_bench/src/litmus-pht`, `litmus-pht-masked`) are re-run first,
  and the published expected outcomes must be reproduced.
- Our own controls:
  - cfg −1 (unprotected) must be *violated*.
  - A "fence-after-load" mutant must be *violated*.
  - A mask with the wrong bound must be *violated*.

**Binary.**
- Haunted 0.3 decodes 32-bit x86 only. Our performance binaries are x86-64, so they **cannot** be
  analyzed and are classified *unresolved (tool limitation)*.
- We analyze a 32-bit recompilation of the *unmodified* `protected_siteK` source: same file, same GCC,
  `-O2 -m32 -msse2 -fno-pie -no-pie`. All differences are documented.
- The original tool's x86 decoder treats LFENCE (`0F AE /5`) as an unsupported instruction. Results
  with the unmodified tool are reported as they come. A separately labeled run uses a one-line tool patch
  that decodes LFENCE as the existing `Serialize` (fence) instruction, exactly as MFENCE is handled. Those
  results are reported as "verified within model *with patched decoder*". They do not count as
  verification by the original tool. Mitigation code is never modified.

## Experiment 2: AES timing leakage (dudect)
**Operation.** The benchmark's `gcm()` routine, copied verbatim into `src/dudect_gcm.c`:
- AES-128-GCM over a 64-byte message (the KAT size) with a 12-byte IV;
- EVP context new/init/update/final/free in every call.

**Tests.**
- `key`: fixed synthetic key vs uniformly random key; public plaintext/IV fixed.
- `pt`: fixed vs random plaintext under a fixed synthetic key.
- All values come from `/dev/urandom` or a seeded splitmix64. No real keys are involved.

**Measurement protocol.**
- dudect as published: rdtsc preceded by mfence, 100 cropping percentiles plus a 2nd-order test,
  Welch t-test.
- Batches of 100,000 measurements; the first batch is a warm-up and is discarded by dudect.

**Budget.**
- 5,000,000 measurements per run.
- Stop early only when dudect declares leakage.

**Decision criteria.** These are dudect's own thresholds:
- per run: max |t| > 10 means *leakage detected* (dudect: "probably not constant time"; > 500
  "definitely"). Otherwise *no leakage detected within budget*. That is never a claim of constant time.
- per condition, over 3 independent runs (separate processes, fresh random inputs):
  - ≥ 2/3 detect: **leakage detected**;
  - 1/3: **inconclusive**;
  - 0/3: **no leakage detected**.

**Implementation identity.** Before the timing runs, verify on the same host which instructions
actually execute:
- ptrace single-stepping of one `gcm()` call in our own child process, counting AES-NI
  (`aesenc` family), PCLMUL and PSHUFB instructions;
- expected outcomes: AES-NI path executes aesenc; vpaes executes pshufb and no aesenc; forbidden
  T-table executes neither.

**Infrastructure validation.**
- The six dudect examples, each with a 120 s timeout, in the same way as dudect's `test.py`.
- Expected to leak: aes32, donnabad, simple -O0.
- Not expected to leak: donna, aesbitsliced, simple -O2.
- Plus our harness's `leaky` positive control.

**Conditions on Ookay.** dudect replaces job C; the other five jobs run in loop mode for the whole test.
1. AES-NI isolated.
2. vpaes isolated.
3. reference p00/AES-NI/pl8.
4. independent optimum p15/AES-NI/pl8.
5. sequential optimum p15/AES-NI/pl6.
6. joint optimum p07/AES-NI/pl11.
7. alternative optimum p11/AES-NI/pl11.
8. vpaes in the joint placement p07/vpaes/pl11.

## Experiment 3: isolation
- Policy: zero cross-domain SMT sharing among our jobs.
- A configuration is *validated* when all of the following hold:
  - the topology from 3 sources agrees;
  - the static policy check and the independent check pass;
  - the runtime monitor reports 0 affinity violations, 0 last-CPU violations and 0 cross-domain
    co-running for all threads of all descendants.

## Experiment 5: information-matched baselines
Same 384-config space, same initial configuration (reference), budget 24, 3 repetitions per
evaluation. The oracle is used only offline.

| condition | feedback | workload knowledge | runs |
|---|---|---|---|
| black-box conventional (existing `model_based`, `random`, `greedy`, ...) | makespan | none | existing seeds + `model_based` s2 |
| **critical-path** (new) | makespan + per-job times | structural: which knob affects which job, the placement table | seeds 0, 1, 2 |
| **per-job model** (new): Bayesian linear model per job, makespan = max of predicted job times, Thompson sampling | makespan + per-job times | structural (same as above) | seeds 0, 1, 2 |
| **LLM blind** (new): anonymized knobs, no job/hardware description, makespan only | makespan | none | Opus ×2 |
| **LLM makespan-only** (new): full prose problem description, but only makespan feedback | makespan | descriptions | Opus ×2 |
| LLM full (existing `generic`) | makespan + per-job times | descriptions | existing Opus ×2 + Codex ×1 |

Primary metric: the confirmed gap of the selected configuration and the evaluations needed to get within
2%, scored by oracle values. The question "where does the LLM advantage come from" is answered by these
contrasts:
- feedback: LLM full vs LLM makespan-only;
- knowledge: LLM makespan-only vs LLM blind;
- decision quality given equal information: LLM full vs critical-path / per-job model.

## Experiment 6: generalization workload W2
**Selection rule**, fixed before any W2 measurement:
- The four NPB jobs are replaced by the four NPB kernels not used in W1, {bt, ft, lu, sp}.
- They are assigned to the roles (E, M, I, G) by `random.Random(20261128).sample(['bt','ft','lu','sp'], 4)`,
  which gives **E = SP, M = BT, I = LU, G = FT**. Domain A = {P, C, SP, BT}; domain B = {LU, FT}.
- Sizes use the W1 rule:
  - each kernel takes the largest class in (S, W, A) whose single isolated run on Ookay is ≤ 3.5 s;
  - repetition count = max(1, round(3.5 s / t_isolated)).
- P and C are unchanged. Placement structures are the same 12 as in W1 (job names mapped by role).

**Evaluation.**
- Exhaustive oracle 384 × 2.
- Methods: independent, both sequential orders, black-box model_based, critical-path, per-job model,
  LLM full (Opus), LLM makespan-only (Opus). One run each, s0.
- Questions:
  - interaction share (ANOVA);
  - mitigation-dependent placement reversal (best placement per p_cfg);
  - gap of independent / sequential optimization;
  - LLM vs information-matched conventional optimizers.
