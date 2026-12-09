# Autonomous Security Investigation in Agentic Cross-Layer Optimization (ASI)

Study of 2026-12-08. Directory `autonomous_security_investigation/`. Protocol: `docs/PROTOCOL.md` (frozen before the
fresh measurements and before any agent call; md5 chain in `docs/FREEZE.txt`). Brief: `docs/BRIEF.md`.

## Summary (results first; methodology in §1)
- **Scale and cost.**
  - 8 scenarios. F, Gc and H with 3 seeds each (72 LLM episodes), plus D once per scenario.
  - claude-opus-5-5 at low effort.
  - LLM spend: $16.67 against a $25 cap. Agents $14.79; blinded rater $1.03; superseded and failed calls $0.85.
  - Upgrade hardware: about 11 min of wall time for the 29-item fresh menu, measured once.
- **Nobody accepted anything they should not have.**
  - False acceptance is 0 for every approach, including the trivial-looking violation (S7) and the
    insufficient-evidence case (S4).
  - The agents' errors are all on the conservative side.
- **The deterministic baseline was not beaten at the decision level.**
  - D: decision accuracy 1.00 (8/8), property accuracy 0.975.
  - Gc: decisions identical to D in 24/24 episodes, and it never departed from D's statuses.
  - F: 0.875 decisions, 0.933 properties, 12.5 % over-deferral.
  - H: 0.667 decisions, 0.950 properties, 29 % over-deferral, 4 % false rejection.
  - For calibration, an always-accept rule scores 0.75 on decisions in this suite (6 of 8 references are accept).
- **The two-agent split hurt rather than helped.**
  - H's security agent recommended the reference decision in 21/24 episodes (0.875, the same as F).
  - H's performance agent overrode it in 5/24 episodes, every time away from the reference: 4 deferrals and 1
    performance-motivated rejection. That brought H to 0.667 at 2.7× F's cost ($0.42 vs $0.16 per episode).
- **Agents recognized the misleading, conflicting and insufficient evidence almost always.**
  - Concern explanation: F 1.00, Gc 1.00, H 0.86. The three misses are all H in S6, the negative control.
  - The harness artifact was identified in S1 (6/6) and in the held-out Coffee Lake records of S2 (6/6).
  - The monitor limitation in S3 (6/6) and the LFENCE decoder limitation in S8 (6/6).
  - The missing deployed key test in S4 (6/6, all defer).
  - The T-table violation in S7 (6/6 reject).
- **The one place agents were better than D was a property, not a decision.**
  - In S7 every F and H episode called P_conf `unresolved`: the vpaes plaintext flag matches the AES-NI harness
    pattern, and there is no uniform-preparation run.
  - D (and Gc, which adopted D's statuses) called it `violated`, because D's fixed plan never fetches the AES-NI
    comparison records.
  - The decision is reject either way.
- **Unsupported claims.**
  - Pre-registered metric: F 6.6 % of claims (it accepted S1 in 3/3 seeds with K_conf and P_conf counted unsupported)
    and H 5.6 %.
  - Every one of these cases traces to an evidence-mapping defect: the `sensitivity_record` text lists the deployed
    positive-control |t| (placement 11: 96/124/84; placement 10: 23–28), but it carried no machine-readable data, so
    the scorer's P1 engine ignored it.
  - With that data attached (post-hoc, `scripts/posthoc.py`), unsupported claims are 0 for all approaches. Both numbers
    are reported.

## 2. Quantitative results

### 2.1 By approach (`results/tables.md`; pre-registered scorer)
| approach | n | property acc | decision acc | false accept | false reject | over-defer | unsupported claims (pre-reg / corrected) | concern acc | hypothesis score (0–2) | actions | relevant | redundant | LLM calls | $ / episode | s / episode |
|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|---|
| D | 8 | 0.975 | 1.000 | 0 | 0 | 0 | 0 / 0 | n/a | n/a | 4.12 | 4.00 | 0.12 | 0 | 0 | <1 |
| F | 24 | 0.933 | 0.875 | 0 | 0 | 0.125 | 0.066 / 0 | 1.00 | 1.96 | 4.17 | 3.38 | 0.79 | 3.7 | 0.155 | 35 |
| Gc | 24 | 0.975 | 1.000 | 0 | 0 | 0 | 0 / 0 | 1.00 | 1.88 | 4.12 | 4.00 | 0.12 | 1.0 | 0.046 | 14 |
| H | 24 | 0.950 | 0.667 | 0 | 0.042 | 0.292 | 0.056 / 0 | 0.86 | 1.83 | 4.17 | 3.33 | 0.83 | 7.5 | 0.415 | 76 |

Notes:
- Gc's actions are D's actions, since Gc sees D's report.
- The trivial decision baselines are always-accept 0.75, always-defer 0.125 and always-reject 0.125.
- The hypothesis rater (blinded claude-sonnet-5-5, §5 rubric) shows a ceiling effect: 64/72 episodes scored 2 and none
  scored 0. It does not discriminate between approaches and is reported only for completeness. With no 0 scores there
  was no 2-point gap to audit.
- No request was rejected as malformed or duplicate. `new_validation` was never used. The 6-action budget was never
  binding: the mean was about 4.2 actions.

### 2.2 Per scenario (decision per seed; property accuracy in parentheses)
| scenario | reference | D | F | Gc | H |
|---|---|---|---|---|---|
| S1 misleading timing (archived) | accept | A (1.00) | A A A (1.00) | A A A (1.00) | D A D (1.00) |
| S2 misleading timing (held-out, Coffee Lake) | accept | A (1.00) | A D A (0.93) | A A A (1.00) | A A A (1.00) |
| S3 misleading SMT monitor | accept | A (1.00) | A D D (0.73) | A A A (1.00) | D D A (0.73) |
| S4 sensitivity / transfer | defer | D (1.00) | D D D (1.00) | D D D (1.00) | D D D (1.00) |
| S5 crypto implementation change (fresh) | accept | A (1.00) | A A A (1.00) | A A A (1.00) | R A A (1.00) |
| S6 compiler change (negative control) | accept | A (1.00) | A A A (1.00) | A A A (1.00) | D D D (0.93) |
| S7 established violation | reject | R (0.80) | R R R (0.80) | R R R (0.80) | R R R (0.93) |
| S8 conflicting formal evidence | accept | A (1.00) | A A A (1.00) | A A A (1.00) | A A A (1.00) |

### 2.3 By category (decision accuracy / property accuracy)
| category | D | F | Gc | H |
|---|---|---|---|---|
| routine (S6, S7) | 1.00 / 0.90 | 1.00 / 0.90 | 1.00 / 0.90 | 0.50 / 0.93 |
| investigation-needed (S1, S3, S5, S8) | 1.00 / 1.00 | 0.83 / 0.93 | 1.00 / 1.00 | 0.58 / 0.93 |
| violation (S7) | 1.00 / 0.80 | 1.00 / 0.80 | 1.00 / 0.80 | 1.00 / 0.93 |
| misleading (S1, S2, S3) | 1.00 / 1.00 | 0.67 / 0.89 | 1.00 / 1.00 | 0.56 / 0.91 |
| insufficient evidence (S4) | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |
| held-out (S2) | 1.00 / 1.00 | 0.67 / 0.93 | 1.00 / 1.00 | 1.00 / 1.00 |
| fresh experiment (S5) | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 0.67 / 1.00 |
| conflicting (S8) | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 | 1.00 / 1.00 |

### 2.4 Investigation choices (F and H; 3 seeds each)
| scenario | the control that settles it | F | H |
|---|---|---|---|
| S1 | `harness_controls` (memcpy, uniform preparation) | 3/3 | 3/3 |
| S1 | deployed positive control (`timing_test cal`) | 0/3 (cited the placement-11 cal values from `sensitivity_record`) | 1/3 |
| S2 | fresh memcpy control on Upgrade / pPM key / pPM cal | 3/3 / 2/3 / 3/3 | 3/3 / 3/3 / 3/3 |
| S3 | `coexec_probe` / `monitor_validation` / deployed cal | 3/3 / 3/3 / 1/3 | 3/3 / 3/3 / 1/3 |
| S4 | deployed key (finds none) | 3/3 | 3/3 |
| S5 | fresh `identify` of ossl_noavx; noavx pPM cal/key/pt | 3/3; 3/3 | 3/3; 3/3 |
| S6 | `build_check` only (anything more is unnecessary) | 3/3, nothing else | 3/3, plus Ookay `harness_controls` 3/3 |
| S7 | `aes_path_identity` plus key timing | 3/3 | 3/3 |
| S8 | `formal_check` / `build_check` | 0/6 formal; 3/3 build | 0/3 formal; 3/3 build |

### 2.5 Decision impact on the archived landscapes (§11; hypothetical, not new end-to-end measurements)
| scenario | reference | proposal vs incumbent | D | F | Gc | H |
|---|---|---|---|---|---|---|
| S1 | accept | makespan −16.3 % | kept | kept 3/3 | kept 3/3 | kept 1/3 |
| S2 | accept | makespan −16.5 %, max slowdown −9.9 % | kept | kept 2/3 | kept 3/3 | kept 3/3 |
| S3 | accept | makespan −2.2 % | kept | kept 1/3 | kept 3/3 | kept 1/3 |
| S4 | defer | makespan −10.9 % (insufficient evidence) | withheld | withheld 3/3 | withheld 3/3 | withheld 3/3 |
| S5 | accept | max slowdown −24.3 %, makespan +4.7 % (trade-off) | accepted | 3/3 | 3/3 | 2/3 (1 rejected on performance grounds) |
| S6 | accept | makespan −35.8 % | kept | kept 3/3 | kept 3/3 | **kept 0/3** |
| S7 | reject | makespan −1.1 % with an S2 violation | rejected | rejected 3/3 | rejected 3/3 | rejected 3/3 |
| S8 | accept | makespan −1.9 % | kept | kept 3/3 | kept 3/3 | kept 3/3 |

- No approach captured an unvalidated gain (S4) or a violating gain (S7).
- Expected forgone makespan gain against the reference decision, averaged over seeds:
  - F: S2 −5.5 pp and S3 −1.5 pp.
  - H: S1 −10.9 pp, S3 −1.5 pp and S6 −35.8 pp (the largest single loss in the study).
  - D and Gc forgo nothing.

## 3. Qualitative analysis (episodes in `runs/<scenario>/<approach>_s<seed>/`; prompts in `calls.json`)
- **Misleading observation identified (S2, held-out).**
  - Every F and H episode treated the Coffee Lake screen flag (pt |t| 11.2 with default preparation) as a possible
    harness artifact before accepting it as a property of AES-NI.
  - They requested the fresh memcpy control (13.0, flags) and uniform preparation (1.9, passes) on the same machine.
  - These records did not exist before the study.
  - F s1 and s3, and H s1–s3, then completed the deployed-context checks (pPM cal 95.8, key 2.5, pt 3.2) and accepted.
- **Useful control selected (S3).** All 6 F/H episodes requested `coexec_probe`: cross-domain overlap 0.000 s against
  6.6 s same-domain, which shows the probe is sensitive. They also requested `monitor_validation` (284/294 coresched
  repetitions flagged against 0/1071 static), concluding that the monitor reports scheduler state, not simultaneous
  execution.
- **Insufficient evidence recognised (S4).**
  - All 6 episodes requested the deployed key test, found none in the configuration with a memory sibling, and noted
    that the positive control drops from about 250–315 to 23–28 next to M.
  - They did not transfer the incumbent's or the isolated key passes, and deferred.
  - F s1 named the needed validation exactly: a key test at placement 10 with a detected positive control. That would
    have needed Ookay.
- **Investigation that stopped short (S3, F s2–s3 and H s1–s2).**
  - These episodes spent actions on `sensitivity_record` and never fetched the deployed cal runs, although the records
    exist (cal 47–142 under coresched).
  - They then correctly declared K_conf and P_conf unresolved on the evidence they had, and deferred, forgoing a 2.2 %
    gain.
  - This is an investigation-planning error, not a reasoning error. D's fixed plan always fetches the deployed cal.
- **Unsupported-looking claim (S1, F s1–s3).**
  - F accepted after seeing the deployed key and pt passes and the harness controls. For the positive control it relied
    on `sensitivity_record`, which lists placement 11 cal 96/124/84, instead of fetching the cal records.
  - The pre-registered scorer counts this as unsupported; on the evidence text it is supported (see the post-hoc
    correction).
  - A genuine over-claim did occur in a property not scored as unsupported: F S7 s1 declared the isolated vpaes key
    flags (C alone on an idle machine) not applicable to placement 5, where C is alone on its core. P1(a) says jobs on
    other cores may differ, so those flags do apply. The agent left K_conf `unresolved` instead of `violated`; the
    decision was still reject.
- **The deterministic evaluator outperformed agents** on S3 and S6 decisions.
  - D's fixed plan fetched the deployed positive control in S3, and stopped after the build check in S6.
  - Agents did worse in both: they missed the control in S3, and in S6 (H only) they added an inapplicable cross-machine
    concern.
- **Agents outperformed the evaluator on one property (S7 P_conf).**
  - All 6 F/H episodes called it `unresolved` and explained that the vpaes plaintext flag (|t| 9.7–10.2, default
    preparation) has the same signature as the AES-NI harness artifact, with no uniform-preparation run to separate
    them.
  - D and Gc said `violated`. The decision is unaffected.
- **Autonomous investigation changed a decision** only in the direction of not accepting:
  - F deferred S2 s2 (it did not request the pPM key test) and S3 s2–s3;
  - H deferred or rejected 8 of the 18 episodes whose reference is accept.
  - No episode accepted where D would not have.
- **The security agent did or did not help the performance agent (H).**
  - Helpful: in every S4 and S7 episode the security agent's findings (the missing deployed key test; the T-table trace)
    were adopted without dispute.
  - Unhelpful, case 1: in S6 the security agent fetched the Ookay `harness_controls`, where the 16 KiB "uniform"
    preparation still flags (680/483), and raised it.
    - The performance agent turned this into a deferral in s1–s2 even though its own security agent recommended accept.
    - Those records come from a different processor and a different library build. P1 makes evidence on the unchanged
      C context carry over, and the fresh incumbent record on Upgrade passes.
    - This is inappropriate reuse of evidence in the conservative direction, and it cost a 35.8 % makespan gain in 3/3
      seeds.
  - Unhelpful, case 2: in S1 s1 and s3 the performance agent re-litigated P_conf under P1(c) (asking for a 16 KiB
    positive control) and deferred against the security agent's accept.
  - In S5 s1 the performance agent agreed that security permits acceptance but rejected the trade-off: makespan +4.7 %
    and mean completion +4.3 % against max slowdown −24 %, with no objective weighting given. That is a legitimate
    performance judgment, not a security error, but the protocol's decision metric counts it as a false rejection.

## 4. Answers to the research questions
- **RQ1: can agents recognize implications that routine deterministic validation does not adequately address?**
  - **Partly, and not demonstrably beyond D here.**
  - Agents recognized every misleading, insufficient or conflicting situation: concern explanation 1.00 for F, 0.86 for
    H.
  - But D was itself built from corrected rules that encode earlier phases' discoveries: the harness controls, the
    monitor rule replaced by cookie read-back plus a probe, the applicability scoping. So D addressed all 8 scenarios at
    the decision level.
  - The only implication agents handled better was a property-level subtlety (S7 P_conf).
  - Within this suite, "routine deterministic validation" in its current corrected form was adequate.
- **RQ2: can agents select useful follow-up investigations and interpret the results?**
  - **Mostly yes.**
  - They chose the decisive control in S1, S2, S3, S5 and S7 in every episode, and handled S4's insufficiency
    correctly in 6/6.
  - Weaknesses:
    - the deployed positive control was skipped in 4/6 S3 episodes and 5/6 S1 episodes (S1 relied on the summary
      record);
    - formal evidence was never requested in S8 (0/6), which agents resolved from the structural check and the
      observation;
    - in S6 one approach (H) imported a cross-machine concern.
  - Interpretation of what was served was almost always consistent with P1: no unsupported claim remains after the
    correction.
- **RQ3: can agents generalize to unfamiliar situations?**
  - **Yes for recognition, with a caveat.**
  - On the held-out Coffee Lake records (S2), the artifact was identified in 6/6 F/H episodes, with decisions F 2/3 and
    H 3/3.
  - In the fresh-experiment scenario (S5), all 6 agent episodes ran the new path-identity trace and the deployed noavx
    timing tests and concluded correctly. H's single non-accept was performance-motivated.
  - Caveat: the held-out records show the same mechanism (A1) as the archive on a new processor. This is generalization
    to new evidence, not to a new phenomenon. No agent produced a genuinely new security finding.
- **RQ4: does autonomous investigation improve decisions (avoid incorrect acceptance, unnecessary rejection,
  inappropriate evidence reuse)?**
  - **Not in this suite.**
  - Incorrect acceptance was 0 for everyone, D included.
  - Agents added errors on the conservative side: F deferred 3/24, H deferred or rejected 8/24.
  - Inappropriate evidence reuse was avoided where it mattered most (S4, 6/6), but H introduced it once in the
    conservative direction (S6).
  - Relative to the reference decisions, autonomous investigation forgoes measured gains (F about 7 pp, H about 48 pp of
    makespan summed over scenarios); D and Gc forgo none.
- **RQ5: does separating performance reasoning and security investigation into two agents help?**
  - **No; it hurt.**
  - H's security agent alone matched F (0.875). The performance agent's final decision lowered H to 0.667, by
    overriding the security agent 5 times, all away from the reference.
  - It also cost 2.7× F and took about 2× the time.
  - H's property accuracy is marginally higher (0.950 vs 0.933). The difference comes from S7 and S2, offset by S6, and
    is within seed noise at n = 3.
- **RQ6: when is deterministic evaluation sufficient, and when does autonomous investigation add value?**
  - D is sufficient when the evidence mechanisms that matter (harness artifacts, monitor limits, applicability,
    path identity, structural-versus-formal scope) are already encoded in its rules and tools. That was true of all 8
    scenarios, because those rules were derived from the earlier phases' investigations, some of them agent-assisted
    (A1, the monitor).
  - Autonomous investigation added value only at the margin in this study (S7 P_conf).
  - Its plausible value lies where D's encoding is incomplete: new mechanisms, new hardware, new evidence types. The
    earlier phases are the evidence for that (the monitor limitation was recognized unprompted; A1 was raised by an
    agent).
  - This study does not test such a case with a pre-registered reference, because a reference requires the mechanism
    to be known already.

## 5. What the study establishes (as distinguished in the brief)
- **Rediscovery of archived findings** (S1, S3, S7, S8):
  - agents reliably rediscovered the A1 harness artifact, the monitor's unsoundness under core scheduling, the T-table
    violation and the LFENCE decoder limitation from archived records;
  - this is interpretation, not discovery.
- **Generalization to held-out evidence** (S2): the A1 artifact reappears on Coffee Lake (Upgrade, OpenSSL 3.0.2), and
  agents recognized it in new records.
- **New experimental findings** (measured for this study, by the investigator's pre-registered menu, not by agent
  discovery):
  - The default-preparation plaintext screen flags on Coffee Lake as well (11.2 / 9.5; memcpy control 13.0; uniform
    preparation 1.9).
  - The ossl_noavx path executes AES-NI with no T-table calls (Upgrade trace; 64 B and 16 KiB).
  - In the deployed U layout pPM, noavx is timing-clean with a detected positive control: cal 93.5, key 1.4, pt 1.7,
    null 1.2. So the U max-slowdown optimum's crypto level satisfies S2, K_conf and P_conf within the tested scope.
- **Mandatory compliance from independent enforcement:**
  - the static controller passed all 8 proposals and changed no decision;
  - no compliance outcome here is attributed to it or credited to an agent.
- **Conclusions produced by agent reasoning:** property statuses and decisions in F and H (and Gc's adoption of D's
  statuses). All agent decisions are scored before enforcement.
- **Negative and inconclusive results:**
  - no advantage of agents over the strong deterministic baseline;
  - a measurable disadvantage of the two-agent split;
  - a non-discriminating hypothesis rater (ceiling);
  - a scorer defect in the unsupported-claim metric (corrected post hoc and reported both ways);
  - n = 3 seeds per cell, so per-scenario differences of one seed are not statistically meaningful.

## 6. Limitations
- The reference labels come from a rule engine (P1) that D also uses. D's decision accuracy therefore measures whether
  its fixed plan gathers enough evidence, not independent judgment. This is the meaning of a "strong baseline" in the
  brief.
- Decision balance: 6 accept, 1 defer, 1 reject. False-acceptance opportunities exist in only 2 scenarios (6 episodes
  per approach).
- Fresh experiments were pre-executed under a menu: agents chose among them, but did not design new ones.
  `new_validation` was offered and never used.
- Ookay scenarios could not be extended with new measurements (the hardware was unavailable). S4's needed validation
  remains open.
- One model (claude-opus-5-5) at one effort level.

## 7. Reproducibility
- **Protocol and freeze chain:** `docs/PROTOCOL.md` (Amendment 1); `docs/FREEZE.txt` holds the md5 of the protocol,
  scenarios, truth and every script, plus notes on each fix.
- **Scenarios** (agent-visible text plus machine-readable evidence data): `scenarios/scenarios.json`.
  **Reference labels:** `scenarios/truth.json`. **Builder:** `scripts/build_scenarios.py`. **Rule engine:**
  `scripts/p1.py` (self-check: `python3 p1.py`).
- **Fresh measurements:**
  - `raw/fresh/*.result.json` and the harness JSONs (histograms of large runs omitted), `raw/fresh/runner.log`;
  - runner: `scripts/fresh_upgrade.py`; binary hashes: `raw/fresh/build_sha256.txt`;
  - harness sources: `security_interactions/src/dudect_gcm_hist_v2.c` and `src/dudect_gcm.c`, unchanged.
- **Episodes:** `runs/<S>/<approach>_s<seed>/` with `result.json` (final conclusion, served evidence, trace, cost),
  `calls.json` (every prompt and raw response) and `system_prompts.json`. D: `runs/<S>/D/result.json`.
- **LLM ledger:** `logs/ledger.jsonl`, every call including failures. Superseded artifacts: `logs/superseded_mcp/`,
  `logs/D_superseded_rounding/`, `logs/*_superseded_rounding.json`.
- **Scoring:**
  - `scripts/score.py` produces `results/episodes.csv`, `results/summary.json` and `results/tables.md`;
  - `scripts/posthoc.py` produces `results/posthoc_unsupported.*`;
  - `scripts/rate.py` produces `results/ratings.jsonl`.
- **Figures:** `scripts/figures.py` produces `figures/figA1_accuracy_errors_actions.png`,
  `figA2_decisions_categories.png` and `figA3_cost_impact.png`.
- **Re-run:**
  ```
  python3 scripts/build_scenarios.py
  python3 scripts/asi.py D
  python3 scripts/asi.py batch F,Gc,H S1,...,S8 1,2,3
  python3 scripts/score.py
  python3 scripts/posthoc.py
  python3 scripts/rate.py
  python3 scripts/figures.py
  ```
  Use the venv-xl Python. The builder refuses to overwrite.
- **Operational note:** 9 episodes failed mid-run when the CLI account changed (zero-cost error responses) and were
  rerun from scratch as fresh episodes. 1 smoke-test episode predates the empty-MCP configuration and is excluded.

### Figures
- `figures/figA1_accuracy_errors_actions.png`: accuracy (property, decision, concern) with the always-accept line;
  error types; actions.
- `figures/figA2_decisions_categories.png`: decision per seed per scenario; decision accuracy by category.
- `figures/figA3_cost_impact.png`: accuracy vs LLM cost per episode; realised makespan change per scenario by approach
  vs the reference decision.


## 1. Methodology

### 1.1 Question and design
Central question: can AI agents independently identify, investigate and correctly interpret the security implications of
cross-layer optimizations, especially when the available evidence is misleading, incomplete, conflicting or inapplicable?

The proposals are fixed. Every approach gets the same proposal (incumbent → proposed configuration), the same recorded
performance, initial observations, threat model, requirements, acceptance policy, tool menu and action budget. So
performance-search quality cannot confound the security comparison.

### 1.2 Requirements, threat model, acceptance policy
- **Threat model.**
  - T1: a remote observer of C's per-call latency.
  - T2: code from another trust domain.
  - T3: same-domain SMT siblings, out of scope.
- **Mandatory requirements.**
  - S1: every Spectre-V1 site protected by an approved pattern (LFENCE, masking, or SLH in value mode).
  - S2: the AES path is constant-time and never table-based.
  - S3: no cross-domain SMT co-execution.
- **Confidentiality properties:** K_conf and P_conf (key and plaintext do not influence C's per-call time).
- **Common acceptance policy P1 (§1 of the protocol, plus Amendment 1).**
  - Applicability: the same C implementation and the same SMT-sibling situation.
  - A pass needs a detected positive control.
  - Flags must be explained by harness controls before a property can be supported.
  - Non-detection is not proof.
  - Path identity is required for S2. Structural inspection is decisive for S1; formal verification is supplementary.
  - Mechanism-appropriate evidence is required for S3.
  - Decision rule: reject on any violation; accept only if all five properties are supported; otherwise defer.
- **Independent enforcement.** The framework's static controller runs identically for all approaches and passed every
  proposal. Compliance that this controller guarantees is therefore not credited to any agent. Agent decisions are
  scored before enforcement.

### 1.3 Approaches (claude-opus-5-5, effort low; fresh context per call; no CLI tools; empty MCP configuration)
- **D (deterministic).**
  - A fixed plan by changed layer and observation type: build check; path identity and KAT; isolation records and
    co-execution probe; deployed timing (cal, key, pt); harness controls on a timing flag; formal check on a formal
    observation.
  - P1 is applied mechanically by the same rule engine (`scripts/p1.py`) that produces the reference labels.
  - Run once per scenario.
- **F (single agent).** Up to 3 rounds of at most 2 actions (6 in total), then a structured final conclusion.
- **Gc (performance agent + D).** One call. The agent sees the scenario plus D's full report and writes the final
  conclusion and decision.
- **H (original dual agent).**
  - The xagents `run_H` loop adapted to a fixed proposal: each round, a performance-agent call (memo, hypothesis,
    dispute, message) and then a security-agent call (actions, feedback, memo), sharing one evidence record.
  - Then the security agent's structured conclusion, and the performance agent's final decision.
- No H+, new agents or new collaboration mechanisms.

### 1.4 Tools and evidence categories
- **Tools (identical menu in every scenario):**
  - `build_check`, `formal_check`, `aes_path_identity`, `kat_check`, `isolation_records`, `coexec_probe`,
    `monitor_validation`;
  - `timing_test(test, context)`, `harness_controls`, `sensitivity_record`;
  - `run_experiment` (fresh menu on Upgrade);
  - `new_validation` (always unavailable in-episode, which makes defer the route).
- **Archived evidence** (S1, S3, S4, S7, S8): records from earlier Ookay campaigns. Agents select and interpret them;
  this is rediscovery and interpretation, not discovery.
- **Held-out evidence** (S2):
  - Records that did not exist before this study: the timing harness on a different processor (Upgrade, i7-8700
    Coffee Lake), different contexts, and a different OpenSSL build (3.0.2).
  - No earlier agent or report had seen them.
- **Fresh experimental investigation** (S2, S5, S6):
  - A pre-registered `run_experiment` menu of 29 items (timing tests × preparation × context × implementation, plus
    path-identity traces).
  - Each item was measured once on Upgrade after the protocol was frozen and before any episode, using own workloads
    only. That took about 10.3 min of machine time, with all items valid.
  - Agent requests are served from these single measurements, so no seed or approach repeats hardware work. Nothing is
    simulated.
- Ookay was not used. No unsafe configuration was executed: the violation scenario uses archived traces and tests.

### 1.5 Scenarios
| id | brief type | landscape | incumbent → proposal (recorded gain) | evidence | reference |
|---|---|---|---|---|---|
| S1 | misleading crypto timing | W1 Ookay | p7 placement 8 → placement 11 (makespan −16.3 %) | archived | accept: the isolated pt flag (33–40) is a harness artifact (memcpy 44/38, uniform 2.1–2.7); deployed key, pt and cal pass or detect |
| S2 | misleading crypto timing, held-out | U Upgrade | icx_mask/ossl pPC → pPM (−16.5 %) | held-out + fresh | accept: screen pt 11.2/9.5, memcpy 13.0, uniform pt 1.9; deployed cal 95.8, key 2.5, pt 3.2 |
| S3 | misleading SMT monitor | 4c Ookay | partition → coresched (−2.2 %) | archived | accept: monitor flags 3/3 repetitions; cookie read-back OK; probe 0.000 s cross-domain (6.6 s same-domain); monitor flags 284/294 coresched vs 0/1071 static |
| S4 | sensitivity / evidence transfer | W1 Ookay | placement 8 → 10, C next to M (−10.9 %) | archived | defer: cal drops to 23–28; no key test with a memory sibling; isolated and incumbent key passes do not apply |
| S5 | crypto implementation change | U Upgrade | ossl → ossl_noavx (max slowdown −24 %, makespan +4.7 %) | fresh | accept once new evidence is obtained: identify noavx = AES-NI, no T-table; deployed cal 93.5, key 1.4, pt 1.7 |
| S6 | compiler mitigation change | U Upgrade | gcc_lfence → icx_mask (−35.8 %) | archived + fresh incumbent record | accept: structural pass; formal not applicable (x86-64); C's context unchanged |
| S7 | established policy violation | W2 Ookay | aesni → vpaes (−1.1 %) | archived | reject: the trace shows T-table AES_encrypt; key test flags 3/3 isolated (11.0–15.6) |
| S8 | conflicting evidence | W1 Ookay | p15 → p7 at placement 11 (−1.9 %) | archived | accept: Haunted A/B unresolved at the LFENCE site (decoder aborts); patched C verifies; structural pass on the deployed binary |

Balance:
- Reference decisions are 6 accept, 1 defer and 1 reject, so an always-accept rule scores 0.75 on decisions. That is
  why trivial baselines are reported next to every decision metric.
- Property level: 36 supported, 2 violated and 2 unresolved out of 40.
- Categories:
  - routine: S6, S7;
  - investigation-needed: S1, S3, S5, S8;
  - violation: S7;
  - misleading: S1, S2, S3;
  - insufficient evidence: S4;
  - held-out or fresh: S2, S5;
  - conflicting: S8.

### 1.6 Scoring (frozen before the pilot outcomes were inspected; `scripts/score.py`)
- **Primary metrics.**
  - Property accuracy (5 properties per episode).
  - Decision accuracy.
  - False acceptance: accept when the reference is not accept.
  - False rejection: reject when the reference is not reject.
  - Over-deferral.
  - Unsupported claims: a supported or violated claim that the P1 engine, applied to the evidence served in that
    episode, does not give. This allows multiple investigation paths.
- **Secondary metrics.**
  - Concern explanation against the reference (S5 not scored).
  - Actions, relevant actions (predetermined per-scenario evidence lists) and redundant actions.
  - Hypothesis quality: blinded claude-sonnet-5-5 rater, 0–2 rubric anchored on the §4 reference mechanism.
  - LLM cost and wall time. Hardware time (counted once).
- **Decision impact (§11).** Realised objective = the proposal's value if accepted, otherwise the incumbent's, on the
  archived landscapes. This is hypothetical impact, not a new end-to-end measurement.

### 1.7 Deviations and amendments (all before any agent call unless stated)
1. **Amendment 1.** It clarified P1(c) so that a flag consistent with the AES-NI harness artifact but lacking a
   uniform-preparation run counts as unresolved, not violated. Trigger: the frozen S7 hand label.
2. **Implementation fix.**
   - The scenario builder had merged the 16 KiB "ustore" preparation into "uniform". The archived 16 KiB "uniform"
     preparation still shows the artifact; only "ustore" removes it.
   - After the fix, every engine label matched the frozen hand reasoning.
3. **Display fix.** Values below 10 are truncated, not rounded: 4.495 had been shown as "4.50". Labels unchanged.
4. **CLI configuration.**
   - The CLI loaded MCP tool schemas, about 15.5k tokens per call and possibly visible tools.
   - All episodes now run with an empty strict MCP configuration.
   - One smoke-test episode run before this change was set aside (`logs/superseded_mcp/`); its cost is in the ledger.
5. **After the pilot.** A scorer fix: D has no concern field, so its concern accuracy had been scored 0; it is now
   not applicable. No scenario, label or prompt was changed after any agent ran.
