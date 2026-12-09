# Cross-layer performance–security co-optimization (ECE 592 final project)

Do security mechanisms at different layers interact on real CPUs, does that make independent
optimization insufficient, and can an LLM agent find and exploit such interactions better than
conventional optimizers under the same hardware budget?

Start with: [FEASIBILITY_REPORT.md](FEASIBILITY_REPORT.md) (Phases A–C: do interactions exist?) →
[EXPERIMENT_REPORT.md](EXPERIMENT_REPORT.md) (full results, optimization comparison, RQ1–RQ6) →
[RESEARCH_PLAN.md](RESEARCH_PLAN.md), [RELATED_WORK.md](RELATED_WORK.md), [AI_DISCLOSURE.md](AI_DISCLOSURE.md),
[docs/PREDICTIONS.md](docs/PREDICTIONS.md) (pre-registered predictions and outcomes).

**Strengthening experiments (2026-11-28/29):**
- [UPDATED_PRELIMINARY_RESULTS.md](UPDATED_PRELIMINARY_RESULTS.md): summary of Experiments 1–6 and what changed;
- [SECURITY_VALIDATION_REPORT.md](SECURITY_VALIDATION_REPORT.md): Haunted Spectre-V1 verification, dudect AES
  timing, SMT isolation validation, and the security evaluation of the five configurations;
- [INFORMATION_MATCHED_BASELINE_REPORT.md](INFORMATION_MATCHED_BASELINE_REPORT.md): where the LLM advantage comes
  from;
- pre-registration: [docs/PREREG_EXPERIMENTS_2026-11-28.md](docs/PREREG_EXPERIMENTS_2026-11-28.md).

Prior projects reused, unmodified: `../SpectrePoC` (Spectre-V1 benchmark + structural validator),
`../secure_scheduling` (NPB placement design; never executed — blocked at sbatch in that session).

## Layout
| Path | Content |
|---|---|
| `src/spectre_v1_bench.c` | copy of `../SpectrePoC/benchmarks/spectre_v1_bench.c` with `-D` size overrides only (defaults identical) |
| `src/aes_bench.c` | fixed-work AES-128-GCM over OpenSSL EVP, NIST KAT + cross-implementation digest |
| `scripts/setup_npb.sh` | NPB 3.4.3 build (sha256-checked archive); `NPB_STATIC=1 NPB_SERIAL=1` for lab hosts |
| `scripts/build_spectre.py` | builds 85 variants, structural mitigation check, caller-identity check, `build/spectre/manifest.json` |
| `scripts/worker.py` | **independent controller/worker**: sysfs topology, trust-domain policy check, pinned launch, `/proc` affinity read-back, per-process perf counters, job self-verification. Modes `plan`, `eval`, `serve`, `topo` |
| `scripts/test_policy.py` | self-check of the policy checker |
| `scripts/plans.py` | static plans: `calib`, `feas` (Hazel CCX), `feas_smt`/`feas_smt_nobg` (lab SMT), `mech` (Phase C) |
| `scripts/problem.py` | the 384-config joint problem on Ookay + security requirements S1–S3 |
| `scripts/evaluator.py` | hardware evaluator with budget accounting (SSH + `flock` on the lab host) |
| `scripts/baselines.py` | independent, sequential (both orders), coordinate descent, random, greedy, Bayesian interaction model; Exp 5: `critical_path`, `model_perjob` |
| `scripts/agent.py` | LLM agent loop, `generic` and `crosslayer` modes (Exp 5 adds `mkonly` and `blind`), Claude / Codex CLI adapters |
| `scripts/run_opt.py`, `oracle.py`, `isolated.py`, `confirm.py` | run a method / exhaustive oracle / job profiles / confirmation block |
| `scripts/analyze_*.py`, `figures.py`, `fig1.py` | analysis and figures |
| `scripts/anova_oracle.py`, `interaction_2x2.py`, `pred_eval.py`, `report_tables.py` | oracle variance decomposition, confirmed 2×2 interaction CI, LLM prediction accuracy, all EXPERIMENT_REPORT tables |
| `scripts/isolation.py`, `test_isolation.py`, `isolation_live_test.py`, `affinity_probe.py`, `audit_isolation.py` | Exp 3: independent topology/policy checker, runtime thread monitor (own descendants only), checker tests, live probes, audit of all campaigns |
| `src/haunted/`, `scripts/haunted_run.py`, `analyze_haunted.py`, `slurm/haunted_*.sbatch` | Exp 1: 32-bit analysis harness + mutants, BINSEC/Haunted driver (artifact, HEAD, HEAD+LFENCE patch), analysis |
| `src/dudect_gcm.c`, `scripts/dudect_campaign.py`, `dudect_posthoc.py`, `analyze_dudect.py`, `slurm/aes_identify.sbatch` | Exp 2: dudect harness around the verbatim `gcm()`, implementation identity (ptrace single-step), campaign, post-hoc, analysis |
| `scripts/confirm_security.py` | Exp 4: five configurations × 6 reps with the isolation monitor |
| `scripts/w2_calibrate.py`, `XL_WORKLOAD=W2` | Exp 6: pre-registered W2 sizing; with the env var, `problem.py`, `analyze_opt.py` and `anova_oracle.py` use W2 and write `w2_*` files |
| `scripts/analyze_infomatched.py` | Exp 5/6: information-matched condition tables and contrasts |
| `slurm/*.sbatch` | Hazel jobs (account `ece592f26_cpu`, partition `compute_partners`, QOS `short`) |
| `results/raw/` | raw JSONL per campaign (never overwritten; invalid campaigns kept with `INVALID.txt`/`README.txt`; `opt_ookay/runs_truncated/` = two LLM runs cut short by a CLI usage limit, re-run as `*_s0r`) |
| `results/processed/` | CSV/JSON tables produced by the analysis scripts |
| `figures/` | PDF + PNG figures |

## Reproduce
Hazel (build on a login node; **all measurements run in Slurm allocations** — the worker refuses to
measure on a login node or outside an allocation):
```sh
cd /share/rotenberg/hlee58/ECE592_final/cross_layer_optimization
scripts/setup_npb.sh && python3 scripts/build_spectre.py && gcc -O2 -o build/aes/aes_bench src/aes_bench.c -lcrypto
python3 scripts/plans.py feas results/plans/feas_v1.json 600000000 300000000
sbatch --cpus-per-task=40 --time=01:30:00 --constraint=genoa --output=results/raw/feas_genoa_v1/slurm-%j.out \
       slurm/run_plan.sbatch results/plans/feas_v1.json results/raw/feas_genoa_v1
python3 scripts/plans.py mech results/plans/mech_v1.json   # then the same sbatch with mech_v1
```
Lab SMT hosts (Ookay / Upgrade; code under `~/xl` there, synced with `rsync -a --relative src scripts results/plans`):
```sh
NPB_STATIC=1 NPB_SERIAL=1 scripts/setup_npb.sh; python3 scripts/build_spectre.py; gcc -O2 -o build/aes/aes_bench src/aes_bench.c -lcrypto
XL_LAB=1 python3 scripts/worker.py plan results/plans/feas_smt_v1.json results/raw/feas_smt_ookay_v1/results.jsonl
```
Optimization study (controller on the Hazel login node; it only issues SSH requests, all execution is on Ookay):
```sh
V=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python    # numpy/scipy/pandas/matplotlib
cd scripts
$V isolated.py ../results/raw/opt_ookay/isolated.jsonl
$V oracle.py ../results/raw/opt_ookay/oracle --reps 2
$V run_opt.py crosslayer ../results/raw/opt_ookay/runs/crosslayer_opus_s0 --llm claude:claude-opus-5-5
$V run_opt.py model_based ../results/raw/opt_ookay/runs/model_based_s0 --seed 0
$V analyze_opt.py && $V confirm.py ../results/raw/opt_ookay/confirm.jsonl
$V anova_oracle.py && $V interaction_2x2.py && $V pred_eval.py && $V report_tables.py && $V figures.py all
```
Strengthening experiments (2026-11-28/29; commands for Exps 1–4 are in SECURITY_VALIDATION_REPORT.md §7):
```sh
cd scripts
$V run_opt.py critical_path ../results/raw/opt_ookay/runs/critical_path_s0 --seed 0      # also model_perjob
$V run_opt.py blind ../results/raw/opt_ookay/runs/blind_opus_s0 --llm claude:claude-opus-5-5   # also mkonly
$V analyze_opt.py && $V confirm.py ../results/raw/opt_ookay/confirm_v2.jsonl --skip results/raw/opt_ookay/confirm.jsonl --no-corners
# Exp 6 (W2): sizing, oracle, methods, analysis; all outputs are separate w2_* files
$V w2_calibrate.py
XL_WORKLOAD=W2 $V oracle.py ../results/raw/opt_ookay_w2/oracle --reps 2
XL_WORKLOAD=W2 $V run_opt.py generic ../results/raw/opt_ookay_w2/runs/generic_opus_s0 --llm claude:claude-opus-5-5
XL_WORKLOAD=W2 $V analyze_opt.py ../results/raw/opt_ookay_w2/runs ../results/raw/opt_ookay_w2/oracle/oracle.jsonl
XL_WORKLOAD=W2 $V anova_oracle.py
XL_WORKLOAD=W2 $V confirm.py ../results/raw/opt_ookay_w2/confirm.jsonl --runs results/raw/opt_ookay_w2/runs \
    --oracle results/raw/opt_ookay_w2/oracle/oracle.jsonl --osum results/processed/w2_opt_oracle_summary.json --no-corners
$V analyze_infomatched.py && $V figures.py fig8 && $V figures.py fig9 && $V figures.py fig10
```
`results/processed/archive_pre_2026-11-29/` keeps the W1 `opt_*` tables exactly as they were before the new runs
were added. `figures.py fig4/fig5` still draw only the original methods.

## Recorded environment
- Hazel: Xeon Platinum 8462Y+ / 8358, EPYC 9654 (Genoa), EPYC 9655 & 9455 (Turin pool); RHEL 9 kernel
  5.14.0-611; GCC 11.5.0; SMT disabled in firmware on all; `perf_event_paranoid=2`. Every result
  header stores job ID, host, CPU model, cpuset and full-L3-domain topology.
- Ookay: i7-7700, Ubuntu 24.04 kernel 6.8.0-100, GCC 13.3, OpenSSL 3.0.13. Upgrade: i7-8700, kernel
  6.8.0-138, GCC 12.3, OpenSSL 3.0.2 (`env.txt` in each lab campaign folder). perf denied on both.
- Python 3.9 (login) / 3.10–3.12 (lab); analysis venv on the course share.

## Cross-layer security study (2026-11-29)
`security_interactions/` holds a self-contained follow-up study. See its `README.md` and
`CROSS_LAYER_SECURITY_REPORT.md`.

**Finding that supersedes earlier text.** The AES-NI GCM "plaintext-dependent timing" in EXPERIMENT_REPORT and
SECURITY_VALIDATION_REPORT §2.4–2.5 is a dudect input-preparation artifact. It is reproduced without AES and removed
by a symmetric preparation. Those files are left unchanged.


## Dual-agent pilot (2026-11-29)
`dual_agent_pilot/` compares a single agent, a performance+security agent pair and a performance agent with a
deterministic evaluator on W1 (AES-NI). It is replay-only: no new hardware runs. See
`dual_agent_pilot/DUAL_AGENT_REPORT.md`; revised protocol: `dual_agent_pilot/v2/DUAL_AGENT_REPORT_V2.md`.
Graph-driven vs record-based dual agents (two matched pairs): `graph_driven_pilot/GRAPH_DRIVEN_EXPERIMENT_REPORT.md`.
Security impact analysis (SIA) vs general security agent (4 scenarios x 3 seeds): `security_impact_pilot/SECURITY_IMPACT_ANALYSIS_REPORT.md`.
Main experiment (permitted space, W1+W2, conventional A–E vs agents F/G/H, four LLMs, fresh hardware confirmation): `main_experiment/MAIN_EXPERIMENT_REPORT.md`.
Extended experiment (Stage 1 feasibility, 2026-12-05): `extended_experiment/EXTENDED_DESIGN.md`.
