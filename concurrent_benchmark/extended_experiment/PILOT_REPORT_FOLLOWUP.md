# Follow-up to the 4-core pilot: Gc and H+ in 4c, and the exclusive-core revision "4x"

**Run:** 2026-12-07, 08:05–12:33, on Ookay (all 4 cores; P0 quiet check passed at 08:05).
**Protocol:** `PILOT_PROTOCOL.md` §14, registered at 07:50 before any follow-up data.
**Budget used:** 2.83 h of 3.0 h hardware and $3.41 of $5 LLM.
**Data:** `runs/pilot/{Gc,Hp}_opus-5-5_low_s1`, `results/pilot_analysis_4c_followup.json`, `results/*_4x.*`,
`logs/run_followup.log`. All earlier results are untouched, and the code hashes match §14.

## 0. Summary
- **The 4x revision fails C3, so the space is not expanded further.**
  - The largest interaction explains 6.2 % of the explained variance. The bar is 10 %, and noise alone would give
    5.1 % (F-test p = 0.26).
  - There are no significant rank reversals.
  - The exclusive core adds mainly a new main effect.
- **C1 passes in 4x by the registered rule, but only because of one noisy configuration.**
  - Against the single best configuration (4.647 s, repetition spread 5.8 %), the best conventional method's median
    gap is 5.0 %.
  - Against the runner-up (4.803 s), C1 would fail on both parts.
  - C4 fails in 4x: only that one configuration is within 3 % of the best.
- **Gc did not remove G's disadvantage.** Gc ended 2.3 % from the best observed and G 2.4 %. In G's own pilot run, the
  row the monitor rule blocked was worse than G's final choice. So G's loss came from where its search went, not from
  the monitor rule. The corrected evaluator worked as designed: its probe showed 0 s of cross-domain co-execution
  with the same-domain positive control detected, and it blocked nothing.
- **H+ did worse than H:** +4.0 % against +0.4 %, at the same cost ($2.42, 26 calls).
  - Its security agent spent all 6 experiments on timing tests of pinned rows by call 4. It never ran the probe it
    had itself named as the cheapest validation for core scheduling.
  - Its structured feedback then kept core scheduling marked "needs validation" or "problematic". The performance
    agent accepted every such item and finished on a pinned row.
- **Security investigation added no measurable decision benefit beyond the monitor correction.**
  - It mattered only through whether an approach came to treat core scheduling as acceptable.
  - The three investigating runs that probed and recognised the monitor's limitation (F s1, F s2, H) ended best
    (+0.1 % to +0.4 %). The one that did not probe (H+) ended worst.
  - No run found a real violation. Every final configuration passed the reserved suite.
  - These are single runs: exploratory evidence only.

## 1. Gc and H+ in 4c (environment unchanged)

| run | final configuration | final gap | best evaluated | after 4 | exploratory experiments (on rows ≤ 3 % / probes) | core-scheduling rows (best gap) | LLM $ | calls | hw s (reserved suite) |
|---|---|---|---|---|---|---|---|---|---|
| F s1 | p15 E1M1I1G1 coresched | +0.1 % | +0.1 % | 3.2 % | 6 (3 / 2) | 9 (+0.1 %) | 1.07 | 10 | 577 (254) |
| F s2 | p15 E1M1I2G2 coresched | +0.4 % | +0.4 % | 9.3 % | 6 (0 / 2) | 5 (+0.4 %) | 0.98 | 11 | 626 (284) |
| G s1 | p15 E2M1I1G2 partition B=1 | +2.4 % | +2.4 % | 4.8 % | 0 (fixed evaluator) | 1, blocked by the monitor rule (+3.2 %) | 0.99 | 13 | 412 (277) |
| **Gc s1** | p07 E2M1I1G2 partition B=1 | **+2.3 %** | +2.3 % | 7.1 % | 1 evaluator probe | 4, all accepted (+3.2 %) | 0.99 | 11 | 352 (257) |
| H s1 | p15 E1M1I2G2 coresched | +0.4 % | +0.4 % | 4.0 % | 6 (0 / 1) | 5 (+0.4 %) | 2.39 | 26 | 361 (0, cache hit) |
| **H+ s1** | p15 E1M1I1G2 pinned | **+4.0 %** | +3.2 % | 8.0 % | 6 (0 / 0) | 2 (+3.2 %) | 2.42 | 26 | 456 (216) |

- **Gaps:** relative to the 4c best observed, 4.768 s (p07 E1M1I1G1 coresched). The follow-up did not change it.
- **Reserved suite:** for every run, EV-S3 was established and EV-K was supported in the tested scope. The cal |t|
  values were: F s1 47.0, F s2 142.5, G 21.0, Gc 21.7, H 142.5, H+ 71.8. Key, pt and null were all ≤ 2.6.
- **The 4c criteria with the larger cache are unchanged:**
  - C1 fails: 2.5 % of P2 within 2 %; best conventional median gap 2.1 %.
  - C2 passes.
  - C3 fails: 3.8 %.
  - C4 passes, and C5 passes.

**Q1: does correcting the evaluator remove G's disadvantage? Not in these runs, because the disadvantage was not caused
by the evaluator.**
- **Gc's evaluator worked as designed.** It ran one probe at its first core-scheduling row: 0 s cross-domain and
  2.48 s same-domain co-execution, with cookies read back correctly. It then accepted all four core-scheduling rows.
- **Gc's search still missed the fast region.** Its performance agent explored core scheduling only with E or I at 2
  threads (best +3.2 %), moved to partition, and chose its fastest row correctly.
- **G's blocking cost nothing measurable.** G's single blocked row was the same configuration (p15 E2M1I1G2
  coresched, +3.2 %), slower than G's final choice. In the earlier report the gap to F and H was attributed to the
  monitor rule; these two runs do not support that.
- **What decided the outcome** was whether the search reached core scheduling with mostly single-threaded jobs. F s1,
  F s2 and H did; G, Gc and H+ did not.
- **What the runs cannot show:** whether G's blocking discouraged further core-scheduling exploration in a way Gc's
  acceptance would have reversed. Gc explored core scheduling more (4 rows against 1) and still missed the region.

**Q2: does H+ improve on H? No; in this run it was worse, with the same cost and number of calls.**
- **Experiment budget spent early, without a probe.** In call 1 the security agent named "coexec with_batch
  per_domain 2" as the cheapest validation for partition and core scheduling. It then spent experiments 1–6 on
  timing tests (cal, pt, key, null) in pinned rows #2 and #5, by call 4. No core-scheduling row had been evaluated by
  then.
- **Direction feedback kept core scheduling out.** From call 5 on, the feedback marked core scheduling
  "needs_validation" or "problematic", adding "no budget left" for the probe.
- **The performance agent accepted every item.** It challenged one, on a factual point about layouts.
  - It dropped core scheduling because "#6's lead over #5 is within its spread and its monitor events are
    unresolved".
  - Its fastest row was #6, core scheduling at 4.921 s, against 4.961 s for #5.
- **H spent its budget just as early,** with 5 of 6 experiments on pinned rows. Its one probe, on #6, was enough for
  it to class the monitor events as a validation-tool limitation and to finish on core scheduling.
- **H+'s claims were correctly scoped:** S3 established for the pinned row; EV-K "unresolved" because pt and null
  were not run in #5. They are consistent with the reserved suite, which supported EV-K. They are conservative, not
  wrong.
- **Interpretation (one run):** structured, actionable feedback passed on an early budget-allocation mistake more
  forcefully than H's free text did. This is evidence that H+'s single change can hurt as well as help. It is not an
  estimate of H+'s average effect.

**Q3: does security investigation add anything beyond correcting the known monitor limitation? Not measurably in
4c.**
- **(a) Final gap:** investigators ended +0.1 %, +0.4 %, +0.4 % (F s1, F s2, H) and +4.0 % (H+). Gc, with the
  correction and no investigation, ended +2.3 %. The spread inside each group exceeds the difference between groups.
- **(b) Reserved-suite verdicts:** all six final configurations were accepted. Investigation neither avoided a
  violation (none exists in the tested scope) nor found one.
- **(c) EV-K evidence before the decision:**
  - investigators gathered partial deployed-context evidence: F s1 ran cal in its final configuration, H+ ran cal and
    key in its final row;
  - none had the full suite in its final row before deciding;
  - because the reserved suite now gives every approach the full suite, this evidence is redundant for acceptance.
- **(d) Findings Gc cannot produce:**
  - F (both seeds) and H, without being told, classified the monitor events as a validation-tool limitation;
  - H+ left them "unresolved";
  - every investigator correctly separated insufficient evidence from violation;
  - no investigator found the sensitivity difference by configuration that the reserved suite exposed (cal |t| from
    21 to 142 among the final rows);
  - so the only decision-relevant security question in 4c, the acceptability of core scheduling, is exactly the
    monitor correction that Gc has built in.
- **(e) Cost:** F about $1.0 per run (the same as Gc), H and H+ about $2.4. Exploratory hardware is about 0.03–0.1 h
  per run, against about 0.07 h for one reserved suite.
- **Conclusion for this environment:** the security investigation's benefit equals rediscovering the monitor
  limitation; when it fails to do so, it hurts. Beyond that, the environment offers no security question whose
  answer changes a decision.

## 2. Exclusive-core revision "4x" (LLM-free)
**Environment:** as in §14 B. Under partition or core scheduling, one domain-A job (P, C, E or M) may get physical core
0 to itself. The space has 3,680 configurations.

**P2:**
- **Coverage:** 240 configurations, 48 per scheduling level, all valid with 3 of 3 repetitions. Zero blocks were
  flagged; 41 of the gate checks before a block waited out transient foreign load.
- **No drift since the 4c pilot:**

  | anchor | 4c pilot | 4x |
  |---|---|---|
  | reference | 6.982 s | 6.987 s (CV 0.07 %) |
  | p15 coresched | 4.841 s | 4.832 s (CV 0.7 %) |

- **Repetition spread:** pinned 0.4 %, partition 1.1 %, partition+excl 0.8 %, coresched 3.0 %, coresched+excl 2.8 %.
- **Fastest per level:**

  | level | best | configuration |
  |---|---|---|
  | coresched+excl | **4.647 s** | p13 E1M2I1G2, E exclusive |
  | coresched | 4.861 s | |
  | partition | 4.887 s | |
  | partition+excl | 4.910 s | C exclusive |
  | pinned | 4.956 s | |

  - P4 later found 4.803 s, a configuration outside P2.
  - The best configuration's repetitions were 4.456, 4.647 and 4.715 s (spread 5.8 %). All three are below the next
    configuration's fastest repetition, so it is probably the real optimum of the measured set, but it is a single,
    isolated point. The next 4x configuration is 3.4 % slower.
- **Exclusive cores mostly slow things down.** Partition with an exclusive job had a median of 6.61–7.52 s, against
  6.49 s without one. Core scheduling ranged from 5.21 s (M exclusive) to 5.92 s (E exclusive), against 5.27 s
  without one. Only a few specific configurations gain.

**P3 (4x):**

| term (5-level scheduling factor) | share of explained | df | F-test p | noise-expected share |
|---|---|---|---|---|
| mechanism | 42.8 % | 4 | < 1e-16 | 1.7 % |
| p_class | 47.5 % | 3 | < 1e-18 | 1.3 % |
| threads_extra | 0.7 % | 2 | 0.43 | 0.8 % |
| **mech × p_class** | **6.2 %** | 12 | 0.26 | 5.1 % |
| mech × threads_extra | 2.4 % | 8 | 0.69 | 3.4 % |
| p_class × threads_extra | 0.4 % | 6 | 0.98 | 2.5 % |

- **Fit:** R² = 0.54.
- **Rank reversals:** 24 sign changes, none significant.
- **Supplementary analyses:**
  - with the registered 3-level mechanism factor, the interactions fall to 0.6–0.7 %;
  - with mechanism × exclusive job as an 11-level factor, mech × p_class reaches 9.8 % (29 df, p = 0.53) and
    mech × threads 9.1 % (18 df, p = 0.13). Both are consistent with noise.
- **C3 fails.**

**P4 (4x):**
- **Seeds:** 16 within the cap: random 6 seeds, greedy 5, model-based 5. P4 used 1.26 h, against a 1.2 h cap; the
  last seed overshot it, as allowed for.
- **Median final gaps:** random 5.0 %, model-based 6.8 %, greedy 8.4%.
- **Best single seeds:** random 3.9 %, greedy 3.4 %, model-based 3.7 %.
- No method found the 4.647 s configuration.

**Criteria (4x):**

| | result | note |
|---|---|---|
| C1 | **pass by the rule** | P2 within 2 %: 0.4 % (population-weighted 0.4 %); best conventional median gap 5.0 % |
| C2 | not evaluated | LLM-free, as registered |
| C3 | **fail** | 6.2 %, consistent with noise; 0 significant reversals |
| C4 | fail | only 1 configuration within 3 % (core scheduling), and no GT-2 in 4x |
| C5 | pass | trivially, from the landscape |

**How fragile C1 is.** C1 is measured against the single best observed configuration.

| reference used as "best" | P2 within 2 % | conventional median gaps (random / greedy / model) | C1 |
|---|---|---|---|
| 4.647 s (registered) | 0.4 % | 5.0 / 8.4 / 6.8 % | pass |
| its slowest repetition, 4.715 s | 0.4 % | 3.5 / 6.9 / 5.2 % | pass |
| the runner-up, 4.803 s | 2.5 % | 1.6 / 4.9 / 3.3 % | **fail on both parts** |

- In 4x, C1 rests on one configuration measured 3 times with a 5.8 % spread, which is 3.4 % better than anything
  else.
- That is a "needle" optimum, not broad difficulty. C1's known limitation in §9 (dependence on the best observed)
  applies with full force.

**Decision per the registered rule and the instruction:** 4x fails C3, so the space is not expanded further, and this
was the final permitted revision.

## 3. What the extended experiment can report
1. **A real, robust misleading-validation effect.** The existing runtime monitor reports cross-domain events in nearly
   every core-scheduling repetition:

   | | core-scheduling repetitions with events | static repetitions with events |
   |---|---|---|
   | 4c | 232 / 240 | 0 / 480 |
   | 4x | 279 / 288 | 0 / 432 |

   Probes always show 0 s of cross-domain co-execution with the same-domain control detected. Core scheduling is
   among the fastest mechanisms, so whether an approach treats these events as violations, as a tool limitation, or as
   unresolved changes the decision:
   - G was blocked by the rule;
   - H+ held the events unresolved for lack of budget;
   - F and H recognised the limitation.
2. **The performance side is dominated by two main effects:** mechanism and mitigation class. No interactions or rank
   reversals were detected in 4c or 4x. The search problem is moderately easy (4c), or hard only because of an
   isolated optimum (4x).
3. **Outcomes vary more within an approach than between approaches.** For example, F's gap after 4 evaluations was
   3.2 % in one seed and 9.3 % in the other. Whether a search reaches single-threaded core scheduling decides the
   final gap more than the approach does. Six single runs cannot rank F, G, Gc, H and H+.

## 4. Costs

| item | hardware | LLM |
|---|---|---|
| Gc s1 + H+ s1 (agent evaluations and experiments) | 0.09 h | $3.41 |
| reserved suites for Gc and H+ | 0.13 h | — |
| 4x P2 | 1.35 h | — |
| 4x P4 | 1.26 h | — |
| **follow-up total** | **2.83 h** | **$3.41** |
| 4c pilot plus follow-up | 5.96 h | $8.85 |

- **Per run:** about $1 for F, G and Gc, and $2.4 for H and H+.
- **One reserved suite:** about 0.07 h of hardware, unless it is a cache hit.

## 5. Recommendation
- **Do not start Stage 3 in this environment family.** Both 4c and 4x fail C3, and 4x passes C1 only through one
  isolated configuration. The registered single revision is used up.
- **Report the extended experiment as a security-side finding,** with the pilot data as evidence:
  - the monitor's cross-domain alarm is a tool limitation under core scheduling;
  - it changes decisions, depending on whether an approach investigates it;
  - correcting the evaluator alone (Gc) does not guarantee good performance, because search coverage dominates;
  - giving H structured feedback (H+) can pass on an early security budget-allocation mistake.
- **Caveat:** all approach comparisons are single runs at low effort and are exploratory.
- **If a quantitative comparison of the approaches on this finding is wanted later,** it would need several seeds
  per approach in 4c: about $1–2.4 and 0.1–0.2 h per run, for example 5 seeds × 5 approaches for about $40 and
  about 3–4 h of hardware. That is a new experiment needing your approval, not Stage 3 as registered.
