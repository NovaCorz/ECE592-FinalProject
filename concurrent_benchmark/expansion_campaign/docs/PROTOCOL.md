# Expansion campaign: protocol (written 2026-12-07 16:25 EST, before any analysis of campaign data)

Scope: the user's "Rapid Expansion" brief (Experiments A–D). No LLM usage and no agents in this campaign. All earlier
results are untouched; everything new is under `expansion_campaign/`. Raw records are append-only JSONL in `raw/`.

## Hardware and access
- **Ookay** (i7-7700 Kaby Lake, 4C/8T, siblings k/k+4): Experiments A and D. Shared host. The host gate (2 s per-CPU
  busy sample before and after every block of trials) discards a block whose "after" sample shows foreign load > 5 % on
  any CPU we use. A second pass re-measures the discarded repetitions.
- **Upgrade** (i7-8700 Coffee Lake, 6C/12T, our login is restricted to CPUs 0,1,6–11): only the full SMT cores
  {0,6} and {1,7} are used. Pairwise screens for B and C. Coffee Lake is the same core microarchitecture family as Kaby
  Lake (Skylake-derived), so Upgrade is a second machine, not a different microarchitecture.
- **Hazel**: compilation and static binary inspection only (no SMT; no benchmarks on the login node).
- No root. perf is denied on both lab hosts (paranoid=4), so no hardware counters are available.
- The worker is `extended_experiment/scripts/xworker.py`, unchanged. It covers the S3 pre-launch check with an
  independent checker, affinity sets, core-scheduling cookies, the runtime monitor, affinity and cookie read-back, and
  per-job verification. `scripts/cworker.py` only adds two workload kinds (`spec2`, `aead`).

## Security requirements (fixed; no method can change them)
- **S1 (Spectre V1, application P).** Every protected lookup is protected by an admitted mitigation.
  - Existing GCC 13 builds `L1_cfgNN` / `LLC_cfgNN`: per-site LFENCE or index masking, structurally checked by
    `build_spectre.py`.
  - Experiment B adds compiler mitigations, admitted only after inspection (`results/build_validation.json`).
  - Unprotected builds are never executed.
- **S2 (AES-GCM service).** Only AES-NI or constant-time implementations are admitted, each passing GCM test cases 3
  and 4 before timing. Each must produce the same order-independent tag digest as every other implementation and
  thread count on the same work. The OpenSSL T-table path (vpaes / cleared AES-NI bit) is never used.
  `OPENSSL_ia32cap` is never set to an empty value.
- **S3 (SMT isolation).** Threads of different trust domains never share a physical core simultaneously.
  - pinned / partition: enforced statically by affinity.
  - coresched: one core-scheduling cookie per domain.
  - The runtime monitor's cross-domain rule is known to be unsound under coresched (earlier finding). It is reported,
    not used to reject trials. Cookie read-back is the enforcement evidence.

## Objective and measurements
Batch makespan (fixed useful work, all jobs start together), per-job completion times, and validity:
- the job's own verification;
- affinity and cookie read-back;
- no affinity or cookie violations;
- no host flag.

Every configuration gets 3 repetitions in a random order within its scenario. Only valid repetitions count.

## Experiment A: generalization across workload scenarios (Ookay)
Layers:
- **App:** P's Spectre-V1 configuration `p_cfg` ∈ {0, 1, 3, 7, 15}, i.e. the first k hottest sites masked and the rest
  LFENCE. Executions protected by LFENCE: 100 / 47 / 20 / 7 / 0 %.
  - These 5 levels span the dimension monotonically. They were chosen from the site structure, not from earlier optima.
  - Solo times from `results/raw/opt_ookay/isolated.jsonl`: cfg07 is slightly faster than cfg15 solo.
- **OS:**
  - every distinct pinned placement (problem.py rule, generalized to any domain assignment);
  - static domain partitioning part1/part2 (and part3 where feasible);
  - Linux core scheduling.

Scenarios (domain A | domain B; NPB serial builds; counts follow the W2 sizing rule "largest class in S/W/A with
isolated time ≤ 3.5 s, count = max(1, round(3.5/t))"):

| id | character | P | C | other A | B |
|---|---|---|---|---|---|
| W1 | mixed (original; re-measured under this protocol) | L1 | aes 3 GiB | ep.A, mg.A×3 | is.A×3, cg.A×3 |
| MEM | memory-intensive + larger application input | LLC variant (15 MB tables), 120M iterations | aes 3 GiB | mg.A×3, ft.A×2 | is.A×3, cg.A×3 |
| CMP | compute-intensive | L1 | aes 3 GiB | ep.A, bt.W×2 | bt.W×2, ep.A |
| CRY | cryptography-intensive (AES-GCM in both domains) | L1 | aes 12 GiB | ep.A, mg.A×3 | aes 12 GiB, cg.A×3 |
| DOM | W1 jobs, different trust-domain assignment | L1 | aes 3 GiB (domain B) | ep.A, is.A×3 (A) | C, mg.A×3, cg.A×3 |

Notes:
- The MEM P iteration count is calibrated so that LLC_cfg00 solo ≈ L1_cfg00 solo (`results/calibration.json`).
- W2 (sp/bt/lu/ft, pinned placements only, 16 p_cfg) is reused from the existing exhaustive oracle and is not
  re-measured. It is reported as a separate, older measurement session.

## Optimization methods (defined on the measured landscape f(a, o) = mean valid makespan)
Let a0 = cfg00 (all LFENCE) and o0 = part2 (static partitioning, 2 cores per domain). (a0, o0) is the
**conservative baseline**: the most serializing mitigation and the strictest OS isolation. For W1 the original
REFERENCE (cfg00, placement P | C | E+M | I+G) is also reported, for continuity.

| method | definition |
|---|---|
| independent | a* = argmin_a f(a, o0) and o* = argmin_o f(a0, o), each layer tuned with the other at its baseline value, then combined: (a*, o*) |
| sequential app→OS | a1 = argmin_a f(a, o0); o1 = argmin_o f(a1, o) |
| sequential OS→app | o1 = argmin_o f(a0, o); a1 = argmin_a f(a, o1) |
| joint | argmin over all (a, o) |

For three layers (Experiment D) the same definitions generalize:
- **independent:** each layer is tuned with the other two at baseline.
- **sequential:** all 6 orders; each step tunes one layer with the earlier ones fixed at their chosen values and the
  later ones at baseline.
- **pairwise:** the two named layers are tuned jointly, with the third at baseline.
- **full joint:** the argmin over the full grid.

Uncertainty:
- Every method is rerun on 2,000 bootstrap landscapes (repetitions resampled within each configuration).
- Report the median and 95 % interval of each method's gap to the joint choice, and P(gap > 0).
- The joint argmin on a noisy landscape is optimistically biased (winner's curse). The configurations selected by the
  methods are therefore re-measured in a fresh interleaved confirmation block, 6 repetitions each, if time permits.

Interaction analysis:
- two-way ANOVA app × OS with repetitions: F-test, p-value, partial η²;
- interaction share of the explained sum of squares, compared with its noise expectation df × MS_resid / SS_explained;
- rank reversals: the best app level per OS level and the best OS level per app level;
- critical job: the last job to finish, per configuration.

A single ANOVA share is never used alone to call an interaction meaningful.

## Experiments B and C (screens on Upgrade; one SMT core pair plus a second core)
- **B:** 7 builds of the same source.
  - GCC 13: cfg00 LFENCE, cfg15 mask, cfg07 mixed.
  - icx 2024.1 (LLVM): cfg00 LFENCE, cfg15 mask, SLH `-mspeculative-load-hardening` on the unprotected source, and
    SLH-LFENCE `-mllvm -x86-slh-lfence`.
  - Each build runs 300M iterations under each of: no co-runner; ep.A, mg.A, cg.A or AES-GCM 3 GiB looping on the SMT
    sibling; the same co-runners on another physical core.
- **C:** AES-128-GCM implementations.
  - OpenSSL default (AES-NI + AVX stitched), OpenSSL without AVX (AES-NI + PCLMUL), Intel IPP-Crypto 2025.3, BearSSL
    0.6 x86ni, BearSSL 0.6 ct64 (constant-time software).
  - Request sizes 1 KiB / 16 KiB / 256 KiB and 1 or 2 threads, over 8 GiB of total work. ct64 is solo-rate only, because
    it is about 90× slower (validation run).
  - Co-run with Spectre LFENCE / mask builds, ep.A and mg.A, on the sibling or on another core, in both directions.
- **Elimination rule** (decided now): an alternative is dropped from D if, in every co-run condition, it is ≥ 10 %
  slower than the best alternative of its layer, and its sibling-vs-other preference matches the best one's.
  "Consistently dominated and no meaningful interaction."

## Experiment D (Ookay)
Full factorial over the survivors: app (≤ 3) × crypto (≤ 3) × OS (≤ 6) × 3 workload environments × 3 repetitions. The
C job does substantial crypto work there (8 GiB), so the crypto layer can matter. Designed after the screens and
documented in `docs/PROTOCOL_D.md` before it runs.

## Threat-model notes
- Masking, LFENCE and SLH all prevent a mis-speculated out-of-bounds load from feeding a dependent (transmitting)
  access, by different means:
  - LFENCE: the load does not issue before the branch resolves;
  - masking: the index is clamped to 0;
  - SLH (value mode): the loaded value is poisoned to all-ones before any use.
- SLH also hardens every other conditional branch, load and return in the program (it is broader than per-site
  protection).
- Evidence for all of them is structural inspection of the emitted code. There is no formal proof: BINSEC/Haunted
  cannot analyze x86-64. No attack code is run.
- Affinity or core scheduling isolates SMT siblings only. It does not isolate the shared LLC or memory bandwidth, and
  no cache side-channel isolation is claimed.

## Amendment (2026-12-07 19:28, before the confirmation block ran)
Confirmation set, decided before any confirmation data existed:
- per A scenario: every distinct configuration chosen by a method, plus the landscape runner-up;
- per D environment: every distinct configuration chosen by any method (baseline, independent, 6 sequential orders,
  3 pairwise, joint), plus the runner-up.

Earlier draft: only the best and worst sequential and pairwise configurations. It was widened because in D-CMP
several sequential and pairwise choices differ only through crypto-level picks that are within noise.

Run: 6 repetitions each, all scenarios interleaved in one random order (`raw/confirm.jsonl`).
