#!/bin/bash
#SBATCH --job-name=xl_probe
#SBATCH --account=ece592f26_cpu
#SBATCH --partition=compute_partners
#SBATCH --qos=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=1G
#SBATCH --time=00:05:00
# Topology / SMT / PMU probe. Read-only; changes nothing on the node.
set -u
echo "job=$SLURM_JOB_ID constraint=${CONSTRAINT:-?} host=$(hostname) date=$(date -Is)"
grep -m1 'model name' /proc/cpuinfo
uname -r
echo "smt/active=$(cat /sys/devices/system/cpu/smt/active 2>&1) smt/control=$(cat /sys/devices/system/cpu/smt/control 2>&1)"
grep -m1 -o ' ht ' /proc/cpuinfo || echo "no ht flag"
lscpu | grep -E 'Thread|Core|Socket|NUMA node|^CPU\(s\)|On-line'
echo "allowed: $(grep Cpus_allowed_list /proc/self/status)"
for c in $(seq 0 3); do echo "cpu$c siblings=$(cat /sys/devices/system/cpu/cpu$c/topology/thread_siblings_list)"; done
echo "paranoid=$(cat /proc/sys/kernel/perf_event_paranoid)"
perf stat -x, -e cycles:u,instructions:u,cache-misses:u,branch-misses:u true 2>&1 | tail -5
echo "--- vulnerabilities"; grep -r . /sys/devices/system/cpu/vulnerabilities/ 2>&1 | sed 's|.*/||'
gcc --version | head -1
