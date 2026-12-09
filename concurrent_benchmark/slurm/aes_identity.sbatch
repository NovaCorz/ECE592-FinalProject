#!/bin/bash
#SBATCH --job-name=xl_aesid
#SBATCH --account=ece592f26_cpu
#SBATCH --partition=compute_partners
#SBATCH --qos=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=2G
#SBATCH --time=00:10:00
# S2 evidence: which OpenSSL AES code path executes for each OPENSSL_ia32cap setting (perf record, user mode)
set -u
cd /share/rotenberg/hlee58/ECE592_final/cross_layer_optimization
echo "job=$SLURM_JOB_ID host=$(hostname) $(grep -m1 'model name' /proc/cpuinfo)"; openssl version
declare -A CAP=([aesni]="" [aesni_noavx512]="~0x0:~0x600c0030000" [vpaes]="~0x200000000000000" [ttable_FORBIDDEN_probe]="~0x200020000000000")
for impl in aesni aesni_noavx512 vpaes ttable_FORBIDDEN_probe; do
  echo "=== $impl cap='${CAP[$impl]}'"
  d=$(mktemp -d); 
  if [ -n "${CAP[$impl]}" ]; then export OPENSSL_ia32cap="${CAP[$impl]}"; else unset OPENSSL_ia32cap; fi
  taskset -c $(cut -d, -f1 <<< "$(grep Cpus_allowed_list /proc/self/status | awk '{print $2}' | tr '-' ',')") \
    perf record -q -e cycles:u -o $d/p.data -- build/aes/aes_bench 2048 2>&1 | tail -1
  perf report -i $d/p.data --stdio --sort dso,sym 2>/dev/null | grep -v '^#' | grep -v '^$' | head -6
  rm -rf $d
done
