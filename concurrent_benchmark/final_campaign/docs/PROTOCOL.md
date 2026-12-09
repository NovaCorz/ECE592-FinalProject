# Final campaign: protocol (registered 2026-12-08 03:15 EST, before any new measurement)

Scope: the user's "Final Experimental Expansion" brief (2026-12-08). Earlier campaigns are read-only. Everything new is
under `final_campaign/`: raw records are append-only JSONL in `raw/`, ledgers are in `logs/`.

Reused unchanged:
- `expansion_campaign/scripts/{camp,cworker,factorial}.py`: trial construction, host gate, worker, method definitions,
  bootstrap, ANOVA.
- `extended_experiment/scripts/{xworker,xagents,xeval}.py`: S3 enforcement, agents F/Gc/H, and the evaluator and
  reserved-validation rules.
- `scripts/baselines.py` logic, ported to a generic categorical grid (see §C).

## Budgets (hard caps)
| resource | cap | tracked in |
|---|---|---|
| Hardware | 4.0 h of block wall time (target 3.5 h) | `logs/hw_ledger.jsonl` |
| LLM | $40, counted from this protocol's timestamp | `logs/llm_ledger.jsonl`; enforced by `xagents.LLM_CAP_USD` |

Ookay CPU 2 was 100 % busy at registration time (another user). The host gate waits for quiet before every block and
discards a block whose "after" sample shows foreign load > 5 %. We never inspect or touch other users' processes. If
Ookay stays busy, replay work proceeds and the hardware experiments are reported as delayed or not run.

## Experiment A: crypto-critical three-layer factorial (Ookay)
Job mix: the D-MIX jobs.
- Domain A: P (Spectre-V1 L1, 600M iterations), C (AES-128-GCM, `aead_bench`), E = ep.A, M = mg.A×3.
- Domain B: I = is.A×3, G = cg.A×3.

Layers (3 × 3 × 6):
- **app:** gcc_lfence (a0), gcc_mixed (cfg07), icx_mask. The same as D.
- **crypto:** these alternatives keep the requests, bytes, key and per-request semantics identical; only the executing
  implementation or the concurrency changes.
  - `ossl1`: OpenSSL default, 1 thread (c0);
  - `noavx1`: OpenSSL with the AVX bit cleared, 1 thread;
  - `ossl2`: OpenSSL default, 2 threads processing the same requests concurrently.
  - Request size is **not** an optimization variable here. Changing it changes message granularity (number of
    IV/tag pairs), and 256 KiB messages exceed the TLS record limit (see CORRECTIONS.md §7). Request size is a property
    of the scenario.
- **OS:** part2 (o0), pl00 P+C|E+M|I+G, pl01 P+E|C+M|I+G, pl02 P+M|C+E|I+G, pl11 P|C|E+M|I+G, coresched. The same as D.
  - Two-thread rule: in a pinned placement a job gets one CPU per slot, so `ossl2`'s threads share one CPU unless C is
    alone on its core. Then C gets both siblings (pl11). Under partition or coresched the threads float, as all jobs do.
    This is the natural meaning of the placement, not a tuned rule.

Crypto-criticality conditions (sizes fixed by the calibration rule below, before any factorial data):
- Calibration: C solo on Ookay (pinned alone, `ossl1`), 4 GiB at 16 KiB and at 1 KiB requests, 3 repetitions. This
  gives t16 and t1 (s per GiB).
- T* = 4.678 s: the D-MIX full-joint makespan, i.e. what the rest of the batch can reach when C is not critical.

| condition | request size | C work | rule |
|---|---|---|---|
| NC (crypto-noncritical) | 16 KiB | 8 GiB | as in D |
| NEAR (crypto-near-critical) | 16 KiB | 0.6·T*/t16 GiB | C's solo time = 0.6 T* |
| CRIT (crypto-critical) | 16 KiB | 1.0·T*/t16 GiB | C's solo time = T* |
| CRIT1K (crypto-critical, many small requests) | 1 KiB | 1.0·T*/t1 GiB | C's solo time = T* |

- Sizes are rounded to a multiple of 256 MiB. They are not changed after factorial data exist.
- 54 configurations × 4 conditions × 3 repetitions = 648 trials, random order within each condition, plus a second pass
  for repetitions discarded by the gate.
- NC also replicates the D-MIX cells measured with `ossl@16384` and `noavx@16384` (Pearson r reported).

Analysis:
- Methods per PROTOCOL.md of the expansion campaign: baseline, independent, all 6 sequential orders, 3 pairwise,
  full joint. Bootstrap gaps to joint.
- 3-way type-I ANOVA, with crypto-term shares versus their noise expectation.
- Conditional best crypto per (app, OS); best app per (crypto, OS).
- Per-job times, C's throughput (GiB / C's completion time), critical job.
- **RQ6 decomposition:** "crypto-only" = the best crypto level with app and OS at baseline, versus the joint gain. A
  benefit counts as cross-layer only if the crypto interactions are significant and above their noise expectation,
  and the conditional-best crypto level changes with the OS or app level.

## Experiment B: compiler hardening in full batches (Ookay)
Builds (existing, validated: `expansion_campaign/results/build_validation.json`; byte-identical binaries on Ookay):
gcc13_L1_cfg00 (GCC LFENCE), gcc13_L1_cfg07 (GCC mixed), gcc13_L1_cfg15 (GCC mask), icx_mask, icx_lfence, icx_slh.
icx_slhlf is excluded: it is 8.7–15.8× slower solo and not relevant.

Environments (C = OpenSSL EVP AES-GCM 3 GiB as in A, unless noted):

| id | jobs | P iterations | OS levels |
|---|---|---|---|
| B_CMP | A-CMP | 600M | part2, coresched, pl09, pl07, pl05 |
| B_DOM | A-DOM | 600M | part2, coresched, pl07, pl04, pl03 |
| B_MEM | D-MEM (C = aead OpenSSL 8 GiB @ 16 KiB) | 600M | the D set (part2, pl00, pl01, pl02, pl11, coresched) |
| B_NC | A-W1 | **200M** (P is never the critical job) | part2, coresched, pl10, pl07, pl04 |

- OS rule for the A-based environments: part2 + coresched + the best pinned placement in the earlier A landscape for
  cfg00, cfg07 and cfg15. On duplicates, the next best for cfg15. B_MEM uses the D set, so its gcc_lfence and
  gcc_mixed cells replicate D-MEM.
- 6 builds × (5 or 6) OS levels × 3 repetitions = 378 trials.

Analysis:
- Two-way ANOVA build × OS; rank reversals; critical job.
- **Standalone-based selection:** pick the build with the best solo time (icx_mask, from the B screen), then the best
  OS for it. Compare it with joint selection over all builds.
- Is any build that is worse solo part of a better system configuration?
- **SLH question:** SLH's best makespan versus the best of the other builds, and versus the best of the mask builds.

## Experiment C: agentic optimization on replayed landscapes
**Replay.** An evaluation returns the recorded measurements of that configuration: its 3 valid repetitions, median
makespan, spread, each job's completion time, and the controller, affinity, cookie and runtime-monitor records. Scoring
uses the landscape mean (as all reported gaps do).

**Agents never see:**
- other cells;
- the optimum;
- any report or summary;
- the earlier methods' choices.

**Environments (6, registered):**
- CMP (A);
- DOM (A);
- A-MEM (A; negative control);
- D-MEM: restricted to the crypto levels with identical request semantics (ossl@16384, noavx@16384): 3 × 2 × 6 =
  36 configurations;
- XA*: the Exp A condition with the largest share of crypto-involving terms;
- XB*: the Exp B environment with the largest gap between standalone-based selection and joint optimum.

**Arms and seeds (LLM: claude-opus-5-5, effort low, as in all earlier agent runs):**

| arm | environments | seeds |
|---|---|---|
| Gc (informed) | all 6 | 1–3 |
| Gc-blind | CMP, DOM, A-MEM | 1–3 |
| F, H (informed) | CMP | 1–3 |

- Estimated cost: about $37.
- If the cap is reached, the unfinished cells of the lowest-priority arm (F/H, then Gc-blind) are dropped as complete
  seeds, never partially.
- H+ is not run.

**Common to all arms:**
- 16 evaluations, ≤ 2 per call;
- reference row #0 = the conservative baseline (free);
- the same system description (informed) or the anonymized description (blind);
- the same security requirements, evidence rules and archived evidence with documented scope.
- **Standalone information:** the solo times of the app and crypto alternatives measured on the lab hosts, labelled in
  the informed arm and anonymized in the blind arm.

**Blind arm:**
- Layers are X / Y / Z with opaque level labels in a fixed random order.
- Jobs are J1..J6 with their trust domains. The domains are a security requirement and stay.
- No machine, mitigation or workload semantics.
- Mechanism-specific validation text is replaced by the evaluator verdict.
- Possible residual leakage is documented in the report.

**Security tools in replay:**
- Exploratory security experiments (F, H) and the Gc evaluator's co-execution probe run **live** on Ookay in the
  deployed context of the chosen row, using the unchanged worker. Results are cached per (environment, configuration,
  parameters) and shared, as in earlier campaigns.
- Timing tests are limited to ≤ 10M measurements in this campaign (hardware budget). The positive-control sensitivity
  scales accordingly; this is stated to the agents.
- The reserved final-validation suite runs after all runs, once per distinct final (environment, configuration):
  - tests cal / key / pt / null, 'uniform' preparation, 10M measurements, seed 1;
  - one co-execution probe (2 per domain, 8 s, batch running).
  - Verdicts follow `xagents.ev_k` / `rfv`.
  - If the deployed crypto implementation is not the one the timing harness exercises (noavx, 2 threads), EV-K is
    "unresolved (outside harness scope)".

**Conventional baselines (no LLM, same 16-evaluation budget, same reference start, 20 seeds each):**
- random;
- coordinate (cyclic per-layer exhaustive, within budget);
- greedy hill-climbing (single-layer moves, random restarts);
- model-based (Bayesian linear regression with main and pairwise-interaction features, Thompson sampling; port of
  `baselines.model_based`);
- architecture-informed critical-path heuristic (port of `baselines.critical_path`);
- independent;
- sequential in all orders.
  - Sequential methods are reported twice: with their natural exhaustive-per-layer budget, and truncated at 16.
- The exhaustive oracle is a reference, not a competitor.

**Reported metrics:**
- best-so-far after 4 / 8 / 12 / 16 evaluations from the same trajectory;
- the final choice;
- the gap to the oracle.
- Seeds 1–3 are exploratory. Statistical claims need consistent differences across seeds and environments; they are
  labelled.

## Fresh confirmation (Ookay, after A, B and the agent runs)
≥ 6 interleaved repetitions of, per agent environment and per new Exp A/B condition:
- the baseline;
- the independent choice;
- the best sequential choice;
- the best pairwise choice;
- the full joint choice;
- the runner-up;
- every distinct agent-selected final configuration.

Each method keeps its own selected configuration; a better runner-up never replaces it.

## Amendment 1 (2026-12-08 05:00 EST): Ookay occupied
Ookay CPU 2 has been 100 % busy (another user's job) from before 03:15 until at least 05:00. The host gate has
blocked every hardware step, including the Gc evaluator's mid-run co-execution probe; all 7 started Gc runs are
waiting at their first coresched row.

Decision, applied uniformly to **every** Gc and Gc-blind run, including the 7 started ones, which are restarted and
resume from their recorded LLM calls:
- **Mid-run probe:** the Gc evaluator's mid-run probe for coresched rows is deferred. The evaluator reports
  "S3 unresolved: co-execution probe deferred to the reserved final validation (lab host occupied)". The row stays
  eligible. This is the framework's existing rule for a probe that cannot run ("S3 unresolved (no probe budget)",
  xagents.det_s3).
- **Final validation:** S3 of the final configuration is still established, or not, by the reserved final-validation
  probe, unchanged.
- **F and H:** these runs, whose security experiments are the object of Study 3, are not changed. They wait for live
  hardware.
- **Experiments A and B and the confirmation:** unchanged, waiting for the gate.

## Amendment 2 (2026-12-08 05:10 EST): hardware chain retry
The host gate still blocks Ookay because another user's process is holding CPU2 at 100 %. That process was not inspected.
`scripts/hw_retry.sh` relaunches the unchanged chain (`run_hw.sh`) whenever it stops on the 3 h gate timeout. It relaunches
at most 4 times. Completed trials are not repeated, and the design, sizes and analysis are unchanged. If Ookay is still
occupied when the final report is due, Experiments A and B are reported as not run. The replay-based Experiment C and
the analysis go ahead as planned.

## Note (2026-12-08 ~05:20 EST): alternative-host inventory check
The user asked for a search of the authorized lab inventory (course PDF Table 1) for hosts with:
- ≥ 4 usable physical SMT cores;
- affinity permission;
- a compatible toolchain;
- low load.

Each host got one read-only probe: topology, SMT state, our affinity mask, compilers, PR_SCHED_CORE, and per-CPU busy
time from /proc/stat. No process was inspected.

| host | access | SMT | SMT cores in our mask | sched_core | busy | verdict |
|---|---|---|---|---|---|---|
| Ookay (i7-7700) | yes | on | 4 | ok | cpu2 100 % (foreign) | only qualifying host; occupied |
| Upgrade (i7-8700) | yes | on | 2 (CPUs 2–5 not allowed) | ok | idle | too few cores |
| Crux (i7-9700) | yes | not supported | 0 | ENODEV | cpu2 100 % | no SMT |
| Sunbird, Thunderbird, Skylark, Artemisia, Charnwood | refused (key and Kerberos) | — | — | — | — | not reachable non-interactively |

The design is unchanged. Hazel is not an option because SMT is disabled on all of its nodes.

## Amendment 3 (2026-12-08 15:40 EST): work that does not wait for Ookay (user direction)
The user directed that Ookay's unavailability must not delay the campaign. Experiments A and B stay registered and
gated on Ookay (the chain's last relaunch waits until about 18:30). Nothing in them changes. The following is added.
This amendment is written before any of it was measured or computed.

### U: targeted three-layer factorial on Upgrade (two complete SMT cores)
- **Host.** Upgrade, i7-8700 (Coffee Lake). Our affinity mask contains only two complete SMT cores: CPUs 0/6 and 1/7.
  Only these are used. CPUs 8–11 are not used, because their siblings 2–5 are outside our mask.
  - Results are reported as **Coffee Lake, 2 cores / 4 hardware threads** and are never pooled with Ookay
    (Kaby Lake, 4 cores) landscapes.
- **Purpose.** To isolate and measure specific interactions between mitigation, crypto and placement. This is not a
  search-difficulty study and not a reduced-core agent pilot: no agents and no search methods run on hardware.
- **Jobs.** The trust-domain-A subset of D-MIX, all in one trust domain:
  - P: Spectre-V1 lookup service, `spec2`, 600M iterations.
  - C: AES-128-GCM service, `aead_bench`, 8 GiB in 16 KiB requests, 1 thread.
  - E: NPB ep.A (floating-point compute).
  - M: NPB mg.A ×3 (memory streaming).
  - Four jobs fill four hardware threads, so SMT sharing is unavoidable.
- **Security requirements** (unchanged worker):
  - S1, app layer: only structurally validated builds (`expansion_campaign/results/build_validation.json`, Upgrade
    binaries): gcc_lfence (cfg00), gcc_mixed (cfg07), gcc_mask (cfg15), icx_lfence, icx_mask, and icx_slh (LLVM SLH).
    - icx_slhlf is excluded: it is 3.6× slower solo than icx_slh with the same protection class, and including it would
      cost about 25 minutes of hardware.
  - S2, crypto layer: ossl@16384 (AES-NI + AVX stitched GCM), ossl_noavx@16384 (only the AVX bit cleared, never an
    empty mask), and bssl_ni@16384 (BearSSL AES-NI + PCLMUL).
    - Each passes the known-answer test (KAT) before timing, and all give the same digest.
    - ipp is excluded: dominated in every screen condition, with a smaller SMT-sensitivity contrast than bssl_ni.
    - bssl_ct64 is excluded: about 96× slower.
  - S3 holds trivially because there is one trust domain. The two-domain case on two cores would require
    oversubscription and was not tested.
- **Placement layer:**
  - pPC = {P+C | E+M};
  - pPE = {P+E | C+M};
  - pPM = {P+M | C+E};
  - float = all four jobs float on CPUs 0, 1, 6 and 7 under Linux CFS.
  - In pinned levels the first-named job is on SMT slot 0.
- **Baseline:** gcc_lfence / ossl@16384 / float.
- **Design.** 6 × 3 × 4 = 72 cells, plus 11 standalone cells. A standalone run is each job at each of its levels, alone
  on CPU 0 with CPU 6 and core 1 idle. That gives 83 configurations × 3 repetitions = 249 trials.
  - Trials run in random order, with standalone runs interleaved, followed by the second pass for gate discards
    (`scripts/ux.py`, raw output to `raw/U.jsonl`).
- **Budget.** At most 1.25 h of Upgrade block wall time, enforced by `ux.py` from the shared `logs/hw_ledger.jsonl`. The
  total hardware cap stays at 4.0 h.
- **Pre-specified analyses.** Nothing is selected after the data are seen.
  - **I1, mitigation × sibling.** T_P by build × pinned pairing; slowdown against its own standalone time.
  - **I2, crypto implementation × sibling.** T_C by implementation × pinned pairing.
  - **I3, mitigation × crypto as SMT siblings.** T_P and T_C in pPC by build × implementation, with the
    {LFENCE, mask} × {ossl, ossl_noavx} 2×2 contrast.
  - **I4, sibling benefit.** The time of P's sibling (C in pPC, E in pPE, M in pPM) by P's build. This is the open
    question of the expansion report: does an LFENCE or SLH build that is not critical help or hurt its sibling?
  - For every objective in the next section:
    - three-factor ANOVA, with shares, noise expectation and p;
    - the methods: independent, the 6 sequential orders, the 3 pairwise joints (third layer at baseline) and full
      joint, with bootstrap gaps to joint (`expansion_campaign/scripts/factorial.py`, unchanged).

### MO: multi-objective reanalysis of existing exhaustive landscapes (no hardware)
- **Landscapes:**
  - Ookay A: W1, CMP, DOM, MEM and CRY (app × OS);
  - Ookay D: MIX, CMP and MEM (app × crypto × OS);
  - and U when it completes.
- **Per-repetition objectives.** "Application" means a job role; its completion time T_i is the end of its last
  instance.
  1. **Batch makespan:** max T_i (the original objective).
  2. **Mean application completion time:** mean T_i.
  3. **Weighted speedup**, two forms:
     - WS_ref = Σ_i T_alone,i(baseline level) / T_i. This is useful-work progress: a faster build or library counts.
     - WS_same = Σ_i T_alone,i(own level) / T_i. This is the textbook interference-only form.
  4. **Maximum slowdown:** MS = max_i T_i / T_alone,i(own level).
  5. **Crypto throughput:** bytes of C / T_C.
  - WS and MS are computed only where standalone runs of the same workload on the same host exist:
    - W1 and DOM: Ookay standalone runs, `results/raw/opt_ookay/isolated.jsonl`, measured 2026-11-28; the
      landscapes are from 2026-12-07.
    - U: standalone runs interleaved with the factorial.
    - Not computed for CMP (bt.W), MEM (ft.A, LLC P), CRY (12 GiB C) or D (`spec2` and `aead_bench` have no Ookay
      standalone runs).
- **Methods:** as above, applied to each objective (maximized objectives are minimized as their reciprocal).
- **Crypto relevance**, on three-layer landscapes, per objective:
  - (a) share of ANOVA terms that involve crypto, compared with the noise expectation;
  - (b) the gap of pair:app+os (crypto left at baseline) to full joint, with bootstrap CI;
  - (c) whether the joint optimum's crypto level differs from the baseline.
- No combined performance–security score. Security enters only as admission (S1–S3 above).
