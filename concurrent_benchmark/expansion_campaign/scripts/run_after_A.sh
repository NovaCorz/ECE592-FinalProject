#!/bin/bash
# Waits for the running Experiment A process, then: A second pass (discarded reps), deploy + validate campaign
# binaries on Ookay, Experiment D. Stops on the first error.
set -euo pipefail
cd "$(dirname "$0")/.."
V=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python
while kill -0 "$(cat logs/A_ookay.pid)" 2>/dev/null; do sleep 30; done
echo "== $(date +%T) A first pass finished; second pass"
$V -u scripts/camp.py run A --host ookay --reps 3 --seed 0
echo "== $(date +%T) deploy to Ookay"
rsync -a build/spectre build/aead_bench ookay.ece.ncsu.edu:xl/camp/build/
rsync -a scripts/cworker.py ookay.ece.ncsu.edu:xl/camp/scripts/
ssh -o BatchMode=yes ookay.ece.ncsu.edu 'cd ~/xl; for c in 00 07 15; do a=$(sha256sum < build/spectre/L1_cfg$c); b=$(sha256sum < camp/build/spectre/gcc13_L1_cfg$c); echo "gcc13_L1_cfg$c identical_to_ookay_build=$([ "$a" = "$b" ] && echo yes || echo NO)"; done
  cd camp/build; for b in spectre/*; do echo "$b $(./$b --check)"; done
  for l in "ossl 16384" "ossl 262144" "ossl_noavx 16384"; do set -- $l; c=""; [ $1 = ossl_noavx ] && c="~0x1000000000000000"; env ${c:+OPENSSL_ia32cap=$c} ./aead_bench $1 16 $2 1 | tr "\n" " "; echo; done' | tee results/validation_ookay.txt
grep -q "identical_to_ookay_build=NO\|fail" results/validation_ookay.txt && { echo "validation failed"; exit 1; }
echo "== $(date +%T) Experiment D"
$V -u scripts/camp.py run D --host ookay --reps 3 --seed 2
echo "== $(date +%T) done"
