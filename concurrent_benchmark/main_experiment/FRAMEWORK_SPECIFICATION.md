# Framework specification (as implemented for the main experiment)

The framework was frozen before the main runs. Code:
- `scripts/agents.py` (approach H, plus the comparison approaches F and G);
- `scripts/mx.py` (replay, evidence, deterministic evaluator).

It reuses unchanged:
- the record-based dual-agent loop of `graph_driven_pilot/scripts/run.py` (framework FA);
- the replay and evidence layer of `dual_agent_pilot/scripts/{replay,replay_v2,pilot_v2}.py`.

The only additions are:
- the workload-aware replay (W2) and the scope labels on W2 evidence;
- the evidence-interpretation rules of the brief;
- the lightweight security-impact guideline;
- a model-agnostic LLM adapter;
- the approaches F and G on the same infrastructure;
- infrastructure-failure handling that does not cache failures.

No knowledge graph is used.

![framework](figures/fig_framework.png)

## Components
| component | role | implemented by |
|---|---|---|
| **Performance agent** (LLM) | analyses history rows, per-job times and shared records; states a testable cross-layer hypothesis (expected observation, competing explanation); proposes the next configuration; judges earlier hypotheses against cited rows; answers security feedback (`response_to_security`) and may dispute it (`dispute`) | `GR.PERF_ROLE`, `GR.ctx_perf` |
| **Security agent** (LLM) | after every evaluated candidate: what changed in hardware behaviour; which properties and existing validation results are affected; security hypotheses; ≤ 4 targeted evidence requests per run (≤ 2 per call); evidence analysis and its limits; status per property with references; evidence-backed feedback; may raise a blocking objection only for a confirmed violation | `GR.SEC_ROLE` + `SIA_GUIDE`, `GR.ctx_sec` |
| **Shared experimental knowledge** | history rows (configuration, makespan, 2 reps, per-job times, free S1/S3 summary, security status tag); records K1.. (specification and general architectural knowledge) and R.. (agent-added findings with status, **conditions** and evidence); hypothesis ledger (H, SH with verdicts and references); evidence digests E1..; status store; disputes; blocked list; rejected proposals | `GR.Run.ledger`, `knowledge_view`, `apply_updates` |
| **Deterministic evidence digests** | every served evidence item becomes a compact digest of raw numbers with no interpretation. Both agents see all digests in every later call, so nothing retrieved is forgotten. Raw answers are kept in the logs | `GR.digest` |
| **Evaluation interface** | replay of one recorded measurement of the requested permitted configuration; duplicate and requirement-breaking proposals are rejected without charge; the oracle is never exposed | `mx.perf`, `GR.Run.propose` |
| **Security validation tools** (replayed records) | S1: build check, deployed binary, BINSEC/Haunted (3 versions); S2: ptrace identity; S3: policy, read-back and monitor records; dudect plaintext/key tests, positive/negative controls, harness variants, blocked-design frequency test | `replay.ITEMS`, `mx.evidence` |
| **Mandatory policy enforcement** | S1–S3 are checked by the controller before any evaluation (`problem.validate`; the permitted space contains only compliant configurations); free per-candidate S1/S3 summaries and a free S2 summary; the agents cannot change them | `problem.validate`, `mx.free_summary` |
| **Statistical evidence assessment** | dudect thresholds, controls, power notes in the evidence units; the controller downgrades any 'supported'/'violation' without a valid evidence reference to unresolved | `GR.Run.store_status`, `GR.finalize` |
| **Logging and replay** | every LLM call (system prompt, user prompt, raw response, usage) in `calls.jsonl`, cached by step; per-iteration decisions in `iterations.jsonl`; state snapshots per evaluation; failures in `infra_failures.jsonl` | `agents.Run.call` |

## Iteration (H)
1. The performance agent receives:
   - the history;
   - the ledger (hypotheses, digests, statuses, blocked candidates, disputes);
   - the records;
   - the latest security feedback;
   - its own 30-word memo.

   It updates hypothesis verdicts, states a new hypothesis and proposes a configuration.
2. The controller validates the proposal and replays the measurement. A rejected proposal costs nothing; the agent
   retries, with at most 12 proposals.
3. The security agent receives the same shared state and the newest row. It investigates and may request evidence.
   Requests are served immediately and become digests. It assesses statuses with references and gives feedback.
4. Both agents' `updates` add or re-status records, each with conditions and evidence references. A status other
   than hypothesized needs a valid reference.
5. The next performance call sees the feedback. A blocking objection takes effect only for a confirmed violation;
   all other feedback is advisory. Disagreement is recorded as a dispute with the evidence that could resolve it.
   No extra negotiation call is made.
6. **Final step:**
   - the performance agent chooses the final configuration (an evaluated, non-blocked one) and must cite evidence
     for any performance it gives up;
   - the security agent gives final statuses with references, decision-relevant findings and the validation still
     needed, i.e. the unresolved properties.

## Comparison approaches on the same infrastructure
- **F single agent.** One LLM holds both roles. It gets the same duties, guideline, rules, records, digests and
  budgets, with a 300-word limit, the sum of H's two agents.
- **G performance agent + deterministic evaluator.** The performance prompt is identical to H's, except for the
  sentence that names the reviewer. Security feedback comes from the fixed criteria in `mx.det_eval`, which makes no
  requests.

## Guideline text given to the security investigators (F and H)
> REASONING GUIDELINE (a lightweight aid, not a required procedure): for each optimization change, consider which
> hardware behaviour it changes (code path, which job shares C's or P's physical core, shared resources), which security
> properties and which existing validation results that could affect (evidence obtained under other conditions may no
> longer apply), and which validation would best discriminate between competing explanations. Report implications you
> can tie to a mechanism; more concerns are not better.

## LLM independence
`--llm claude:<model>` or `--llm codex:<model>` selects the backend. The adapter normalizes token usage into:
- uncached input;
- cache write;
- cache read;
- output;
- thinking/reasoning tokens;
- cost, where the CLI reports it.

Prompts, budgets, replay and controller rules do not depend on the model.
