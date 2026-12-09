# Pre-registered predictions (written before the corresponding measurement)

## P1 — Phase C flip test (recorded 2026-11-27T23:19:34-05:00, before job submission)
Context: Phase A (feas_*_v1) showed no placement effect for L1-resident tables and a 2-4x
pack-with-MG penalty for the LLC variant, with no mitigation-ranking reversal for P's own time.

Mechanism hypothesis: cfg7 vs cfg15 differ only at site 3 (LFENCE vs CMP/SBB mask). The site-3
LFENCE waits for all older loads, i.e. for the site-3 load issued 8 outer iterations earlier.
If that load hits in the CCX L3 (~25 ns at 1.96 GHz on Genoa) it completes within ~8 iterations of
work (~50 ns for cfg7), so the fence is nearly free; if a same-CCX streaming co-runner (MG.B) evicts
the table and the load goes to DRAM (>~100 ns), the fence exposes the miss.

Variant S3_k: sites 0-2 at original L1 sizes, site 3 scaled by k (k=64: 128 KiB, k=512: 1 MiB,
k=4096: 8 MiB), 2^18-row index stream.

Predictions (Genoa, P fixed work, MG.B loop partner):
- P1a: S3_4096 spread/alone: T(cfg7) <= T(cfg15) * 1.05 (cfg7 not worse than ~5%).
- P1b: S3_4096 pack-with-MG: T(cfg7) > T(cfg15), i.e. the cfg7/cfg15 ranking reverses vs spread.
- P1c: S3_64 (L2-resident site 3): no reversal; cfg7 <= cfg15 in all placements.
- P1d: Counter evidence: under pack, ls_dmnd_fills_from_sys.dram_io_near per site-3 access rises
  and local_ccx fills fall relative to spread; ls_alloc_mab_count/cycles (MLP) is lower for cfg0
  than cfg15 in the LLC variant.
If P1b fails, the mitigation choice is placement-independent on non-SMT Hazel for this workload.

### P1 outcome (recorded 2026-11-27T23:38:24-05:00, after jobs 2127478/2127479)
- P1a: supported only in the weak form (cfg7 within 5% of cfg15 in spread: Genoa 4.357 vs 4.183 s), but
  cfg15 was still faster - the site-3 LFENCE costs ~4% even with L3 hits.
- P1b: FALSIFIED. Under pack-with-MG cfg15 stays best (Genoa 4.40 vs 6.00 s; Turin 2.17 vs 2.60 s);
  no reversal occurs in any placement. The cfg7/cfg15 crossover happens between 128 KiB and 1 MiB
  site-3 tables in every placement, i.e. it is an application working-set property, not a placement one.
- P1c: supported (S3_64: cfg7 best in alone/pack/spread on both CPUs).
- P1d: supported. LLC variant MLP (ls_alloc_mab_count/cycle): all-LFENCE 0.78 vs all-mask 7.56 (Genoa);
  pack raises DRAM demand fills/kinst 1.97 -> 19.9 for cfg0, 0.23 -> 5.7 for cfg15.
