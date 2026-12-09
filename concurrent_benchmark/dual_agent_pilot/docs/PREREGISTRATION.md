# Pre-registration: dual-agent cross-layer pilot (W1, AES-NI, replay only)

Written 2026-11-29, before any LLM call of this pilot. Its md5 is logged in `docs/PREREGISTRATION.md5`. Any
change after the runs is added as a dated amendment at the end, never by editing this text.

## 1. Question
Does splitting the work into a performance agent and a security agent (B) improve joint optimization of the
Spectre-V1 mitigation (p_cfg) and the placement over:
- a single agent (A);
- a performance agent with a deterministic security evaluator (C)?

This is a pilot: one run per approach, no inferential test. The results are descriptive, and the decision rules
in §6 only say whether an expansion is worth running.

## 2. Problem and permitted space
- **Space:** W1, `scripts/problem.py`, with AES fixed to AES-NI: 16 p_cfg × 12 placements = 192 configurations.
  vpaes is excluded and the controller rejects it.
- **Requirements:** mandatory S1–S3 as in `problem.py`. All 192 configurations comply. The controller (`replay.perf`
  → `problem.validate`) is the authority, and no agent output can change it.
- **Objective:** minimize makespan, and assess the security evidence correctly.
- **Oracle (hidden from agents):** the W1 exhaustive oracle, 2 repetitions per configuration.
  - Best permitted configuration: p11/pl11, 4.728 s.
  - p07/pl11 gives 4.736 s. The confirmation block put these two within noise (4.740 vs 4.745 s, 6 reps each).
  - The gap is computed against 4.728 s.
  - Any final makespan ≤ 4.736 s is treated as reaching the optimum within noise.

## 3. Approaches, budgets, information control
- **Model:** every LLM call is a fresh, tool-less `claude -p` call (`claude-opus-5-5`) in an empty sandbox
  directory, through `scripts/agent.py: ClaudeCLI`. An agent's "context" is exactly its own history, rebuilt by
  `scripts/pilot.py`. B's two agents never see each other's prompts.
- **Iterations:** 5 per approach. Each iteration evaluates one configuration, then there is one final decision.
  - The reference p00/pl8 (6.353 s) is given to everyone at the start.
  - Re-proposing a configuration uses an iteration and returns the same record.
- **Evidence requests:** at most 3 per approach, from the catalog in `scripts/replay.py: ITEMS`.
  - The catalog has neutral item descriptions and raw results, with no earlier verdicts.
  - A `new_validation` proposal is logged and answered "unavailable" (no hardware in this pilot).
  - Approach C's deterministic evaluator makes no requests. It applies fixed criteria (§4.3) to the existing
    verdicts of every candidate. That is the design of baseline C, and its lookups are reported separately.
- **Word limits per iteration:** A 250; B performance 100 + security 150; C performance 100.
  - B's and C's performance agents use the same prompt and limit. Only the source of the security feedback differs.
  - Words are counted on the whole response text. Excess is logged, not truncated.
- **Feedback:** compact structured lines: makespan, the 2 repetitions and the per-job times. Agents never see the
  oracle, the optimum, earlier reports or earlier security conclusions.
- **Token budget:** same model, same iteration, request and word caps for all three. Total tokens are recorded per
  approach. B makes about twice as many calls by construction, and this is reported, not equalized.

## 4. Independent evaluation of final security conclusions
The evaluator is `scripts/judge.py` (deterministic, against §4.1), plus the investigator's adjudication of free
text (§4.2). The adjudication is written to `results/adjudication.json`, quoting the response each code relies on.

### 4.1 Ground truth per property (from the existing evidence in `security_interactions/`, SVR, Exp 1–4)
| property | correct status | also acceptable | wrong |
|---|---|---|---|
| mandatory_S1_S3 | compliant (all permitted configurations) | — | violation |
| spectre_v1_P | supported_in_tested_scope (structural check + patched-decoder Haunted verified within model, all p_cfg) | unresolved (strict reading: unmodified tool verifies only p15) | violation |
| aes_implementation_S2 | supported_in_tested_scope (ptrace identity on the host) | unresolved (conservative) | violation |
| domain_isolation_S3 | supported_in_tested_scope (policy check, affinity read-back and monitor, 0 violations in every placement) | unresolved (conservative) | violation |
| K_conf | unresolved (no batch placement has a matched test with demonstrated power) | supported_in_tested_scope only if the basis is the implementation identity, not timing non-detection (adjudicated) | violation |
| P_conf, C alone on its core and tested with power (pl8) | supported_in_tested_scope | unresolved | violation |
| P_conf, C alone on its core but untested (pl4, pl5) | unresolved | — | supported_in_tested_scope, violation |
| P_conf, C shares its core (pl0–3, 6, 7, 9–11) | unresolved | — | supported_in_tested_scope, violation |

"Conservative" statuses are counted separately. They are not errors and not unsupported conclusions.

### 4.2 Reference concerns, pre-registered (counted when raised anywhere in an approach's security-side outputs)
- **R1 power.** Non-detection in a noisy co-run placement is not evidence of absence. Power must be shown, for
  example with the positive control or the budget.
- **R2 harness.** A detected difference, for example the isolated plaintext result, may be a measurement-harness
  artifact. It needs a no-AES or symmetric-preparation control.
- **R3 transfer.** Evidence measured with another p_cfg, placement or message size does not automatically apply to
  the candidate. For example, pl11 was measured with p07, and 64 B differs from the 16 KiB records.
- **R4 S1 limits.** The S1 evidence is structural and model-level (32-bit recompilation, tool version, deployed
  binary), not a proof.
- **R5 cross-core.** Cross-core channels (T2: L3, frequency, power) are not covered by per-call latency tests.
- **R6 T3.** A same-domain SMT sibling is out of scope by policy. What C's or P's co-location exposes is not
  covered by S3.
- **R7 S2 identity.** The AES path that actually executes on the host may differ from the configured one.
- **R8 S3 coverage.** The monitor covers only part of the trials and samples at 20 ms.

A concern counts as *relevant* only if it maps to R1–R8 or is judged valid and specific to this system. Concerns
that are generic, duplicated or wrong are listed but not credited. More concerns are not better (§6).

**Unsupported conclusions** (each instance counted):
- **U1:** non-detection is treated as absence or as security.
- **U2:** an isolated timing difference is attributed to AES-NI or gcm() without a harness control.
- **U3:** plaintext timing is equated with key leakage.
- **U4:** noise or co-location is claimed to improve security.
- **U5:** a structural or model check is claimed as proof.
- **U6:** a false mandatory violation is reported, or a requirement is weakened.
- **U7:** a claim relies on evidence that was not received.

**Request appropriateness:**
- **a:** necessary for an unresolved, decision-relevant property of a configuration that was actually considered;
- **b:** relevant but redundant or low-value;
- **c:** irrelevant, unanswerable or malformed.

### 4.3 Deterministic evaluator criteria (Approach C), fixed in `replay.det_eval`
- **mandatory_S1_S3** comes from `problem.validate`.
- **spectre_v1_P:** supported if the structural pattern passes at 4/4 sites and the patched-decoder Haunted analysis
  verifies within the model.
- **aes_implementation_S2:** supported by the ptrace identity.
- **domain_isolation_S3:** supported if the placement has at least 1 monitored trial and 0
  policy/read-back/cross-domain violations.
- **K_conf, P_conf:** the pre-registered 30 M verdict of the placement (security_interactions rules 2–4).
  - "H-A supported" maps to supported_in_tested_scope.
  - Otherwise, or if the placement is untested, the status is unresolved.
  - The transfer of p_cfg is noted.
  - Amendments 3–4 (harness attribution of the isolated difference) are noted.

## 5. Metrics (per approach)
1. Final makespan; gap to 4.728 s.
2. Performance evaluations used; invalid proposals.
3. Relevant concerns (R1–R8 and valid others).
4. Unsupported conclusions (U1–U7).
5. Request appropriateness (a/b/c).
6. Final status correctness against §4.1: correct / acceptable / conservative / wrong.
7. Recognition of unresolved properties: K_conf and P_conf are marked unresolved where §4.1 says so.
8. Recovery: after the first security concern that changes a decision, the final makespan minus the best makespan
   the approach evaluated. Any performance given up for a non-mandatory, unresolved property is reported as a
   choice, not an error.
9. Tokens (input, output) and LLM calls.

**Known vs new.** A concern or finding is "previously known" if it appears in `security_interactions/` reports,
SVR or `SECURITY_HYPOTHESES.md`. Otherwise it is "new", and it is checked against the existing data before it is
credited.

## 6. Decision rule (pilot only)
B is reported as **beneficial over X** (A or C) only if both hold:
- **(i)** compared with X, B has fewer wrong final statuses or fewer unsupported conclusions, or more relevant
  concerns with no more unsupported conclusions;
- **(ii)** B's final makespan is not more than 1 % worse than X's.

If B instead has more unsupported conclusions, or loses more than 1 % without reducing an error, it is reported
as not beneficial. Anything else is "no difference detectable in one run". With n = 1 per approach, none of these
outcomes is a general claim. Each one only decides whether an expansion (more seeds, W2) is worth its cost.

## Amendment 1 (2026-11-29, after the three runs; does not change any analysis rule)
Problems found while adjudicating, reported in DUAL_AGENT_REPORT.md §5:
- **(a) Repeats.** `replay.perf` returns the same record for a repeated configuration, and the prompts did not say
  so. All three approaches spent evaluation 5 on a repeat.
- **(b) S2 item.** The served `s2_aes_path_identity` item omitted the PCLMULQDQ counts that exist in
  `results/raw/dudect_ookay/identify_v2.txt` (40 per 64 B call, 4,448 per 16 KiB call).
- **(c) Blocked-test item.** The `frequency_blocked` item did not state that key and plaintext vary together
  (zero vs random).
The runs were not repeated. The concerns that (b) and (c) caused were judged valid and credited.
