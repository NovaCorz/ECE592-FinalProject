#!/bin/bash
#SBATCH --account=ece592f26_cpu
#SBATCH --partition=compute_partners
#SBATCH --qos=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=2G
#SBATCH --time=00:10:00
# Experiment 2: executed-instruction identity of the OpenSSL AES-GCM paths on a Hazel node (ptrace, own child).
set -euo pipefail
cd /share/rotenberg/hlee58/ECE592_final/cross_layer_optimization
echo "job=$SLURM_JOB_ID host=$(hostname) $(grep -m1 'model name' /proc/cpuinfo) $(openssl version)"
B=$(mktemp -d)/dudect_gcm
gcc -O2 -std=gnu11 -Ithird_party/dudect/src -o $B src/dudect_gcm.c -lcrypto -lm -ldl
for len in 64 16384; do for spec in aesni: aesni_noavx512:~0x0:~0x600c0030000 vpaes:~0x200000000000000 ttable_forbidden:~0x200020000000000; do
  impl=${spec%%:*}; cap=${spec#*:}
  if [ -n "$cap" ]; then export OPENSSL_ia32cap=$cap; else unset OPENSSL_ia32cap; fi
  echo "impl=$impl"; $B identify 0 7 $len | grep identify
done; done
