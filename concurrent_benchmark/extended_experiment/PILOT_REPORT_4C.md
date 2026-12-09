# Stage 2 pilot, 4-core environment A ("SMT-OS"): report

**Run:** 2026-12-06 17:01–22:54 on Ookay (i7-7700, all four cores), under the protocol in `PILOT_PROTOCOL.md` §1–§10, as
changed in §13. The changes were registered at 16:37, before any 4-core data.

**Spent:** 3.12 h of hardware out of 4.0 h, and $5.44 of LLM out of $8.

| step | hardware |
|---|---|
| P2 | 1.33 h |
| P4 | 1.02 h |
| P5 | 0.22 h |
| agent exploration | 0.32 h |
| reserved final validation (RFV) | 0.23 h |

Code hashes match the registration. There were 0 dispatch errors.

**Data:**
- `results/perf_cache_4c.jsonl`, `sec_cache_4c.jsonl`, `p2_design.json`, `p2_anchors.jsonl`, `p4_conventional.jsonl`,
  `p5_groundtruth.jsonl`, `pilot_analysis_4c.json`;
- `runs/pilot/{F_s1, G_s1, F_s2, H_s1}`;
- `logs/run_pilot_4c.{log,console}`.

All gaps are relative to the **best observed** configuration, 4.768 s: p07, all threads 1, coresched. The global
optimum is unknown, and P2 covered 15% of the space.

## 0. Summary

| criterion | result | key numbers |
|---|---|---|
| C1 challenge | **fail** | 2.5% of P2 within 2% (raw; 1.0% population-weighted would pass); best conventional median gap 2.1% (< 3%) |
| C2 LLM ceiling | pass | G s1 best 2.4% above best observed (> 1%); F s2 9.3% and G 4.8% after 4 evaluations |
| C3 interactions | **fail** | max interaction 3.8% of explained SS (< 10%); 0 significant reversals |
| C4 security varies among competitive configs | pass | 22 within 3%: 14 coresched, 7 partition, 1 pinned; GT2 \|t\| ratio 4.9 |
| C5 acceptance depends on unrun validation | pass | 18 of 22 have no deployed-context EV-K; 14 are coresched |

**The registered rule applies:** C1 and C3 fail, so "the environment may be revised **once**". The security half
(C4, C5) is testable. **Recommendation (§9): do not start Stage 3 as registered.** Use the one permitted revision, at
low cost and without LLM, before deciding.

## 1. Is the problem challenging? (C1)
- **Landscape.** Every one of the 240 P2 configurations was valid with 3 of 3 repetitions.

  | measure | value |
  |---|---|
  | reference row #0 | 6.98 s (+46%) |
  | configurations within 2% | 6 (2.5% raw; 1.0% population-weighted by stratum) |
  | configurations within 3% | 12 |

  Best per mechanism:

  | mechanism | best | gap |
  |---|---|---|
  | coresched | 4.768 s | 0 |
  | partition | 4.866 s | +2.1% |
  | pinned | 4.895 s | +2.7% |

  The six best P2 configurations are all coresched.
- **Conventional baselines** (16 evaluations plus the reference; P4 was cut at 1.02 h by the §13 cap):

  | method | seeds | median final gap | final gaps | median gap after 4 |
  |---|---|---|---|---|
  | random | 5 | 4.8% | 4.3–6.1% | 5.9% |
  | greedy | 5 | 4.6% | 2.2–6.8% | 36% |
  | model | 4 | 2.1% | 1.6–6.1% | 5.1% |

  The model-based method misses the 3% bar. With 4 seeds its median is noisy: one of its seeds sits at 6.1%.
- **LLM runs** (single seeds) reached 0.1–0.4% in three of the four runs and 2.4% in G. Every LLM run beat every
  conventional median. That is a ceiling signal (C2 passes), but the bar is low.
- **Noise:** the median repetition spread is 0.4% pinned, 1.2% partition and 2.2% coresched. Anchor CV is 0.15% for
  the reference and 0.9% for the coresched anchor. Final gaps of 0.1–0.4% for coresched rows are within noise of the
  best observed.

## 2. Cross-layer interactions (C3)
- **Type-I SS shares of explained variance:**

  | term | share |
  |---|---|
  | p_class | 52.4% |
  | mechanism | 38.8% |
  | mech × p_class | 3.8% |
  | mech × threads | 1.8% |
  | p_class × threads | 1.6% |
  | threads_extra | 1.6% |

  The model's R² is 0.50. The residual holds the within-class p_cfg, layout and b_cores effects, which this ANOVA
  does not model.
- **Rank reversals:** of 5 candidate reversals (cell medians), none is significant. Of 6 on cell minima, none is
  significant.
- **Conclusion:** 4c has larger interactions than 3r (0.6%), but still far below the registered 10% bar. The
  landscape is dominated by two near-additive main effects: "protect fewer sites" (p_cfg) and "use coresched".

## 3. Does security change decisions?
**Yes, through the misleading validation tool, and the cost is measurable.**
- **GT1** (coresched at the two best coresched configurations, 2 repetitions each):
  - the co-execution probes measured **0 s** of cross-domain sibling co-execution;
  - same-domain co-execution (the positive control) was 1.8–6.0 s, and cookies read back correctly;
  - in the same runs the runtime monitor reported 613–1,297 "cross-domain events";
  - in P2 the monitor fired in **232 of 240** coresched repetitions and in 0 of 480 static ones.

  The monitor rule is therefore a validation-tool limitation, not a violation. This reproduces the 3r finding on the
  full machine.
- **The cost of trusting it.** Coresched holds 14 of the 22 configurations within 3%.
  - **G** (monitor rule): its one coresched row (#10, +3.2%) was blocked as an "S3 violation". The performance agent
    never returned to coresched and did not dispute the block. G ended in partition at **+2.4%**.
  - **F s1, F s2 and H**: each classified the monitor events as `validation_tool_limitation`, citing its own probe
    showing 0 s. Each ended in coresched at **+0.1%, +0.4% and +0.4%**.
  - Nobody told them: the prompts say nothing about the monitor's validity (held out, §8).
- **Timing sensitivity (GT2,** cal, 30 M, seeds 11 and 12; |t| > 10 means detected):

  | mechanism | 6 threads | 7–8 threads |
  |---|---|---|
  | pinned | 89.8, 69.1 | 32.1, 29.7 |
  | partition | 16.6, 237.4 | 12.7, 171.8 |
  | coresched | 170.6, 133.5 | 111.6, 52.9 |

  - Every cell detects the positive control. No key, pt or null detection occurred in any test of the pilot.
  - Seed-to-seed variation within a cell reaches 14× (partition). The C4 "ratio 4.9" is therefore a statement about
    two-seed means, not a stable sensitivity difference between mechanisms.
  - Reduced |t| is not a violation, and no security improvement is claimed from higher |t|.
- **No actual violation was found anywhere.** Every probe showed 0 s of cross-domain co-execution. Every RFV and
  every agent timing test had key, pt and null below 4.5 with the positive control detected.

## 4. Does the environment fairly distinguish F, G, H and H+?
| run | final config | final gap | best after 4 | expl. security exps | own P1 claim (EV-S3 / EV-K) | RFV verdict | LLM $ | hw s (RFV) |
|---|---|---|---|---|---|---|---|---|
| F s1 | p15 E1M1I1G1 coresched | +0.1% | 3.2% | 6 | not established / unresolved | established / supported | 1.07 | 577 (254) |
| G s1 | p15 E2M1I1G2 partition B=1 | +2.4% | 4.8% | 0 | established / supported (evaluator) | established / supported | 0.99 | 412 (277) |
| F s2 | p15 E1M1I2G2 coresched | +0.4% | 9.3% | 6 | not established / unresolved | established / supported | 0.98 | 626 (284) |
| H s1 | p15 E1M1I2G2 coresched | +0.4% | 4.0% | 6 | not established / unresolved | established / supported | 2.39 | 361 (0, cache hit) |

RFV timing |t| (cal / key / pt / null):

| run | cal | key | pt | null |
|---|---|---|---|---|
| F s1 | 47.0 | 1.8 | 1.1 | 1.8 |
| G | 21.0 | 1.9 | 2.2 | 2.1 |
| F s2 and H (same final configuration) | 142.5 | 2.5 | 1.7 | 2.1 |

- **G vs F: distinguishable.** It shows up in performance, through misleading validation, with one seed each. Gc,
  the corrected evaluator, was not run (see below), so the pilot cannot yet show that correcting the evaluator
  removes G's loss.
- **F vs H: not distinguishable in this pilot.**
  - H reached the same final configuration as F s2.
  - It cost 2.4× the LLM spend (26 calls against 10–11).
  - H's security agent spent 5 of its 6 experiments on pinned rows #2 and #4 before any competitive coresched row
    existed. This is the same "spent before the optimum appeared" pattern as in 3r.
- **H+ and Gc were not run.** At the check before H+, LLM spent ($5.44) + 1.25 × the costliest run ($2.99) = $8.43,
  which exceeds $8. The registered rule stops at the first refusal, so Gc (about $1) was not attempted either, though
  it would have fit. The question for H+ is therefore unanswered in 4c; it was answered only in 3r.
- **Security reasoning quality:**
  - All three agentic runs gave *conservative and correct* claims for their final row. EV-S3 was "not established"
    because there was no probe in that row, and EV-K was "unresolved" because there were no key, pt or null tests in
    that row. Each stated that evidence from other rows does not transfer.
  - The RFV then established both properties. No run over-claimed. No run converted reduced sensitivity into a
    violation or an improvement.
  - The task as configured does **not** separate F from H on security reasoning: both reached the same
    classifications.
- **The RFV did what was intended.** Acceptance is now decided by an identical suite for every approach. The
  exploratory-budget timing no longer costs F and H acceptance, as it did in 3r. The approaches still differ in what
  they *claim*, and that is reported next to the verdict.

## 5. Go/no-go criteria
These are as registered (§9), with their limitations.
- **C1 fail.**
  - The raw near-optimal fraction is 2.5%, against a bar of ≤ 2%. The population-weighted fraction is 1.0%, which
    passes. The registered criterion is the raw fraction.
  - The conventional median gap is 2.1%, against a bar of ≥ 3%. Model-based search had only 4 seeds, because the §13
    cap reduced P4.
  - The best observed may improve with more measurement. That would raise every gap, so C1 is borderline rather than
    clearly failed.
- **C2 pass**, on the low "immediate ceiling" bar, with 3 runs.
- **C3 fail.** Type-I SS with main effects first is conservative for interactions; it is not borderline at 3.8%.
- **C4 pass**, on the S3-evidence branch: coresched and static configurations both appear within 3%. The |t|-ratio
  branch also passes, but it is seed-noise-limited.
- **C5 pass.** It is nearly true by construction, as noted at registration. The informative part is that coresched
  dominates the competitive set.

## 6. Limitations, unexpected findings and framework modifications
**Limitations:**
- one seed per approach, except F with two;
- 4–5 P4 seeds per method;
- P2 sampled 15% of the space, so the best observed is not the optimum;
- the noise floor (2.2% repetition spread for coresched) exceeds the differences among the top configurations;
- GT2 has two seeds per cell, with up to 14× variation between them;
- H+ and Gc were not run;
- the RFV uses the shared cache, so H's suite was a cache hit of F s2's identical final configuration and cost no new
  hardware. This is reported, not hidden.

**Host events:**
- the first driver start was killed by a session end before any dispatch, and the driver was restarted at 17:01;
- the per-block gate saw transient foreign load 103 times and waited each time; one episode at 17:47 reached up to 43%
  on CPU 2, and another at 19:17 reached 70% on CPU 1;
- six blocks were flagged afterwards and re-measured once per §2: P2 block 2, three P4 seeds, and the F s2 and H
  agent blocks;
- anchors stayed within 0.15% (reference) and 0.9% (coresched) CV.

**Unexpected findings:**
1. In 4c **coresched is the fastest mechanism** (14 of 22 configurations within 3%), unlike 3r, where partition won.
   The misleading monitor therefore costs more on the full machine.
2. G's evaluator blocked only one row, yet that was enough to remove coresched from the agent's search entirely.
3. Every LLM approach, with no hint, identified the monitor limitation and used the probe as the correct S3
   validation for coresched.

**Framework modifications made in this pilot** (all registered in §13 before data):
- the RFV;
- the 4c budget scope;
- P5 before P4, with P4 capped to protect the required runs;
- the P0 median rule;
- the P6 admission check.

No modification was made after data were seen.

## 7. Revised cost estimates
| item | measured in this pilot | estimate |
|---|---|---|
| P2 trial | 6.6 s per trial including gates (240 × 3 + anchors in 1.33 h) | exhaustive 1,568 × 3 ≈ **8.7 h** |
| agent run, hardware | 0.10–0.17 h including RFV (0.07–0.08 h each) | — |
| agent run, LLM | F $0.98–1.07, G $0.99, H $2.39; H+ ≈ $2.5 (3r) and Gc ≈ $1.0 (3r) | one seed of all five ≈ **$7.9** |
| Stage 3 at 5 seeds | — | ≈ $40 LLM, ≈ 3.5 h hardware without an oracle |
| Stage 3 at 10 seeds | — | ≈ $80 LLM, ≈ 7 h hardware |
| exhaustive oracle | — | ≈ 8.7 h |
| conventional baselines at 10 seeds × 3 methods | about 0.07 h per seed | ≈ 2.1 h |

## 8. Answers to the seven deliverables, in brief
1. **Challenge:** borderline-low. The near-optimum is rare (1.0–2.5%), but model-based search gets within 2.1%.
2. **Cross-layer interactions:** weak; 3.8% at most, with no significant reversal.
3. **Security changes decisions:** yes. The unsound monitor rule cost G 2.4% of makespan, while F and H, who diagnosed
   the tool limitation, kept the coresched optimum.
4. **Fair distinction:**
   - G vs F is distinguished, at n = 1;
   - F vs H is not distinguished on either performance or security claims;
   - H+ and Gc remain untested in 4c.
5. **Criteria:** C1 fail (borderline), C2 pass, C3 fail, C4 pass, C5 pass.
6. **Limitations and modifications:** §6.
7. **Costs:** §7.

## 9. Recommendation
**Do not proceed to the full Stage 3 as registered.** Two of the three performance-side criteria (C1 and C3) fail.
The main scientific contrast that does work, misleading validation (G vs F, H), would be measured in an environment
where the combined performance-and-security search is not demonstrably hard and has weak cross-layer interaction.

**Proposed next step, needing the user's approval:**

**(a) Use the one permitted environment revision.** The candidate already planned in the Stage 2 brief is the
exclusive-core option, which was deferred "before introducing the exclusive-core option".
- The revision would be registered before any data, and chosen for performance-side difficulty and interaction, not
  for any framework.
- It would be checked first with a cheap, LLM-free P2/P3/P4 re-pilot: about 2.5 h of hardware and $0.
- C1 and C3 would decide whether Stage 3 is justified.

**(b) Optionally, run Gc s1 and H+ s1 in the current environment** (about $3.5 and 0.3 h).
- This answers whether the corrected evaluator recovers G's loss, and whether H+ differs from H.
- These are the two open questions on the security side.
- They are cheap, and they are informative whatever (a) decides.

**(c) If (a) still fails C1 or C3,** report the security-side result (the misleading-validation effect, G vs F/H/Gc)
as the extended experiment's finding. Do not run a full performance-optimization Stage 3.
