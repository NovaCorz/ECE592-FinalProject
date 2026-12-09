#!/bin/bash
#SBATCH --job-name=xl_hwgen
#SBATCH --account=ece592f26_cpu
#SBATCH --partition=compute_partners
#SBATCH --qos=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=4G
#SBATCH --time=00:45:00
# Hardware generalization (no SMT on Hazel): solo cost of every Spectre-V1 build and AES-GCM implementation,
# 3 interleaved repetitions, pinned to one CPU of the allocation. usage: sbatch --constraint=X --output=raw/hwgen/%j.out slurm/hwgen.sbatch
set -uo pipefail
cd /share/rotenberg/hlee58/ECE592_final/cross_layer_optimization/expansion_campaign
cpu=$(taskset -pc $$ | awk -F': ' '{print $2}' | cut -d, -f1 | cut -d- -f1)
echo "job=$SLURM_JOB_ID host=$(hostname) cpu=$cpu model=$(grep -m1 'model name' /proc/cpuinfo | cut -d: -f2) start=$(date -Is)"
unset OPENSSL_ia32cap
for r in 1 2 3; do
  for b in gcc13_L1_cfg00 gcc13_L1_cfg07 gcc13_L1_cfg15 icx_lfence icx_mask icx_slh icx_slhlf; do
    s=$(date +%s.%N); out=$(taskset -c $cpu build/spectre/$b --iterations 300000000 --warmup 30000000 --seed 1); e=$(date +%s.%N)
    echo "RES rep=$r kind=spectre name=$b wall=$(echo "$e - $s" | bc) out=$out"
  done
  for i in ossl ossl_noavx ipp bssl_ni; do
    if [ $i = ossl_noavx ]; then export OPENSSL_ia32cap='~0x1000000000000000'; else unset OPENSSL_ia32cap; fi
    echo "RES rep=$r kind=aead name=$i out=$(taskset -c $cpu build/aead_bench $i 8192 16384 1 | tr '\n' ' ')"
  done
  unset OPENSSL_ia32cap
  echo "RES rep=$r kind=aead name=bssl_ct64 out=$(taskset -c $cpu build/aead_bench bssl_ct64 1024 16384 1 | tr '\n' ' ')"
done
echo "end=$(date -Is)"
