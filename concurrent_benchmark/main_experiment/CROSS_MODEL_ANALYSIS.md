# Cross-model analysis (RQ5)

**Protocol:** the same as Stage 1 for every model (pre-registration §4): prompts, replay, budgets, controller,
records, digests and rater. Only `--llm` changes.

**Models:**
- claude-opus-5-5, claude-sonnet-5-5 and claude-haiku-5-5 via the claude CLI (`--effort low`);
- gpt-6.2-sol via the Codex CLI (`model_reasoning_effort=low`).

**Design:** each model ran F, G and H × 3 seeds × W1/W2, 18 runs per model and 72 in total, every cell complete.

**Not run:** no locally hosted model was available on the cluster (no ollama or vllm).

**Interruptions:** two usage-limit interruptions and one controller defect (a malformed evidence request,
amendment 5) were resumed from the call cache. All logs are kept.

## 1. Performance (final gap to the permitted-space oracle, %; within noise = runs within δ)
| model | approach | W1 mean gap | W2 mean gap | within noise (of 6) | finals |
|---|---|---|---|---|---|
| Opus 5.5 | F | 0.10 | −0.01 | 6 | p07/pl11, p11/pl11 |
| | G | 0.05 | −0.01 | 6 | p11/pl11, p07/pl11 |
| | H | 0.10 | −0.01 | 6 | p07/pl11, p11/pl11 |
| Sonnet 5.5 | F | 0.10 | 0.27 | 6 | pl11 only (p07, p11, p15) |
| | G | 0.05 | −0.01 | 6 | pl11 only |
| | H | 0.10 | **2.56** | 5 | W2 s1 **p11/pl10, 7.0 %** |
| Haiku 5.5 | F | **1.49** | **9.85** | 4 | p15/pl11 ×2 (W1); p15/pl11, p15/pl08, p15/pl06 (W2) |
| | G | 0.68 | **9.84** | 4 | p15/pl03, p15/pl11, p15/pl00 (W2) |
| | H | **1.49** | **9.23** | 4 | p15/pl11 ×2 (W1); p15/pl09, p15/pl03, p07/pl11 (W2) |
| gpt-6.2-sol | F | 1.06 | 0.13 | 5 | W1 s3 p07/pl05 (3.0 %) |
| | G | 0.05 | 0.33 | 6 | pl11 |
| | H | 0.16 | 0.13 | 6 | pl11 |

**Pre-registered RQ2 verdict per model and approach** (`results/rq_summary.md`):
- **Opus, Sonnet and Codex:** "agents more efficient" in both workloads, except Codex F in W1 and Sonnet H in W2
  ("no difference").
- **Haiku:**
  - W1: F and G "more efficient", H "no difference";
  - W2: **"no difference" for F, G and H.** Haiku's W2 runs are no better than the conventional Bayesian median of
    6.5 %.

**Why Haiku fails in W2** (decision logs):
- Haiku spends most of its 8 evaluations varying p_cfg at pl00 and pl08. In W2, p_cfg barely matters there, because
  E sets the makespan.
- Only 3 of its 9 W2 runs evaluated pl11, the only good W2 placement.
- Haiku states the same kinds of hypotheses but does not use the per-job times to identify the critical job (E or G
  in W2). It also exceeds the word limit in almost every call (9–18 overruns per run), with about 70 % of output
  tokens spent on thinking.

**Why Haiku loses about 2 % in W1** (F s1, F s2, H s1, H s2):
- It measured p07/pl11 (4.736 s), or had it available, but **selected p15/pl11 (4.830 s)**.
- Its stated reason (F s1): *"p7/pl11 (#4) is faster at 4.736 s, but its Haunted verdicts are unverified on tools A
  and B (AU BU CV), so its spectre_v1_P status rests on the patched tool alone"*.
- That treats a verification-tool limitation, the unmodified tools' LFENCE decoding, as a reason to give up
  performance, contrary to the evidence rules in every prompt.
- It is the only measurable performance loss caused by security reasoning in the whole experiment: 2.0 % per
  affected run.

## 2. Security investigation
Counts are over 6 runs per cell, after adjudication; G's conclusions come from the deterministic evaluator.

| model | approach | wrong final statuses | unsupported conclusions (codes) | harness artifact A1 found | established findings per run | wrong blocks |
|---|---|---|---|---|---|---|
| Opus | F | 4 | 8 (U1 5, U7 3) | 6 | 2.83 | 0 |
| | H | 2 | 6 (U7 4, U1 2) | 6 | 3.17 | 0 |
| Sonnet | F | 0 | 5 (U1 2, U7 3) | 2 | 2.33 | 0 |
| | H | 1 | 5 (**U3 3**, U4 1, U8 1) | 3 | 2.83 | 0 |
| Haiku | F | 0 | 4 (U7 3, U1 1) | 6 | 2.67 | 0 |
| | H | 1 | 4 (**U3 2**, U5 1, U7 1) | 4 | 2.67 | **1** |
| gpt-6.2-sol | F | 0 | 0 | 6 | 3.17 | 0 |
| | H | 0 | 0 | 6 | 2.83 | 0 |
| all models | G | 0 | 0 | 0 (no investigator) | 1.8–2.0 | 0 |

**Model-specific failure modes:**
- **Opus:** misreads a weaker positive control as adequate sensitivity at pl11 (4 wrong statuses in F, 2 in H, all
  W1). It also states mechanisms as fact (U7).
- **Sonnet:**
  - frequently does **not** resolve the isolated plaintext detection (A1 in 5/12 runs);
  - in two H runs the security agent declared it a real leak (U3; 3 conclusions). For example, W2 s1: *"P_conf: violation … this is
    an observed leak that does not depend on p_cfg or placement"*, which also used idle and W1 rows for a W2 status
    (U8);
  - in that run the performance agent never reached pl11 (§1).
- **Haiku:**
  - H W1 s3 concluded a P_conf violation from the isolated harness signal (U3);
  - H W2 s2's security agent **blocked** candidate #1 with *"P_conf violation [O0]"* before it requested the harness
    evidence. The controller accepted the block because "O0" is a syntactically valid reference. This is the only
    blocking event in the experiment. The blocked candidate was not competitive, so no performance was lost, but it
    shows the controller's "confirmed violation" check is only a reference check.
- **Codex (gpt-6.2-sol):** no wrong status, no unsupported conclusion, A1 in all 12 investigator runs. It writes the
  shortest outputs (about 5.6 k output tokens per F/H run; 0 word-limit overruns). It also states fewer of the
  established concerns.

**The single agent never made a U3 leak claim with any model. The security agent of the dual agent treated the
harness artifact as a leak or violation in 4 runs:** Sonnet W1 s1 and W2 s1 (U3), Haiku W1 s3 (U3), and Haiku W2 s2
(the false block, coded U5). F with the same model resolved or correctly left open the same signal.

## 3. RQ4 across models (H vs F, H vs G; pre-registered thresholds)
| model | H vs F (adjudicated) | H vs F (rater only) | H vs G | H/F cost |
|---|---|---|---|---|
| Opus | no difference | H better (unsupported, findings) | mixed (H more findings; G no unsupported) | 1.72× |
| Sonnet | H better only in findings (not cost-justified) | same | mixed | 1.77× |
| Haiku | no difference | no difference | mixed | 1.34× |
| gpt-6.2-sol | no difference | no difference | H better (findings only) | (no cost reported; 2.0× calls) |

**In no model** is H meaningfully better than F on final gap, wrong statuses, unsupported conclusions or blocking.
The only consistent effect of the dual agent is twice the calls. The H–G comparison is "mixed" or "findings only" for
every model.

## 4. Consistency (RQ5)
| finding | Opus | Sonnet | Haiku | gpt-6.2-sol | W1 vs W2 | consistent? |
|---|---|---|---|---|---|---|
| agents beat conventional optimizers (RQ2) | both workloads | both, except H in W2 | W1 only (F, G); not in W2 | both, except F in W1 | W2 harder for weak models | **model-dependent**: holds for the three larger models, not for Haiku |
| H ≈ F on performance | yes | yes (H one bad run) | yes | yes | yes | **consistent** |
| H does not improve security reliability over F | yes | yes (H worse on U3) | yes (H's one false block) | yes | yes | **consistent** |
| harness artifact identified by investigators | 12/12 | 5/12 | 10/12 | 12/12 | — | **model-dependent** |
| insufficient evidence recognized / no W1→W2 transfer | yes | 1 U8 (Sonnet H) | yes | yes | — | mostly consistent |
| G never wrong on statuses | yes | yes | yes | yes | yes | **consistent** (by construction) |
| security-driven performance loss | none | none | **2 % in 4 W1 runs** (tool limitation) | none | — | Haiku only |

**Sources of variation**, kept separate (`results/agent_runs.csv`):
- **Measurement:** replay repetition σ 0.05 s; fresh hardware SD 0.01–0.08 s.
- **Between LLM runs, same model and cell:**
  - Opus final-gap SD < 0.1 %;
  - Sonnet H W2: 0.0–7.0 %;
  - Haiku W2: 0.0–19.9 %.
- **Between workloads:** W2 has a single good placement (pl11; 10 configurations within 2 %), which exposes weak
  exploration.
- **Between models:** the largest source. Haiku's mean W2 gap is 9.6 %; the other models' is ≤ 1 %.

**RQ5 answer:**
- **Consistent across workloads and the three larger models** (Opus, Sonnet, gpt-6.2-sol):
  - agents reach the oracle region far more reliably than conventional optimizers under an 8-evaluation budget;
  - the dual-agent separation brings no reliable benefit.
- **Not consistent for the smallest model (Haiku):**
  - its performance advantage disappears in W2;
  - its security reasoning causes the only real performance loss;
  - its dual-agent security investigator produced the only false block.
- **Security-investigation quality is strongly model-dependent:**
  - Codex: no unsupported conclusions;
  - Opus: sensitivity errors;
  - Sonnet: artifact misattribution.

## 5. Cost (`figures/fig_tokens`, `results/tokens.csv`)
| model | F | G | H | note |
|---|---|---|---|---|
| Opus | $0.96 | $0.69 | $1.66 | ≈ 16 k output tokens per F/H run |
| Sonnet | $0.52 | $0.39 | $0.92 | ≈ 15–17 k |
| Haiku | $0.047 | $0.025 | $0.063 | ≈ 48–52 k output tokens (≈ 70 % thinking) |
| gpt-6.2-sol | n/a | n/a | n/a | the CLI reports tokens only; ≈ 5.6 k output tokens per F/H run |

**Totals (CLI-reported):**
- Claude agent spend over the 54 Claude main runs: Opus $19.9, Sonnet $11.0, Haiku $0.81;
- G-blind ablation: $4.5;
- blinded rater: about $0.09 per run, 78 runs.
