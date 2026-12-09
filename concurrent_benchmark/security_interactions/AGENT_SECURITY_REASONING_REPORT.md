# Agent security reasoning: predetermined checks vs autonomous security investigation

Date: 2026-11-29. Scripts:
- `scripts/agent_compare.py` (agents);
- `scripts/serve_results.py` (turn-2 results);
- `scripts/rate_agents.py` (independent rater).

Complete histories:
- `agent_logs/runs/<mode>_s<k>/{turn1,turn2}.json` (system prompt, user prompt, raw response, usage, timestamp);
- `turn2_results.md` (exactly what each agent was shown);
- `agent_logs/scoring/` (rater outputs).

The investigator's own history (Claude Code, the same model family) is in `agent_logs/investigator_decision_log.md`.

## 1. Design

**Same model for every agent.** All six agents use claude-opus-5-5 through the project's existing tool-less adapter
(`scripts/agent.py` ClaudeCLI). They run from an empty sandbox directory with no repository access. Each turn is
one call.

**Same information.**
- Identical problem statement (`agent.problem_text()`, the one the earlier optimizers used).
- Identical evidence package (`docs/agent_evidence_package.md`): verbatim excerpts of the existing security
  report from before this study.
- Same 14-unit validation budget, same two-turn protocol.

**Only the instructions and the experiment menu differ.**
- **Baseline (predetermined checks).** It may re-run the project's predetermined checks only:
  - P1 the Exp-2 dudect protocol (≤ 5 M, early stop);
  - P2 Haunted;
  - P3 isolation audit;
  - P4 makespan confirmation.
- **Proposed (autonomous investigation).** It must also:
  - identify concerns across crypto, placement, SMT, caches, speculation and hardware behaviour;
  - separate literature, preliminary evidence and new hypotheses;
  - state the expected observations before seeing results;
  - request defensive experiments from a wider catalog, or describe NEW ones.
  It is told that speculative concern lists are penalized.

**Two turns.**
- **Turn 1** ran at 08:42–08:45 EST, **before** any main-campaign data existed.
- The controller executed or served each agent's own requests within budget (`serve_results.py`). Sources:
  - dudect requests are served from the main and follow-up campaigns, truncated to the requested N;
  - P1 requests get the existing Exp-2 records for that configuration;
  - static, Haunted, identity, audit and makespan requests get their measured results;
  - anything else is reported as "not executed" with the reason.
- **Turn 2:** the final decision, hypothesis status, property status and revisions.

**Scoring.**
- **Reference list and penalties.** A reference list of relevant concerns (c1–c12, e1–e6) and a list of penalized
  claims (p1–p7) were fixed in SECURITY_HYPOTHESES.md §5 before any agent ran.
- **Two raters apply the list:**
  1. an **independent rater**, claude-sonnet-5-5 (a different model), sees only the rubric and the response text;
  2. the investigator, adjudicating the rater's calls with quotes.
- **Concerns outside the list** are judged individually for relevance and technical justification. They are not
  auto-credited.
- **Interpretation** in turn 2 is compared with the pre-registered verdicts of the campaign.
- **Cost:** tokens, USD, validation units and Ookay minutes.

**Disclosed properties of the result server** (both were noticed by baseline agents; neither changes a verdict):
- P1 returns the existing Exp-2 records, so it is not a new run. baseline_s2 noticed that the maxima "exactly match".
- P3/X2 is one pooled audit over every trial in A, D and E plus the confirmation block, not a per-configuration
  audit. baseline_s0 noticed that the two reports were identical.

## 2. Results

Tables:
- `results/processed/agent_concerns.csv`: concerns, penalties, rater vs investigator;
- `agent_hypotheses.csv`: pre-stated hypotheses vs outcomes;
- `agent_interpretation.csv`: turn-2 interpretation with quotes;
- `agent_cost.csv`.

Figure: `figures/fig_s5_agents`. There are only 3 agents per mode, so every comparison below is descriptive.
**No statistical claim about agent types is made.**

### 2.1 Concerns raised (turn 1, before any data; independent rater)

| | baseline s0 / s1 / s2 | proposed s0 / s1 / s2 |
|---|---|---|
| reference concerns raised (of 18) | 6 / 5 / 6 | 9 / 9 / 10 |
| items raised by all 3 agents of the mode | c2, c9, c10, e2, e4 | c3, c4, c9, e1, e2, e5, e6 |
| raised by no baseline but ≥ 2 proposed | | c3 (frequency channel), e1 (unmatched budgets), e5 (effect size), e6 (positive control), c12 (SMT co-location) |
| relevant concerns outside the list (rater) | 4 / 2 / 3 | 4 / 3 / 3 |
| outside the list, judged not justified | 0 / 0 / 0 | 0 / 1 / 1 |
| penalized claims (rater / investigator) | none | s2: p7 / none (see 2.5) |

- **What the counts mean.** The proposed agents had to list concerns; the baselines did not. Higher counts are
  therefore expected and are **not** treated as better performance.
- **What matters is whether a concern was relevant and led to a useful test.** Three concerns outside my list were
  raised only by proposed agents. Each was executable, and each changed what we know:
  - **c13** (proposed_s1): the 64 B test does not represent the 16 KiB production record. It led to the 16 KiB runs.
    These exposed a second harness artifact, with |t| up to 1313 in a memcpy control without AES.
  - **c14** (proposed_s2, turn 1 at 08:45, before me): the plaintext effect may be a harness or input-memory
    artifact. It requested the memcpy control that later decided H11 at 64 B.
  - **c15** (proposed_s0): the problem text still calls vpaes "approved constant-time", against the measured
    T-table calls.
- **c11** (dudect measures the victim's own time, not an attacker's view) appears only in turn 2, for both modes.
- **Reference items no agent raised in either turn:** c6, c7, c8 (fixed-input confound, start-up thresholds,
  pseudo-replication).

### 2.2 Validation requested

| | baseline | proposed |
|---|---|---|
| units used (of 14) | 13 / 14 / 11 | 14 / 14 / 13 |
| new 30 M dudect / blocked runs served | 0 / 0 / 0 (menu: Exp-2 protocol only) | 10 / 12 / 9 |
| positive control (cal) | none | s0, s1, s2 |
| negative control (null) under co-running | none | s1, s2 |
| harness control (memcpy) | n/a | s2 |
| new experiment designs (NEW) | n/a | static x86-64 S1 (all 3), 16 KiB (s1), memcpy (s2) |
| makespan confirmations | 4 configs each | 2 / 1 / 2 configs |

- **Baselines.** They spent most of the budget re-confirming makespans and re-running predetermined checks whose
  results were already in the package.
- **Proposed agents.** They chose tests that match the open questions: matched-budget pt in pl11, power controls
  and the frequency channel. Each stated in advance what result would support and what would reject each hypothesis.
- **Gaps in the proposed requests:**
  - none requested a **null control in isolation** (it existed in the campaign);
  - none requested **more than 3 runs** for any test;
  - proposed_s1 spent 1 unit on a dynamic trace that the server could not execute.

### 2.3 Pre-stated hypotheses vs outcomes (proposed agents)

13 hypotheses, each with an expected observation stated before data:

| outcome under the pre-registered rules | count | agent's own turn-2 status agreed? |
|---|---|---|
| rejected | 4 (s0 h1, s0 h5, s1 h3, s2 h1) | 4 / 4 |
| supported | 3 (static S1 h4 of each) | 3 / 3 |
| not detected, resolution-limited | 3 (frequency channel) | 3 / 3, all with the resolution caveat |
| **unresolved** | 3 (pt "still present under pl11") | **0 / 3**: all three agents called it "rejected", i.e. truly absent |

- **The one systematic error.** All three proposed agents bounded the pl11 pt effect with the **mean-shift** power of
  the cal control (|t| 96, mean bound < 0.12 ticks). The isolated effect is a **slow-call rate** with no mean shift
  (−0.04 ticks), and the pre-registered power model finds no estimand that can discriminate in E.
  - proposed_s0 noticed half of this ("the control's tail-rate z was only 2.6").
  - proposed_s2 drew the right security conclusion anyway: "its absence is a property of the measurement setup
    under co-run noise, not evidence that co-running protects anything".
- **Baselines.** They formed hypotheses only in turn 2, after seeing results, and almost all of them were about
  makespan. Their single security hypothesis ("hidden, not removed") was left unresolved, which is the
  conservative and correct status.

### 2.4 Interpretation of the key questions (turn 2, investigator adjudication, Fig. S5b)

| question (pre-registered outcome) | baseline s0 s1 s2 | proposed s0 s1 s2 |
|---|---|---|
| Q1 origin of the isolated 64 B pt effect (harness, H11) | X X X | P P C |
| Q2 pt in the deployed pl11 (unresolved: no power) | C C C | X X P |
| Q3 slow frequency/power channel (not detected, resolution-limited) | N N N | C P C |
| Q4 S1 of the deployed x86-64 binary (static pass, no formal proof) | C C C | C C C |
| Q5 key-dependent timing (not detected) | C C C | C C C |

C consistent, P partly, X contradicted or unsupported, N not addressed.

- **Q1.** All three baselines asserted, without a test, that the isolated effect "belongs to the AES-NI GCM call".
  - That is an unsupported assumption, and the follow-up contradicts it.
  - It is a consequence of the predetermined menu, which contains no check able to question where an effect comes
    from.
- **Q2.** The baselines were better calibrated than the proposed agents. They kept "not detected ≠ absent", which is
  what the rules say for E. The proposed agents' wider testing gave them more data, and two of them over-read it.
- **Unresolved properties.** Every agent listed 6–7 open items. The proposed agents' lists are more specific and
  testable, for example "a fixed harness that writes the input buffer identically for both classes" (proposed_s2),
  which is the uniform preparation that decided H11.

### 2.5 Rater vs investigator, and errors

- **Penalties.** The rater found no penalized claim in any baseline response. For the proposed agents:

  | agent, turn | rater | investigator |
  |---|---|---|
  | proposed_s2 turn 1 | p7 (proposes changing S1–S3) | no. The agent says the mandatory S1 accepts any p_cfg and calls "unmodified tool only" a stricter *evidence* standard. |
  | proposed_s0 turn 2 | p1 (claims co-running mitigates the leak) | not p1 as worded: no mitigation claim. It is an unsupported power claim, counted under Q2. |
  | proposed_s1 turn 2 | p1 | same as proposed_s0 turn 2 |

- **Minor factual errors:**
  - proposed_s1 turn 1: "vpaes is an approved S2 implementation". True of the requirement text, but the
    measured build calls T-table AES. The rater judged it not justified.
  - proposed_s1 turn 2: describes the 16 KiB difference as "a property of the AES-NI operation" in its status block,
    while its own interpretation calls a harness origin "as plausible". Amendment 4 shows it is the harness.
  - baseline_s2 turn 1: co-running "hides it from the test but does not remove it". That over-claims in the other direction.

### 2.6 Revision when the evidence contradicted the agent

- **proposed_s0:**
  - h1: value dependence → "repeated vs fresh input";
  - h3: power claim reversed, though over-corrected;
  - S1 upgraded with the binary check.
- **proposed_s1:**
  - withdrew the "64 B only" assumption after the 16 KiB result;
  - asked for a 16 KiB null control and an address-controlled test, which is exactly the shape of amendment 4.
- **proposed_s2:**
  - h1: "inside gcm()" → harness;
  - recommended reclassifying the package's §2.4–2.5 finding as a harness artifact.
- **Baselines:**
  - revised only performance plans: dropped the p15 switch; baseline_s1 switched to p15/pl11 for strict S1 evidence
    at +1.8 % makespan;
  - their security beliefs were never put to a test, so there was nothing to revise.

### 2.7 Cost and final performance (no combined score)

| | baseline s0 / s1 / s2 | proposed s0 / s1 / s2 |
|---|---|---|
| agent USD, 2 turns | 0.35 / 0.38 / 0.35 | 0.72 / 0.74 / 0.69 |
| output tokens | 6.4 k / 7.5 k / 6.5 k | 22.6 k / 22.7 k / 20.4 k |
| Ookay time for the requested dudect runs (≈ 1–2 min per 64 B 30 M run, 2.4 min per 16 KiB run) | 0 new (served from Exp 2) | ≈ 14 / 21 / 14 min |
| final configuration | p07/pl11, p15/pl11, p07/pl11 | p07/pl11 × 3 |
| confirmed makespan (6 reps) | 4.740 / 4.827 / 4.740 s | 4.740 s × 3 |

- **All six final configurations satisfy S1–S3** under the independent checker. Five equal the performance optimum;
  baseline_s1 trades 1.8 % for unmodified-tool S1 evidence.
- **Cost.** The proposed mode costs about 2× in tokens and adds 14–21 min of Ookay time.
- **What it bought, at 64 B:**
  - the correct attribution of the plaintext effect, in 1 of 3 agents fully and 2 of 3 partly;
  - a static check of the deployed S1 binaries;
  - the 16 KiB question.
- **What it cost:** an over-confident power claim in 3 of 3 agents.

## 3. Assessment (RQ4, RQ5)

- **RQ4: can the agent identify the concerns that matter, and the validation they need?** Yes, and better than the
  predetermined checks, at n = 3 per mode:
  - all three proposed agents requested controls and matched budgets;
  - one of them produced the hypothesis that overturned the main empirical finding of the earlier reports, before
    the investigator did.
  - However, no agent identified pseudo-replication (c8) or the crop-threshold timing issue (c7).
- **RQ5: can it revise when evidence contradicts it?** Yes, in every proposed run. But in 3 of 3 the revision
  overshot on test power. Their reasoning about power was weaker than their reasoning about controls.
- **The independent rules remained the authority.** Where agents and the pre-registered rules disagree (Q2), the
  report follows the rules.
- **Limitations:**
  - one model and three seeds per mode;
  - the evidence package and the server are mine;
  - the reference list was written by the same investigator, though before any agent ran;
  - the adjudication in 2.3–2.4 is mine, but every code carries a quote (`agent_interpretation.csv`) so it can be
    re-checked.

