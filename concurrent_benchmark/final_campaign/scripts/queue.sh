#!/bin/bash
# usage: queue.sh LISTFILE PARALLEL   (lines "ENV ARM SEED"; complete runs are skipped by replay.py)
cd "$(dirname "$0")/.."
V=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python
grep -v '^#' "$1" | xargs -P "$2" -L 1 bash -c 'f=runs/$0/$1_s$2/result.json; [ -f $f ] && exit 0; '"$V"' -u scripts/replay.py run $0 $1 $2 >> logs/runs/$0_$1_s$2.log 2>&1; echo "$(date +%T) $0 $1 $2 exit=$?"'
