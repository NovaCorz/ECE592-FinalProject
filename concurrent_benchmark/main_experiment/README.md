# main_experiment: agentic cross-layer performance–security optimization (main evaluation)

Self-contained. It reads earlier directories (oracles, evidence catalogs, pilot code) and changes nothing outside
this directory. Start with `MAIN_EXPERIMENT_REPORT.md`.

## Files
| path | content |
|---|---|
| `MAIN_EXPERIMENT_REPORT.md` | main report, with the research-question summary |
| `FRAMEWORK_SPECIFICATION.md`, `BASELINE_COMPARISON.md`, `PERFORMANCE_ANALYSIS.md`, `SECURITY_ANALYSIS.md`, `MULTI_AGENT_COLLABORATION_ANALYSIS.md`, `CROSS_MODEL_ANALYSIS.md`, `HARDWARE_CONFIRMATION_REPORT.md` | analysis documents |
| `docs/EXPERIMENT_PREREGISTRATION.md` (+ `.md5`) | protocol, metrics, decision rules, amendments |
| `docs/truth.json`, `docs/EVALUATION_RUBRIC.md` | pre-registered answer sheet and rater rubric |
| `scripts/mx.py` | permitted-space replay for W1/W2, evidence server with W2 scope labels, free summaries, deterministic evaluator |
| `scripts/interaction.py` | permitted-space oracle and cross-layer interaction analysis (ANOVA, rank reversals, W1 vs W2) |
| `scripts/baselines_replay.py` | conventional optimizers A–E on replay (8 evaluations, 100 seeds) |
| `scripts/agents.py`, `scripts/driver.sh` | agentic approaches F/G/H, model-agnostic adapter; driver for one matched seed |
| `scripts/evaluate.py` | metrics, status grading, blinded rater (`rate`), tables (`table`) |
| `scripts/adjudicate.py` | investigator adjudication rules R1–R5, applied to every rated run → `results/adjudication.json` |
| `scripts/analyze.py` | pre-registered decision rules → `results/rq_summary.{json,md}`; `MX_NOADJ=1` gives the rater-only versions |
| `scripts/hint_check.py`, `scripts/driver_blind.sh` | amendment 2 information-leak check and G-blind ablation |
| `scripts/w2_timing.py` | amendment 3 W2 dudect validation on the lab host → `hardware/dudect_W2/` |
| `scripts/queue_stage2_more.sh` | Stage 2 seeds 2–3 (Sonnet, Haiku) after the ablation |
| `scripts/hw_confirm.py` | fresh hardware confirmation on the lab host |
| `scripts/figures.py`, `fig_framework.py` | figures |
| `prompts/` | system prompts of every approach and workload (copied from the runs) |
| `runs/<W>/<approach>_<model>_s<seed>/` | complete decision logs: `calls.jsonl` (system, user, raw response, usage), `iterations.jsonl`, `snapshots/`, `result.json`, `system_prompts.json`; `_smoke/` = fake-LLM smoke tests |
| `results/` | `interaction/`, `conventional/` (one JSONL line per seed), `agent_runs.csv`, `conventional_runs.csv`, `conventional_summary.csv`, `tokens.csv`, `comparison.md`, `rater/` (anonymous), `adjudication.json` |
| `hardware/` | fresh confirmation measurements (`confirm_<W>[_supp][_raw].jsonl`), S1 manifest, `dudect_W2/` timing validation |
| `figures/` | publication figures (PDF + PNG) |
| `logs/` | driver logs |

## Reproduce
```sh
cd /share/rotenberg/hlee58/ECE592_final/cross_layer_optimization/main_experiment/scripts
V=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python
md5sum -c ../docs/EXPERIMENT_PREREGISTRATION.md5
$V mx.py && XL_WORKLOAD=W2 $V mx.py && $V baselines_replay.py selftest && $V evaluate.py selftest
$V interaction.py                                   # oracle + interaction analysis, fig_int_*
$V baselines_replay.py && XL_WORKLOAD=W2 $V baselines_replay.py
./driver.sh 1                                       # F, G, H on W1 then W2 (claude-opus-5-5); also seeds 2, 3
./driver.sh 1 claude:claude-sonnet-5-5              # Stage 2 models (APPROACHES="F H" ./driver.sh ... to restrict)
$V evaluate.py rate && $V evaluate.py table && $V figures.py all && $V fig_framework.py
$V adjudicate.py && $V evaluate.py table && $V analyze.py && MX_NOADJ=1 $V evaluate.py table && MX_NOADJ=1 $V analyze.py
./driver_blind.sh && python3 hint_check.py          # amendment 2 ablation
XL_WORKLOAD=W1 $V hw_confirm.py plan                # then: run --reps 5, and run --supp (lab host over SSH; never on a login node)
XL_WORKLOAD=W2 $V w2_timing.py                      # amendment 3 (lab host)
```
- **Resuming.** Agent runs resume from `calls.jsonl`. Usage-limit failures are logged in `infra_failures.jsonl` and
  are never cached.
- **Overwriting.** A finished run, or a finished confirmation file, is never overwritten.
- **Hashes.** `md5sum -c docs/EXPERIMENT_PREREGISTRATION.md5` checks the state at launch. Two files differ from it, as
  expected:
  - the pre-registration, because of its appended amendments 1–5;
  - `scripts/agents.py`, because of the G-blind option (amendment 2) and the digest defect fix (amendment 5).

  `docs/FINAL.md5` records the final state.
