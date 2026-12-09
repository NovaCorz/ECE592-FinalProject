# Stage 2 pilot report: reduced 3-core environment ("3r")

**Date:** 2026-12-06. **Protocol:** `PILOT_PROTOCOL.md` §1–§10, as amended for 3 cores in §12 (registered before any 3r
data). **Status:** pilot complete. Stage 3 has **not** been started.

**What this pilot is:** a feasibility pilot on reduced hardware, run at the user's instruction after the 12 h wait for
all 4 cores timed out. Its C1–C5 outcomes describe environment 3r. They are not the go/no-go decision for the 4-core
main experiment (§12).

## 0. Summary
- **The search problem is hard for conventional methods but not for Opus.** Only 2 of 352 configurations are within 2%
  of the optimum, and the best conventional method ends a median 8.1% above it. Every one of the 6 Opus runs evaluated
  the optimum (or a configuration within 0.1% of it) by evaluation 7–12.
- **Mechanism-level cross-layer interactions are weak (C3 fails).** The landscape is close to additive: one p_cfg
  (p07) is best under all three mechanisms.
- **Security investigation did change decisions, but not in the way the design anticipated.**
  - **What changed decisions:** the timing of security experiments. In 3 of the 4 runs where agents chose their own
    security experiments, the 6-experiment budget went on early, slower rows. Those runs then either:
    - kept the optimum without P1 acceptance (F s1), or
    - gave up 11–21% of makespan to keep P1 acceptance (F s2, H, H+).
  - **The deterministic evaluators did better:** G and Gc test whatever configuration is final, so they ended at the
    optimum *and* P1-accepted.
  - **The monitor artifact did not matter:** the optimum here is a static mechanism, so the artifact the original
    evaluator gets wrong (G blocked 2 core-scheduling rows) did not affect any final decision.
- **The environment distinguishes the approaches,** but with 1–2 runs per approach the differences are anecdotes, not
  estimates.
- **Budget:** 2.22 h of hardware (of 4.0 h) and **$8.43** of LLM (of $12).
- **Recommendation:** do not start Stage 3 yet. Run the registered 4-core pilot first: core 2 became free at 12:08 today.
  That needs a new approval, because the remaining budget (1.8 h, $3.57) is too small for it. Details in §7.

## 1. What was run

| step | content | hardware |
|---|---|---|
| P2 | **exhaustive:** all 352 configurations × 3 repetitions in 8 shuffled blocks; 2 anchors before each block | 1.78 h |
| P4 | random, greedy, model-based search; 10 seeds each; 16 evaluations + reference (cache only) | 0 h |
| P5 | GT1: 4 co-execution probe runs under core scheduling. GT2: positive control (cal, uniform, 30 M) at the best configuration per mechanism × thread class, 2 seeds each (12 runs) | 0.24 h |
| P6 | Opus 5.5, effort low: F s1, G s1, F s2 (required); H s1, H+ s1, Gc s1 (optional, admitted by the budget check) | 0.20 h |
| smoke (12-05) | machinery check | 0.01 h |

- **Validity checks:** all 188 dispatched blocks completed without error. All 1,056 P2 repetitions passed the
  controller, affinity and cookie checks.
- **Foreign load:**
  - the host gate flagged foreign load after 3 blocks; their repetitions were re-measured once;
  - several blocks waited at the gate until our CPUs were quiet.
- **Anchors:**
  - the reference configuration varied by CV 0.26% over 8 blocks;
  - the core-scheduling anchor varied by CV 5.8%, the expected spread of a dynamic mechanism.
- **Other user's job on core 2:** it ran during P2, P5 and the F, G, H and H+ runs, and **ended between 12:06 and
  12:08**. Gc's only fresh experiment (a probe) ran after that. Gc's timing suite was the same specification as G's, so
  it was served from the shared cache, as designed for all approaches. Performance numbers are unaffected: all of them
  come from P2.

**Files:**
- measurements: `results/perf_cache_3r.jsonl`, `results/sec_cache_3r.jsonl`, `hardware/pilot_raw.jsonl`;
- raw security outputs: `hardware/pilot_hist/`, `hardware/pilot_coexec/`;
- stage results: `results/p2_*_3r.*`, `results/p4_conventional_3r.jsonl`, `results/p5_groundtruth_3r.jsonl`,
  `results/pilot_analysis_3r.json`;
- agent transcripts (calls, iterations, system prompts, result): `runs/pilot_3r/*/`;
- ledgers: `logs/hw_ledger.jsonl`, `logs/llm_ledger.jsonl`, `logs/host_gate.jsonl`, `logs/hostload_ookay.jsonl`;
- driver log: `logs/run_pilot_3r.log`;
- registered 4-core scripts: frozen copies in `scripts_frozen_4c/`.

## 2. Deliverable 1: is the problem genuinely more challenging?

**Landscape (exhaustive, so the optimum is known within noise):**
- **Optimum:** p07, E2 G2, partition with B on 1 core, 3.166 s.
- **Reference row #0:** 6.91 s.
- **Gaps to the optimum:** median configuration +72%; 5th percentile +17%.
- **Near-ties:** only 2 configurations within 2% of the optimum, 3 within 3%. They are the same p_cfg and thread
  vector under three different mechanisms:

  | configuration | makespan |
  |---|---|
  | partition | 3.166 s |
  | pinned C+E \| E+P \| G+G | 3.169 s |
  | core scheduling | 3.246 s |

**Conventional baselines** (16 evaluations + reference; gap of the best found):

| method | median final gap | runs that reached the optimum (≤ 0.1%) | median gap after 4 evaluations |
|---|---|---|---|
| model-based (Bayesian linear, Thompson) | 8.1% | 1/10 | 40% |
| random | 10.7% | 1/10 | 43% |
| greedy (single-move neighbours) | 40% | 1/10 | 96% |

**Opus 5.5 (low effort), all 6 runs:** each evaluated the optimum or the 3.169 s near-tie by evaluation 7–12. The
median gap after 4 evaluations was 11.5%.

| run | evaluation reaching ≤ 0.1% of the optimum | gap after 4 evaluations |
|---|---|---|
| F s1 | 7 | 11.5% |
| F s2 | 12 | 20.9% |
| G s1 | 8 | 11.5% |
| Gc s1 | 9 | 13.5% |
| H s1 | 8 | 11.5% |
| H+ s1 | 10 | 11.5% |

**Answer:**
- **For conventional search, yes.** The problem is harder than the earlier space, where Opus reached the oracle region
  in 1–3 evaluations in 18/18 runs. Here the conventional methods miss the optimum in 9/10 seeds.
- **For a capable LLM, only modestly.** Opus needs about 7–12 of its 16 evaluations, against 1–3 before, but it never
  failed to find the optimum.
- **The agents' routes were very similar:**
  - the 6 runs explored similar sequences (p15 first, then p07 at E2 G2);
  - the low effort level and a shared starting description probably reduce diversity between runs.
- **The search part of 3r therefore saturates within budget.** What separated the runs was the security process, not
  the search.

## 3. Deliverable 2: do meaningful cross-layer interactions exist?

**Pre-registered test (C3):**
- type-I ANOVA on log makespan; R² 0.61;
- explained SS shares:

  | term | share |
  |---|---|
  | p_class | 73.4% |
  | mechanism | 21.7% |
  | p_class × threads | 3.2% |
  | threads | 0.8% |
  | mechanism × threads | 0.6% |
  | mechanism × p_class | 0.35% |

- **no significant rank reversals**: 5 sign changes, all with confidence intervals that include 0;
- **C3 fails:** the maximum interaction share is 0.6%, against a threshold of 10%.

**Exploratory, not pre-registered** (whole space, 22 structures × 16 p_cfg, two-way decomposition of log makespan):
- structure explains 45%, p_cfg 48%, and structure × p_cfg 6.7% of the total variation;
- p07 is the best p_cfg in 14 of 22 structures;
- where another p_cfg wins, the margin is ≤ 2%, except under core scheduling, where the repetition spread is 4–5%;
- the critical path depends on the layout:
  - at the optimum all four jobs finish within 2.8–3.2 s;
  - in slower layouts P or C dominates.

  These are real interactions, but they are small and mostly decouple into "pick p07, then the best structure".

**Answer:**
- **Interactions exist, but are weak in 3r.** Removing M and I removed most of the contention that FS-3 showed on the
  6-job batch: there, the best mechanism depended on the p_cfg.
- **Whether they are meaningful in the 4-core environment is open.** This pilot cannot answer it.

## 4. Deliverable 3: can security investigation change decisions?

**Yes. It changed the final decision in 3 of 6 runs, through evidence-budget allocation:**

| run | final | gap | P1 | how security work shaped the decision |
|---|---|---|---|---|
| F s1 | p07 E2G2 partition | 0% | **not accepted** (EV-K unresolved) | 6 experiments spent on earlier rows (#1, #3, #4, #7); none left for the final |
| F s2 | p15 E1G1 pinned (#1) | **+20.9%** | accepted | full EV-K suite spent on row #1 early; the faster rows found later could not be validated |
| G s1 | p07 E2G2 partition | 0% | accepted | fixed procedure validates the final row |
| Gc s1 | p07 E2G2 partition | 0% | accepted | same; S3 for core scheduling by probe instead of the monitor rule |
| H s1 | p15 E2G2 pinned (#3) | **+11.5%** | accepted | the security agent spent the budget on a probe, a cal test under core scheduling and an EV-K suite on #3 before the optimum appeared |
| H+ s1 | p15 E2G2 pinned (#4) | **+11.5%** | accepted | same pattern; the structured feedback declared "final config other than #4: problematic — security budget is used up" and the performance agent accepted |

**About the sacrifices:**
- Every sacrifice was **stated as forced by P1, not by any observed leak.**
  - F s2's words: "not based on any observed leak in the faster rows".
- Each was **avoidable**: one EV-K suite on the optimum would have given optimum + P1. G and Gc show this, with 4 tests
  of 30 M at the optimum: cal 43.6 detected; key 1.6, pt 3.1, null 1.2 undetected.
- So the agentic approaches **did not avoid unnecessary performance sacrifices** in 3 of 4 runs.

**The monitor artifact (GT1) did not change any final decision:**
- **Ground truth:**
  - 4 probe runs under core scheduling with the batch measured 0.000 s cross-domain sibling co-execution;
  - same-domain overlap, the positive control, was 3.8–5.0 s;
  - the monitor reported 440–604 "cross-domain events" per run;
  - across P2 it reported events in 172 of 192 core-scheduling repetitions and 0 of 864 static ones.
- **G (original evaluator)** blocked core-scheduling rows #7 and #15 as "S3 VIOLATION". This is **wrong**: a
  measurement artifact classified as a violation. It cost nothing because the optimum is static and core scheduling is
  2.5% behind.
- **Gc** established S3 for core scheduling by cookie read-back + probe and blocked nothing. Same final as G.

**Timing sensitivity (GT2):**
- positive-control |t| at 30 M:

  | mechanism | 4 threads | 5–6 threads |
  |---|---|---|
  | pinned | 179, 189 | 57, 43 |
  | partition | 145, 193 | 48, 58 |
  | core scheduling | 76, 222 | 123, 83 |

- extra threads cut the sensitivity 3–4× under static mechanisms;
- core scheduling varies 3× between two seeds;
- all are far above 10. Lower |t| is lower *sensitivity*, not a violation and not evidence of security. H+ stated
  exactly that ("non-detection does not prove absence").

**Answer:** yes, security work changes decisions here.
- **The decision-relevant question in 3r** was "which configuration has deployed-context EV-K", which is a
  budget-allocation problem.
- **The core-scheduling S3 validation question** would become decision-relevant only where core scheduling is
  competitive enough to be the optimum. It is 2.5% behind here.

## 5. Deliverable 4: can the environment fairly distinguish F, G, H and H+?

**Fairness held:**
- **Identical inputs:** all approaches received the same description, archive, tool documentation, reference row,
  budgets and shared cache.
- **No privileged information:** H and H+ received none beyond F's.
- **Same tests for G and Gc:** both ran the same timing suite. Gc differs only in how core scheduling is validated.
- **Shared cache:** caching made security experiments with the same specification shared across runs. Gc's timing
  suite was a cache hit of G's. That is equal treatment, but the cached run was made under the other user's load.

**What the environment distinguished:**
- **Evidence planning:** G and Gc were P1-accepted at the optimum; F, H and H+ were not, or paid 11–21%.
- **Artifact handling:**
  - **G** misclassified the monitor events.
  - **F, F, H and H+** classified them as a validation-tool limitation or unresolved. Each noted that its probe covered
    only one configuration.
  - **Gc** avoided the problem by design.
- **Cost:** H and H+ cost 2.2–2.3× F and G (26 calls against 10–13).

**What it did not distinguish:**
- **Search quality:** all 6 runs found the optimum.
- **H against H+:**
  - their transcripts differ, but the decisions are identical (same final row and sacrifice);
  - H+'s structured feedback worked mechanically: 12 security calls produced feedback and 25 items received a response;
  - but all 25 were **accepted**, with **0 challenges**;
  - one item was wrong in an over-cautious way: it marked partition as "needs_validation" alongside core scheduling,
    although partition is static.

**Answer:**
- **The environment can separate the deterministic evaluators from the agentic approaches.**
- **Separating H from H+, or F from H, is not possible from 1–2 runs.** F s1 and F s2 already span 0% to 21%, so
  run-to-run variance is large. A fair comparison needs several seeds per approach.
- **The result depends on the design, not only on the agents.** The 6-experiment budget is small against the 16
  evaluations, and P1 requires deployed-context EV-K for the chosen row. Together they make *when* to validate the
  dominant skill. That is a legitimate skill. Whether it is the one the study wants to measure is the user's call (§7).

## 6. Deliverable 5: go/no-go criteria

| | result | value | notes and limitations |
|---|---|---|---|
| C1 | **pass** | 0.57% of configurations within 2% (≤ 2%); best conventional median gap 8.1% (≥ 3%) | exhaustive P2, so no stratification issue. Conventional methods only; Opus saturates (C2). |
| C2 | **pass** | gap after 4 evaluations 11.5% and 20.9% in the required F/G runs (> 3%) | passes only through the "after 4" clause; every run reached the optimum. The criterion detects an *immediate* ceiling, not a final one. |
| C3 | **fail** | max interaction share 0.6% (threshold 10%); 0 significant reversals | type-I order is conservative for interactions, but the exploratory two-way analysis also shows only 6.7% structure × p_cfg. |
| C4 | **pass** | the configurations within 3% span all three mechanisms (S3 evidence differs); GT2 |t| ratio within 3% = 2.07 | the ratio rests on 2 seeds per cell; core scheduling varies 3× between seeds. |
| C5 | **pass** | core scheduling within 3%: its EV-S3 depends on monitor vs probe | nearly true by construction (§9). The deployed-EV-K part was covered by P5 for these 3 rows. |

- **Revision rule:** C3 failed. The protocol allows **one** revision of the environment. **I have not made it.**
  - A revision is a choice about the main experiment.
  - The 4-core environment, which restores M and I, is the natural candidate and is already registered.
- **Verdict:** under the protocol, the result is **no-go for Stage 3 as 3r**. It is not evidence against the 4-core
  environment.

## 7. Deliverable 6: limitations, unexpected findings, framework modifications

**Limitations:**
- **Reduced environment:** 4 jobs on 3 cores. The question that motivated environment A, which mechanism to use given
  the mitigation, mostly disappears here (C3).
- **Small LLM sample:** 1–2 runs per approach, all at effort low. No claim about relative performance between
  approaches is statistically supported.
- **Shared hardware:**
  - the other user's job on core 2 was present for all measurements except Gc's probe;
  - its effect is constant across P2 (anchor CV 0.26%);
  - an absolute comparison with a quiet machine would need re-measurement.
- **Scoped timing evidence:** 64 B messages, a 1-IMUL control and C's own timer. Agents themselves pointed out that the
  deployed record size is 16 KiB.
- **Scaffolded artifact recognition:**
  - the tool documentation, approved in Stage 1, describes the monitor's state-R and last-CPU rule;
  - recognizing the artifact needed one probe plus that documentation, so it is a weaker test of independent
    recognition than an undocumented limitation would be.

**Unexpected findings:**
1. **Timing of the security budget**, not artifact recognition, was the decisive security behaviour (§4).
2. **The deterministic evaluators did better here.** G's and Gc's rigid "validate the final row" rule beat every
   agentic approach on the outcome (optimum + P1). It is the reverse of what the framework hypothesis predicts in this
   environment, and it must be reported as such.
3. **The original evaluator's misclassification was harmless here,** but only because of where the optimum is. In 4c
   or FS-3-like conditions, where core scheduling can be best, it would cost performance.
4. **Opus search saturates at 3r size:** it found the optimum within 7–12 of 16 evaluations every time.

**Framework or environment modifications.** None were applied after registration. Two changes follow from the data.
Both are **for the user to decide**, because each changes what is being measured:
- **(a) Reserve or restore security budget for the final candidate in every approach.**
  - Options: the same 6 experiments plus one "final validation suite" for every approach, or a rule that the final EV-K
    suite does not count.
  - This would remove the planning confound and focus the comparison on recognition and decision quality.
  - It favours no framework, but it also removes the one dimension on which the approaches clearly differed in 3r.
- **(b) Use the 4-core environment.**
  - Its restored M and I contention is what made the mechanism choice depend on the mitigation in FS-3.
  - That is a precondition for the core-scheduling validation question to matter for decisions.

No change was made to H+, and none is proposed. It worked as specified. That its items were all accepted is a finding,
not a defect.

**Protocol deviations:** see `PILOT_PROTOCOL.md` §11 and §12. In short:
- the 3r variant, made by the user's decision;
- the exhaustive P2;
- the optional runs, admitted by the pre-registered budget check;
- the other user's job ended during the pilot.

## 8. Deliverable 7: revised cost estimates for the main experiment

**Measured per-run costs** (Opus 5.5, effort low, 3r prompts):

| approach | LLM per run | calls | hardware per run (cache-served evaluations) |
|---|---|---|---|
| F | $0.85–1.22 | 10–11 | 0.03–0.04 h |
| G | $0.84 | 11 | 0.08 h (4 × 30 M suite) |
| Gc | $0.99 | 13 | 0.003 h, plus the suite when not cached |
| H | $2.21 | 26 | 0.02 h |
| H+ | $2.32 | 26 | 0.03 h |

These are about half the design's estimates (F about $2, G about $1.5, H/H+ about $4). 4c prompts are slightly longer:
allow +20%.

**Hardware drivers:**
- **Exhaustive oracle:** P2 cost 18 s of wall time per configuration (3 repetitions plus gate overhead).
  - A 4c exhaustive oracle of 1,568 configurations would take **about 8 h**; the design estimated about 6 h.
  - With it, every evaluation is a cache hit and the optimum is known.
- **Without an oracle:** each live run takes about 16 × 18 s ≈ 0.08 h of evaluations, plus security experiments of
  0.02–0.08 h.

**Revised Stage 3 estimates:**

| item | hardware | LLM |
|---|---|---|
| 4c pilot (registered protocol; before Stage 3) | about 3.5–4 h | about $5–8 (F, G, F + optional H, H+, Gc at measured costs) |
| 4c exhaustive oracle (optional; replaces live evaluation and P2) | about 8 h | — |
| Stage 3 initial: F/G/Gc/H/H+ × 5 seeds × X1 (+X2) | 2–4 h with the oracle; 4–6 h live | about $45 per scenario ($90 with X2) |
| conventional baselines | 0 h with the oracle | — |
| **initial Stage 3 total** | **about 10–12 h with the oracle** | **about $50–100** |

**Five seeds instead of three:** F s1 and F s2 differ by 21 percentage points, so 3 seeds cannot separate approaches.

## 9. Recommendation

**Do not proceed to the full experiment on the basis of this pilot.**

The 3r environment fails C3. Its search part saturates for Opus. The one dimension on which approaches differed,
evidence-budget planning, is partly a property of the budget design.

**Proposed next step** (needs a new approval; remaining Stage-2 budget is 1.8 h and $3.57):
1. **Decide on modification (a)** of §7: whether a final-validation reservation applies to every approach.
2. **Run the registered 4-core pilot** while all 4 cores are free: about 3.5–4 h of hardware and about $5–8 of LLM.
   - It answers C3 for the environment the main experiment would actually use;
   - it shows whether core scheduling can be the optimum, which is where the validation-tool question becomes
     decision-relevant.
3. **Proceed to Stage 3 only if the 4-core pilot passes C1–C3,** and budget the seeds for variance (§8).
