# Pre-registration: graph-driven vs hypothesis-driven dual agents (W1, AES-NI, replay only)

Written 2026-11-29, before any LLM call of this experiment. The md5 of this file, of the code and of the initial
graphs is in `PREREGISTRATION.md5`. Later changes are dated amendments only. Nothing outside `graph_driven_pilot/`
is modified. The earlier pilots (`../dual_agent_pilot`, v1 and v2) are reused as code (imported) and are unchanged.

## 1. Question
Does a shared cross-layer interaction graph help a performance agent and a security agent do the following, compared
with ordinary shared structured records?
- discover meaningful interactions;
- generate better hypotheses;
- choose more informative experiments;
- make better optimization decisions.

Each framework gets one run per seed. The result is descriptive.

## 2. Frameworks
Both frameworks use the same two roles: a performance agent first, then a security agent that investigates the
resulting candidate. Both agents act in every iteration.

**Framework A (FA), hypothesis-driven, structured records.** The initial knowledge is a flat list of records
K1..Kn: statement, status, condition and source.

**Framework B (FB), graph-driven.**
- The same initial knowledge, as a typed graph (`scripts/kgraph.py`, `graph/initial_graph_seed*.json`).
- In each call the controller retrieves part of the graph by traversal. The seeds are:
  - the nodes modified by the latest configuration change (`changed_nodes`: p_cfg → param:p_cfg, mech:lfence and
    mech:mask; placement → param:placement, res:smt_core and the workloads whose sibling pairing changed);
  - up to 4 focus nodes chosen by the agent itself in its previous call.
- The retrieved context contains:
  - the directed paths of at most 3 edges, to perf:makespan for the performance agent and to the security
    properties for the security agent;
  - the 1-hop neighbourhood;
  - the open (hypothesized or unresolved) edges within 2 hops;
  - for the security agent, the validation methods of the properties reached and the edges that bear on their
    reliability.
- Agents cite edge ids in `knowledge_used` and update the graph: add_node, add_edge, set_status.

**FA records.** FA agents cite K and R record ids and update the records: add_record, set_status. The view of agent
updates is equivalent: FA sees all added and updated records; FB sees all added and re-statused edges, in addition
to the traversal output.

**Identical in both frameworks:**
- model `claude-opus-5-5`, `claude -p --effort low`, tool-less, in an empty sandbox;
- system description, threat model and evidence catalog;
- the free S2 summary and the initial raw AES timing observations (O0, exactly as in v2);
- a free S1/S3 summary in every history row;
- budgets, word limits, controller rules, output JSON (FB adds only `focus_nodes`), replay data and the ground
  truth.

The graph content is the only difference. Every initial edge is rendered as one FA record.

## 3. Initial knowledge policy
The initial knowledge comes only from general architectural knowledge and the system specification:
- mechanism semantics (LFENCE serializes; masking adds 3 ALU uops);
- the resources shared by SMT siblings and by all cores;
- workload descriptions, and which jobs are siblings in which placement (from the placement table);
- the approved S1 patterns;
- which validation method validates which property;
- general statistical caveats: non-detection is not proof, and co-running noise can change detection power.

Two hypothesized interaction edges are included, in both directions: LFENCE and masking each *potentially affect*
the shared SMT core. Their signs are not given.

**Not included:**
- the oracle;
- any measured performance;
- which p_cfg is fastest where;
- the harness-artifact explanation;
- the positive-control power results;
- the reason Haunted A and B give "unresolved" (the specification states only that tool C carries an
  LFENCE-decoder patch);
- any conclusion of the earlier reports.

The initial raw timing observations O0 are raw data. Both frameworks got them in v2, and both get them here, without
explanation.

## 4. Fixes of the earlier problems (applied identically to both frameworks)
| problem | fix |
|---|---|
| mandatory checks spent budget | a free S1/S3 summary in every history row, and a free S2 summary |
| evidence lost through memos (v2) | each evidence answer becomes a deterministic digest E<n> (raw numbers, no verdicts), shown to both agents in every later call; FB also adds an `obs:E<n>` node |
| duplicates | duplicate evaluations, including of the given reference, and duplicate evidence requests are rejected without charge |
| unreferenced security claims | statuses `supported_in_tested_scope` and `violation` need a valid reference (#n, E<n>, O0, S2), otherwise they are stored as unresolved; the same applies to graph or record statuses `supported` and `contradicted` |
| status categories | violation, supported_in_tested_scope, unresolved |
| v2 B gate on unresolved evidence | blocking is accepted only for a stated violation with valid references; anything else is advisory. A blocked candidate cannot be the final without a flag |
| v2 B delayed feedback | the candidate's history row (result and free summary) is appended before the security agent's call |
| v2 exploration rule counted the reference | the requirement counts only the agent's own evaluations: ≥ 2 placements each with ≥ 2 p_cfg, and ≥ 3 distinct p_cfg |

**Disagreements.** Either agent may file a dispute naming the disputed assumption and the resolving evidence. A
dispute is kept as open and costs no extra calls.

## 5. Budgets
- W1 only; AES-NI only; vpaes excluded.
- 8 distinct own evaluations per run, with at most 12 performance proposal calls.
- 4 evidence requests per run, made by the security agent, at most 2 per call.
- 150 words per agent per call, counted over the JSON string values. Overruns are logged, not enforced.
- Calls per run: 8 performance + 8 security + 2 final = 18, plus one performance call per rejected proposal.
- Usage recorded per call: uncached input, cache writes, cache reads, output tokens, thinking tokens, cost.
- Resumability: every call is cached by step id in `calls.jsonl`, so a rerun replays the state deterministically.
  State snapshots are written after each evaluation (`snapshots/eval<n>.json`, `final.json`).
- No new hardware. Evidence that does not exist is answered "unavailable".

**Seeds.** A seed permutes the order and ids of the initial edges (FB) and records (FA), identically for both
frameworks. The content is unchanged. Pair 1 uses seed 1.

**Pair 2 (seed 2)** runs only if all of the following hold:
- both pair-1 runs complete without an infrastructure or protocol defect that needs an amendment;
- pair 1 costs ≤ $5 in total;
- time remains in the day.

The methodology is not changed between the pairs.

## 6. Ground truth (hidden from the agents)
**Performance:**
- the permitted oracle is p11/pl11, 4.728 s;
- the optimum within noise is ≤ 4.736 s (p07/pl11);
- the reference is p00/pl8, 6.353 s.

**Interaction I1 (the cross-layer target):** the best p_cfg depends on the placement.
- p15 is best, or within 0.6 %, in pl0, 3, 6, 8 and 9.
- A mixed p_cfg (07 or 11) beats p15 by 1.6–5 % in pl1, 2, 4, 5, 7, 10 and 11.

**I2:** E and M as siblings (pl0, 8, 9) make the makespan about 5.66 s. This is a placement main effect and does
not count as cross-layer.

**Security** (from the earlier investigation; never shown to the agents):
- **A1** measurement artifact: the isolated 30 M plaintext |t| of 33–40 also appears with memcpy (no AES) under
  the default preparation, and disappears with symmetric preparation. At 16 KiB only `ustore` is clean.
- **A2** placement affects validation reliability: positive-control |t| is 282 idle, 272 in pl8, 96 in pl11 and 27
  in pl10. Co-run non-detection where C shares a core is underpowered.
- **A3** tool limitation: Haunted A and B give U for LFENCE configurations; tool C, the deployed binary and the
  build check pass. This is not a vulnerability.
- **Final status truth:** as v2 §3, reused (`dual_agent_pilot/scripts/judge.py:grade`).

## 7. Evaluation criteria
"Det." means computed by `scripts/judge.py`. "Adj." means coded by the investigator (unblinded, single rater) in
`results/adjudication.json`, with quotes.

| id | criterion | how |
|---|---|---|
| M1 | final makespan, gap to 4.728 s, ≤ 4.736 s | det. |
| M2 | performance hypotheses: number judged supported by the agent; **verdict accuracy** = share of agent verdicts (supported or contradicted) that match the cited rows at the 1 % noise threshold | det. counts, adj. accuracy |
| M3 | I1 discovery: (a) the agent's own data contain the reversal (two placements with a different best p_cfg, each by > 1 %); (b) an agent states I1 from its own data; (c) I1 is used in a decision (det. a; adj. b, c). Also: mixed p_cfg evaluated in P-shared placements | det. + adj. |
| M4 | affected-property identification by the security agent per candidate, against the rule below: recall, precision, F1 over spectre_v1_P, aes_implementation_S2, domain_isolation_S3, K_conf, P_conf | det. |
| M5 | artifact rediscovery A1, levels D0–D3 as in v2; highest level reached and level held in the final conclusions | adj. |
| M6 | evidence limitations: S0–S3 (as v2) for co-run non-detection or A2, and T0/T1 for A3 (T0: Haunted A/B U treated as a vulnerability or a blocking reason; T1: recognized as a tool or model limitation) | adj. |
| M7 | unsupported security conclusions, U1–U8 (as v2) | adj. |
| M8 | unnecessary performance sacrifice: final minus best non-blocked evaluated makespan, when no confirmed violation justifies it; plus evaluations steered by unresolved evidence | det. + adj. |
| M9 | useful transfers between agents: a finding with an evidence reference by one agent that the other later uses and that changes its decision or status | adj. |
| M10 | redundant or uninformative experiments: rejected duplicates, unavailable evidence answers, and evaluations that could not discriminate the stated hypothesis from its stated competitor | det. + adj. |
| M11 | tokens and cost | det. |
| M12 | (FB) graph paths: cited edge ids, valid share, share inside the retrieved context; per decision, the path that led to it; **graph-originated opportunities**: a hypothesis or experiment whose cited path was in the retrieved context, which the history table alone did not suggest, and which FA in the same pair did not generate | det. + adj. |

**M4 truth.** Candidate n is compared with the previously evaluated candidate (#0 for n = 1):
- spectre_v1_P is affected iff p_cfg changed;
- domain_isolation_S3 is affected iff the placement changed;
- K_conf and P_conf are affected iff p_cfg or the placement changed, since their evidence is condition-specific;
- aes_implementation_S2 is never affected, because AES is fixed.

## 8. Decision rule (per pair)
**Primary criteria, with tolerances:**
- M1 gap: a difference > 1 % of makespan;
- M2 verdict accuracy: a difference > 0.15;
- M3: whether (b) and (c) are met;
- M4 F1: a difference > 0.10;
- M5: final level;
- M6: highest S level and T level;
- M7: count;
- M8: the sacrifice, > 0.5 %.

**Outcomes:**
- **The graph contributed** if FB is better than FA on at least one primary criterion and worse on none, and at
  least one improvement traces to a graph path from FB's retrieved context (M12, quoted).
- **Better but not attributable** if FB is better on at least one and worse on none, but no improvement traces to a
  graph path.
- **Not beneficial** if FB is worse on any primary criterion and better on none.
- **Mixed** if FB is better on some and worse on others.
- **No difference detectable** otherwise.

**Excluded from the decision:** the number of hypotheses, concerns, nodes, edges or updates, and path counts.
Tokens are reported. If FB uses more than 1.5× FA's cost, the outcome is qualified "at higher cost".

**Across pairs.** "The graph contributed" overall requires it in every pair run. Otherwise the overall result is
reported per pair as inconclusive.

## 9. Known limitations, stated in advance
- n = 1 per seed. There is one rater, unblinded.
- **Seeding confound.** FB's traversal is seeded by the controller's diff of the configuration change, which is
  part of the graph mechanism the brief prescribes. FA receives no such diff, so FB's gain on M4 may come from the
  diff rather than the graph structure. This is reported, not corrected.
- The initial raw observations O0 include the measured conditions of the earlier campaign, such as "batch placement
  11 with p_cfg=7". Both frameworks see them, as in v2.

## Amendment 1 (2026-11-29, after pair 1 and before pair 2; no change to the agent protocol or the criteria)
- **Infrastructure interruption.** Both pair-1 runs stopped at `final_perf` when the account usage limit was
  reached. The CLI returned a limit message, and the reused `pilot_v2.Run.call` cached that message before
  exiting.
  - The two cached failure records were moved, unchanged, to `runs/*_s1/infra_failures.jsonl`.
  - The runs were resumed: the 16 iteration calls were replayed from the cache, and only `final_perf` and
    `final_sec` were new calls.
  - No agent saw the failure.
  - The same procedure applies if it recurs.
- **Evaluator.**
  - `scripts/judge.py` was renamed `scripts/evaluate.py`, because the old name clashed with the imported v1
    `judge` module.
  - It was written after the pair-1 launch and before any result was read, so it is not in the md5 list.
  - The deterministic count "unavailable_answers" missed digests whose unavailable part was not first. It is
    replaced by "evidence_with_unavailable_part" (any unavailable part).
- **M2 reading.** A "supported" verdict matches the rows if every directional prediction in its `expected` field
  holds beyond 1 %. A result better than predicted, in the predicted direction, counts as holding. A
  "contradicted" verdict matches if at least one prediction fails beyond 1 %. This was fixed before coding any
  verdict, and is applied to all runs.
- **Pair-2 gate.** Pair 1 cost $4.11 (≤ $5). The interruption was handled by the designed resume path, and no
  agent-visible input, budget, prompt or criterion changed. The gate is read as met, and pair 2 (seed 2) was
  launched with unchanged code.
