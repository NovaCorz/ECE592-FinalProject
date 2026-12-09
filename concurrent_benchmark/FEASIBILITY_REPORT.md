# Feasibility report (Phases A–C): do cross-layer security mechanisms interact?

All numbers below are medians of 5 independent repetitions per cell unless noted, with 95% percentile
bootstrap CIs (4000 resamples) for effects. Trial order was randomized and placements rotated across
physical cores / CCXs. Every trial passed correctness (workload self-verification), affinity read-back
and the trust-domain policy check (0 invalid trials in every campaign below).
Processed tables: `results/processed/feas_*`, `mech_v1_cells.csv`. Raw: `results/raw/<campaign>/results.jsonl`.

## 0. Environment facts that shaped the study
- **Hazel has no SMT.** `smt/control=notsupported`, `smt/active=0`, every CPU its own sibling on
  Sapphire Rapids 8462Y+, Ice Lake 8358, Genoa 9654, Turin 9655 (jobs 2126864–2126867). The originally
  planned SMT-sibling placement cannot run on Hazel. Hazel Layer B became **L3-domain (CCX) isolation**:
  cross-domain jobs may not share an L3. Genoa/Turin allocations of 32–40 CPUs yielded whole CCXs
  (verified from sysfs `index3/shared_cpu_list`); partially owned L3 domains are never used.
- The `--constraint=turin` pool contains two SKUs (EPYC 9655 and 9455); results are labeled by the
  CPU model actually allocated, never by constraint.
- **SMT experiments ran on ECE lab hosts** Ookay (i7-7700, Kaby Lake, 4C/8T; siblings cpu c and c+4) and
  Upgrade (i7-8700, Coffee Lake; our session cpuset contains only CPUs 0,1,6–11, i.e. two complete
  cores 0/6 and 1/7 — CPUs 2–5 were left untouched). `perf_event_paranoid=4` there: timing only.
- Hazel compute nodes: `perf_event_paranoid=2`; user-mode generic and Zen-specific events work.

## 1. Workloads
| Job | Source | Character (Genoa calibration, `calib_genoa_v2`) |
|---|---|---|
| P, L1 variant | `../SpectrePoC/benchmarks/spectre_v1_bench.c` unchanged sizes (15 KiB tables) | IPC 0.67 (all-LFENCE) / 3.1 (cfg7) |
| P, LLC variant | same source, `-DTABLE_SCALE=4096 -DWORKLOAD_SIZE=2^18` (15 MiB tables) | ~41–45 cache-misses/kinst; all-LFENCE 10× slower than all-mask |
| P, S3_k | only site-3 table ×k (Phase C) | — |
| NPB 3.4.3 EP/CG/MG/IS/FT/BT/LU/SP | NASA, gfortran -O3, 1 thread | MG streaming, CG/IS irregular, EP compute |
| AES-128-GCM | OpenSSL EVP, 16 KiB records, NIST KAT | AES-NI 32 Gb/s vs vpaes 4.5 Gb/s (Ookay), identical digest |

All 85 Spectre builds pass the original structural check (marker between bounds branch and load,
no foreign marker) and a new check that `run_workload` is instruction-identical across configs of a
variant. This is **structural evidence only**; no leakage experiment or proof was performed.

## 2. Phase A on Hazel: Spectre mitigation × CCX placement (non-SMT)
Design: P (domain A, fixed work, starts 2 s after co-runners) with a same-domain partner X looping
either in P's CCX (*pack*) or in another CCX (*spread*); a domain-B pair always loops in a third CCX.
Factors: variant {L1, LLC} × cfg {0, 7, 15} × partner {MG.B, EP.B} × place; 150 trials per CPU.

| CPU | variant | partner | placement effect pack−spread, log ratio (cfg0 / cfg7 / cfg15) |
|---|---|---|---|
| Genoa 9654 | L1 | MG or EP | all |Δ| ≤ 0.013, CIs include 0 |
| Genoa 9654 | LLC | EP | CIs include 0 |
| Genoa 9654 | LLC | **MG** | **+0.71 / +0.83 / +0.72** (2.0–2.3× slowdown) |
| Turin 9455 | LLC | **MG** | **+1.40 / +1.40 / +1.33** (3.7–4.1×) |

Interaction (difference of placement effects): additive cfg0 vs cfg15 = +22.2 s [21.0, 25.4] on
Genoa — large, but because cfg0 is 10× slower. Multiplicative interaction is small: cfg7 vs cfg15
+0.11 [0.05, 0.23] (Genoa), +0.09 [0.02, 0.19] (Turin). **No ranking reversal:** for P's own time,
spread is always best and the best cfg never depends on placement.

## 3. Phase C on Hazel: mechanism and a pre-registered flip test
Zen 4/5 events: `ls_alloc_mab_count` / cycles = average in-flight L1D misses (MLP);
`ls_dmnd_fills_from_sys.{local_l2, local_ccx, dram_io_near}` = where demand misses are served.

| Genoa, LLC variant | MLP | DRAM fills / kinst | P time (s) |
|---|---|---|---|
| cfg0 spread / pack | 0.78 / 0.89 | 1.97 / 19.9 | 7.82 / 15.89 |
| cfg15 spread / pack | 7.57 / 5.40 | 0.23 / 5.69 | 0.78 / 1.57 |
| unprotected spread | 7.41 | 0.28 | 0.79 |

Established: LFENCE collapses memory-level parallelism to ≈1 outstanding miss; masking preserves
unprotected-level MLP. Sharing the CCX with MG converts P's L3 hits into DRAM fills. LFENCE-protected
code pays each DRAM miss serially, which is why the absolute placement penalty scales with fences.

Pre-registered flip test (`docs/PREDICTIONS.md`, written before the jobs): P1b predicted that with an
8 MiB site-3 table the cfg7/cfg15 ranking would reverse between spread and pack. **Falsified.** cfg15
wins in every placement (Genoa spread 4.18 vs 4.36 s, pack 4.40 vs 6.00 s; Turin same direction). The
crossover between cfg7 and cfg15 lies between 128 KiB and 1 MiB site-3 tables in *every* placement,
an application working-set property. P1c and P1d were supported.

**Conclusion for non-SMT LLC isolation:** real, mechanistically explained interaction in magnitude,
but no decision reversal for the protected application. Independent optimization of the mitigation
(choose by working-set size) is sufficient for P's own runtime on these CPUs. Any joint benefit must
come from batch-level effects (critical path), not from mitigation choice.

## 4. Phase A/B on SMT hosts: mitigation × SMT sibling × partner (incl. AES implementations)
Design: P on core 0 thread 0; same-domain partner X loops on P's SMT sibling (*pack*) or on another
core (*spread*); on Ookay a domain-B CG.A loops on core 3. Partners: EP.A, MG.A, IS.A, AES-NI GCM,
vpaes GCM. 330 trials per host.

Ookay (i7-7700), L1 variant, P median time (s):

| partner | cfg0 pack / spread | cfg7 pack / spread | cfg15 pack / spread |
|---|---|---|---|
| none (alone) | 6.21 | 2.24 | 2.36 |
| EP.A | 7.74 / 6.34 | **3.08** / 2.26 | 3.75 / 2.39 |
| MG.A | 7.88 / 6.43 | **3.18** / 2.37 | 3.79 / 2.46 |
| AES-NI | 7.95 / 6.37 | **3.18** / 2.28 | 3.88 / 2.39 |
| **IS.A** | 7.61 / 6.32 | 3.24 / **2.28** | **3.16** / 2.39 |

1. **The best mitigation depends on the SMT sibling.** cfg7 is best alone, spread, and paired with
   EP/MG/AES, but with an IS.A sibling **cfg15 beats cfg7** (additive interaction cfg7−cfg15:
   +0.19 s [0.17, 0.22] Ookay; +0.24 s [0.19, 0.26] Upgrade). Reproduced on both hosts.
2. **The SMT penalty depends on the mitigation.** Log pack/spread effect with EP: cfg0 +0.20,
   cfg7 +0.31, cfg15 +0.45; interaction cfg0−cfg15 −0.25 [−0.25, −0.23]. LLC variant (DRAM-bound on
   the 8 MiB-L3 desktop parts): cfg0 loses only +1–4% to an EP/IS/AES sibling vs +27–40% for cfg7/15.
3. **Mitigation choice is an externality for the sibling.** Partner instance time when sharing a
   core with P: AES-NI 1.40 s next to cfg0 vs 1.74 s next to cfg15 (0.98 s with no sibling); vpaes
   2.23 vs 2.79 (1.84). LFENCE leaves issue slots idle that the sibling uses.

Hypothesized mechanism for (1), **not established** (no counters on lab hosts): IS's random accesses
over a 32 MiB key array evict P's 15 KiB tables from the shared L1D/L2, so the site-3 LFENCE in cfg7
now waits on longer-latency loads; with no L1 pressure the fence is cheaper than the mask's extra
µops. This is the same fence-waits-on-miss mechanism the Hazel flip test targeted, appearing through
SMT cache sharing instead of LLC sharing. It is consistent with (a) the reversal appearing only with
the most cache-hostile partner and (b) Phase C's demonstration that fence cost tracks miss latency.

## 5. Verdict on the RQ1/RQ2 gate
- RQ1: Yes — meaningful, reproducible interactions on SMT hosts (decision reversal, 2× differences in
  relative SMT penalty, partner externality). On non-SMT Hazel with LLC isolation: interactions in
  magnitude only, no decision reversal for the protected app.
- RQ2 (preliminary): independent optimization can only fail on the SMT hosts, where the best
  mitigation depends on which job shares the core and the mitigation changes the sibling's speed.
- Decision: the main optimization study uses the SMT host Ookay (384-config joint space, oracle by
  exhaustive enumeration). Hazel results are reported as the contrasting non-SMT case (RQ5).
