# security_impact_pilot: optimization-induced security impact analysis (SIA) vs a general security agent

Self-contained addition to `cross_layer_optimization/`. It only reads earlier directories and changes nothing
outside this one. Replay only: no hardware, no new experiments, and the performance agent is not rerun.

## Files
| path | content |
|---|---|
| `SECURITY_IMPACT_ANALYSIS_REPORT.md` | report |
| `docs/EXPERIMENT_PREREGISTRATION.md` (+ `.md5`) | pre-registration, decision rules, amendments |
| `docs/truth.json` | pre-registered answer sheet per case (never shown to agents) |
| `docs/EVALUATION_RUBRIC.md` | common rubric (rater and deterministic parts) |
| `scenarios/case{1..4}.json` | scenario specifications: configurations, change list, performance records, routine checks, the exact step-1 scenario text |
| `prompts/` | system prompts (A, B; seed 1 catalog order), JSON schemas per step, step tasks |
| `scripts/sia.py` | scenarios, evidence server, prompts, 3-call runner (resumable) |
| `scripts/evaluate.py` | blinded rater (`rate`) and metrics (`table`) |
| `runs/case<k>_<A|B>_s<seed>/` | `calls.jsonl` (system prompt, user prompt, raw response, usage, per call), `result.json` (served requests with raw results, request log, final, controller) |
| `results/` | `per_run.csv`, `comparison.md`, `tokens.csv`, `rater/` (anonymous rater outputs), `adjudication.json` |
| `logs/` | driver logs |

## Reproduce
```sh
cd /share/rotenberg/hlee58/ECE592_final/cross_layer_optimization/security_impact_pilot
V=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python
$V scripts/sia.py selftest && $V scripts/evaluate.py selftest
md5sum -c docs/EXPERIMENT_PREREGISTRATION.md5
for s in 1 2 3; do for c in 1 2 3 4; do for a in A B; do $V scripts/sia.py run $a $c --seed $s; done; done; done
$V scripts/evaluate.py rate      # claude-sonnet-5-5 rater, one call per run, cached in results/rater/
$V scripts/evaluate.py table
```
Runs resume from `calls.jsonl`; a usage-limit response is logged in `infra_failures.jsonl` and is not cached.
The agents run with `claude -p --model claude-opus-5-5 --effort low --tools ""` from an empty sandbox directory.
