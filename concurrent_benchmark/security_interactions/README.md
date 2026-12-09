# security_interactions: cross-layer security study (AES-NI timing under placement)

Self-contained addition to `cross_layer_optimization/`. Nothing outside this directory was changed, except one
additive workload kind (`dudecth`) in `scripts/worker.py`.

## Reports
| file | content |
|---|---|
| `CROSS_LAYER_SECURITY_REPORT.md` | main report (RQ1-RQ5, results, limitations) |
| `SECURITY_HYPOTHESES.md` | threat model, concerns, hypotheses H1-H11 written before the data; §6 status |
| `docs/EXPERIMENT_PREREGISTRATION.md` | estimands, decision rules, amendments 1-3 (md5 log in `.md5`) |
| `AGENT_SECURITY_REASONING_REPORT.md` | baseline vs proposed agent comparison |
| `agent_logs/investigator_decision_log.md` | the investigator's own timestamped decisions and revisions |

## Layout
- `src/dudect_gcm_hist.c`: main harness (dudect loop + verbatim `gcm()` of `../src/aes_bench.c`, per-class histograms).
- `src/dudect_gcm_hist_v2.c`: follow-up harness (memcpy control, `uniform` input preparation, compile-time message size).
- `scripts/`: `campaign.py` (trials), `analyze.py` (pre-registered analysis), `followup.py` (amendments 3-4), `agent_tables.py`,
  `figures.py`, `config_evidence.py`, `confirm_configs.py`, `static_s1_check.py`, `agent_compare.py`,
  `serve_results.py`, `rate_agents.py`, `histlib.py`.
- `results/raw/`: `{pilot,main,followup,followup2}.jsonl` (one record per trial: placement, checker, monitor),
  `hist/<trial>.{json,hist.gz}` (per-chunk, per-class 1-tick histograms), `confirm_configs.jsonl`, `static_s1/`.
- `results/processed/`: `runs.csv`, `conditions.csv`, `verdicts.csv`, `blocked.csv`, `tables.md`,
  `followup_runs.csv`, `followup.md`, `config_evidence.{csv,md}`, `agent_*.csv`.
- `figures/fig_s1`-`fig_s6` (PDF + PNG).
- `agent_logs/runs/<mode>_s<k>/`: complete agent histories (prompts, responses, usage, served results);
  `agent_logs/scoring/`: rater outputs and the investigator's adjudication.

## Reproduction
Hardware: Ookay (i7-7700, 4C/8T), reached over ssh from the Hazel login node; code mirrored to `~/xl` with rsync.
Every Ookay operation, including builds, holds `flock results/.hw.lock`. No root, no system setting changes.
Python for analysis: `/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python` (numpy, scipy, pandas, matplotlib).

```bash
# 1. build on Ookay (under the lock), from ~/xl/security_interactions
gcc -O2 -I ../third_party/dudect/src -o build/dudect_gcm_hist     src/dudect_gcm_hist.c    -lcrypto -lm
gcc -O2 -I ../third_party/dudect/src -o build/dudect_gcm_hist_v2  src/dudect_gcm_hist_v2.c -lcrypto -lm
gcc -O2 -I ../third_party/dudect/src -DMSG=16384 -DBATCH=10000 -DCHUNK_B=100 \
    -o build/dudect_gcm_hist_16k src/dudect_gcm_hist_v2.c -lcrypto -lm
gcc -O2 -I ../third_party/dudect/src -DMSG=16384 -DBATCH=10000 -DCHUNK_B=100 -DUSTORE \
    -o build/dudect_gcm_hist_16k_us src/dudect_gcm_hist_v2.c -lcrypto -lm   # amendment 4
# 2. trials (from Hazel, scripts/): each phase is shuffled with a fixed seed and appends to results/raw/<phase>.jsonl
python campaign.py pilot; python campaign.py main; python campaign.py followup; python campaign.py followup2
python confirm_configs.py ../results/raw/confirm_configs.jsonl
python static_s1_check.py
# 3. analysis and figures
python analyze.py main; python followup.py   # followup.py also applies the amendment-3/4 rules
python figures.py all; python config_evidence.py
# 4. agent comparison (claude CLI, same model for every agent)
python agent_compare.py turn1 baseline 0   # ... modes baseline/proposed, seeds 0-2
python serve_results.py baseline_s0 ...    # serves measured results for each agent's own requests
python agent_compare.py turn2 baseline 0 ../agent_logs/runs/baseline_s0/turn2_results.md
python rate_agents.py turn1 baseline_s0 ...; python rate_agents.py turn2 baseline_s0 ...
python agent_tables.py                     # agent CSVs + Fig. S5 (includes the investigator adjudication)
```
The `// build:` comment at the top of `src/dudect_gcm_hist_v2.c` was copied from the main harness and is stale;
the commands above are the ones used (deployed md5: main 42ad4446…, v2 7200a376…, 16k 33ac866a…, 16k_us 9d02f221…).
