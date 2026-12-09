# dual_agent_pilot: single vs dual vs agent+deterministic-evaluator (W1, AES-NI, replay)

Pilot run for `DUAL_AGENT_REPORT.md`.
- **Replay only.** No new hardware measurement was made. Every performance number and every piece of security
  evidence is an existing record, served through a controlled lookup.
- **Nothing outside this directory was changed.**

## Layout
| path | content |
|---|---|
| `docs/PREREGISTRATION.md` (+ `.md5`) | protocol, ground truth, reference concerns, metrics, decision rule; hashed before the first LLM call |
| `scripts/build_catalog.py` | freezes the replay data into `data/perf_table.json` (192 AES-NI W1 oracle records) and `data/evidence_catalog.json` |
| `scripts/replay.py` | lookup interface: `perf(cfg)` (requested config only), `evidence(request)` (catalog `ITEMS`), `det_eval(cfg)` (Approach C evaluator) |
| `scripts/pilot.py` | the three approaches; every LLM call is cached by step id in `runs/<X>/calls.jsonl`, so a rerun resumes without new tokens |
| `scripts/judge.py` | independent evaluation: final statuses against the pre-registered ground truth, plus metrics; merges `results/adjudication.json` |
| `runs/{A,B,C}/calls.jsonl` | complete agent communication logs (system prompt, user prompt, response, token usage, words) |
| `runs/{A,B,C}/iterations.jsonl` | per-iteration decisions, performance replies, evidence replies, security messages |
| `runs/{A,B,C}/result.json` | final configuration, final conclusions, budgets, tokens |
| `results/` | `comparison.{md,csv}`, `iterations.csv`, `tokens.csv`, `adjudication.json` (investigator coding with quotes) |

## Reproduce
```bash
cd dual_agent_pilot/scripts
python3 build_catalog.py         # optional: rebuilds data/*.json from ../results and ../security_interactions
python3 replay.py                # self-check
python3 pilot.py A --fake        # smoke test without tokens (writes runs/fake_A)
python3 pilot.py A; python3 pilot.py B; python3 pilot.py C   # claude CLI, model claude-opus-5-5
python3 judge.py                 # writes results/comparison.md
```
- **Resuming.** `pilot.py` refuses to overwrite a finished run. A rerun of an interrupted run reuses the cached
  calls.
- **Replicates.** A new replicate needs a new output directory, for example by moving `runs/A` away first.
- **Hashes.** The md5 of the scripts and data at launch are in `docs/PREREGISTRATION.md5`.

## v2 (revised protocol, 2026-11-29)
- `v2/DUAL_AGENT_REPORT_V2.md`: the v2 report. `v2/docs/PREREGISTRATION_V2.md`: the protocol, criteria and
  amendment 1.
- `v2/runs/{A,B,B_fix,C}`, `v2/results/`: the v2 runs and results. The code is in `scripts/replay_v2.py`,
  `pilot_v2.py` and `judge_v2.py`. The v1 files are unchanged.

```bash
cd scripts && python3 pilot_v2.py A && python3 pilot_v2.py B && python3 pilot_v2.py C && python3 pilot_v2.py B --fix-row-order && python3 judge_v2.py
```
