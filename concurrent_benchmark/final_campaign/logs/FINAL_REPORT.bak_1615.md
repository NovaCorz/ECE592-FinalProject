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
2. **Order matters more than jointness.** [S, N]
   - Application-first sequential tuning comes within 0–2.9 % of the joint optimum everywhere.
   - OS-first tuning behaves like independent tuning (up to 24 % short).
3. **Three-layer optimization adds nothing measurable when crypto is off the critical path.** [S, N]
   - Crypto terms are ≤ 0.2 % of variance.
   - ⟨PENDING-HW: Experiment A tests the crypto-critical case.⟩
4. **Agents are efficient but not superior in final quality.** [replay; E]
   - At 16 evaluations, application-first sequential tuning matches the agents within noise (≤ 1.6 points).
   - The informed agent reaches within 2 % of the oracle in a median of 3–5 evaluations, against 6.5–13 for
     application-first. The Holm-adjusted p is 0.02–0.04 in 3 of 4 environments.
5. **Architecture knowledge helped only where a mechanism-level interaction exists.** [E]
   - In CMP, informed agents found the core-scheduling × full-masking optimum in 2 of 3 seeds. Blind agents (anonymized
     variables) behaved like application-first sequential tuning in 3 of 3.
   - Elsewhere blind matched informed at about half the LLM cost.
6. **Security investigation.** [E]
   - Agents repeatedly identified that the runtime co-execution monitor is unsound under core scheduling.
   - Agents detected the timing-harness artifact before the investigators did.
   - Every security "finding" in replay was a rediscovery of archived evidence.

### Negative results
- No measurable benefit from a third (crypto) layer when crypto is not critical.
- Dual-agent (H) designs are not better than a single agent and cost about 1.7–2.4× more.
- SLH and compiler-LFENCE variants are dominated at system level. ⟨PENDING-HW: Experiment B re-tests this in full
  batches.⟩
- Extended environments (3r, 4c, 4x) failed the interaction criterion.
- The critical-path heuristic is the worst conventional method.

### Security limitations
- Compiler-mitigation evidence is structural, not formal verification.
- Timing tests have finite sensitivity. No detected leakage is not proof of security.
- The co-execution monitor is unsound under core scheduling.
- Replay experiments cannot discover anything that was not already archived.
- No attacks were developed or run.

### Conclusions
⟨written last⟩

---

## 1. What the final campaign did

### 1.1 Scope and budgets
- The protocol was registered at 03:15 EST on 12-08, before any new measurement (`docs/PROTOCOL.md`).
- **Hardware cap:** 4.0 h of Ookay block time. ⟨used: PENDING⟩
- **LLM cap:** $40, enforced in code at $39. ⟨used: PENDING; $13.55 after the Gc/Gcb replay runs⟩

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
⟨to write⟩

## 7. Figures
⟨list⟩

## 8. Reproducibility
⟨list⟩
