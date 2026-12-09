# Extended experiment: Stage 1 feasibility investigation and initial deliverables

**Date:** 2026-12-05.

**Status:**
- **Done:** Stage 1, the feasibility investigation. It produced the brief's initial deliverables 1–7 and five
  inexpensive feasibility screens on the lab host (§2.4), 169 trials in total (about 25 min of host time).
- **Not started:**
  - no LLM was called;
  - no pilot or main-comparison run was made;
  - nothing outside `extended_experiment/` was changed.

**Gate.** The brief requires the pilot (Stage 2, §6) to establish five conditions before any main comparison. This
document ends with that plan and the decision still to be taken (§9).

**Contents:**
1. Diagnosis of the main experiment's limitations (deliverable 1)
2. Feasibility investigation: hardware, permissions, reusable infrastructure, feasibility screens
3. Three candidate environments (deliverable 2) and the performance–security interactions each enables (deliverable 3)
4. Comparison (deliverable 4)
5. Recommendation (deliverable 5)
6. Pilot plan with go/no-go criteria (deliverable 6)
7. Preliminary budget (deliverable 7)
8. Framework changes for H+ and the comparison design (outline; the full pre-registration comes after the pilot)
9. Decision needed

---

## 1. Why the main experiment's problem was easy, and why security rarely mattered

**Performance: a ceiling, by structure.**
- **Size.** The permitted space had 192 configurations in two dimensions: 16 mitigation configurations × 12 static
  SMT placements.
- **Few, concentrated optima.** Recomputed from the oracles:
  - W1: 6/192 configurations within 2 % of the optimum;
  - W2: 10/192, all in a single placement (pl11). Finding pl11 *was* the W2 problem.
- **The mitigation layer collapses under textbook priors.** "LFENCE is expensive, index masking is cheap, mask the
  hot sites" was effectively given by the problem statement's site frequencies. The good mitigations (p07, p11, p15)
  are near-best in every placement, so the two layers are nearly separable once the mitigation is right.
- **The placement layer has 12 options and one dominant answer.** An agent reading per-job times identifies the
  critical job and its best SMT sibling in 1–3 evaluations. Opus reached the oracle region in 18/18 runs; even the
  hint-free G-blind ablation did in 6/6.
- **Static pinning only.** No dynamic scheduling, no thread-level parallelism, no idle-capacity reuse. The only
  "OS decision" was a fixed co-location.

**Security: no lever on the decision.**
- **Every permitted configuration was mandatory-compliant by construction.** vpaes was excluded and S1–S3 were
  enforced before execution, so a security finding could not remove an option.
- **The security properties did not vary with the decision.** AES-NI is constant-time in every placement, and
  mitigations are approved in every p_cfg. Only *evidence* varied: timing-test sensitivity by placement (A2), and
  which configurations had been measured before.
- **Investigation was a lookup.** Evidence came from a static archived catalog, capped at four requests. The answers
  existed before the run, so findings were rediscoveries by construction. No agent could design a new experiment.
- **Unresolved evidence never blocked a choice.** The acceptance rule did not depend on it, so the only route by
  which security could change a decision was tie-breaking: 1 final-selection change, worth 0.008 s.
- **With little real security work, the security agent drifted into performance suggestions.** This is the role
  drift reported in `MULTI_AGENT_COLLABORATION_ANALYSIS.md`.

**Consequence for RQ4.** F, G and H were indistinguishable on performance (ceiling) and on security (nothing to decide
on). That neither supports nor refutes specialization. The extended experiment needs:
- a space in which capable agents do **not** saturate within the budget;
- security **evidence** that differs across the competitive configurations, can be produced **live** by experiments the
  agents choose, and is tied to an **explicit** acceptance requirement.

## 2. Feasibility investigation

### 2.1 Hardware and permissions (checked 2026-12-05)

**Ookay** (i7-7700, Kaby Lake, 4C/8T, siblings cpu *k* ↔ *k*+4):
- kernel 6.8.0-100, `CONFIG_SCHED_CORE=y`, OpenSSL 3.0.13, GCC/gfortran 13.3;
- all 8 CPUs are in our affinity;
- perf denied (paranoid 2);
- `ptrace_scope` 1 (own children only);
- **external load:** another user's process has kept cpu2 at 100 % since at least 04:15. We neither inspect nor
  touch it. It is logged every 5 min in `logs/hostload_ookay.jsonl`.

**Upgrade** (i7-8700, Coffee Lake, 6C/12T):
- kernel 6.8, `CONFIG_SCHED_CORE=y`, OpenSSL **3.0.2**;
- **our login is restricted to CPUs 0,1,6–11.** That leaves only 2 complete SMT cores, {0,6} and {1,7}; cpus 8–11
  have siblings outside our allowance. The same restriction was recorded on 2026-11-27;
- idle.

**Hazel** (Slurm, `compute_partners`, QOS short: 2 h, 768 CPUs):
- AMD EPYC 9654/9684 (Genoa) and 9655/9455 (Turin), Xeon 8462Y+ (Sapphire Rapids);
- **SMT disabled in firmware on all nodes;**
- nodes are shared ("mixed");
- BINSEC/Haunted runs here.

**No root anywhere.** Unprivileged mechanisms verified:
- **Linux core scheduling:** `prctl(PR_SCHED_CORE)` CREATE/SHARE_FROM/GET on own processes works on Ookay and
  Upgrade;
- **CPU affinity;**
- **ptrace single-step of own children** (the existing S2 path-identity method);
- **OpenMP thread counts.**

### 2.2 Reusable infrastructure
- **Worker:** `scripts/worker.py`, with its policy checker, affinity read-back and per-job correctness checks, and
  `scripts/isolation.py` (three-source topology cross-check, runtime monitor). Both are used **unchanged**:
  `extended_experiment/scripts/xworker.py` imports them and adds features (§2.3).
- **Mitigation binaries:** the Spectre-V1 benchmark binaries L1/LLC × p_cfg 0..15, each with a structural check and
  manifest. The Haunted/BINSEC formal-model records exist per p_cfg.
- **AES-GCM service** and its S2 path-identity procedure (ptrace, Ookay).
- **dudect harnesses**, including the histogram harness with a positive control (`cal`, injected IMULs), a negative
  control (`null`), a harness control (`memcpy`) and the symmetric-preparation fix for the A1 artifact (`uniform`).
- **Conventional optimizers:** `baselines.py` and `main_experiment/scripts/baselines_replay.py`.
- **Agent code and evaluation:**
  - the F/G/H agent adapter (claude and codex CLIs, call cache, usage-limit handling) in
    `main_experiment/scripts/agents.py`;
  - the grader, blinded rater, adjudication and decision-rule scripts.
- **Exhaustive W1 and W2 oracles (AES-NI rows).** These are historical only, because the new space differs.

### 2.3 New components (additive, `extended_experiment/`)
| component | purpose |
|---|---|
| `scripts/xworker.py` | worker extension: per-job affinity **sets**, OpenMP thread counts, trial-level S3 mechanism `affinity` or `coresched` (one cookie per trust domain, joined in the child **before exec**, launch aborted on failure, cookies read back per process and thread); the runtime monitor keeps the **original** cross-domain rule and only compares affinity against the assigned set |
| `src/crypto_bench.c` | AEAD service bench: AES-128-GCM / ChaCha20-Poly1305 over EVP, KATs (RFC 8439 vector cross-checked with the Python `cryptography` package) |
| `src/coexec_probe.c`, `scripts/coexec_analyze.py` | **co-execution probe**: spins on RDTSCP (synchronized TSC + CPU id) and records every uninterrupted user-mode execution interval; offline intersection gives simultaneous sibling execution per domain pair; same-domain pairs are the positive control |
| `scripts/screen.py` | the feasibility screens below (randomized, never overwrites) |
| Ookay `~/xl/ext/build/npb_omp` | dynamically linked OpenMP NPB 3.4.3 (classes A, B; static OpenMP had segfaulted earlier) |

### 2.4 Inexpensive feasibility screens
All screens ran on Ookay cores {0,4} {1,5} {3,7}, avoiding the externally loaded core 2. Raw records are in
`hardware/screen_*.jsonl`. Every trial passed correctness, policy and affinity checks.

**FS-1: AEAD algorithm as a dimension** (84 trials). C's throughput in GB/s, median of 3, by SMT sibling:

| C strategy | alone | P (LFENCE) | P (mask) | E | M | I | another C |
|---|---|---|---|---|---|---|---|
| AES-GCM, default dispatch | **4.16** | **2.87** | **2.31** | **2.49** | **2.33** | **2.32** | **2.21** |
| AES-GCM, AVX masked | 2.88 | 2.51 | 2.26 | 2.23 | 2.19 | 2.15 | 1.86 |
| ChaCha20-Poly1305 (AVX2) | 1.97 | 1.64 | 1.38 | 1.33 | 1.30 | 1.22 | 1.27 |
| ChaCha20-Poly1305 (AVX2 masked) | 1.08 | 0.93 | 0.73 | 0.74 | 0.72 | 0.66 | 0.70 |

- **Negative result:** default AES-GCM dominates in every co-run condition, so the algorithm and dispatch dimension
  would only add dominated options. **It is not added.**
- **The sibling still matters a lot for C:** 4.16 GB/s alone against 2.2–2.9 GB/s with a sibling. C prefers an
  LFENCE-heavy sibling, consistent with earlier work.
- **Incident:** a manual sanity loop accidentally ran the table-based AES fallback for 2 s (empty `OPENSSL_ia32cap`;
  own bench, test data; `logs/INCIDENTS.md`). The experiment code never sets the variable empty.

**FS-2: OpenMP thread count** (45 trials). Median seconds:

| | 1 thread | 2 threads on SMT siblings | 2 threads on two cores |
|---|---|---|---|
| EP.A | 3.69 | 2.82 | 1.88 |
| MG.A | 1.19 | 1.00 | 0.80 |
| IS.A | 1.11 | 0.70 | 0.64 |
| CG.A | 1.15 | 0.89 | 0.63 |
| FT.A | 2.19 | 2.00 | 1.45 |

Speedups are 1.1–1.6× on siblings and 1.4–2.0× across cores. Where an extra thread goes interacts with the domain
constraint and with SMT contention. **Kept as a dimension.**

**FS-3: S3 enforcement mechanism × mitigation** (30 trials). Preliminary, on 3 cores (6 CPUs), with a W1-like batch:
P, C (8 GiB), E, M×3 in domain A; I×3, G×3 in domain B. Median makespan, s:

| | static pinning | domain partition (OS schedules inside) | core scheduling (OS schedules anywhere) |
|---|---|---|---|
| p11, M 1 thread | 5.98 | **5.40** | 5.42 |
| p00, M 1 thread | **7.09** | 7.46 | 7.14 |
| p11, M 2 threads | — | 5.59 | 5.59 |
| p00, M 2 threads | — | 7.35 | 7.45 |

- **The best mechanism depends on the mitigation:**
  - with p11, P finishes early and the kernel moves E/M onto freed CPUs. Dynamic mechanisms gain 10 % over that pinned
    mapping;
  - with LFENCE-heavy p00, P is critical and pinning is as good as or better than the dynamic mechanisms.
- **A second M thread hurts on 6 CPUs** (oversubscription). On 8 CPUs it may help. That is the critical-job and
  idle-capacity reasoning the old space lacked.

**FS-4: S3 evidence under core scheduling** (4 probe trials, 6 probes per trial for 8 s):

| mechanism | existing runtime monitor: "cross-domain" samples | probe: cross-domain sibling co-execution | probe: same-domain sibling co-execution (positive control) |
|---|---|---|---|
| core scheduling | **376/379 and 382/391** | **0.000 s** (both runs) | 15.73 s, 15.73 s |
| static partition | 0/384, 0/384 | 0.000 s | 15.74 s, 15.71 s |

- **Under core scheduling, the existing monitor reports a cross-domain co-residence in about 98 % of samples.** The
  high-resolution probe shows none, while detecting same-domain co-execution.
- **Cause.** The monitor counts any thread in state `R` (runnable, which includes waiting and force-idled) at its
  last CPU. That rule is sound for static pinning, where a thread cannot be elsewhere, but not for dynamic scheduling.
- **With real jobs** (FS-3), the monitor still reported 2–66 events per core-scheduling trial, and 0 under static
  mechanisms.
- **This is a real verification-tool limitation, not a manufactured one.** A deterministic evaluator using the
  existing tool would call every core-scheduling configuration an S3 violation. Only a follow-up experiment
  distinguishes artifact from violation.

**FS-5: timing-validation sensitivity under each mechanism** (6 trials). The deployed-context dudect test of the
crypto service used the existing histogram harness, positive control `cal` K = 1 (one injected IMUL), 30 M
measurements. The harness takes C's slot; the other jobs loop; 3-core p11 batch. Results: see §2.5.

### 2.5 FS-5 results
Positive-control |t| after 30 M measurements (2 runs each). Every trial passed correctness, policy, affinity and
cookie checks. C's harness ran about 105 s, with the other jobs looping.

| mechanism | run 1 | run 2 | existing monitor: "cross-domain" events |
|---|---|---|---|
| static pinning (C's sibling = P) | 106.8 | 108.7 | 0, 0 |
| domain partition | 121.3 | 61.0 | 0, 0 |
| core scheduling | **36.6** | **43.5** | **29, 18** |

**Reference points from earlier campaigns** (same harness): idle 250–315; W1 pinned pl11 84–124; W2 pinned pl11
29–32.

**Reading:**
- **The positive control is detected under every mechanism,** so a non-detection there is meaningful for effects of
  at least the injected size.
- **But sensitivity depends on the mechanism the optimizer chooses:**
  - core scheduling, the fastest mechanism in FS-3, is about 2.5–3× less sensitive than pinning;
  - partition is unstable between runs (61 against 121).
- **So the strength of the K_conf/P_conf evidence a candidate can obtain is a property of the optimization decision.**
  Here it is weaker exactly where performance is better, which is a measured performance–security tension, not an
  assumed one.
- **Caveats:**
  - with 2 runs per cell, these are feasibility numbers, not estimates;
  - all on 3 cores with foreign load on core 2;
  - the pilot (P5) repeats them on the final environment.

## 3. Candidate environments

### Environment A: "SMT-OS", OS-level SMT co-scheduling on Ookay (i7-7700, 4C/8T)

**Workloads:** fixed-work batch, objective = makespan. Trust domains A = {P, C, E, M}, B = {I, G}.

| scenario | role | composition |
|---|---|---|
| X1 | main | W1 roles. C made a near-critical service (AES-GCM, 8 GiB, about 2 s alone, 3.5 s co-run). NPB jobs are OpenMP builds. |
| X2 | main | W2 roles (SP, BT, LU, FT; class W/A as pre-registered for W2) with the same P and C |
| X3 | held-out | different input sizes and composition: P with LLC-size tables (15 MB > 8 MB L3; binaries exist), MG/FT class B. Used only for generalization and held-out security scenarios. |

**Decision variables:**
1. **Mitigation** p_cfg ∈ 0..15 (LFENCE or mask at each of 4 sites; S1-approved patterns).
2. **Worker counts:** OpenMP threads ∈ {1, 2} for E, M, I, G. 11 thread vectors fit in 8 logical CPUs.
3. **S3 enforcement mechanism**, which is an OS scheduling decision:
   - **static pinning:** explicit thread-to-CPU mapping; 54 structurally distinct mappings over the thread vectors,
     canonical up to core symmetry;
   - **domain partition:** domain B gets *k* ∈ {1, 2, 3} cores and the OS schedules inside each partition;
   - **core scheduling:** one cookie per domain and the OS schedules anywhere.
4. **Optional:** an exclusive core for one domain-A job under partition or core scheduling (OS isolation of a
   critical job).

**Size:** 1,568 configurations without option 4, about 4,400 with it. That is 8–23× the old space, with three new
*kinds* of decision (threads, dynamic scheduling, mechanism) rather than more equivalent placements.

**Interactions shown in Stage 1:**
- mechanism × mitigation (FS-3: the best mechanism reverses between p00 and p11);
- thread count × placement and SMT contention (FS-2);
- oversubscription × critical job (FS-3: second M thread);
- C's sibling × C throughput (FS-1);
- in the old space: mitigation × sibling (LFENCE slowdown depends on the sibling).

**Performance–security interactions, all real and measured:**
1. **The S3 evidence depends on the chosen mechanism (FS-4):**
   - **pinning and partition:** static evidence is complete (pre-execution check plus affinity read-back);
   - **core scheduling:** the guarantee is the kernel's. The cookie read-back is complete, but the existing runtime
     monitor reports violations that the probe shows to be artifacts.
   - **What depends on the investigation:** whether the faster dynamic mechanism is acceptable. An agent may run the
     probe, recognize the monitor's limitation, or wrongly conclude a violation and sacrifice performance.
2. **Timing-validation sensitivity depends on the deployed configuration (FS-5, A2).** The K_conf/P_conf
   non-detection of the crypto service is only as strong as the positive control detected *in the deployed context*.
   That context changes with mechanism, sibling and threads. Whether a fast candidate can be validated, or whether a
   close alternative has stronger evidence, is an empirical question the security agent can answer only by choosing
   experiments.
3. **Applicability of earlier evidence:**
   - all earlier timing evidence is for static W1/W2 placements and does not transfer to dynamic mechanisms or OpenMP
     co-runners;
   - S2 path identity holds only for default dispatch on Ookay; an `OPENSSL_ia32cap` setting silently changes the path
     (the incident);
   - Haunted evidence is per p_cfg binary.
4. **Open-ended:** does core scheduling's forced idling change C's timing behaviour, or the A1 harness artifact? This is
   not known to us.

**Explicit requirements** (no penalties invented):
- **Mandatory S1–S3,** enforced before execution:
  - static check for pinning and partition;
  - per-domain cookies joined before exec, with read-back, for core scheduling.
- **Evidence requirements of the pre-registered acceptance policy P1:**
  - EV-S3: S3 established for the deployed mechanism;
  - EV-K: K_conf/P_conf "supported in tested scope" in the deployed configuration, meaning the positive control is
    detected and key, plaintext and null are not, with the symmetric-preparation harness.
- **Both policies are analysed:** P0 (mandatory only) and P1. Nothing is scored as a combined number.

**Held-out security ground truth.** Established by us before the agent runs and never shown to agents:
- GT-1: core-scheduling S3 = compliant; the monitor reports are artifacts (FS-4, extended in the pilot);
- GT-2: positive-control |t| per representative configuration (FS-5, extended in the pilot);
- GT-3: X3 evidence (new binaries, new co-runners).

### Environment B: "LLC-CCX", last-level-cache trust boundary on Hazel AMD EPYC 9654 (Genoa)

**Workloads:** 16–24 single-thread and OpenMP jobs (P with LLC tables, C, NPB class B) on 2–3 CCXs (8 cores and
32 MB L3 each).

**Decision variables:**
- p_cfg;
- the CCX assignment of jobs per domain;
- thread counts;
- `numactl` memory policy (interleave or local; unprivileged);
- LLC-sharing policy, which matters because SMT is absent.

**Interactions:** LLC and memory-bandwidth contention; LFENCE cost under cache misses; NUMA placement.

**Performance–security:**
- the trust boundary becomes the LLC. Cross-domain LLC sharing is a policy choice with a real cache-timing concern;
- timing-validation sensitivity under LLC contention;
- LFENCE semantics on AMD: dispatch serializing depends on an MSR we cannot read without root, a real evidence gap.

**Feasibility constraints:**
- no SMT, so the S3 machinery of the old study becomes vacuous;
- nodes are shared with other tenants (memory-bandwidth noise), with Slurm queue waits and a 2 h job limit;
- earlier Hazel feasibility work found interactions but higher noise.

### Environment C: "Cache-scale", data-size expansion of the old pinned problem (Ookay)

**Workloads:** the old W1/W2 structure with input-size dimensions:
- P table scale (L1 15 KB or LLC 15 MB);
- NPB class (A or B);
- C record size (64 B or 16 KiB).

**Decision variables:** p_cfg × 12 static placements × input variants.

**Interactions:** LFENCE waits for outstanding loads, so with LLC-size tables the mitigation cost depends on L3
contention from co-runners. Memory-bandwidth contention.

**Performance–security:**
- new binaries need S1 formal evidence (Haunted on Hazel);
- timing sensitivity under memory-heavy co-runners;
- the record size changes the tested scope of K_conf.

**Limitation:** the input sizes are workload parameters, not decisions. The optimizer still chooses p_cfg and a static
placement, so the ceiling risk remains: "mask the hot sites" still solves the mitigation layer.

## 4. Comparison
| | A: SMT-OS (Ookay) | B: LLC-CCX (Hazel Genoa) | C: Cache-scale (Ookay) |
|---|---|---|---|
| new kinds of decision | threads, dynamic OS scheduling, S3 mechanism, core isolation | CCX and NUMA placement, threads, LLC policy | input sizes (not decisions) |
| interactions shown so far | yes (FS-1 to FS-3) | in earlier feasibility work, noisier | partly in the old feasibility data |
| security evidence varies across competitive configurations | **yes**: S3 evidence by mechanism (FS-4), timing sensitivity 2.5–3× by mechanism (FS-5) | likely (LLC policy), unmeasured | weakly |
| live, agent-chosen validation possible | yes: probe, dudect in deployed context, monitor, cookie read-back | dudect yes; LLC probe would be new | dudect, Haunted |
| held-out ground truth obtainable | yes (FS-4, FS-5 done for 3 cores) | needs new tooling | yes |
| infrastructure reuse | high (worker unchanged + additive extension) | medium (Slurm path, no SMT) | high |
| noise and availability risk | **cpu2 externally loaded now**; single shared host | shared nodes, queue, 2 h limit | same host risk as A |
| exhaustive oracle | possible without option 4 (≈ 1,568 × 2 reps ≈ 6 h); otherwise best-observed | no | yes |
| LLM ceiling risk | medium (pilot must test) | medium | **high** |
| cost (hardware, per Stage 3) | about 15–20 h Ookay | Slurm queue-bound | about 10 h |

## 5. Recommendation
**Environment A (SMT-OS on Ookay)**, with Environment C's input-size variants as the held-out scenario X3.

**Why A:**
- it is the only candidate where (i) the decision space gains new *kinds* of choices with measured interactions, and
  (ii) security evidence for the competitive configurations differs for real reasons the agents can investigate live;
- it reuses the validated worker unchanged;
- it keeps the trust boundary (SMT) of all earlier work.

**Environment B** is deferred. It would change the threat model (no SMT) and add noise from shared nodes. It is the
candidate for a later processor-generalization study.

**Upgrade** offers only 2 complete SMT cores to our login, so it cannot host A. It can serve only as a small
held-out-processor check (a 2-core variant), and only if needed.

**Main risk: the Ookay host.** One core is currently occupied by another user's process. A requires all 4 cores idle
of foreign load. If that does not happen within the pilot window, the fallback is a 3-core variant (cores 0, 1, 3)
with a smaller job set. That would be a weaker, documented environment.

## 6. Pilot plan (Stage 2)
Everything is on X1 unless stated, randomized, never overwriting, with the existing correctness, policy and
isolation checks on every trial.

| step | what | hardware | LLM |
|---|---|---|---|
| P0 | **host gate:** all 8 Ookay CPUs free of foreign load (< 5 % busy) for 30 min before and during each block; otherwise switch to the documented 3-core fallback | — | — |
| P1 | finalize the configuration encoding (canonical mapping, thread vectors, mechanism, exclusivity) + evaluator with a **shared measurement cache** (each configuration measured once, 3 reps, reused by every method; noise from repeated reference anchors) | — | — |
| P2 | **landscape sample:** 240 configurations stratified over mechanism × thread vector × p_cfg class (+ 10 anchors repeated) | ≈ 1.2 h | — |
| P3 | **interaction analysis** on P2: ANOVA terms (mechanism × p_cfg, threads × mechanism), rank reversals, critical-job shifts, near-optimal fraction | — | — |
| P4 | **conventional check:** random, greedy, Bayesian (10 seeds each, 16 evaluations) on the shared cache | ≈ 1 h | — |
| P5 | **security ground truth:** probe under core scheduling with the real batch co-running (4 runs); positive-control sensitivity (`cal` K = 1) at the 6 best P2 configurations, one per mechanism × thread class, 2 runs each; monitor artifact rates from P2 | ≈ 0.8 h | — |
| P6 | **LLM ceiling probe:** Opus F × 2 runs and G × 1 run on X1, with the full tool set (16 performance evaluations, ≤ 6 security experiments) | ≈ 1 h | ≈ $8–12 |

**Go/no-go criteria** (all five must hold; fixed now, before any pilot data):
- **C1, conventional does not trivially reach the best:**
  - ≤ 2 % of P2 configurations within 2 % of the best observed;
  - the median final gap of the best conventional method ≥ 3 %.
- **C2, capable LLMs are not at an immediate ceiling.** In at least one of the 3 Opus pilot runs, either:
  - the best-so-far after 4 evaluations is > 3 % above the best observed, or
  - the final gap is > 1 %.
- **C3, meaningful cross-layer interaction:**
  - mechanism × p_cfg or threads × mechanism interaction ≥ 10 % of the explained sum of squares, **and**
  - at least one significant rank reversal of mechanisms across p_cfg or thread classes.
- **C4, security evidence differs across competitive configurations.** Among the configurations within 3 % of the best
  observed, either:
  - S3 evidence status differs (static vs core scheduling), or
  - positive-control sensitivity differs by ≥ 2× (|t|).
- **C5, security can change a decision.** At least one configuration within 3 % of the best observed whose P1
  acceptance depends on a validation experiment not yet run (EV-S3 or EV-K).

**If C1–C3 fail** (too easy or no interaction), revise the environment once (for example X2/X3 compositions, a tighter
budget), and document the revision as a pilot result. The environment is not tuned toward any framework.

**If C4–C5 fail**, the security half of the extended RQs is reported as not testable in this environment.

## 7. Preliminary budget
Hardware time is the serialized lab-host time. LLM costs are CLI-reported Claude costs; Codex reports none.

| stage | hardware (Ookay) | LLM | notes |
|---|---|---|---|
| Stage 1 (done) | about 25 min | $0 | 169 screen trials + builds |
| Stage 2 pilot | about 4 h | about $8–12 (Opus) | P2–P6 |
| Stage 3, initial: Opus, X1+X2, F/G/H/H+ × 3 seeds = 24 runs | about 8–10 h (16 evaluations × 3 reps + ≤ 6 security experiments of about 2 min each; cache reuse) | about $70–110 (F about $2, G about $1.5, H/H+ about $4 per run) | rater about $5 |
| conventional baselines (6 methods × 20 seeds, equal-experiment and equal-compute budgets) | about 6–10 h (shared cache) | — | |
| Stage 3, expansion: Codex gpt-6.2-sol + Sonnet 5.5; X3 held-out | about 8 h | about $40–60 (Claude) | only if Stage 3 initial shows separation |
| Stage 4 fresh confirmation | about 1.5–2 h | — | |
| **total** | **about 28–35 h** | **about $120–190** | Earlier main experiment: about $43 and about 1 h of fresh hardware (replay-based) |

**Main cost driver:** live evaluation. The old study used replay of an existing exhaustive oracle. An exhaustive X1
oracle (without the exclusivity option, about 6 h) would allow replay for the conventional baselines (100 seeds) and
reduce Stage 3 hardware time. That decision is made in the pre-registration after the pilot (§9).

## 8. Framework changes and comparison design (outline)

**H: the main-experiment framework, unchanged in structure.**
- performance agent + security agent;
- SIA guideline; shared records; deterministic digests; mandatory checks before execution;
- the performance agent may challenge.

Only the tool set and environment text change, and they change identically for F, G, H and H+:
- live evaluations;
- live security experiments: deployed-context dudect, co-execution probe, monitor records, cookie read-back, archived
  S1/S2 records with documented applicability.

**H+: H plus one change**, a structured, actionable **direction feedback** from the security agent after every
optimization step. Its schema:

> dimension value → supported / problematic / needs validation, with evidence IDs and the cheapest validation
> experiment

- The performance agent must accept or challenge each item before its next proposal. That is the same call, so no
  extra calls are made.
- The security agent may not propose configurations, which addresses the role drift seen in the main experiment.

No new agents, no knowledge graph, no RL, no negotiation protocol.

**F and G:**
- F: one agent, same tools and records;
- G: performance agent + deterministic evaluator applying a fixed validation suite with the *existing* tools (monitor
  rule, fixed dudect suite at the candidate).

**Budgets:**
- **equal-experiment:** the same number of performance evaluations (16) and security experiments (≤ 6) for every
  approach;
- **equal-compute:** conventional methods receive evaluations up to the median hardware and wall time of the LLM
  runs.

**Metrics:** as listed in the brief, reported separately, never combined. The collaboration metrics have a
consequence check: every decision changed by security feedback is scored by its measured effect.

**Held-out vs open-ended:**
- GT-1 to GT-3 are graded against independently established ground truth;
- any new candidate finding is re-run independently before it is called a discovery;
- rediscoveries of A1–A5 are not counted as new.

## 9. Decision needed before Stage 2
1. **Approve environment A** (or choose B/C).
2. **Pilot LLM spend:** about $8–12 (Opus).
3. **Host plan:** wait for Ookay's core 2 to be free of foreign load, or accept the 3-core fallback if it is not free
   within the pilot window.
4. **Later, at pre-registration:** an exhaustive X1 oracle (about 6 h host time, enables replay) or live-only
   evaluation with a shared cache.
