# AI / LLM assistance disclosure

| Tool | Task / artifact | Type of help | What the team must verify and be able to explain |
|---|---|---|---|
| Claude Code (Claude Opus 5.5), interactive session 2026-11-27/28 | Entire `cross_layer_optimization/` directory: worker, plans, problem definition, evaluator, baselines, agent framework, analysis and figure scripts; README, RESEARCH_PLAN, RELATED_WORK, FEASIBILITY_REPORT, EXPERIMENT_REPORT | Experiment design, code generation, running Slurm and lab-host experiments, statistical analysis, plotting, literature search (web search over abstracts/listings), drafting text | Every measurement came from real hardware runs whose raw JSON is preserved; the team should re-derive key numbers from `results/raw/**/results.jsonl` with the analysis scripts, and read `scripts/worker.py` (policy check, affinity read-back, verification) before relying on any compliance claim |
| Claude Opus 5.5, Claude Sonnet 5.5 (`claude -p`, tools disabled) | Online optimization agent decisions (`results/raw/opt_ookay/runs/*_opus_*`, `*_sonnet_*`) | Experimental subject: the LLM chose configurations / diagnostics | Each prompt, response, token count and cost is in `decisions.jsonl`; outcomes were measured by the controller, not reported by the LLM |
| Codex CLI (`gpt-6.2-sol`, medium reasoning, read-only sandbox, ephemeral) | Online optimization agent decisions (`*_codex_*`) | Experimental subject | Same logging; Codex CLI reports tokens but not cost |
| Claude Code (Claude Opus 5.5), session 2026-11-28/29 | Strengthening experiments: pre-registration, Exps 1–6 code (`src/haunted/`, `src/dudect_gcm.c`, `scripts/isolation*.py`, new baselines and agent modes, W2), Slurm and Ookay runs, analysis, SECURITY_VALIDATION_REPORT, INFORMATION_MATCHED_BASELINE_REPORT, UPDATED_PRELIMINARY_RESULTS, Figs. 8–10 | Same as above, plus a one-line patch to the BINSEC/Haunted x86 decoder (`results/raw/haunted/tool_patch/`) | Whether the LFENCE decoder patch is an acceptable model of LFENCE (SECURITY_VALIDATION_REPORT §1.4: position-sensitive mutant m1); every invalid/superseded run directory and why it was replaced |
| Claude Opus 5.5 (`claude -p`, tools disabled), 2026-11-28 | Exp 5/6 agent decisions: `blind_opus_*`, `mkonly_opus_*` (W1), `generic_opus_s0`, `mkonly_opus_s0` (W2) | Experimental subject | Prompts, responses, tokens and cost in each run's `decisions.jsonl`; the blind prompt contains no workload or hardware description |
| Codex (earlier sessions, prior projects) | `../SpectrePoC` benchmark + structural validator; `../secure_scheduling` design | Code reused here (benchmark source copied with size overrides only; validator logic re-implemented in `scripts/build_spectre.py`) | Original files were not modified |
| Claude Code (Claude Opus 5.5), session 2026-11-29 | `security_interactions/` (cross-layer security study): harnesses, campaign and analysis scripts, pre-registration and amendments, the four reports, figures S1–S6; one additive workload kind in `scripts/worker.py` | Experiment design, code, Ookay runs, statistical analysis, drafting; the investigator's own decisions are logged in `security_interactions/agent_logs/investigator_decision_log.md` | The H11 attribution (harness artifact) and the investigator's adjudication of agent responses (`results/processed/agent_interpretation.csv`, with quotes) |
| Claude Opus 5.5 (`claude -p`, tools disabled), 2026-11-29 | Security-agent comparison subjects (`security_interactions/agent_logs/runs/*`) | Experimental subject | Full prompts, responses, served results, tokens and cost per turn |
| Claude Sonnet 5.5 (`claude -p`, tools disabled), 2026-11-29 | Independent rater of agent responses (`security_interactions/agent_logs/scoring/*`) | Rater against a list fixed before any agent ran | Rater calls the investigator disagreed with are listed in AGENT_SECURITY_REASONING_REPORT.md §2.5 |

Notes
- The LLM agents never had shell, file or web access during decisions and never saw oracle data or
  other runs' histories. The coordinating Claude Code session did see all results; it did not relay
  any of them into agent prompts (prompts are archived verbatim).
- Literature claims in RELATED_WORK.md are based on abstracts/listings located by web search, not
  full-text reading; one requested reference ("SMTcheck") could not be found and is marked unverified.
- All text was drafted by the AI assistant and must be reviewed by the students, who remain
  responsible for every claim.
- Dual-agent pilot (`dual_agent_pilot/`): the AI assistant designed it, wrote the code, ran the three LLM approaches
  (claude-opus-5-5 via the claude CLI, replayed data only), adjudicated the outputs and wrote the report. The
  adjudication is the assistant's own, unblinded coding (`results/adjudication.json`).
- Graph-driven pilot (`graph_driven_pilot/`): the AI assistant designed it, wrote the graph, controller and evaluator,
  ran four LLM runs (claude-opus-5-5 via the claude CLI, replayed data only), coded the outputs and wrote the report.
  The coding is the assistant's own, unblinded (`graph_driven_pilot/results/adjudication.json`).
- Security impact analysis pilot (`security_impact_pilot/`): the AI assistant designed it, wrote the scenarios,
  answer sheet, prompts, controller and evaluator, ran 24 agent runs (claude-opus-5-5) and 24 blinded rater calls
  (claude-sonnet-5-5) on replayed data only, adjudicated the rater's unsupported-claim flags (unblinded, with
  reasons in `security_impact_pilot/results/adjudication.json`) and wrote the report.
- Main experiment (`main_experiment/`): the AI assistant (Claude Code) did the following.
  - **Design and code:** audited the existing infrastructure; recomputed the permitted-space oracle; wrote the
    pre-registration (with three amendments), the replay layer, the agents runner, the baselines, the evaluator, the
    adjudication script and the figures.
  - **Agent runs** (replayed data only): Opus 5.5, Sonnet 5.5 and Haiku 5.5 via the claude CLI, and gpt-6.2-sol via
    the Codex CLI.
  - **Rating:** blinded rater calls with claude-sonnet-5-5. The adjudication (`main_experiment/scripts/adjudicate.py`)
    is the assistant's own unblinded coding, with scripted rules applied to every run.
  - **Hardware:** dispatched the fresh confirmation and the W2 timing validation to the lab host over SSH, through
    the existing worker.
  - **Writing:** wrote all main_experiment reports.
- **Extended experiment, Stage 1 (2026-12-05, Claude Opus 5.5 in Claude Code):**
  - **Design and code:** the assistant wrote the feasibility design (`extended_experiment/EXTENDED_DESIGN.md`), the
    additive worker extension `xworker.py`, the AEAD bench, the co-execution probe and the screens.
  - **Hardware:** ran 169 feasibility trials on Ookay over SSH through the extended worker. No LLM agent runs were
    made.
  - **Incident:** one accidental 2 s run of the table-based AES fallback in a manual check (`logs/INCIDENTS.md`).
