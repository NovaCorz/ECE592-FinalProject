#!/bin/bash
#SBATCH --account=ece592f26_cpu
#SBATCH --partition=compute_partners
#SBATCH --qos=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=2
#SBATCH --mem=16G
#SBATCH --time=02:00:00
# Experiment 1: Binsec/Haunted (original published image) on litmus tests + our 32-bit analysis binaries.
set -euo pipefail
module load apptainer/1.4.2-1
P=/gpfs_common/share03/rotenberg/hlee58/ECE592_final/cross_layer_optimization
SIF=/gpfs_common/share04/ece592f26/hlee58/haunted_image/haunted.sif
OUT=$P/results/raw/haunted/${LABEL:-orig}_$SLURM_JOB_ID
mkdir -p $OUT
echo "job=$SLURM_JOB_ID host=$(hostname) $(date -Is)" | tee $OUT/env.txt
apptainer exec -B /gpfs_common/share03 -B /gpfs_common/share04 $SIF sh -c 'binsec -version; boolector --version; gcc --version | head -1; ls /home/binsec; cd /home/binsec && (git log -1 --format="%H %ci" 2>/dev/null || cat VERSION); which ocaml opam ocamlfind 2>&1 | head; ocaml -version 2>&1' >> $OUT/env.txt 2>&1 || true
# 32-bit analysis binaries (unmodified mitigation source; container toolchain)
# binaries prebuilt on Ookay with GCC 13.3 (src/haunted/build.sh); container lacks a 32-bit libc
cat $P/build/haunted/gcc_version.txt $P/build/haunted/cflags.txt >> $OUT/env.txt; sha256sum $P/build/haunted/sites_* >> $OUT/env.txt
apptainer exec -B /gpfs_common/share03 -B /gpfs_common/share04 $SIF sh -c "objdump -d --no-show-raw-insn $P/build/haunted/sites_cfg00 | awk '/<protected_site0>:/,/^\$/'" > $OUT/disasm_cfg00_site0.txt
apptainer exec -B /gpfs_common/share03 -B /gpfs_common/share04 $SIF sh -c "objdump -d --no-show-raw-insn $P/build/haunted/sites_cfg15 | awk '/<protected_site0>:/,/^\$/'" > $OUT/disasm_cfg15_site0.txt
cat > $OUT/binsec.sh <<W
#!/bin/sh
exec apptainer exec -B /gpfs_common/share03 -B /gpfs_common/share04 $SIF ${BINSEC:-binsec} "\$@"
W
chmod +x $OUT/binsec.sh
cd $OUT
python3 $P/scripts/haunted_run.py $OUT/binsec.sh $OUT --suite ${SUITE:-all} --timeout ${TMO:-1200} --label ${LABEL:-orig}
