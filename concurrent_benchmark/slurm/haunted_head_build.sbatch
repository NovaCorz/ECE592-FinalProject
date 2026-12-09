#!/bin/bash
#SBATCH --account=ece592f26_cpu
#SBATCH --partition=compute_partners
#SBATCH --qos=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=8G
#SBATCH --time=01:30:00
# Experiment 1: build Binsec/Haunted GitHub HEAD (2508b22, decodes MFENCE as a fence) and HEAD + one-line patch
# decoding LFENCE (0F AE /5) to the same fence instruction, with the published container's OCaml 4.05 toolchain.
set -euo pipefail
module load apptainer/1.4.2-1
SIF=/gpfs_common/share04/ece592f26/hlee58/haunted_image/haunted.sif
SRC=/gpfs_common/share03/rotenberg/hlee58/ECE592_final/cross_layer_optimization/third_party/haunted
B=/gpfs_common/share04/ece592f26/hlee58/haunted_head
rm -rf $B && mkdir -p $B/tmp
for v in head head_patched; do
  git -C $SRC archive --format=tar --prefix=$v/ HEAD | tar -x -C $B
done
sed -i 's/^      | 6 -> Mfence$/      | 5 | 6 -> Mfence (* PATCH (ECE592 Exp.1): spare 5 = LFENCE decoded as the existing fence *)/' $B/head_patched/src/disasm/x86/x86decoder.ml
diff -u $B/head/src/disasm/x86/x86decoder.ml $B/head_patched/src/disasm/x86/x86decoder.ml > $B/lfence.patch || true
test -s $B/lfence.patch && cat $B/lfence.patch
for v in head head_patched; do
  apptainer exec -B /gpfs_common/share04 -B /gpfs_common/share03 $SIF sh -c "export TMPDIR=$B/tmp PATH=/root/.opam/ocaml-base-compiler.4.05.0/bin:\$PATH OPAMROOT=/root/.opam; cd $B/$v && autoconf && ./configure > configure.log 2>&1 && cd src && make depend > depend.log 2>&1 && make -j4 binsec 2>&1 | tail -4; ls -la binsec"
done
