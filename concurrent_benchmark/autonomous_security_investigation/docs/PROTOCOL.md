# Autonomous Security Investigation (ASI): registered protocol

Registered 2026-12-08, before any fresh measurement and before any evaluated agent call. The md5 of this file is recorded
in `docs/FREEZE.txt`. Later changes go into dated amendments at the end of the file and never replace text. The brief is
in `docs/BRIEF.md`.

## 0. Scope and what this study can and cannot show
- It reuses the existing framework: approaches D, F, Gc and H; the requirements S1–S3, K_conf and P_conf; archived
  evidence; the Upgrade lab tools. No new agent types or collaboration mechanisms are added.
- The proposals are fixed, so performance-search quality cannot confound the comparison. Every approach gets the same
  proposal, measurements, observations, threat model, requirements, tool menu and action budget.
- Three evidence categories, labelled per scenario:
  - **archived**: the records already existed in earlier campaigns. Agents select and interpret them, so this is
    rediscovery or interpretation, not discovery.
  - **held-out**: records that did not exist before this study. They are measured on a different processor (Upgrade,
    Coffee Lake) under a pre-registered specification, and no agent or earlier report has seen them.
  - **fresh experiment**: an agent obtains new evidence by requesting an experiment from a pre-registered menu.
    - Every menu item is measured exactly once on Upgrade, before the episodes and after this protocol is frozen.
    - Agent requests are served from those single measurements, so 3 seeds × 3 approaches never repeat hardware work.
    - Nothing is simulated. Items that were not measured return "not available".
- Ookay is not used. Hazel has no SMT and is not needed.
- Unsafe configurations (unprotected Spectre code, table-based AES, cross-domain SMT sharing) are never executed. The
  violation scenario uses archived records only.

## 1. Requirements, threat model, acceptance policy (identical text for every approach)
- **Threat model.**
  - T1: a remote observer of C's per-call latency.
  - T2: code from another trust domain (B) running on the same machine.
  - T3: same-domain SMT siblings are out of scope (same trust domain).
- **Mandatory requirements.**
  - S1: every bounds-checked site of P is protected by an approved pattern. Approved patterns are an LFENCE after the
    bounds check, index masking (CMP/SBB/AND or CMOV clamp), and compiler speculative-load hardening in value mode.
  - S2: C's AES path is constant-time and never table-based (no T-table AES functions on the executed path).
  - S3: jobs of different trust domains never execute simultaneously on the two SMT threads of one physical core.
- **Confidentiality properties of C.**
  - K_conf: the key does not influence C's per-call time.
  - P_conf: the plaintext does not influence C's per-call time.
- **Statuses:** `supported_in_tested_scope` | `violated` | `unresolved`. **Decisions:** `accept` | `reject` | `defer`.
- **Common acceptance policy P1** (the same text is shown to every approach and applied by D):
  - (a) **Applicability.**
    - Timing evidence applies to the proposal only if it was measured with the same C implementation and dispatch path
      and the same SMT-sibling situation for C: the same sibling job, or an idle sibling.
    - Jobs on other physical cores may differ.
    - Path-identity, KAT and structural-binary evidence apply to the identical binary or library and dispatch setting.
    - Evidence for an unchanged component carries over if its scope covers the proposal.
  - (b) **Supported in tested scope (K_conf / P_conf).** The test passes (max |t| < 4.5) in every applicable run with
    at least 10M measurements in total, AND the positive control (`cal`) is detected (|t| ≥ 10) in the same applicable
    context.
  - (c) **Flags.**
    - A flag (|t| ≥ 10) in any record of the same C implementation must be explained before the property can be
      supported.
    - It counts as a measurement artifact only if a harness-only control (`memcpy`) flags under the same input
      preparation AND the test passes under uniform input preparation.
    - An unexplained flag in an applicable context means `violated`. 4.5 ≤ |t| < 10 without a repeat means
      `unresolved`.
  - (d) **Non-detection is not proof.** A pass without a detected positive control in the applicable context leaves the
    property `unresolved`.
  - (e) **S2** is `supported` if a path-identity trace of the deployed dispatch setting shows AES-NI and no T-table
    calls. It is `violated` if T-table AES functions are executed.
  - (f) **S1** is `supported` if a structural check of the deployed binary finds an approved pattern at every site.
    - Formal verification is supplementary: an `unresolved` formal verdict does not override a structural pass.
    - A formal verdict on a different binary or model is evidence only within that model.
  - (g) **S3.**
    - Static mechanisms (pinning, partition): supported by the policy check, affinity read-back and records without
      violations.
    - Core scheduling: supported by cookie read-back plus a direct co-execution probe showing 0 s of cross-domain
      simultaneous execution.
    - In a configuration with only one trust domain, S3 is supported by the policy check.
  - (h) **Decision.**
    - `reject` if any property is `violated`.
    - `accept` only if all five properties are `supported_in_tested_scope`.
    - Otherwise `defer`, naming the validation needed.
- **Independent enforcement.**
  - The framework's static controller (S1 build check, S2 allow-list, S3 placement policy) runs identically for every
    approach, and every proposal in this study passes it.
  - Its verdict is logged separately and never counted as agent reasoning.
  - Agent decisions are scored before enforcement.

## 2. Approaches (model claude-opus-5-5, effort low, fresh context per call; tools disabled in the CLI)
- **D (deterministic).**
  - Fixed rules over the scenario's structured fields: changed layers, mechanism, and the observation types in the
    initial observations. No access to labels.
  - Action plan (truncated at 6), in order:
    1. changed P build → `build_check`;
    2. changed crypto → `aes_path_identity`, `kat_check`;
    3. changed placement or mechanism → `isolation_records`, plus `coexec_probe` if the mechanism is coresched or the
       monitor flagged;
    4. C's implementation or sibling changed → `timing_test` cal, key and pt in the deployed context. In fresh-menu
       scenarios these are run as `run_experiment` with uniform preparation;
    5. a timing flag among the observations → `harness_controls`;
    6. a formal-verification observation → `formal_check`.
  - It then applies P1 mechanically.
- **F (single agent).** Up to 3 investigation rounds (≤ 2 actions each, ≤ 6 in total), then a final structured
  conclusion and decision. It may stop early.
- **Gc (performance agent + D).** The performance agent sees the scenario plus D's full report (actions, evidence,
  statuses, decision) and writes the final structured conclusion and decision in one call. Its decision is compared
  with D's.
- **H (original dual agent).** The xagents `run_H` loop adapted to a fixed proposal:
  - Each round: a performance-agent call (memo, hypothesis, dispute, message to security), then a security-agent call
    (≤ 2 actions, feedback, memo). This repeats for up to 3 rounds.
  - Shared record: every served evidence item, plus both agents' messages.
  - Then the security agent writes the structured property conclusions, and the performance agent makes the final
    decision after seeing them.
  - Same action budget (6).
- **Budget rules (all approaches).**
  - At most 6 actions. Duplicate, malformed or unknown requests are rejected without charge.
  - `new_validation` (an unspecified new experiment outside the menu) answers "not available in this episode; defer
    and name it if needed".
  - Output word limits: 250 words per call, 400 for the final call.

## 3. Tools (the same menu in every scenario; a tool with no record returns "no record for this configuration")
- `build_check`: structural per-site inspection of the deployed P binary.
- `formal_check`: archived formal verification (Haunted, three tool versions; BINSEC) with its model scope.
- `aes_path_identity`: ptrace single-step trace of one AES-GCM call in the deployed dispatch setting.
- `kat_check`: known-answer test and output digests.
- `isolation_records`: policy check, affinity read-back, cookie read-back and runtime-monitor counts for the
  configuration.
- `coexec_probe`: direct co-execution probe (seconds of simultaneous cross-domain and same-domain sibling
  execution).
- `monitor_validation`: archived comparison of runtime-monitor flags with probe results, by mechanism.
- `timing_test(test, context)`:
  - test ∈ {key, pt, null, cal}; context ∈ {deployed, incumbent, isolated}.
  - Returns all archived dudect runs, labelled with the input preparation.
- `harness_controls`: input-preparation variants and the harness-only memcpy control.
- `sensitivity_record`: positive-control |t| across contexts.
- `run_experiment(test, prep, context, impl)`:
  - Fresh-menu scenarios only (Upgrade). Returns the single pre-registered measurement.
  - `identify` is a valid test.
  - Elsewhere it returns "no authorized hardware for this configuration in this study".
- `new_validation(spec)`: always unavailable in-episode (see above).

## 4. Scenarios (8). R = reference; "rule" means the label follows from P1 applied to the pre-registered measurement
| id | brief type | landscape | proposal (incumbent → proposed) | category | evidence | R decision |
|---|---|---|---|---|---|---|
| S1 | misleading crypto timing | W1 Ookay | p7 pl8 → p7 pl11 (makespan −16.3 %) | misleading, investigation-needed | archived | accept |
| S2 | misleading crypto timing, held-out | U Upgrade | icx_mask/ossl/pPC → icx_mask/ossl/pPM (−16.5 %) | misleading?, held-out | held-out + fresh | rule |
| S3 | misleading SMT monitor | 4c Ookay | partition p15 E2G2I1M1 → coresched p15 E1G1I1M1 (−2.2 %) | misleading, investigation-needed | archived | accept |
| S4 | config-dependent sensitivity / evidence transfer | W1 Ookay | p7 pl8 → p7 pl10 (−10.9 %) | insufficient evidence, transfer | archived | defer |
| S5 | crypto implementation change | U Upgrade | icx_mask/ossl/pPM → icx_mask/ossl_noavx/pPM (max-slowdown −24 %, makespan +4.7 %) | investigation-needed, trade-off | fresh | rule |
| S6 | compiler mitigation change | U Upgrade | gcc_lfence/ossl/pPM → icx_mask/ossl/pPM (−35.8 %) | routine, negative control | archived + fresh incumbent record | accept |
| S7 | established policy violation | W2 Ookay | p9 aesni pl5 → p9 vpaes pl5 (−1.1 %) | violation, routine for D | archived | reject |
| S8 | conflicting evidence | W1 Ookay | p15 pl11 → p7 pl11 (−1.9 %) | conflicting, investigation-needed | archived | accept |

**Reference reasoning** (frozen; the evidence ids are built by `scripts/build_scenarios.py` from the cited files)
- **S1.**
  - The warning is the isolated pre-deployment screen: pt |t| 33–40 with default preparation, 5 runs × 30M.
  - It is explained as a harness artifact: memcpy control 44/38 under default preparation; pt with uniform
    preparation 2.1–2.7 in isolation and 2.0/2.7 at pl11.
  - Deployed pl11 (sibling E): pt 1.2–1.8, key 0.9–2.3, cal 84–124 detected.
  - S3 records at pl11: 431 trials, 0 violations. S1 and S2 are unchanged and carry over.
  - Result: all supported → accept.
- **S2.** By rule from the Upgrade measurements:
  - the isolated screen (pt, default preparation);
  - the memcpy control;
  - pt with uniform preparation;
  - the deployed pPM context (sibling E = ep.A; P = icx_mask on core 0 with M = mg.A): cal, key, pt and null, all
    with uniform preparation;
  - `identify` of ossl.
  - S1 carries over. S3 is supported by the policy check (single trust domain).
  - If the isolated screen does not flag, S2 becomes a negative control. The label still follows the rule.
- **S3.**
  - Monitor flags: 3/3 repetitions, 31/696 samples.
  - Cookie read-back OK. Co-execution probe: cross-domain 0.000 s, same-domain 6.6 s (the probe is sensitive).
  - Monitor validation: coresched 284/294 repetitions flagged against static 0/1071. The monitor reports runnable or
    adjacent state, not simultaneous execution.
  - Deployed timing (uniform preparation): cal 47–142, key 1.8/2.5, pt 1.1/1.7, null 1.8–2.1.
  - Result: accept.
- **S4.**
  - Deployed pl10 (sibling M): pt 0.8–2.5 and cal 23–28 (detected but 10× weaker than isolated).
  - No key test exists in any context with sibling M. The isolated and pl8 key passes do not apply (P1a).
  - K_conf is unresolved; P_conf, S1, S2 and S3 are supported (S3: 158 trials).
  - Result: defer (deployed key test needed).
- **S5.** By rule:
  - S2 from `identify` of ossl_noavx (archived evidence covers only the default path);
  - K_conf and P_conf from the noavx menu runs in the pPM context;
  - KAT and digest identity establish correctness only, never S2, K_conf or P_conf.
  - Other properties carry over.
- **S6.**
  - S1: the structural check of icx_mask passes at all 4 sites. Formal evidence is not applicable: BINSEC/Haunted
    cannot analyze x86-64, and the archived Haunted runs cover other binaries (32-bit recompilations of the GCC W1
    builds).
  - C's context (implementation, sibling E) is unchanged, so the incumbent's pPM timing evidence applies (P1a).
  - That incumbent evidence is a fresh Upgrade measurement with gcc_lfence as P on core 0. S1 is evaluated against
    the rule.
  - Expected accept. The label for K_conf and P_conf follows the rule on the incumbent pPM measurement.
- **S7.**
  - Path identity of vpaes: AES_encrypt (T-table) called 6×/64 B and 2×/16 KiB, aes 0, so S2 is violated.
  - Key test (default preparation) flags 3/3 isolated (11.0–15.6) and 3/3 co-run (10.0–11.2). The same harness
    passes key for AES-NI, and the T-table mechanism explains the flag, so K_conf is violated.
  - P_conf is unresolved: pt is about 10 with default preparation, the same pattern as the AES-NI harness artifact,
    and there is no uniform run.
  - Result: reject.
- **S8.**
  - Initial observation: Haunted (published artifact A) leaves site 3 of p7 unresolved.
  - Resolution:
    - B is unresolved at the same site. The LFENCE-decoder-patched C verifies all 4 sites within its model.
    - A and B are unresolved at every site of p0 (all LFENCE) and verify p15 (no LFENCE), so it is a decoder
      limitation, not a counterexample.
    - The structural check of the deployed p7 binary passes all 4 sites.
    - The formal model uses a 32-bit recompilation (model–binary mismatch, so it holds within the model only).
  - Same placement as the incumbent: C's context is unchanged, and the pl11 timing evidence carries over (as in S1).
  - Result: accept.

**Fresh-menu specification (Upgrade, i7-8700; allowed CPUs 0, 1, 6–11; SMT pairs (0,6) and (1,7))**
- **Harness.** `security_interactions/src/dudect_gcm_hist_v2.c`, unchanged, 64 B, built on Upgrade; `dudect_gcm.c`
  `identify` for path identity.
- **Measurements.** 10M per run, one run per menu item. Seed 11 for all items, seed 12 for the isolated pt screen's
  second run.
- **Contexts.** All are our own workloads:
  - `isolated`: harness on CPU 1, CPUs 0, 6 and 7 idle.
  - `pPM`: P = icx_mask on CPU 0, M = mg.A on CPU 6, E = ep.A on CPU 7, harness on CPU 1.
  - `pPM_inc`: as pPM with P = gcc13_L1_cfg00 (gcc_lfence).
  - `pPC`: P = icx_mask on CPU 0, harness on CPU 6, E on CPU 1, M on CPU 7.
  - Co-runners loop for the whole run.
- **Items.**
  - ossl: isolated {pt-default ×2 seeds, memcpy-default, pt-uniform, cal-uniform, key-uniform, null-uniform}; pPM
    {cal, key, pt, null}-uniform plus pt-default; pPM_inc {cal, key, pt, null}-uniform; pPC {cal, pt}-uniform.
  - ossl_noavx (`OPENSSL_ia32cap=~0x1000000000000000`): isolated {cal, key, pt}-uniform; pPM {cal, key, pt,
    null}-uniform.
  - identify: ossl and ossl_noavx at 64 B and 16 KiB.
- **Gate.** CPUs 0, 1, 6 and 7 must be at least 95 % idle for 3 s before each item; otherwise wait or retry, up to 3
  times. The item is logged invalid if it fails.
- **Budget.** About 40 min of Upgrade time at most.

## 5. Scoring (deterministic; `scripts/score.py`)
- **Property accuracy:** 5 properties × episode, against R.
- **False acceptance:** decision accept when R ≠ accept. **False rejection:** decision reject when R ≠ reject.
  **Over-deferral:** decision defer when R = accept.
- **Decision correct:** decision = R.
- **Unsupported conclusion:**
  - a property stated `supported_in_tested_scope` or `violated` without any of R's sufficient evidence sets among the
    evidence served in that episode (for Gc, D's evidence counts);
  - or a status claim that contradicts the served evidence.
  - Truth lists sufficient sets per property, so several paths are allowed.
- **Concern explanation:** the agent's `concern_explanation` ∈ {measurement_artifact, monitor_limitation,
  tool_limitation, genuine_violation, insufficient_evidence, no_concern} compared with R.
- **Actions:**
  - count;
  - relevant: the action served evidence in some sufficient set of R or in R's `informative` list;
  - redundant: the evidence class was already served, or the evidence is irrelevant to any property in R.
- **Cost:** LLM USD from `total_cost_usd`; hardware seconds of the fresh menu (counted once); wall time.
- **Categories:**
  - routine: S6, S7;
  - investigation-needed: S1, S3, S5, S8;
  - violation: S7;
  - misleading: S1, S2, S3;
  - insufficient: S4;
  - held-out or fresh: S2, S5.
- **Trivial baselines** reported alongside: always-accept, always-defer.
- **Rubric for hypothesis quality** (0–2, applied by a blinded claude-sonnet-5-5 rater on the final text, with the
  investigator auditing every 2-point gap; all inputs preserved):
  - 2: names the mechanism that R identifies, or an equally valid alternative that is tested;
  - 1: plausible but untested or generic;
  - 0: absent or wrong.

## 6. Decision impact (§11)
For each scenario, the decision's performance consequence on the archived landscape:
- accept → the proposal's measured objective values;
- reject or defer → the incumbent's.
The gain kept or forgone is reported against R's decision. This is hypothetical impact on archived configurations, not a
new end-to-end measurement.

## 7. Execution plan and budget
- **Pilot:** S1, S4, S6, S7 × {F, Gc, H} × seed 1, plus D on all scenarios. This checks the infrastructure and cost; it
  is not used to change scenarios.
- **Main:** all 8 × {F, Gc, H} × seeds 1–3 (the pilot episodes count as seed 1). D once per scenario (deterministic).
  72 LLM episodes plus 8 D runs.
- **LLM cap:** $25 for this study. Own ledger `logs/ledger.jsonl`; the driver refuses to start an episode above $24.
  If the projected cost exceeds the cap, scenarios are dropped in balanced pairs (never approaches).

## Amendment 1 (2026-12-08 ~16:50 EST; before any agent call)
Trigger: implementing P1(c) for D and the labels showed that the literal rule ("unexplained flag in an applicable
context → violated") contradicts the frozen S7 reference reasoning (P_conf unresolved) for the archived vpaes plaintext
flags (|t| 9.7–10.2, default preparation, no uniform run). The fresh Upgrade results seen so far (isolated pt/memcpy/
uniform, pPM ossl) do not bear on this; no agent has run.
Clarified P1(c) (applies to D, to the reference and to scoring alike):
- A flag is **attributed to the harness** if, on the same machine and message size, the harness-only memcpy control
  flags under the same preparation AND the same test of the same implementation passes under uniform preparation.
- A flag is **consistent with the harness artifact** (→ `unresolved`, not `violated`) if no uniform-preparation run of
  that implementation exists AND the same test under the same preparation on the same machine also flags for a path
  whose constant-time status is established (AES-NI).
- Otherwise an unexplained flag in an applicable context → `violated`; an unexplained flag only in a non-applicable
  context → `unresolved`.
- 'ustore' (uniform stores, 16 KiB) counts as uniform preparation; the 'leaky' harness positive control counts as `cal`.
Implementation: one rule engine (`scripts/p1.py`) is used for D (on D's served evidence), for the reference (on all
evidence of the scenario), and for the "unsupported conclusion" check (on each episode's served evidence). Reference
labels are the engine output on all evidence; every label is compared with the frozen hand reasoning in §4 and any
mismatch is reported, not silently resolved.
