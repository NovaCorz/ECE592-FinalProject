#!/bin/sh
exec apptainer exec -B /gpfs_common/share03 -B /gpfs_common/share04 /gpfs_common/share04/ece592f26/hlee58/haunted_image/haunted.sif /gpfs_common/share04/ece592f26/hlee58/haunted_head/head_patched/src/binsec "$@"
