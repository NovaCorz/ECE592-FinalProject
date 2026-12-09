#!/bin/bash
#SBATCH --account=ece592f26_cpu
#SBATCH --partition=compute_partners
#SBATCH --qos=short
#SBATCH --ntasks=1
#SBATCH --cpus-per-task=4
#SBATCH --mem=16G
#SBATCH --time=01:30:00
# Experiment 1: convert the published Binsec/Haunted Docker image (Zenodo 4442337, md5 0b7e09b6...) to an
# Apptainer SIF without root.
set -euo pipefail
module load apptainer/1.4.2-1
D=/gpfs_common/share04/ece592f26/hlee58/haunted_image
export APPTAINER_TMPDIR=$D/tmp APPTAINER_CACHEDIR=$D/cache
mkdir -p $APPTAINER_TMPDIR $APPTAINER_CACHEDIR
cd $D
apptainer build --force haunted.sif docker-archive://binsec-haunted.tar
apptainer exec haunted.sif sh -c 'which binsec boolector z3 gcc; ls ~ / ; binsec -version 2>&1 | head -3' || true
