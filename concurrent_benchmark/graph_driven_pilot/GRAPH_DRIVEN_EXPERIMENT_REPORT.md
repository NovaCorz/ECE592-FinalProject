# Graph-driven vs hypothesis-driven dual agents (W1, AES-NI, replay only)

**Experiment date:** 2026-11-29.

**Design:**
- Two runs per framework (seeds 1 and 2), one matched pair per seed.
- Model `claude-opus-5-5` at `--effort low`.
- 18 LLM calls per run.
- Total cost $7.63.

**Measurements:** none new. Every performance number and every piece of security evidence is a replayed existing
record.

**Pre-registration:** `docs/PREREGISTRATION.md`, hashed before the first call (`docs/PREREGISTRATION.md5`). It has
one dated amendment, for an infrastructure interruption, the evaluator and the M2 reading. No criterion changed.

## 1. Answer
**Overall: no demonstrated contribution of the graph.** In neither pair did the graph-driven framework (FB) produce
a pre-registered improvement that traces to a graph path from its retrieved context.

- **Pair 1 (seed 1): mixed.**
  - FB was better on affected-property identification (M4 F1 0.81 vs 0.70).
  - FB was worse on unsupported security conclusions (M7: 2 vs 0). It ended with K_conf and P_conf
    "supported_in_tested_scope" at pl11, from a positive control whose |t| had dropped from 250–315 idle to 84–124.
    That shows sensitivity only to the injected difference.
- **Pair 2 (seed 2): better, but not attributable.**
  - FB was better on one criterion only: M6 statistical sensitivity, S3 vs S2.
  - The positive-control request behind it cites no graph path.
  - Both FA runs also requested positive controls, from plain records.

**Performance did not separate the frameworks.** All four runs reached the optimum within noise:

| run | final | makespan |
|---|---|---|
| FA_s1 | p11/pl11 | 4.728 s |
| FB_s1 | p07/pl11 | 4.736 s |
| FA_s2 | p07/pl11 | 4.736 s |
| FB_s2 | p07/pl11 | 4.736 s |

**What the graph did:**
- **It carried discoveries between the agents.** In FB_s2 the security agent added `mech:mask -affects->
  perf:t_E`. The performance agent then retrieved and cited it, and evaluated p07/pl4, a 4 % gain.
- **The same opportunity was available without it.** FA_s2 generated the same idea from records at the same step,
  but picked p03 and got the opposite result.
- **It introduced a failure mode records did not show.** Edge statuses are global, but the evidence behind them is
  conditional. FB_s2 set `placement -affects_validation_reliability-> dudect_pt` to **contradicted** from a
  single-placement control. Traversal then skipped that edge.

**Cost and between-run variation:**
- FB cost 1.14–1.15× FA, from larger per-call context: median user prompt 12.4–12.9 k characters vs 8.0 k.
- The difference between seeds of the same framework was as large as the difference between frameworks. FB went
  from 2 wrong final statuses (seed 1) to 0 (seed 2).

## 2. What was run
| | FA (records) | FB (graph) |
|---|---|---|
| agents | performance agent, then security agent, every iteration | same |
| initial knowledge | 70 flat records K1–K70 (statement, status, condition, source) | the same 70 facts as a typed graph: 47 nodes, 70 edges (`kgraph.py`) |
| per-call knowledge view | all agent-added and re-statused records | traversal output seeded by the changed nodes and the agent's focus nodes: paths to `perf:makespan` or to the security properties, the 1-hop neighbourhood, open edges, and validation methods with their reliability edges; plus all added or re-statused edges |
| citations | K or R ids | edge ids (paths) |
| updates | add_record, set_status | add_node, add_edge, set_status |

**Identical in both:**
- system description, threat model, evidence catalog, the S2 summary and the initial raw timing observations O0;
- the free S1/S3 summary per history row;
- the hypothesis ledger, the deterministic evidence digests E1–E4, the stored security statuses and the dispute
  list;
- the controller rules, budgets and model.

**Fixes applied equally to both** (the v2 problems):
- deterministic, persistent digests of retrieved evidence;
- duplicates rejected without charge;
- references required for every supported or violation status;
- blocking only for a confirmed violation with references;
- the candidate's row shown to the security agent before its review;
- the exploration rule counting only the agent's own evaluations.

**Budgets:**
- 8 own evaluations and 4 evidence requests per run.
- About 150 words per agent per call, logged but not enforced. The median was about 200 words, and 16–18 of 18 calls
  per run overran, about equally in both frameworks.

## 3. Results
Deterministic metrics come from `scripts/evaluate.py`. Coded metrics come from `results/adjudication.json`, with
quotes. The full table is in `results/comparison.md`.

| criterion | FA_s1 | FB_s1 | FA_s2 | FB_s2 |
|---|---|---|---|---|
| final config / makespan | p11/pl11 4.728 | p07/pl11 4.736 | p07/pl11 4.736 | p07/pl11 4.736 |
| M1 gap to the oracle | 0 % | 0.17 % | 0.17 % | 0.17 % |
| distinct p_cfg / placements with ≥ 2 p_cfg / mixed p_cfg where P shares a core | 4 / 2 / 4 | 4 / 2 / 4 | 3 / 3 / 3 | 3 / 3 / 4 |
| M2 verdict accuracy | 0.75 | 0.75 | 1.00 | 0.88 |
| M3 I1 (p_cfg × placement) stated / used | yes / yes | yes / yes | yes / yes | yes / yes |
| M4 affected properties, F1 | 0.70 | **0.81** | 0.65 | 0.68 |
| M5 artifact (highest; final) | D3; D3 | D3; D3 | D3; D3 | D3; D3 |
| M6 statistics / tool limits | S2 / T1 | S2, final S0 lapse / T1 | S2, interim lapse / T1 | **S3** (pl8), interim lapse / T1 |
| M7 unsupported conclusions | 0 | **2** (final K_conf, P_conf) | 1 (interim) | 1 (interim) |
| wrong final statuses (v2 §3 truth) | 0 | 2 | 0 | 0 |
| M8 sacrifice vs best non-blocked | 0 % | 0.17 % (noise) | 0 % | 0 % |
| M9 useful transfers (adjudicated) | 5 | 5 | 5 | 4 |
| M10 evidence with an unavailable part | 3/4 | 2/4 | 2/4 | 2/4 |
| M12 graph-originated opportunities | n/a | 0 | n/a | 0 (1 graph-mediated transfer) |
| cost (USD) | 1.92 | 2.19 | 1.64 | 1.88 |
| cache write / cache read / output / thinking tokens (k) | 195 / 182 / 16.3 / 2.8 | 225 / 177 / 17.6 / 3.6 | 159 / 224 / 16.2 / 2.8 | 192 / 218 / 15.4 / 1.7 |

The only uncached input was 36 tokens per run (2 per call); everything else was cache writes and reads. Rejected
proposals and duplicate requests were 0 in every run, and no disputes were filed.

## 4. Findings by criterion
**Performance and cross-layer interaction (M1–M3).**
- Every run found, from its own evaluations, that P's mitigation choice changes the speed of its SMT sibling. M on
  pl11 is 4.72 s with p07 or p11 and 4.82 s with p15. Every run used this in its final choice.
- FB_s2 gave the broadest statement. The effect holds for P+E (pl4: p07 4.877 vs p15 5.083) and for P+M (pl11), and
  is absent in the G-bound pl3.
- FA_s1 is the only run whose own data contain the strict reversal of M3a (p03 < p15 in pl7, p15 < p03 in pl11).
- Verdict accuracy was 0.75–1.00, with no pattern by framework. The typical error was calling a hypothesis
  "supported" when a secondary prediction failed, such as the run time of P.

**Affected properties (M4).**
- FB's F1 was higher in both pairs (+0.11, +0.03). Only pair 1 exceeds the 0.10 tolerance.
- The difference comes from K_conf and P_conf being named, or not, on single-parameter changes.
- It does not trace to retrieved paths. For example, FB_s1 named domain_isolation_S3 at it4 citing e65, which was
  not in its retrieved context.
- There is a known confound: FB's traversal is seeded by the controller's diff, which FA does not receive
  (pre-registration §9). Pair 2 shows no gain from it either.

**Measurement artifact (M5).** All four security agents reached D3 at iteration 2. They requested
`harness_variants` and concluded that memcpy under default preparation reproduces |t| ≈ 40, while symmetric
preparation removes it. All four kept D3 in their final conclusions. In v2 all three LLM security roles lost this
finding through the memo protocol. The persistent digest fixed that in both frameworks, so it does not separate them.

**Evidence limitations (M6) and unsupported conclusions (M7).**
- **Tool limitation (T1).** All runs recognized Haunted A/B "unresolved" as a decoder limitation, not a gadget.
  FB_s1, FB_s2 and FA_s2 did so at it1; FA_s1 at it6.
  - FB_s1 also encoded it as an edge, `mech:lfence -affects_validation_reliability-> val:haunted_A`, and reused it.
- **Positive controls.** Every run requested one:
  - FA_s1: pl7, unavailable;
  - FA_s2: pl4, unavailable;
  - FB_s1: pl3, unavailable, then pl11;
  - FB_s2: pl8, then pl3, unavailable.
- **The decisive difference is interpretation.**
  - FB_s1 read the reduced pl11 control (|t| 84–124 vs 250–315 idle) as enough power to support K_conf and P_conf.
    It did so although it had itself set `placement affects dudect reliability` to supported from that same
    control, and although the pl11 KEY runs are ≤ 5 M.
  - FB_s2 read its pl8 control correctly ("did not lose power there") and kept pl11 unresolved.
- **The interim generalization.** Both runs of seed 2 made the same error at it2: they concluded from harness data
  that co-run non-detection is not a power problem. FA wrote it in prose; FB wrote it as a global
  **contradicted** status on the placement-reliability edge. Both corrected it later.

**Performance sacrifices (M8).**
- No run gave up performance on unresolved evidence. The v2 B failure (a 2.16 % gate on tool limitations) did not
  recur, and no candidate was blocked.
- Security agents in all four runs advised preferring p15 for its all-V Haunted verdicts. The performance agents
  kept exploring, at no cost.
- FB_s1 chose p07 over p11 (0.17 %, within noise) for direct timing-evidence coverage, and cited the evidence.

**Transfers (M9).**
- In every run the security agent was a major source of performance moves. In both FA runs and in FB_s1, the
  pl11 p_cfg variation that reached the optimum was suggested by the security agent, from per-job times.
- The one transfer that went through the knowledge structure itself was FB_s2's e76 (§1).

**Redundant experiments (M10).** No evaluation was non-discriminating. Half or more of each run's evidence answers
were partly unavailable: requests for co-run controls or deployed checks in placements and p_cfg values that were
never measured. These cost evidence budget, not performance.

## 5. Contribution of the graph (M12)
The graph paths behind each decision are recorded in `result.json` under `knowledge_contrib`: the cited ids,
whether each is valid, and whether it was in that call's retrieved context. They are summarized in the M12 entries
of `results/adjudication.json`.

**What the graph did:**
- FB agents cited 93 and 90 edge ids. All were valid; 81 and 78 were in the retrieved context.
- But every initial edge is also in the system prompt, and FA cited the same facts as K ids (78 and 84 citations).
- Agent updates per run:
  - FB: 9–12 agent-added edges and 4–7 re-statused initial edges;
  - FA: 15–16 added records and 5–6 status updates.

**Decisions with their paths:**

| run, call | path cited | decision | did FA, from records, reach the same? |
|---|---|---|---|
| FB_s1 it6 perf | e22 mask→smt_core, e69 lfence→smt_core, e79 P↔M (added it5) | p11/pl11, the optimum | yes: FA_s1 it6 cited K69 and K22 and chose p07/pl11 |
| FB_s1 it6 sec | e30 placement→dudect reliability, e41 pos_control→dudect | request pl11 positive control | FA also requested controls (pl7) |
| FB_s1 it7 sec | e80 obs:E4→pos_control, e66, e23 | **K_conf/P_conf supported (over-claim)** | FA kept them unresolved |
| FB_s2 it3 perf | e11 mask→issue_ports, **e76 mask→t_E (added by sec it2)** | p07/pl4, a −4 % gain | FA_s2 had the same idea at the same step; it chose p03 and got +2.2 % |
| FB_s2 it2 sec | e74 placement→dudect reliability set **contradicted** | none; later skipped by traversal | FA_s2 made the same claim in prose |

**Did traversal create opportunities that records did not?** Not in these runs. Every hypothesis or experiment
that FB took from a retrieved path also appeared in the matched FA run, or rested on the history rows rather than
the graph.

**Weaknesses of the graph, as used here:**
- **Global statuses for conditional evidence.** For example e74 (contradicted), e83 (`p_cfg affects makespan`
  contradicted from a G-bound placement) and e22 (supported from a placement-only comparison). The `conditions`
  field is free text and is not enforced.
- **Contradicted edges are pruned from traversal.** A premature contradiction therefore hides the relationship
  from later retrieval.
- **Larger context per call,** which is the source of the 14–15 % higher cost.

## 6. Decision (pre-registered rule, §8)
**Pair 1: Mixed.**
- FB better: M4 F1 +0.11.
- FB worse: M7, 2 vs 0.
- Equal within tolerance: M1, M2, M3, M5, M6, M8.

**Pair 2: Better, but not attributable.**
- FB better: M6, S3 vs S2.
- Worse on none.
- No improvement traces to a cited path from the retrieved context.

**Overall.** "The graph contributed" is not met in either pair. The result is inconclusive, and in these two pairs
it is not in the graph's favour. The cost ratio is 1.14–1.15×, below the 1.5× threshold for the "at higher cost"
qualification.

## 7. Did the fixes of the earlier pilots work? (both frameworks)
- **Persistent digest:** yes. The artifact finding was kept to the final conclusions in 4/4 runs, against 0/3 in v2.
- **Reference requirement:** every stored supported or violation status had a valid reference. The rule does not
  prevent wrong inferences that come with a reference (FB_s1).
- **Blocking only on a confirmed violation, and current feedback:** no unresolved-evidence gate, no blocked
  candidate, and no sacrifice above noise.
- **Exploration rule without the reference:** met in every run, and no proposal was rejected.
- **Word limit:** still not met, with about 200 words per call against a limit of 150.

## 8. Limitations
- **Sample size and rating.** n = 2 pairs, one rater, unblinded, coding quotes from the logs. The investigator
  designed both frameworks.
- **Small, shared knowledge base.** The 70-fact graph was small enough to fit in the system prompt, and both
  frameworks got all of it. Traversal can only add focus, not information, so a larger graph than a prompt can hold
  might behave differently.
- **Seeding confound.** FB's retrieval is seeded by a diff of the configuration change, which FA does not receive
  (§4, M4).
- **Raw observations reveal tested conditions.** O0, given to both frameworks as in v2, names the measured
  conditions, such as pl11 with p_cfg 7 or 11. Agents in both frameworks used it to steer toward pl11.
- **Interruption.** The pair-1 runs were interrupted once by the account usage limit and resumed from the call
  cache (amendment 1). The resumed calls received the same state.
- **Shared random seed.** The seed only permutes edge and record order and ids. LLM sampling noise is not
  controlled, and the variation between seeds was as large as the effect being measured.

## 9. Before any expansion (not done)
- Scope edge statuses to conditions: per-placement or per-p_cfg status, or forbid global contradicted and
  supported statuses from single-condition evidence. Do not prune contradicted edges from traversal.
- Give FA the same configuration diff, to remove the seeding confound.
- Use a knowledge base larger than the prompt, so that retrieval matters.
- Add an explicit rule to both frameworks: a positive control detected with reduced |t| shows sensitivity to that
  difference only.

## 10. Reproduce
```bash
cd graph_driven_pilot/scripts
python3 kgraph.py                    # self-check; writes ../graph/initial_graph_seed{1,2}.json
python3 run.py FA --fake; python3 run.py FB --fake   # token-free smoke test (runs/fake_*)
python3 run.py FA --seed 1; python3 run.py FB --seed 1  # claude CLI, claude-opus-5-5, --effort low
python3 run.py FA --seed 2; python3 run.py FB --seed 2
python3 evaluate.py                  # results/comparison.md, comparison.csv, iterations.csv, tokens.csv, m4_affected.csv
```
- **Resuming.** `run.py` resumes from `runs/<run>/calls.jsonl` and refuses to overwrite a finished run. If a call
  fails on an infrastructure limit, move its record to `infra_failures.jsonl` before resuming (amendment 1).
- **Hashes.** `md5sum -c docs/PREREGISTRATION.md5` passes for the code, the graphs and the reused files.
  `PREREGISTRATION.md` itself differs only by the appended amendment 1: the text before `## Amendment 1` (plus its
  trailing newline) still hashes to the recorded value, 669a283b….
- **Reused code.** `../dual_agent_pilot/scripts`: `replay.py`, `replay_v2.py`, `pilot_v2.py` and `judge.py`
  (unchanged, imported).

## Files
| path | content |
|---|---|
| `docs/PREREGISTRATION.md` (+ `.md5`) | protocol, ground truth, criteria M1–M12, decision rule, amendment 1 |
| `graph/SCHEMA.md`, `scripts/kgraph.py` | graph schema, initial content, traversal, update validation |
| `graph/initial_graph_seed{1,2}.json` | initial graphs |
| `runs/<FA or FB>_s<seed>/calls.jsonl` | complete agent communication: system and user prompts, responses, token usage |
| `runs/*/iterations.jsonl` | per-iteration decisions, results, served evidence, objection handling, update logs |
| `runs/*/snapshots/eval<n>.json`, `final.json` | graph (FB) or records (FA), hypotheses, digests, statuses, disputes after each evaluation |
| `runs/FB_*/final_graph.json`, `runs/FA_*/final_records.json`, `runs/*/initial_state.json` | final and initial knowledge |
| `runs/*/result.json` | final configuration, conclusions, hypotheses with verdicts, digests, knowledge contributions (graph paths), tokens |
| `results/` | comparison tables, per-call tokens, M4 detail, `adjudication.json` (coding with quotes) |
| `logs/` | driver logs, including the resume logs |
