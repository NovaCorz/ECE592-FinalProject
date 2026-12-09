#!/bin/bash
#SBATCH --job-name=xl_plan
#SBATCH --account=ece592f26_cpu
#SBATCH --partition=compute_partners
#SBATCH --qos=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=32
#SBATCH --mem=16G
#SBATCH --time=01:00:00
# usage: sbatch --constraint=X --output=RUNDIR/slurm-%j.out slurm/run_plan.sbatch PLAN.json RUNDIR
set -euo pipefail
plan=$1; rundir=$2; mkdir -p "$rundir"
cd /share/rotenberg/hlee58/ECE592_final/cross_layer_optimization
echo "job=$SLURM_JOB_ID host=$(hostname) start=$(date -Is)"
cp "$plan" "$rundir/plan.json"
python3 -u scripts/worker.py plan "$rundir/plan.json" "$rundir/results.jsonl"
echo "end=$(date -Is)"
