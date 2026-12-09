# extended_experiment: harder cross-layer environment (Stage 1 feasibility)

Start with `EXTENDED_DESIGN.md` (brief deliverables 1-7 + feasibility results). Stage 2 (pilot) has not started.
Nothing outside this directory was changed. The lab-host copy lives in `~/xl/ext` on Ookay.

| path | content |
|---|---|
| `EXTENDED_DESIGN.md` | diagnosis, feasibility screens FS-1..FS-5, environments A/B/C, comparison, recommendation, pilot plan with go/no-go criteria, budget |
| `scripts/xworker.py` | additive worker extension (affinity sets, OpenMP threads, core-scheduling cookies); imports `../scripts/worker.py` and `isolation.py` unchanged |
| `scripts/screen.py` | feasibility screens: `pairs` (FS-1), `threads` (FS-2), `mech3` (FS-3), `coexec` (FS-4), `timing3` (FS-5) |
| `scripts/coexec_analyze.py` | intersects co-execution probe intervals (FS-4) |
| `scripts/hostload.sh` | per-CPU busy logger for a lab host (observation only) |
| `src/crypto_bench.c`, `src/coexec_probe.c` | AEAD service bench (KATs), co-execution probe |
| `hardware/screen_*_ookay.jsonl` | raw screen records (worker output incl. monitor and checks) |
| `hardware/coexec_raw/`, `hardware/timing3_hist/` | probe intervals, dudect histogram JSONs of FS-5 |
| `logs/hostload_ookay.jsonl`, `logs/INCIDENTS.md` | host load observations; incident log |

Reproduce (controller on Hazel login node; it only dispatches over SSH):
```sh
V=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python
rsync -a src scripts ookay.ece.ncsu.edu:xl/ext/      # then on Ookay: gcc -O2 -o build/crypto_bench src/crypto_bench.c -lcrypto;
                                                     # gcc -O2 -o build/coexec_probe src/coexec_probe.c; OpenMP NPB: see EXTENDED_DESIGN §2.3
$V scripts/screen.py pairs --reps 3; $V scripts/screen.py threads --reps 3; $V scripts/screen.py mech3 --reps 3
$V scripts/screen.py coexec --reps 2; $V scripts/screen.py timing3 --reps 2
$V scripts/coexec_analyze.py hardware/coexec_raw coresched_r0
```
