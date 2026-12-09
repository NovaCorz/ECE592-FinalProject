#!/bin/bash
#SBATCH --account=ece592f26_cpu
#SBATCH --partition=compute_partners
#SBATCH --qos=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=01:00:00
# Experiment 1 (separately labeled): rebuild Binsec/Haunted with a ONE-LINE decoder patch that decodes
# LFENCE (0F AE /5) to the same DBA Serialize instruction already used for MFENCE (0F AE /6).
set -euo pipefail
module load apptainer/1.4.2-1
SIF=/gpfs_common/share04/ece592f26/hlee58/haunted_image/haunted.sif
W=/gpfs_common/share04/ece592f26/hlee58/haunted_patched
rm -rf $W && mkdir -p $W
apptainer exec -B /gpfs_common/share04 $SIF sh -c "cp -a /home/binsec $W/binsec"
cd $W/binsec
cp src/disasm/x86/x86decoder.ml src/disasm/x86/x86decoder.ml.orig
sed -i 's/      | 6 -> Mfence$/      | 5 | 6 -> Mfence (* PATCH (ECE592 Exp.1): 5 = LFENCE decoded as the existing fence *)/' src/disasm/x86/x86decoder.ml
diff -u src/disasm/x86/x86decoder.ml.orig src/disasm/x86/x86decoder.ml > $W/lfence.patch || true
cat $W/lfence.patch
apptainer exec -B /gpfs_common/share04 $SIF sh -c "mkdir -p $W/tmp; export TMPDIR=$W/tmp PATH=/root/.opam/ocaml-base-compiler.4.05.0/bin:\$PATH OPAMROOT=/root/.opam; cd $W/binsec/src && make -j4 binsec 2>&1 | tail -15; ls -la binsec"
