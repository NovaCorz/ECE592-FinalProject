# Agentic cross-layer microarchitectural performance–security optimization: consolidated final report

This report consolidates every phase of the project:
- the original study (phases A–H, 11-28 to 11-29);
- the main experiment (11-30 to 12-01);
- the extended pilots and follow-up (12-05 to 12-07);
- the expansion campaign (12-07);
- the final campaign (12-08).

Earlier reports are preserved unchanged. Corrections to them are listed separately in `docs/CORRECTIONS.md`, and the
earlier facts quoted here were re-checked against their sources (`docs/PRIOR_FACTS_VERIFIED.md`).

**Evidence labels.**
- **[S]** statistically supported: a pre-specified test, interval or replication on this data.
- **[E]** exploratory: n ≤ 3 runs, no test, or a screening test only.
- **[N]** a negative result.
- **[I]** inferred: a mechanism or explanation that was not directly measured (there are no hardware counters).
- **[replay]**: on archived measurements, not new hardware.

> Status markers `⟨PENDING-HW⟩` show results that need Ookay. Ookay has been occupied by another user since before the
> final campaign began (protocol Amendments 1–2). Any marker still present when the report is final means that
> experiment was not run.

---

## 0. Presentation summary

### Motivation
- Microarchitectural security mechanisms each change performance in their own way:
  - Spectre-V1 compiler hardening;
  - SMT isolation through placement, partitioning or core scheduling;
  - the choice of cryptographic implementation.
- These costs are not additive. Which mechanism is cheapest at one layer depends on the choices at the others.
- A system needs every security requirement satisfied and the batch finished as early as possible. It therefore faces
  a cross-layer search problem in which independent per-layer tuning can be badly wrong.
- **Question.** Can AI agents, with an explicit and separately enforced security evaluation, search this space
  efficiently?

### Framework
- **Layers and requirements.**
  - Three layers: application/compiler mitigation, cryptographic implementation, and OS scheduling.
  - Fixed security requirements: S1 Spectre-V1 hardening, S2 constant-time crypto, S3 no cross-domain SMT co-execution.
  - The objective is batch makespan. It is never combined with security into a single score.
- **Agents.**
  - **F:** a single agent.
  - **Gc:** a performance agent plus a corrected deterministic security evaluator.
  - **H / H+:** a performance agent plus a security agent.
  - They search under a fixed evaluation budget, and a reserved final validation decides whether the final
    configuration is accepted.

### Methods (all phases)
- Exhaustive full-factorial landscapes on SMT hardware (Ookay, i7-7700; Upgrade, i7-8700) are the ground truth.
- These are compared with:
  - conventional optimizers: random, coordinate, greedy, Bayesian/model-based, a critical-path heuristic, independent
    tuning, and every sequential order;
  - LLM agents on replayed landscapes, at budgets of 8–24 evaluations.
- Fresh-hardware confirmation re-measures the selected configurations.
- Security evidence comes from:
  - structural checks of compiled mitigations;
  - TVLA/dudect-style timing tests;
  - core-scheduling cookie read-back and co-execution probes.

### Strongest findings
1. **Cross-layer interaction is real and large in specific conditions.** [S]
   - Joint optimization beats independent per-layer tuning by 18–24 % (gap to the joint optimum) in four expansion
     landscapes: CMP, DOM, D-MIX and D-CMP.
   - Fresh 6-repetition confirmation gives 16.2–21.8 %, with every confidence interval excluding 0.
   - The original 384-configuration W1 study showed +19.7 %, and +20 % on fresh hardware (5 repetitions,
     Mann-Whitney p = 0.008).
   - The gap is small in W1-re-measured (5.1 % fresh) and in MEM (1.7 %).
   - D-MEM's 20 % gap rests on a selection tie (CORRECTIONS §9).
   - The optimal placement reverses with the mitigation level in every two-layer landscape.
   - The same structure reproduces on a second processor and core count: Upgrade (Coffee Lake), 2 SMT cores, 4 jobs.
     There independent tuning is 19.8 % short and app-first reaches joint (§2.6).
2. **Order matters more than jointness.** [S, N]
   - Application-first sequential tuning comes within 0–2.9 % of the joint optimum everywhere.
   - OS-first tuning behaves like independent tuning (up to 24 % short).
3. **The crypto layer matters only when the objective weights the crypto job, and its implementation needs
   co-optimization only for fairness.** [S, N]
   - **Makespan:** crypto terms are ≤ 0.9 % of variance on Ookay D and on Upgrade U.
   - **Mean completion time:** crypto is statistically visible (1.3–13 % of variance) but never worth tuning; default
     OpenSSL is already optimal.
   - **Crypto throughput:** the only Ookay gain is request batching (a workload change).
   - **Maximum slowdown (U):** the crypto implementation is 72 % of variance. Leaving the default in place costs
     18.6 % [17.6, 19.7], because AVX-stitched GCM is the most SMT-sensitive job (×1.8) (§2.5–2.6).
   - ⟨PENDING-HW: Experiment A, the crypto-critical case on Ookay.⟩
4. **The large cross-layer penalty depends on the objective.** [S]
   - Under mean completion time and WS_ref, independent or any sequential tuning lands within 0–4.9 % of joint.
   - Under makespan it is up to 24 %, and under maximum slowdown up to 18 % (U) and 8 % (W1).
   - Objectives conflict: the crypto-throughput optimum costs 6–82 % in makespan (§2.5).
5. **Agents are efficient but not superior in final quality.** [replay; E]
   - At 16 evaluations, application-first sequential tuning matches the agents within noise (≤ 1.6 points).
   - The informed agent reaches within 2 % of the oracle in a median of 3–5 evaluations, against 6.5–13 for
     application-first. The Holm-adjusted p is 0.02–0.04 in 3 of 4 environments.
6. **Architecture knowledge helped only where a mechanism-level interaction exists.** [E]
   - In CMP, informed agents found the core-scheduling × full-masking optimum in 2 of 3 seeds. Blind agents (anonymized
     variables) behaved like application-first sequential tuning in 3 of 3.
   - Elsewhere blind matched informed at about half the LLM cost.
7. **Security investigation.** [E]
   - Agents repeatedly identified that the runtime co-execution monitor is unsound under core scheduling.
   - Agents detected the timing-harness artifact before the investigators did.
   - Every security "finding" in replay was a rediscovery of archived evidence.
   - **ASI study** (§4.4; 8 frozen scenarios, 72 episodes, references fixed before any agent ran).
     - No approach falsely accepted.
     - The deterministic evaluator D and Gc were correct on every decision. F scored 0.875 and H 0.667. All agent
       errors were conservative (over-deferral).
     - Agents recognized the misleading, insufficient and conflicting evidence in nearly every episode, including new
       Coffee Lake records (S2).

### Negative results
- No measurable benefit from a third (crypto) layer when crypto is not critical.
- Dual-agent (H) designs are not better than a single agent and cost about 1.7–2.4× more.
  - In ASI (§4.4) the split hurt. H's security agent alone matched F (0.875). The performance agent overrode it 5 times
    in 24 episodes, each time away from the reference. That left H at 0.667 decision accuracy, at 2.7× F's cost.
- Autonomous security investigation did not beat a strong deterministic evaluator in ASI.
  - Its added value was one property-level subtlety (S7 P_conf).
  - It forwent measured gains through over-deferral: about 7 pp of makespan summed over scenarios for F, 48 pp for H.
- SLH and compiler-LFENCE variants are dominated at system level.
  - In a full 4-job batch on Upgrade (U), no LFENCE or SLH build is optimal for makespan, mean completion, WS_ref or
    maximum slowdown.
  - LFENCE is the gentlest neighbour for a short sibling (−15 % for C), but harms longer siblings.
  - SLH is the harshest neighbour in every pairing.
  - ⟨PENDING-HW: Experiment B on Ookay.⟩
- Extended environments (3r, 4c, 4x) failed the interaction criterion.
- The critical-path heuristic is the worst conventional method.

### Security limitations
- Compiler-mitigation evidence is structural, not formal verification.
- Timing tests have finite sensitivity. No detected leakage is not proof of security.
- The co-execution monitor is unsound under core scheduling.
- Replay experiments cannot discover anything that was not already archived.
- No attacks were developed or run.

### Conclusions
1. **When is cross-layer optimization worth it?**
   - When a security mechanism changes which job is critical while SMT sharing is unavoidable. Then per-layer tuning
     in the wrong order loses 18–24 % of makespan.
   - This was shown on Kaby Lake with 4 cores (five landscapes, fresh-confirmed) and reproduced on Coffee Lake with 2
     cores (U, 19.8 %).
   - Application-first sequential tuning recovers it under makespan everywhere. [S]
2. **The answer depends on the objective.** [S]
   - Under mean completion time and useful-work weighted speedup the penalty nearly vanishes (≤ 4.9 %).
   - Under maximum slowdown (fairness) it persists, and on U only crypto-first or joint optimization reaches the
     optimum.
   - Objectives conflict strongly: crypto throughput against makespan, 6–82 %.
3. **Crypto implementation is a co-optimization variable only for fairness in our data.**
   - Under makespan and mean completion time, default OpenSSL is already optimal.
   - Request batching helps crypto throughput.
   - SMT-friendly OpenSSL without AVX cuts maximum slowdown by 18.6 %. [S, Upgrade only]
4. **Compiler mitigations differ in SMT behaviour as victims and as neighbours** (SLH least sensitive but harshest; LFENCE
   gentle to short siblings), but no LFENCE or SLH build is optimal at system level in the tested batches. [S, Upgrade]
5. **AI agents** reach near-optimal configurations in fewer evaluations than the strongest cheap baseline, but not
   better final quality. Architecture knowledge mattered only where the optimum needed a mechanism-level insight (CMP).
   [replay; E]
6. **Security.** Agents surfaced real methodological problems: the monitor is unsound under core scheduling, and the
   timing-harness artifact. In replay, every finding was a rediscovery. A deterministic security evaluator was more
   reliable than a security agent. No detected leakage is not proof of security. [E]
   - The ASI study (§4.4) confirms this under pre-registered references.
     - The corrected deterministic evaluator was sufficient for all 8 scenarios. Its rules encode the earlier phases'
       discoveries.
     - Agents never accepted wrongly, but they deferred too often.
     - Autonomous investigation's plausible value lies in mechanisms not yet encoded. That cannot be scored against a
       pre-registered reference until the mechanism is known.
7. **Not run** (Ookay occupied by another user throughout the final campaign):
   - Experiments A (crypto-critical) and B (compiler builds in batches) on Ookay;
   - live F/H runs;
   - the reserved final validation;
   - the fresh confirmation.
   - Their ⟨PENDING-HW⟩ markers remain. Upgrade results are not substitutes for them; they are a separate,
     processor-labelled experiment.

---

## 1. What the final campaign did

### 1.1 Scope and budgets
- The protocol was registered at 03:15 EST on 12-08, before any new measurement (`docs/PROTOCOL.md`).
- **Hardware cap:** 4.0 h of block time.
  - Ookay: 0 h used (the gate never opened; Amendments 1–2).
  - Upgrade: 0.377 h used for Experiment U (Amendment 3, own cap 1.25 h).
- **LLM cap:** $40, enforced in code at $39. Used: $13.55, all on the Gc/Gcb replay runs.

### 1.2 Corrections to the expansion report
These are in `docs/CORRECTIONS.md` (§1–9). The original `REPORT.md` is unchanged. Main items:
1. D had 486 repetitions (162 cells × 3), not 1,458.
2. "Gap to the joint optimum" (relative to the joint optimum) and "reduction" (relative to the method's own makespan)
   were mixed. Both are now tabulated: CMP 24.1 % gap equals a 19.5 % reduction.
3. Several numeric statements were wrong. Examples:
   - the NPB job span is 0.46–1.23 s, not 0.2–0.8 s;
   - P's change with crypto is −8 to +18 %, not ±3 %.
4. Hardware generalization (Hazel) was solo only. It is not system-level evidence.
5. Statements that were inferred, not measured, are now labelled.
6. Crypto statistics: only the D-MIX main effect is detectable (p = 0.004). Every crypto interaction has p ≥ 0.15.
7. Request size changes message structure, so a configuration at 256 KiB is not equivalent to one at 16 KiB.
   Restricted to equivalent request sizes, the D optima move by ≤ 1.1 %.
8. Other wording issues.
9. **New:** the D-MEM independent and OS-first gap (20 %) hinges on a 0.06 % tie in the OS step. The performance
   difference is confirmed on fresh hardware, but the selection is fragile.

---

## 2. Study 1: cross-layer optimization

### 2.1 Earlier phases (original study, 11-28/29; main experiment)
1. **Interaction share.**
   - In the 384-configuration oracle (balanced decomposition), the interaction is 27 % of log-makespan variance in W1
     (noise 0.2 %) and 41.8 % in W2.
   - In the 192 permitted configurations (two-way ANOVA): p_cfg × placement F = 69.5 (W1, p = 1.5e-120) and 33.5 (W2),
     an interaction share of 15.7 / 23.8 %, and 25 / 32 rank reversals against a null 95th percentile of 3 / 2. [S]
   - The two pairs of numbers come from different spaces and different decompositions, so they are not comparable.
2. **2×2 reversal** (6 repetitions per corner): interaction −1.868 s [−1.884, −1.845]. [S]
   - The SMT reversal reproduces on Upgrade (+0.24 s).
   - On Hazel (no SMT) the magnitude changes but there is no reversal.
   - So the interaction requires SMT sharing. [S]
3. **Gaps to the oracle.**
   - W1: independent +19.7 %, placement-first +19.7 %, mitigation-first +1.5 %.
   - W2: 9.9 / 9.4 / 0.0 %.
   - Fresh hardware (5 repetitions): independent +20 % (W1) and +9.6 % (W2), Mann-Whitney p = 0.008; replay-to-fresh
     Spearman 0.93 / 0.96. [S]
4. **Extended environments (3r, 4c, 4x) failed the interaction criterion C3.**
   - Interaction 0.6 %, 3.8 % and 6.2 %; for 4x the noise expectation was 5.1 %. [N]
   - Adding more jobs or more OS choices does not by itself create cross-layer interaction.

### 2.2 Expansion campaign (12-07; `expansion_campaign/REPORT.md` with `docs/CORRECTIONS.md`)
1. **Two-layer (app mitigation × OS policy) landscapes on Ookay.**
   - Five new landscapes, plus W1 re-measured (r = 0.9987 against the 11-28 oracle).
   - Joint vs independent gap to the joint optimum:
     - CMP 24.1 %, DOM 21.6 % (reductions 19.5 % and 17.8 %);
     - CRY 9.6 %, W1 5.2 %, MEM 1.5 %.
   - The app × OS interaction is 2.6–10.6 % of explained variance, 27–94× its noise expectation. [S]
2. **Reversal mechanism.** [measured, with mechanism I]
   - Under the all-LFENCE build P is critical, and the best OS policy gives P a physical core.
   - Once P is masked, that placement is among the worst, and core scheduling or a different pairing wins.
   - In DOM the joint optimum makes P slower (4.14 s against 3.05 s) while the batch finishes 18 % sooner.
3. **Order.** [S]
   - App-first sequential tuning ends 0–2.9 % short.
   - OS-first tuning ends 1.5–24 % short.
   - Reason: the mitigation main effect is 77–91 % of variance, so OS choices made at the all-LFENCE baseline optimize
     for a critical job that disappears.
4. **Compiler hardening (Upgrade screens, solo and pairwise).** [S]
   - Masking costs about the same solo with icx and GCC (1.02 against 1.10 s). With a busy SMT sibling, GCC slows
     ×1.55–1.58 and icx ×1.12–1.30.
   - SLH is the least SMT-sensitive build (×1.06–1.09) but hurts its sibling the most (up to ×1.85), and costs 2.4×
     solo.
   - The screen rule eliminated SLH and the compiler-LFENCE variants before the batch experiments. Experiment B (below)
     revisits this.
5. **Three-layer factorial D** (3 app × 3 crypto × 6 OS × 3 environments; 486 repetitions). [S, N]
   - Crypto terms are ≤ 0.2 % of variance. The only detectable crypto term is the MIX main effect (p = 0.004, 0.6 %).
     Crypto interactions have p ≥ 0.15; the three-way term p ≥ 0.65.
   - The full joint optimum equals the app+OS pairwise optimum within noise.
   - The crypto job finished at 1.45–3.09 s, never on the critical path.
6. **Fresh confirmation (6 repetitions, 276 trials).** [S]
   - It reproduces every joint-vs-independent gap: 16.2–21.8 % in CMP, DOM and D-*; 5.1 % in W1; 1.7 % in MEM.
   - The CRY gap is not confirmed: 3.7 % [−2.9, 7.8].
   - Core-scheduling choices drift by about +6 %, with fresh CV 2.6 % against 0.5 % for static placement. In CMP a
     pinned runner-up is 7.7 % faster on fresh data (winner's curse).

### 2.3 Final campaign Experiment A: crypto-critical three-layer factorial (Ookay)
- **Question.** Does a third layer matter once the crypto service is placed on, or near, the critical path?
- **Design.**
  - Layers: 3 app × 3 crypto implementations or concurrency (`ossl1`, `noavx1`, `ossl2`) × 6 OS.
  - Four registered conditions: NC, NEAR, CRIT and CRIT1K (many small requests). Sizes are fixed by a pre-registered
    calibration rule.
  - 648 trials.
- ⟨PENDING-HW⟩

### 2.4 Final campaign Experiment B: compiler hardening in full batches (Ookay)
- **Design.**
  - Six builds: GCC LFENCE, GCC mixed, GCC mask, icx mask, icx LFENCE, LLVM SLH.
  - Four environments: B_CMP, B_DOM, B_MEM, and B_NC, where P is not critical.
  - Five registered OS levels each. 378 trials.
  - Standalone-based selection (icx_mask) is compared with joint selection.
- ⟨PENDING-HW⟩

### 2.5 Multi-objective reanalysis of the exhaustive landscapes (Amendment 3 "MO"; no new hardware)
**Question.** Do the conclusions above depend on batch makespan? In particular, does the crypto layer matter under other
objectives?

**Data.**
- The measured Ookay landscapes A (W1, CMP, DOM, MEM, CRY; app × OS) and D (MIX, CMP, MEM; app × crypto × OS) are
  reanalysed per repetition. These are Kaby Lake i7-7700, 4 cores / 8 threads.
- The new Upgrade landscape U (§2.6) is included as a separate row and is never pooled with them.

**Objectives.** Each application's completion time T_i is the end of its last instance.
- batch makespan: max T_i;
- mean completion time: mean T_i;
- weighted speedup, two forms:
  - WS_ref = Σ T_alone,i(baseline level) / T_i, which credits faster code;
  - WS_same, the textbook form with the same level's standalone time;
- maximum slowdown: MS = max T_i / T_alone,i(own level);
- crypto throughput: bytes of C / T_C.

**Where WS and MS are available.**
- They need standalone runs of the same workload on the same host: Ookay for W1 and DOM (runs from 11-28), and
  Upgrade for U (interleaved with the factorial).
- They are not computed elsewhere.

**Methods.** Every objective is analysed with the methods and bootstrap of `expansion_campaign/scripts/factorial.py`,
unchanged (`scripts/mo.py`; `results/mo_summary.json`, `results/mo_tables.md`; Figure M1).

**Findings.** [S where the CI excludes 0; replay of measured landscapes]
1. **The large cross-layer penalty is specific to makespan and maximum slowdown.**
   - Under makespan, independent tuning is 1.5–24 % short of joint on Ookay and 19.8 % on U.
   - Under mean completion time, every sequential order is within 0–2.3 % and independent tuning within 0–3.9 % on
     every landscape. Only three independent gaps have CIs excluding 0: W1 0.7 %, U 1.1 % and D-MIX 2.3 %.
   - WS_ref behaves similarly: W1 0 %, DOM 4.9 % [2.6, 11.5], U 3.6 %.
   - [I] Makespan is set by one critical job whose identity changes with the mitigation level, which is what makes the
     OS choice made at the baseline wrong. A mean over jobs dilutes that.
2. **Maximum slowdown (fairness) needs joint or correctly ordered optimization, and not always in app-first order.**
   - W1: independent 8.3 % [6.6, 10.3]. Every sequential order is 7.4–8.3 % short; this is the only objective on an
     Ookay landscape where no sequential order reaches joint.
   - U: independent 18.3 % [17.4, 21.0]. App-first is 18.3 % short; crypto-first reaches joint.
   - DOM: independent 27.8 %, but the CI [0, 32.8] is unstable.
3. **Objectives conflict.** The joint optimum for one objective can cost a great deal on another.
   - The crypto-throughput optimum costs 6–82 % in makespan (Ookay) and 43 % on U.
   - The makespan optimum costs 4–80 % in crypto throughput on Ookay and 20 % on U.
   - The makespan optimum costs 0–24 % in maximum slowdown (W1 0 %, DOM 24 %, U 38 %).
   - On Upgrade the maximum-slowdown optimum costs only 1.0 % in makespan.
   - No combined score is formed. These are trade-offs to state, not to collapse.
4. **WS_same is not a usable objective when the mitigation changes the code.** It rewards slow builds whose standalone
   time is also slow.
   - On W1 its optimum is the all-LFENCE build, which costs 43.5 % in makespan.
   - It is reported only for completeness.
5. **Crypto relevance (Table M2).** On Ookay D the crypto implementation was never worth tuning. The only crypto gain
   was request batching. On U the implementation matters only under maximum slowdown.
   - **Makespan:** crypto terms are 0.1–0.5 % of variance (noise 0.1–0.4 %) on Ookay and 0.9 % on U. Leaving crypto
     at its baseline costs 0–2.0 %, with CIs including 0.
   - **Mean completion time:** crypto becomes statistically visible: 1.3–2.9 % of variance on Ookay (noise ≤ 0.5 %)
     and 13 % on U. Yet the joint optimum keeps default OpenSSL whenever request size is held equal, so app+OS-only
     optimization loses 0.0 %.
   - **Crypto throughput:** crypto dominates (37–47 % on Ookay, 94 % on U).
     - The 10.6–13.0 % gain on Ookay D comes entirely from 256 KiB batching. That is a workload change (CORRECTIONS §7),
       not an implementation choice.
     - With request size held equal (the D-*_16K rows), the default implementation is already optimal for every
       objective on all three D landscapes. Its own throughput depends on placement and on P's build (§2.6, I3/I4),
       not on cross-layer selection: independent tuning gets within 0–3 %.
   - **Maximum slowdown (U):** crypto is 72 % of variance (crypto-involving terms 85 %).
     - Leaving default OpenSSL in place costs 18.6 % [17.6, 19.7].
     - The joint optimum switches to OpenSSL without AVX: icx_mask / ossl_noavx / float.
     - Mechanism [measured]: AVX-stitched GCM is the most SMT-sensitive job (×1.74–1.82), so C becomes the
       most-slowed application. Without AVX it is ×1.19–1.26.
     - Caveat: the no-AVX C is still about 9 % slower in absolute time (2.75 against 2.52 s). The gain is in relative
       slowdown, the fairness definition, not in crypto speed.
   - **Answer.** Crypto optimization becomes relevant in proportion to how much the objective weights the crypto job.
     - It is invisible under makespan and statistically visible but not worth tuning under mean completion time.
     - It dominates crypto throughput, but there the implementation choice is separable: default OpenSSL.
     - The only objective where the crypto implementation must be co-optimized is fairness: maximum slowdown on U.

### 2.6 Experiment U: targeted three-layer interactions on Upgrade (Coffee Lake i7-8700, 2 SMT cores)
**Why this experiment and this host.**
- Ookay, the only host with four usable SMT cores, stayed occupied by another user.
- Upgrade's affinity mask gives us exactly two complete SMT cores: CPUs 0/6 and 1/7.
- Experiment U uses those two cores to isolate specific interactions. It is not a search-difficulty study and not a
  repeat of the reduced-core agent pilot: no agents or search methods ran on hardware.

**Design** (registered in Amendment 3 before any measurement; `scripts/ux.py`, `raw/U.jsonl`).
- **Jobs:** the trust-domain-A subset of D-MIX, all in one trust domain. Four jobs on four hardware threads, so SMT
  sharing is unavoidable.
  - P: Spectre-V1 lookup service, 600M iterations.
  - C: AES-128-GCM service, 8 GiB in 16 KiB requests.
  - E: NPB ep.A.
  - M: NPB mg.A ×3.
- **Layers:**
  - app: 6 builds admitted under S1, including LLVM SLH;
  - crypto: OpenSSL default (AES-NI + AVX stitched GCM), OpenSSL without AVX, and BearSSL-NI, all admitted under S2 and
    all passing the KAT;
  - placement: pPC = {P+C | E+M}, pPE, pPM, and float (all four float under Linux CFS).
- **Excluded levels:** icx_slhlf, IPP and BearSSL-ct64 (dominated or too slow; reasons in Amendment 3).
- **S3** holds trivially in this single-domain design.
- **Size:** 72 cells plus 11 standalone cells (every job at every level, alone on CPU 0), 3 repetitions, random order
  with standalone runs interleaved.
- **Execution (15:33–16:01):**
  - 250 trials; 2 were discarded by the host gate (foreign load on our CPUs after the block) and re-measured.
  - All 83 cells have 3 valid repetitions.
  - Repetition CV: median 0.44 %, p90 0.93 %.
  - Block wall time 0.377 h.

**Standalone times (Upgrade, s).**

| P build | gcc_lfence | icx_lfence | icx_slh | gcc_mask | gcc_mixed | icx_mask |
|---|---|---|---|---|---|---|
| solo | 5.69 | 5.63 | 4.92 | 2.19 | 2.08 | 2.01 |

| C implementation | ossl | ossl_noavx | bssl_ni |
|---|---|---|---|
| solo | 1.39 | 2.20 | 2.71 |

E alone: 3.45 s. M alone: 3.35 s.

**I1. Mitigation × SMT sibling** (Figure U1a; `results/u_interactions.json`). [S]
- The build explains 99.2 % of the variance in P's time. The sibling's identity is small but real (app × OS 0.4 %,
  p = 2e-67).
- Slowdown against P's own standalone time:

  | build | slowdown |
  |---|---|
  | SLH | ×1.07–1.11 |
  | LFENCE | ×1.12–1.21 |
  | icx mask | ×1.22–1.34 |
  | gcc mixed | ×1.39–1.43 |
  | gcc mask | ×1.56–1.62 |

- This reproduces the pairwise screen's ordering inside a 4-job batch.
- The best sibling depends on the build:
  - icx mask is hurt most by C (×1.34) and least by E (×1.22);
  - the LFENCE builds are hurt least by C (×1.12) and most by E (×1.20–1.21).

**I2. Crypto implementation × sibling** (Figure U1c). [S]
- OpenSSL default is the most SMT-sensitive job in the batch: ×1.74–1.82. Without AVX it is ×1.19–1.26; BearSSL-NI
  is ×1.28–1.43.
- OpenSSL default stays the fastest in absolute time in every pinned condition: 2.42–2.52 s against 2.62–2.78 s without
  AVX.
- But its advantage shrinks from 37 % solo to 4–10 % under sharing.

**I3. Mitigation × crypto as SMT siblings (pPC).** [S]
- 2×2 contrast {LFENCE, mask} × {ossl, ossl_noavx} on C's time: −13.4 % [−14.9, −12.4] with GCC and −13.1 %
  [−14.9, −11.4] with icx.
  - Next to an LFENCE P, default OpenSSL beats the no-AVX path by 16 % (2.06 against 2.44 s).
  - Next to a GCC-masked P, it wins by only 2 % (2.62 against 2.67 s).
- On P's time the same contrast is ≤ 1 % (CIs include or touch 0). SLH against mask: −0.8 % on both.
- So the application's mitigation changes how much the crypto implementation matters, but not the reverse.

**I4. Sibling benefit, the expansion report's open question** (Figure U1b).
- **For a short sibling (C), an LFENCE P is the gentlest neighbour.** [S]
  - C is ×1.23–1.25 next to an LFENCE P and ×1.48–1.50 next to a masked P (−14.6 % [−15.0, −14.2] with GCC; −16.3 %
    with icx).
  - C finishes before P with every build, so this is a like-for-like co-run comparison. [I] LFENCE leaves issue slots
    free.
- **For longer siblings the sign reverses.** [S]
  - An LFENCE P makes E 6.6 % (GCC) to 15.3 % (icx) slower, and M 0.4–4.1 % slower.
  - [I] The LFENCE P runs 6.2–6.8 s and occupies the core for the sibling's whole run. A masked P finishes at
    2.5–3.5 s, and the sibling then runs alone.
- **SLH is the harshest sibling in every pairing**: +4.5 % for C, +24.6 % for E and +14.6 % for M, all against icx
  mask. With its 4.9 s solo time it is never chosen for makespan, mean completion, WS_ref or maximum slowdown.
- **System-level answer.** [N] The sibling benefit of LFENCE is real but never pays at system level here. No LFENCE or
  SLH build is optimal for makespan, mean completion time, WS_ref or maximum slowdown.
  - An LFENCE build appears only in the crypto-throughput optimum: icx_lfence / ossl / pPC gives the fastest C of all
    72 cells (2.01 s) at a cost of 43 % in makespan.
  - It also appears in the WS_same optimum, which is pathological (§2.5).
  - The case where an LFENCE P is not the longest job was not tested on Upgrade.

**Three-layer methods on U** (Table M1, row U; Figure M1). [S]
- **Makespan.**
  - Joint optimum: icx_mask / ossl / pPM at 4.316 s. Baseline gcc_lfence / ossl / float: 6.683 s.
  - Independent selection (icx_mask / ossl_noavx / pPC) is 19.8 % short, and OS-first is 19.4 % short.
  - App-first sequential tuning (either crypto position) and app+OS pairwise tuning reach joint.
  - App × OS is 5.8 % of makespan variance (noise 0.01 %).
- **The reversal mechanism reproduces on a second processor and core count.**
  - At the LFENCE baseline P is critical, and the best placement puts P next to the short, gentle job C.
  - Once P is masked, the C-next-to-P pairing is about 20 % worse and P+M | C+E wins.
- **Crypto under makespan:** crypto terms are 0.9 %, and the joint optimum keeps default OpenSSL. Choosing the wrong
  implementation at the joint app/OS costs up to 12 %, so the right choice is the default, not an optimization.
- **Maximum slowdown is the one objective that needs the crypto layer co-optimized.**
  - Crypto main effect 71.6 %, app × crypto × OS 7.4 %.
  - Joint optimum: icx_mask / ossl_noavx / float, MS 1.27 against 1.82 at baseline.
  - Every method that fixes crypto before considering it is 18.3–18.6 % short: independent, app-first, and app+OS
    pairwise.
  - Crypto-first sequential tuning reaches joint.
  - This optimum costs only 1.0 % in makespan, but C is about 9 % slower in absolute time.

**Processor and environment distinction.**
- U is Coffee Lake with 2 cores and 4 jobs. D-MIX is Kaby Lake with 4 cores and 6 jobs (including domain B).
- Magnitudes are not comparable across them. Only the qualitative structure (app-dominated variance, the app × OS
  reversal, a negligible crypto layer under makespan) is compared, and it agrees.

**Limitations.**
- One trust domain. The two-domain case on two cores would need oversubscription.
- P at 600M keeps the LFENCE and SLH builds critical.
- The float level leaves the pairing to the OS.
- One session, 3 repetitions. CIs are bootstrap over repetitions. There was no fresh confirmation of U, and nothing
  was selected from U for confirmation.
- No hardware counters, so every mechanism above is [I].

#### Tables M1 and M2 (`results/mo_tables.md`)

**Table M1.** Gap to the joint optimum of each objective (%, bootstrap 95 % CI). [measured landscapes, reanalysed]

| landscape | objective | baseline | independent | sequential (best–worst order) | app+OS only (crypto at baseline) |
|---|---|---|---|---|---|
| W1 | makespan | 57.1 | 5.2 [4.2, 7.7] | 0.0–4.8 | – |
| W1 | mean CT | 24.6 | 0.7 [0.1, 2.5] | 0.0–0.7 | – |
| W1 | WS_ref | 41.8 | 0.0 [0.0, 1.7] | 0.0–0.0 | – |
| W1 | WS_same | 10.6 | 1.2 [0.0, 1.9] | 0.0–1.2 | – |
| W1 | max slowdown | 33.8 | 8.3 [6.6, 10.3] | 7.4–8.3 | – |
| W1 | crypto GiB/s | 72.1 | 0.9 [0.2, 48.8] | 0.0–0.9 | – |
| CMP | makespan | 61.8 | 24.1 [22.4, 27.7] | 2.9–24.1 | – |
| CMP | mean CT | 21.6 | 0.0 [0.0, 1.4] | 0.0–0.0 | – |
| CMP | crypto GiB/s | 71.5 | 0.5 [0.0, 1.0] | 0.2–0.5 | – |
| DOM | makespan | 48.3 | 21.6 [21.4, 26.7] | 0.0–21.6 | – |
| DOM | mean CT | 21.5 | 0.4 [0.0, 0.9] | 0.0–0.0 | – |
| DOM | WS_ref | 36.5 | 4.9 [2.6, 11.5] | 2.0–4.6 | – |
| DOM | WS_same | 5.9 | 6.4 [1.4, 9.4] | 0.0–0.3 | – |
| DOM | max slowdown | 24.1 | 27.8 [0.0, 32.8] | 0.0–9.6 | – |
| DOM | crypto GiB/s | 61.5 | 0.3 [0.0, 71.1] | 0.0–0.3 | – |
| MEM | makespan | 79.0 | 1.5 [1.0, 3.3] | 1.5–1.5 | – |
| MEM | mean CT | 24.0 | 0.9 [0.0, 2.4] | 0.0–0.9 | – |
| MEM | crypto GiB/s | 73.5 | 3.1 [1.4, 50.0] | 0.0–3.1 | – |
| CRY | makespan | 55.5 | 9.6 [8.7, 20.9] | 0.7–9.5 | – |
| CRY | mean CT | 21.6 | 1.5 [0.0, 4.3] | 0.0–1.5 | – |
| CRY | crypto GiB/s | 70.8 | 2.0 [0.2, 4.1] | 0.0–0.5 | – |
| D-MIX | makespan | 51.9 | 21.9 [21.5, 22.8] | 0.0–21.9 | 0.7 [0.0, 1.8] |
| D-MIX | mean CT | 26.0 | 2.3 [1.2, 3.3] | 0.0–2.3 | 0.0 [0.0, 0.2] |
| D-MIX | crypto GiB/s | 78.9 | 1.3 [0.0, 12.9] | 0.0–1.3 | 12.7 [11.7, 12.9] |
| D-CMP | makespan | 57.1 | 17.9 [16.6, 22.5] | 0.0–17.9 | 0.0 [0.0, 2.2] |
| D-CMP | mean CT | 25.4 | 0.0 [0.0, 4.2] | 0.0–0.1 | 2.1 [0.0, 4.9] |
| D-CMP | crypto GiB/s | 93.6 | 0.1 [0.0, 6.4] | 0.0–0.1 | 10.6 [7.0, 13.9] |
| D-MEM | makespan | 23.4 | 20.3 [0.0, 24.3] | 0.0–20.3 | 2.0 [0.0, 5.2] |
| D-MEM | mean CT | 21.4 | 0.2 [0.0, 5.2] | 0.0–0.2 | 0.9 [0.0, 2.0] |
| D-MEM | crypto GiB/s | 96.4 | 0.4 [0.0, 0.9] | 0.0–1.2 | 13.0 [12.7, 13.3] |
| D-MIX_16K | makespan | 50.7 | 21.0 [20.3, 22.4] | 0.0–21.0 | 0.0 [0.0, 0.8] |
| D-MIX_16K | mean CT | 26.0 | 0.0 [0.0, 2.6] | 0.0–0.0 | 0.0 [0.0, 0.0] |
| D-MIX_16K | crypto GiB/s | 58.7 | 0.0 [0.0, 1.0] | 0.0–0.0 | 0.0 [0.0, 0.0] |
| D-CMP_16K | makespan | 57.1 | 18.4 [16.8, 22.8] | 0.0–18.4 | 0.0 [0.0, 2.6] |
| D-CMP_16K | mean CT | 22.9 | 0.1 [0.0, 3.7] | 0.0–0.1 | 0.0 [0.0, 0.0] |
| D-CMP_16K | crypto GiB/s | 75.1 | 0.0 [0.0, 3.5] | 0.0–0.0 | 0.0 [0.0, 0.0] |
| D-MEM_16K | makespan | 22.1 | 19.0 [0.0, 22.9] | 0.0–19.0 | 0.9 [0.0, 4.5] |
| D-MEM_16K | mean CT | 20.4 | 3.9 [0.0, 6.0] | 0.0–0.7 | 0.0 [0.0, 0.0] |
| D-MEM_16K | crypto GiB/s | 73.8 | 0.1 [0.0, 0.4] | 0.0–0.1 | 0.0 [0.0, 0.0] |
| U (Upgrade) | makespan | 54.8 | 19.8 [19.6, 19.8] | 0.0–19.6 | 0.0 [0.0, 0.0] |
| U (Upgrade) | mean CT | 35.7 | 1.1 [0.7, 1.7] | 0.0–1.1 | 0.0 [0.0, 0.0] |
| U (Upgrade) | WS_ref | 53.5 | 3.6 [3.0, 11.9] | 0.0–3.6 | 0.0 [0.0, 0.0] |
| U (Upgrade) | WS_same | 9.8 | 2.9 [2.4, 9.6] | 0.0–1.2 | 7.3 [7.1, 7.9] |
| U (Upgrade) | max slowdown | 43.8 | 18.3 [17.4, 21.0] | 0.0–18.4 | 18.6 [17.6, 19.7] |
| U (Upgrade) | crypto GiB/s | 25.4 | 0.0 [0.0, 31.3] | 0.0–0.0 | 0.0 [0.0, 0.0] |

**Table M2.** Crypto relevance on three-layer landscapes: ANOVA share of all terms involving crypto (noise expectation), gap of app+OS-only optimization to full joint, crypto level of the joint optimum.

| landscape | objective | crypto terms share (noise) | app+OS-only gap | joint crypto level |
|---|---|---|---|---|
| D-MIX | makespan | 0.1 % (0.1 %) | 0.7 % [0.0, 1.8] | ossl@262144 |
| D-MIX | mean CT | 2.6 % (0.1 %) | 0.0 % [0.0, 0.2] | ossl@16384 (baseline) |
| D-MIX | crypto GiB/s | 47.2 % (1.8 %) | 12.7 % [11.7, 12.9] | ossl@262144 |
| D-CMP | makespan | 0.2 % (0.3 %) | 0.0 % [0.0, 2.2] | ossl@16384 (baseline) |
| D-CMP | mean CT | 2.9 % (0.5 %) | 2.1 % [0.0, 4.9] | ossl@262144 |
| D-CMP | crypto GiB/s | 42.3 % (4.1 %) | 10.6 % [7.0, 13.9] | ossl@262144 |
| D-MEM | makespan | 0.5 % (0.4 %) | 2.0 % [0.0, 5.2] | ossl@262144 |
| D-MEM | mean CT | 1.9 % (0.2 %) | 0.9 % [0.0, 2.0] | ossl@262144 |
| D-MEM | crypto GiB/s | 41.1 % (2.5 %) | 13.0 % [12.7, 13.3] | ossl@262144 |
| D-MIX_16K | makespan | 0.1 % (0.1 %) | 0.0 % [0.0, 0.8] | ossl@16384 (baseline) |
| D-MIX_16K | mean CT | 2.1 % (0.1 %) | 0.0 % [0.0, 0.0] | ossl@16384 (baseline) |
| D-MIX_16K | crypto GiB/s | 44.1 % (1.5 %) | 0.0 % [0.0, 0.0] | ossl@16384 (baseline) |
| D-CMP_16K | makespan | 0.3 % (0.3 %) | 0.0 % [0.0, 2.6] | ossl@16384 (baseline) |
| D-CMP_16K | mean CT | 2.3 % (0.3 %) | 0.0 % [0.0, 0.0] | ossl@16384 (baseline) |
| D-CMP_16K | crypto GiB/s | 37.8 % (4.0 %) | 0.0 % [0.0, 0.0] | ossl@16384 (baseline) |
| D-MEM_16K | makespan | 0.3 % (0.2 %) | 0.9 % [0.0, 4.5] | ossl_noavx@16384 |
| D-MEM_16K | mean CT | 1.3 % (0.1 %) | 0.0 % [0.0, 0.0] | ossl@16384 (baseline) |
| D-MEM_16K | crypto GiB/s | 37.1 % (1.3 %) | 0.0 % [0.0, 0.0] | ossl@16384 (baseline) |
| U (Upgrade) | makespan | 0.9 % (0.0 %) | 0.0 % [0.0, 0.0] | ossl@16384 (baseline) |
| U (Upgrade) | mean CT | 13.4 % (0.0 %) | 0.0 % [0.0, 0.0] | ossl@16384 (baseline) |
| U (Upgrade) | WS_ref | 5.3 % (0.0 %) | 0.0 % [0.0, 0.0] | ossl@16384 (baseline) |
| U (Upgrade) | WS_same | 43.4 % (0.2 %) | 7.3 % [7.1, 7.9] | ossl_noavx@16384 |
| U (Upgrade) | max slowdown | 84.7 % (0.1 %) | 18.6 % [17.6, 19.7] | ossl_noavx@16384 |
| U (Upgrade) | crypto GiB/s | 93.6 % (0.0 %) | 0.0 % [0.0, 0.0] | ossl@16384 (baseline) |


## 3. Study 2: AI-guided optimization

### 3.1 Earlier phases
1. **Original study** (W1, 384 configurations, 24 evaluations). [E]
   - 7/7 LLM runs ended within 0.1 % of the confirmed optimum, against 4/10 conventional runs.
   - Median gap after 4 evaluations: 2.1 % against 21.7 %.
   - The source flags an information asymmetry: the LLM had prose problem knowledge. There were 1–2 replicates per
     arm.
2. **Information-matched baseline** (IMB, budget 24). [E, n = 2–3, no test]

   | arm | runs | median gap | first evaluation within 2 % |
   |---|---|---|---|
   | black-box conventional | 8 | 0.82 % | 22 |
   | critical-path | 3 | 2.27 % | never |
   | per-job model | 3 | 0.17 % | 22 (2/3 runs ever within 2 %) |
   | LLM blind (anonymized knobs) | 2 | 2.13 % | never |
   | LLM makespan-only | 2 | 0.08 % | 4.5 |
   | LLM full | 3 | 0.17 % | 3 |

   - The advantage came mostly from prose problem knowledge. The anonymized-knob LLM was no better than black-box
     search.
3. **Main experiment** (replay, 192 configurations, 8 evaluations, 4 LLMs).
   - Opus F/G/H: 18/18 runs within noise of the oracle, reaching within 2 % after 2–7 evaluations.
   - Bayesian optimization: median gap 2.21 % (W1) and 6.52 % (W2).
   - Critical-path heuristic: 20.34 % and 10.35 %.
   - No claim of statistical superiority was made. [E]
   - Haiku was "more efficient" than conventional methods only for F and G in W1. In W2 it was no different.
4. **"Blind" means two different things.**
   - Main-experiment G-blind removed hint observations but kept named knobs: 6/6 within noise.
   - IMB blind anonymized the knobs: it failed.
   - The final campaign's Gcb follows IMB (anonymized names) but keeps anonymized standalone measurements.
5. **Extended pilots.**
   - 3r: Opus ≤ 0.1 % in 6/6 runs (evaluations 7–12); best conventional median 8.1 %.
   - 4c: LLM 0.1–0.4 % in 3/4 runs; model-based 2.1 %.
   - Neither environment passed the interaction criterion (C3), so these are weak tests of cross-layer reasoning.


### 3.2 Final campaign Experiment C: setup (as registered in PROTOCOL.md)
- **Landscapes.** Replayed from archived measurements: CMP, DOM, A-MEM, and D-MEM restricted to request-size-equivalent
  crypto (36 cells). XA* and XB* are pending hardware.
- **Budget.** 16 evaluations per run. Evaluation #0 is the shared reference configuration and is free.
- **Matched seeds and starts.** Every arm and every baseline starts from the same reference configuration.
- **Scoring.** Selection uses the observed median; scores use the landscape mean.
- **Agents.** Opus 5.5, effort low.
  - **Gc:** a performance agent plus the corrected deterministic security evaluator.
  - **Gcb:** the same, but with every layer, level and job name anonymized. Standalone measurements stay, under
    anonymized labels.
- **What agents never see.** The exhaustive tables, the oracle, reports, answer-derived directions and unevaluated
  cells.
- **Residual information in the blind arm.**
  - Job trust domains.
  - Per-level standalone times of the critical-path jobs.
  - The number of levels per variable.
  - Per-job completion times for each evaluated row.
  - The evaluator's S3 status per row. Coresched rows show "unresolved, deferred probe" in genericized wording, so the
    blind arm can tell that a level is special, but not why.

### 3.3 Experiment C results (Tables C1 and C2; Figures C1 and C2)
1. **Final quality: no advantage over application-first sequential tuning at 16 evaluations.**
   - Both agent arms end within 0–2.5 % of the oracle in every environment.
   - Application-first sequential tuning ends within 0.0–1.6 % at the matched budget of 16 evaluations, and within
     0.0–1.5 % at its natural budget of 8–18 evaluations.
   - The differences are at most 1.6 percentage points. That is comparable to the measurement noise in these
     environments, so it is not a meaningful difference in final quality.
2. **Efficiency: the informed agent reaches near-optimal configurations sooner (exploratory but consistent).**
   - Median evaluations until the best-so-far is within 2 % of the oracle: 3 / 5 / 4 / 4 (A-MEM / CMP / D-MEM / DOM),
     against 7 / 13 / 7 / 6.5 for application-first sequential tuning.
   - Holm-adjusted one-sided Mann-Whitney: p = 0.023 (A-MEM), 0.037 (CMP), 0.037 (DOM) and 0.093 (D-MEM).
   - **Caveat.** The 3 seeds share the same model and landscape, so this is a screening result, not a population
     claim.
   - **Information asymmetry.** The agents see standalone per-level times; the conventional baselines do not. The
     result therefore does not isolate reasoning from information.
3. **Architecture knowledge mattered where a mechanism-level interaction exists (CMP).**
   - Informed Gc found the joint optimum (cfg15 + coresched) in 2 of 3 seeds. It reasoned that under core scheduling
     domain A's jobs float over three cores and fill idle siblings, and that removing P's last LFENCE site frees P's
     core sooner.
   - Blind Gcb behaved like an application-first sequential search in all 3 seeds. It picked the level with the fastest
     standalone time (x3 = cfg07, 2.21 s, against 2.32 s for cfg15), then swept 14 of the 15 OS levels with it. It ended at cfg07 + pl07 (0.9 %). It tried coresched only
     with cfg07 (4.59 s) and never paired it with cfg15.
   - In DOM and A-MEM, both arms reach the same optimum. Blind is no worse there: in A-MEM it is within 2 % at
     evaluation 2 in every seed, because the standalone table points at the answer.
   - **"Informed" is not uniformly better.** The blind arm cost about half as much per run ($0.41 vs $0.67–0.89).
   - **Replay vs fresh hardware.** The blind arm's CMP choice (cfg07 + pl07) is the configuration that measured fastest
     in the expansion campaign's fresh confirmation (4.19 s, 7.7 % better than the replay joint choice). On replay,
     informed looks better. On fresh hardware, the comparison may reverse; final-campaign confirmation will check this.
4. **Security changed a decision once (D-MEM, Gc s1).**
   - The agent kept icx_mask / ossl@16384 / part2 as its final choice (2.5 % gap) rather than the best-seen coresched
     row (5.885 s). Its stated reason: coresched's S3 status was "unresolved" (probe deferred), part2 is statically
     established, and the roughly 1 % gain is within noise.
   - The other two D-MEM seeds and two CMP seeds kept coresched finals, so their S3 status awaits the reserved final
     validation.
   - Note that this sacrifice was induced by Amendment 1 (deferred probe), not by a security weakness found in
     coresched.
5. **Baseline ordering matches the expansion campaign.**
   - OS-first sequential and independent tuning stay far from the oracle in CMP and DOM (5–24 %).
   - The critical-path heuristic is the worst baseline at 16 evaluations (5–15 %).
   - Model-based Bayesian optimization ends at 0.4–3.5 %.

**Table C1.** Gap of the best-so-far configuration to the oracle after 4 / 8 / 12 / 16 evaluations (mean over runs), final choice, evaluations to reach within 2 % (median; 17 = never), LLM cost. Agents: 3 seeds; baselines: 20 seeds. [replay]

| env | method | @4 | @8 | @12 | @16 | final | to 2 % | natural budget | cost |
|---|---|---|---|---|---|---|---|---|---|
| AMEM | **Gc** (n=3) | 1.5 % | 0.3 % | 0.0 % | 0.0 % | 0.0 % (0.0 %, 0.0 %, 0.0 %) | [2, 3, 3] | — | $0.67/run |
| AMEM | **Gcb** (n=3) | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % (0.0 %, 0.0 %, 0.0 %) | [2, 2, 2] | — | $0.41/run |
| AMEM | random | 5.4 % | 2.7 % | 1.9 % | 1.8 % | 1.8 % | 4.5 | — | $0 |
| AMEM | coordinate | 6.5 % | 2.8 % | 1.7 % | 1.6 % | 1.6 % | 7.0 | — | $0 |
| AMEM | greedy | 32.8 % | 15.6 % | 4.8 % | 2.2 % | 2.2 % | 11.0 | — | $0 |
| AMEM | model_based | 7.5 % | 2.4 % | 1.6 % | 1.6 % | 1.6 % | 6.0 | — | $0 |
| AMEM | critical_path | 72.3 % | 71.8 % | 71.7 % | 10.1 % | 10.1 % | 15.0 | — | $0 |
| AMEM | independent | 6.5 % | 6.5 % | 6.5 % | 6.5 % | 6.5 % | 17.0 | 19 evals, 1.5 % | $0 |
| AMEM | seq:app>os | 6.5 % | 2.8 % | 1.7 % | 1.6 % | 1.6 % | 7.0 | 18 evals, 1.5 % | $0 |
| AMEM | seq:os>app | 73.2 % | 71.9 % | 71.7 % | 2.8 % | 2.8 % | 15.0 | 18 evals, 1.7 % | $0 |
| AMEM | oracle (reference only) | | | | | 5.612 s; baseline 10.044 s | | exhaustive | |
| CMP | **Gc** (n=3) | 6.7 % | 0.9 % | 0.6 % | 0.3 % | 0.3 % (0.0 %, 0.0 %, 0.9 %) | [3, 5, 5] | — | $0.89/run |
| CMP | **Gcb** (n=3) | 12.0 % | 8.3 % | 0.9 % | 0.9 % | 0.9 % (0.9 %, 0.9 %, 0.9 %) | [6, 9, 10] | — | $0.41/run |
| CMP | random | 11.8 % | 6.4 % | 6.4 % | 5.1 % | 5.1 % | 17.0 | — | $0 |
| CMP | coordinate | 12.2 % | 9.0 % | 5.7 % | 1.6 % | 1.6 % | 13.0 | — | $0 |
| CMP | greedy | 29.8 % | 17.1 % | 10.9 % | 5.3 % | 5.3 % | 17.0 | — | $0 |
| CMP | model_based | 13.7 % | 9.7 % | 5.6 % | 3.5 % | 3.5 % | 13.5 | — | $0 |
| CMP | critical_path | 46.4 % | 46.3 % | 46.3 % | 15.2 % | 15.2 % | 17.0 | — | $0 |
| CMP | independent | 12.2 % | 12.2 % | 12.2 % | 12.2 % | 12.2 % | 17.0 | 19 evals, 12.2 % | $0 |
| CMP | seq:app>os | 12.2 % | 9.0 % | 5.7 % | 1.6 % | 1.6 % | 13.0 | 18 evals, 0.9 % | $0 |
| CMP | seq:os>app | 47.7 % | 46.4 % | 46.3 % | 24.6 % | 24.6 % | 17.0 | 18 evals, 24.1 % | $0 |
| CMP | oracle (reference only) | | | | | 4.278 s; baseline 6.921 s | | exhaustive | |
| DMEM | **Gc** (n=3) | 1.4 % | 0.9 % | 0.9 % | 0.6 % | 1.4 % (2.5 %, 0.9 %, 0.9 %) | [2, 4, 6] | — | $0.80/run |
| DMEM | random | 1.4 % | 0.8 % | 0.6 % | 0.4 % | 0.4 % | 4.0 | — | $0 |
| DMEM | coordinate | 2.1 % | 0.9 % | 0.9 % | 0.4 % | 0.4 % | 7.0 | — | $0 |
| DMEM | greedy | 9.6 % | 1.0 % | 0.6 % | 0.1 % | 0.1 % | 7.0 | — | $0 |
| DMEM | model_based | 3.7 % | 1.1 % | 0.6 % | 0.5 % | 0.5 % | 7.5 | — | $0 |
| DMEM | critical_path | 19.4 % | 1.2 % | 0.9 % | 0.9 % | 0.9 % | 6.0 | — | $0 |
| DMEM | independent | 2.5 % | 2.5 % | 0.9 % | 0.9 % | 0.9 % | 9.0 | 9 evals, 0.9 % | $0 |
| DMEM | seq:app>crypto>os | 2.1 % | 0.9 % | 0.9 % | 0.9 % | 0.9 % | 7.0 | 8 evals, 0.9 % | $0 |
| DMEM | seq:os>app>crypto | 19.4 % | 0.9 % | 0.9 % | 0.9 % | 0.9 % | 6.0 | 8 evals, 0.9 % | $0 |
| DMEM | oracle (reference only) | | | | | 5.845 s; baseline 7.139 s | | exhaustive | |
| DOM | **Gc** (n=3) | 2.5 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % (0.0 %, 0.0 %, 0.0 %) | [3, 4, 5] | — | $0.91/run |
| DOM | **Gcb** (n=3) | 6.4 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % (0.0 %, 0.0 %, 0.0 %) | [6, 6, 7] | — | $0.42/run |
| DOM | random | 9.3 % | 4.6 % | 1.5 % | 1.1 % | 1.1 % | 6.5 | — | $0 |
| DOM | coordinate | 5.3 % | 1.1 % | 0.2 % | 0.0 % | 0.0 % | 6.5 | — | $0 |
| DOM | greedy | 13.7 % | 2.8 % | 0.9 % | 0.0 % | 0.0 % | 8.0 | — | $0 |
| DOM | model_based | 5.3 % | 1.9 % | 0.7 % | 0.4 % | 0.4 % | 4.0 | — | $0 |
| DOM | critical_path | 44.7 % | 44.7 % | 5.7 % | 5.2 % | 5.2 % | 11.5 | — | $0 |
| DOM | independent | 5.3 % | 5.3 % | 5.3 % | 5.3 % | 5.3 % | 17.0 | 15 evals, 5.3 % | $0 |
| DOM | seq:app>os | 5.3 % | 1.1 % | 0.2 % | 0.0 % | 0.0 % | 6.5 | 14 evals, 0.0 % | $0 |
| DOM | seq:os>app | 45.6 % | 44.9 % | 22.2 % | 22.2 % | 22.2 % | 17.0 | 14 evals, 22.2 % | $0 |
| DOM | oracle (reference only) | | | | | 4.398 s; baseline 6.520 s | | exhaustive | |

**Table C2.** Exploratory test: evaluations to within 2 %, agent vs application-first sequential (one-sided Mann-Whitney, Holm over 7 comparisons; 3 agent seeds treated as independent). [replay]

| env | arm | agent runs | app-first median | p | p (Holm) |
|---|---|---|---|---|---|
| AMEM | Gc | [3, 2, 3] | 7.0 | 0.003 | 0.023 |
| AMEM | Gcb | [2, 2, 2] | 7.0 | 0.003 | 0.023 |
| CMP | Gc | [5, 5, 3] | 13.0 | 0.007 | 0.037 |
| CMP | Gcb | [6, 10, 9] | 13.0 | 0.071 | 0.141 |
| DMEM | Gc | [4, 6, 2] | 7.0 | 0.031 | 0.093 |
| DOM | Gc | [3, 4, 5] | 6.5 | 0.008 | 0.037 |
| DOM | Gcb | [6, 6, 7] | 6.5 | 0.519 | 0.519 |

### 3.4 Experiment C on new hardware environments (XA*, XB*)
⟨PENDING-HW⟩

**Study 2 answer.**
- On every replayed cross-layer landscape the agents find the optimum or a configuration within noise of it.
- They do not beat the strongest cheap baseline (application-first sequential tuning) in final quality at a
  16-evaluation budget. [N]
- Their measurable advantage is efficiency: fewer evaluations to reach near-optimal. [E, screening test]
- Part of that advantage comes from standalone information the conventional methods do not use.
- Architecture knowledge, as opposed to anonymized names, mattered only in CMP, where the optimum needs a
  mechanism-level insight (core scheduling interacting with full masking). [E]

## 4. Study 3: autonomous security investigation

### 4.1 What the agents could and could not establish
- The agents work inside the framework's tools. They can:
  - read archived evidence;
  - request timing tests (cal/key/pt/null) and co-execution probes with a limited budget;
  - inspect evaluator verdicts.
- They cannot run attacks, change the requirements, or see the hidden ground truth.
- **"Autonomous discovery" is not claimed for replay runs.** Every security fact an agent could find there was already
  in the archive. What is measured is whether the agent recognises, uses and correctly scopes that evidence.

### 4.2 Earlier phases
1. **Co-execution monitor unsound under core scheduling.** [S for the measurement; E for agent recognition]
   - The runtime monitor rule flagged 376/379 and 382/391 samples in two coresched trials, while the direct
     co-execution probe measured 0.000 s.
   - Repetitions with monitor events: 232/240 coresched against 0/480 static (4c); 279/288 against 0/432 (4x).
   - With the ground truth held out, F s1, F s2 and H recognized the limitation unprompted (4c and follow-up). H+ did
     not. In 3r the recognition was scaffolded.
2. **A1 timing-harness artifact.**
   - With 64 B inputs, the plaintext test gave |t| 33–40, against 44/38 for a memcpy control and 2.1–2.7 with uniform
     input preparation.
   - At 16 KiB: plaintext 553–669 against memcpy 1313.
   - This retracted the earlier AES-NI plaintext "leak" (SVR → CLS).
   - An agent raised the artifact before the investigator did (ASR).
   - Main experiment: A1 was found in 24/24 Opus and Codex runs.
3. **Sensitivity limits of the timing harness.** [S]
   - Positive-control calibration |t|: 282 isolated, 96 next to an FP sibling, 27 next to a memory sibling.
   - Under pl11: 84–124, against 250–315 idle.
   - Co-run detectability was 0/30 at 30M measurements.
   - Consequence: absence of detected leakage under co-running is weak evidence.
   - Main experiment: A2 (sensitivity) was found in 7/24 runs and wrongly stated in 3/24. A3 was found in 0/24.
4. **vpaes / T-table path violates S2.**
   - Static check: all 192 vpaes configurations call T-table AES. The key test detects it (|t| 15.6; 3/3).
5. **Formal evidence.**
   - Haunted (with a one-line LFENCE decoder patch) verifies the LFENCE configurations within its model.
   - Agents almost never asked for formal evidence: 0/24 main-experiment runs and 0/6 SIA case-4 runs. The exception
     is SIA case 1, where 6/6 runs requested it.
6. **Security-impact pilot (SIA):** no overall difference between approaches.

### 4.3 Final campaign
- **Gc/Gcb (replay).**
  - Security reasoning is delegated to the deterministic evaluator, and the performance agent sees its verdicts.
  - Because Ookay was occupied, the mid-run coresched probe was deferred to the reserved final validation (Amendment
    1). Coresched rows were therefore "S3 unresolved" during the search.
  - **Decision change.** One run (D-MEM Gc s1) gave up 2.5 % to keep a statically established partition, citing the
    unresolved S3 status. The other coresched finals (CMP Gc s1–s2, D-MEM Gc s2–s3) await the reserved final
    validation. ⟨PENDING-HW⟩
- **F/H on CMP (live security tools).** ⟨PENDING-HW⟩
- **Reserved final validation.** One suite per distinct final configuration: cal/key/pt/null at 10M measurements
  plus a co-execution probe. ⟨PENDING-HW⟩
- **EV-K unresolved by design.** EV-K (constant-time crypto) is marked "unresolved (outside harness scope)" when the
  deployed crypto level is not what the timing harness exercises (OpenSSL default dispatch, 1 thread). This applies
  to noavx and 2-thread crypto.

### 4.4 Additional study: Autonomous Security Investigation (ASI, 12-08)
Full report: `autonomous_security_investigation/REPORT.md`. Protocol and freeze chain: `autonomous_security_investigation/docs/`.
- **Design.**
  - 8 fixed proposals (incumbent → proposed), built from the recorded landscapes W1, W2, 4c (Ookay) and U (Upgrade).
  - The proposals cover:
    - misleading crypto timing, archived (S1) and held-out on Coffee Lake (S2);
    - a misleading SMT monitor (S3);
    - sensitivity / evidence transfer (S4);
    - a crypto implementation change (S5, fresh evidence);
    - a compiler mitigation change, as a negative control (S6);
    - an established S2 violation, vpaes calling T-table AES (S7);
    - conflicting formal evidence (S8).
  - Reference statuses and decisions were frozen before any agent ran, from P1 applied to all evidence and checked
    against hand reasoning: 6 accept, 1 defer, 1 reject.
  - Approaches D, F, Gc and H (original roles; no H+). claude-opus-5-5, low effort, 3 seeds; at most 6 actions per
    episode.
  - The static controller passed every proposal and is credited with nothing.
- **Fresh evidence (Upgrade).**
  - A pre-registered 29-item menu, measured once (about 11 min), own workloads only.
  - Coffee Lake reproduces the A1 artifact: default-preparation pt 11.2 / 9.5, memcpy control 13.0, uniform 1.9.
  - ossl_noavx executes AES-NI with no T-table calls (64 B and 16 KiB traces).
  - In U's pPM layout (sibling E), noavx passes with a detected positive control: cal 93.5, key 1.4, pt 1.7, null 1.2.
  - So, within the tested scope, U's maximum-slowdown optimum crypto level satisfies S2, K_conf and P_conf, which
    updates "EV-K unresolved by design" in §4.3 for noavx on Upgrade. This is processor-labelled and not a substitute
    for the Ookay validation.
- **Results** (decision accuracy / property accuracy / over-deferral / $ per episode):

  | approach | decision acc | property acc | over-defer | $ / episode |
  |---|---|---|---|---|
  | D | 1.00 | 0.975 | 0 | 0 |
  | Gc | 1.00 | 0.975 | 0 | 0.046 |
  | F | 0.875 | 0.933 | 0.125 | 0.155 |
  | H | 0.667 | 0.950 | 0.29, plus one performance-motivated rejection | 0.415 |

  - False acceptance is 0 everywhere. An always-accept rule would score 0.75 on decisions.
  - Concern explanation: F 1.00, Gc 1.00, H 0.86.
  - Unsupported claims: 6.6 % (F) and 5.6 % (H) under the pre-registered scorer; 0 after a documented evidence-mapping
    correction.
  - Gc never departed from D.
- **Qualitative.**
  - Agents chose the decisive control in S1, S2, S3, S5 and S7 in every episode, and never transferred evidence wrongly
    in S4.
  - They skipped the deployed positive control in 4/6 S3 episodes (deferring) and never requested formal evidence in
    S8.
  - H imported a cross-machine harness concern into the negative control S6 and forwent its 35.8 % makespan gain in
    3/3 seeds.
- **RQ answers** (details in the ASI report §4):
  - Agents recognize the implications, but did not exceed the corrected deterministic evaluator.
  - They select useful follow-ups and generalize to new records of a known mechanism.
  - They did not improve decisions here.
  - The two-agent split hurt.
  - Deterministic evaluation is sufficient once mechanisms are encoded.
- **What it shows:**
  - rediscovery (S1, S3, S7, S8);
  - held-out generalization (S2);
  - new measured findings by the investigator's pre-registered menu (Coffee Lake artifact, noavx path and timing);
  - no new agent-discovered finding.

## 5. Study 4: end-to-end framework

### 5.1 Earlier phases
- **Dual-agent pilots.**
  - v1: no approach had a wrong final status. All kept K_conf and P_conf unresolved.
  - v2: the LLM approaches over-claimed K_conf as supported in tested scope. The deterministic evaluator did not.
  - Not beneficial overall (n = 1).
- **Graph-driven pilot:** no contribution.
- **Main experiment, H vs F (Opus).**
  - No difference after adjudication.
  - H costs 1.72× and makes 1.96× the calls. Cost per run: F $0.96, G $0.69, H $1.66.
  - With Sonnet and Haiku, H's security agent caused every artifact-as-leak error and the only false block.
- **Compliance.**
  - All final configurations were compliant.
  - Wrong K/P_conf statuses: Opus F 4, H 2, G 0.
  - A deterministic evaluator removes this class of error.
- **3r:** F s1 0 % but not accepted under P1; F s2 +20.9 %; H and H+ +11.5 %; G and Gc 0 % and accepted.
- **4c:** F +0.1 / +0.4 %, H +0.4 %, G +2.4 %, Gc +2.3 %, H+ +4.0 %. All were accepted by the reserved final
  validation.

### 5.2 Final campaign
⟨PENDING-HW: F/H on CMP, reserved final validation of every final configuration, and fresh confirmation (≥ 6
repetitions) of baseline, independent, best sequential, best pairwise, joint, agent-selected configurations and
runner-ups. Selection quality vs fresh performance is reported separately. No method's choice is replaced after the
fact.⟩

## 6. Costs
| item | final campaign | cap | notes |
|---|---|---|---|
| LLM | $13.55 | $40 (code cap $39) | 21 replay runs (Gc ×12 at $0.67–0.91, Gcb ×9 at $0.41–0.42). F/H runs were not started (they need live Ookay). `logs/llm_ledger.jsonl` |
| Hardware, Ookay | 0 h | 4.0 h total | The gate never opened. CPU 2 was held at 100 % by another user's process (not inspected) from before 03:15 to at least 16:00. |
| Hardware, Upgrade | 0.377 h | 1.25 h (Amendment 3) | Experiment U, 250 trials. `logs/hw_ledger.jsonl` |
| Analysis | — | — | Hazel login node, CPU-only analysis (no benchmarks there). |

ASI study (§4.4):
- LLM: $16.67 against a $25 cap. Agents: F $3.72, Gc $1.10, H $9.97. Blinded rater $1.03. Superseded and failed calls
  $0.85. Ledger: `autonomous_security_investigation/logs/ledger.jsonl`.
- Upgrade: about 11 min for the 29-item fresh menu (`autonomous_security_investigation/raw/fresh/`).

Earlier phases (from their reports):
- main experiment: cost per run F $0.96, G $0.69, H $1.66;
- H costs 1.72× F and makes 1.96× the calls.

## 7. Figures
All figures are in `figures/` as PNG and PDF. Every plotted number is also in a table in this report or in `results/`.

| figure | content | section |
|---|---|---|
| figS1_joint_vs_indep_seq | Gap to the oracle of independent and sequential tuning (natural budget) on every replayed landscape | §3.3 |
| figC1_agents_convergence | Best-so-far gap after 4/8/12/16 evaluations: agents vs baselines | §3.3 |
| figC2_informed_vs_blind | Evaluations to within 2 %: informed vs blind agent, app-first median | §3.3 |
| figC3_costs | LLM cost per agent run | §3.3, §6 |
| figM1_objectives_methods | Gap to joint of independent / sequential / app+OS-only per objective and landscape (Ookay A, D; Upgrade U) | §2.5 |
| figU1_upgrade_interactions | Experiment U: P slowdown by build × sibling (I1), sibling slowdown by P's build (I4), C slowdown by implementation (I2) | §2.6 |

ASI figures (`autonomous_security_investigation/figures/`):
- figA1_accuracy_errors_actions: accuracy, error types and actions by approach;
- figA2_decisions_categories: decisions per scenario and seed, and accuracy by category;
- figA3_cost_impact: accuracy vs LLM cost, and decision impact on the archived landscapes.

Expansion-campaign figures (`expansion_campaign/figures/`) are cited, not redrawn.

## 8. Reproducibility
- **Protocol:** `docs/PROTOCOL.md`, registered 12-08 03:15, with Amendments 1–3.
  - Amendment 3 (Experiment U and the multi-objective reanalysis) was written before those data were measured or
    computed.
- **Python:** `/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python` (3.9). Run from `final_campaign/scripts/`.

| step | command | output |
|---|---|---|
| Experiment U (hardware) | `ux.py selfcheck`; `ux.py run` | `raw/U.jsonl`, `logs/hw_ledger.jsonl`, `logs/host_gate_upgrade.jsonl` |
| U interactions I1–I4 | `u_interactions.py` | `results/u_interactions.json`, `.txt` |
| multi-objective reanalysis | `mo.py A D U` | `results/mo_summary.json`, `results/mo_tables.md` |
| replay agents (Exp. C) | `replay.py run ENV ARM SEED`; `analyze_agents.py`; `tables_final.py` | `runs/`, `results/agents_*.json`, `results/tables_final.md` |
| conventional baselines | `baselines_grid.py` | `results/baselines_*.json` |
| figures | `figures_final.py [convergence costs ablation methods mo u]` | `figures/` |
| Ookay chain (gated) | `run_hw.sh` (calibration → levels → XA → XB), `hw_retry.sh` | `raw/calib.jsonl`, `raw/XA.jsonl`, `raw/XB.jsonl` (not yet produced) |

- **Inputs reused unchanged:**
  - `expansion_campaign/raw/{A,D}.jsonl`;
  - `results/raw/opt_ookay/isolated.jsonl` (Ookay standalone runs);
  - `expansion_campaign/scripts/{camp,factorial}.py`;
  - the lab-host workers `cworker.py` / `xworker.py`.
- **ASI study.** Run from `autonomous_security_investigation/scripts/`:
  - `build_scenarios.py` → `scenarios/`;
  - `asi.py D`;
  - `asi.py batch F,Gc,H S1,...,S8 1,2,3` → `runs/`;
  - `score.py`, `posthoc.py`, `rate.py`, `figures.py` → `results/`, `figures/`;
  - fresh menu: `fresh_upgrade.py`, run on Upgrade.
- **Preservation:** raw files are append-only, and no earlier result file was modified.
