# Expansion campaign: cross-layer performance–security optimization across workloads, compiler mitigations and crypto strategies

Campaign of 2026-12-07, 16:05–20:25 EST (report finalized 2026-12-08).
- Protocol written before analysis: `docs/PROTOCOL.md`.
- The Experiment D design was registered after the screens and before D ran: `docs/PROTOCOL_D.md`.
- No LLMs or agents were used. All earlier results are unchanged.
- Every number below is produced by `scripts/` from the append-only raw records in `raw/`. The full tables are in
  `results/tables.md`.

Evidence labels:
- **[measured]**: a direct measurement;
- **[structural]**: an emitted-code inspection;
- **[hypothesis]**: an architectural explanation that is not directly measured (perf is denied on both lab hosts, so
  there are no hardware counters);
- **[negative]**: a result against the expectation or against a candidate alternative.

---

## 0. Presentation summary

### Strongest findings
1. **The original finding generalizes.** Five new full-factorial landscapes on Ookay (app mitigation × OS policy): W1
   re-measured, memory-intensive, compute-intensive, crypto-intensive, and a different trust-domain assignment.
   - Joint optimization beats independent per-layer tuning in all 5:
     - by 21.6–24.1 % (DOM, CMP);
     - by 5.2–9.6 % (W1, CRY);
     - by only 1.5 % (MEM, CI 1.0–3.3 %).
   - The app × OS interaction is 2.6–10.6 % of explained variance, 27–94× its noise expectation (all p ≤ 7e-50).
   - W1 replicates the 2026-11 oracle: r = 0.9987 over 60 shared cells.
2. **The optimal placement depends on the mitigation, and vice versa, in every scenario.** [measured]
   - With the conservative all-LFENCE build, P is the critical job, and the best OS policy gives P a physical core of
     its own.
   - Once P is masked, the same placement is among the worst, and core scheduling (or a different pairing) wins.
     Fig 2 shows the crossings: the largest 2×2 contrasts are 27–34 % of the mean makespan.
   - In DOM the best mitigation itself changes with placement: 4 different p_cfg levels are optimal under different OS
     policies. The joint optimum keeps two LFENCE sites and pairs P with a sibling, making P slower (4.14 s versus
     3.05 s under independent tuning) while the batch finishes 18 % sooner.
3. **Order matters.** [measured]
   - App-first sequential optimization reaches the joint optimum exactly in 3 of the 7 A landscapes (W1, DOM, old W2)
     and ends 0.7–2.9 % short in the other 4 (CRY 0.7, old W1 1.3, MEM 1.5, CMP 2.9).
   - OS-first sequential optimization behaves like independent tuning: 1.5–24 % short.
   - Cause: the mitigation main effect is 77–91 % of the variance in the five new landscapes, and OS choices made at the all-LFENCE baseline
     optimize for a critical job that disappears once P is mitigated cheaply.
4. **Compiler hardening changes SMT behaviour more than solo cost suggests** (Experiment B, Upgrade). [measured]
   - icx and GCC masking cost nearly the same solo (1.02 versus 1.10 s). With a busy SMT sibling, however, the GCC build slows
     down ×1.55–1.58 and the icx build ×1.12–1.30 (non-overlapping CIs).
   - LLVM Speculative Load Hardening (SLH) is the least SMT-sensitive build (×1.06–1.09) but slows its sibling the most
     (up to ×1.85). LFENCE builds show the opposite profile.
   - SLH costs 2.4× the fastest mask solo on Coffee Lake and 2.7–3.3× on Zen 4, Ice Lake and Sapphire Rapids.
5. **The crypto layer gives no system-level optimization opportunity in these batches.** [negative, measured]
   - Implementations differ a lot in isolation. OpenSSL stitched AES-GCM is fastest everywhere on Kaby and Coffee
     Lake. OpenSSL without AVX is about 60 % slower solo but ×1.06 instead of ×1.45 SMT-sensitive. IPP-Crypto and
     BearSSL are 40–120 % slower. BearSSL constant-time software is about 96× slower.
   - In the 3-layer full factorial (D: 3 app × 3 crypto × 6 OS × 3 environments, 1,458 valid repetitions), crypto and
     every crypto interaction are ≤ 0.2 % of variance. All crypto interactions have p ≥ 0.15; the one detectable term is
     the crypto main effect in MIX (p = 0.004), where no-AVX is on average 0.6 % slower. The full 3-layer joint optimum matches the app+OS
     pairwise optimum within noise.
   - Reason: the crypto job never reaches the critical path (finishes at 1.7–3.1 s; makespans are 4.5–7.3 s).
6. **Hardware generalization of the costs.** [measured]
   - LFENCE costs 3.9–4.2× masking on Genoa, Ice Lake and Sapphire Rapids, versus 2.7–2.8× on Coffee Lake.
   - On the AVX-512/VAES CPUs, IPP-Crypto overtakes OpenSSL (it was 2× slower on Coffee Lake).
   - The mitigation and crypto rankings that drive the cross-layer choices are therefore microarchitecture-dependent.

### Limitations
- SMT experiments run on two Skylake-family machines (Kaby Lake, Coffee Lake). The other microarchitectures were
  measured solo only (Hazel has no SMT).
- Single objective (makespan). No hardware counters, so mechanisms are inferred from per-job times and controlled
  screens.
- Security evidence for compiler mitigations is structural (no formal tool for x86-64, no attack run).
- The bootstrap CIs on gaps to the joint optimum are optimistic for the joint method (winner's curse).
  - The fresh confirmation block (§B.6) confirms every joint-versus-independent and OS-first gap except CRY's
    (significant only against the best confirmed configuration).
  - The joint choice itself drifted by +5.7 % in CMP and +5.8 % in CRY, where core scheduling (fresh CV 2.6 % versus
    0.5 % for static placement) won a noisy argmin. In CMP a pinned runner-up is 7.7 % faster on fresh data.

### Figures
- `figures/fig1_A_methods.png`
- `figures/fig2_A_interaction.png`
- `figures/fig3_B_mitigations_smt.png`
- `figures/fig4_C_crypto.png`
- `figures/fig5_D_methods.png`
- `figures/fig6_D_order_pairwise.png`
- `figures/fig7_hw_mitigation_cost.png`

---

## A. Methodology

### A.1 Hardware
| host | CPU | used for | SMT | notes |
|---|---|---|---|---|
| Ookay | i7-7700 (Kaby Lake) 4C/8T, siblings k/k+4 | A, D, confirmation | yes | shared; host gate before and after every block |
| Upgrade | i7-8700 (Coffee Lake) 6C/12T | B and C screens | yes | our login is restricted to CPUs 0,1,6–11, so only full cores {0,6} and {1,7} are used; same core family as Kaby Lake |
| Hazel | EPYC 9654 (Zen 4), Xeon 8358 (Ice Lake-SP), Xeon 8462Y+ (Sapphire Rapids) | solo costs | no (firmware) | Slurm jobs; OpenSSL 3.5 there versus 3.0 on the lab hosts |

- **Hardware time used:**
  - Ookay: about 4.1 h of wall time including gates (A 2.5 h, D 1.1 h, confirmation 0.5 h);
  - Upgrade: 0.6 h (B 0.3 h, C 0.3 h);
  - Hazel: 3 Slurm jobs of about 6 min each.
- **Host-gate discards** (foreign load > 5 % on a used CPU right after a block): 4 blocks on Ookay, 1 on Upgrade. All
  were re-measured.
  - One Ookay discard was caused by my own `scp` from Ookay during a run, and was caught by the gate. Afterwards
    nothing touched Ookay during measurement except the gate itself and the deployment step between A and D.
- There is no root and perf is denied. Other users were never inspected.

### A.2 Workloads (fixed useful work, all jobs start together, objective = batch makespan)
- **P:** the Spectre-V1 benchmark (4 protected lookup sites executed at relative frequencies 1, ½, ¼, ⅛).
  - L1 variant: 600M iterations.
  - LLC variant (MEM only): 15 MB tables, 8 MB index stream, 120M iterations; calibrated so that all-LFENCE solo time
    equals the L1 one (`results/calibration.json`).
- **C:** the AES-128-GCM service.
  - A: OpenSSL EVP, 3 GiB (12 GiB in CRY, plus a second 12 GiB service in domain B).
  - D: `aead_bench`, 8 GiB.
- **NPB 3.4.3 serial:** ep.A, mg.A ×3, cg.A ×3, is.A ×3, ft.A ×2, bt.W ×2. Counts come from the W2 sizing rule
  (about 3.5 s each).

**Experiment A scenarios.**

| id | character | domain A | domain B |
|---|---|---|---|
| W1 | mixed, re-measured | P, C, ep.A, mg.A×3 | is.A×3, cg.A×3 |
| MEM | memory-intensive + larger P input | P(LLC), C, mg.A×3, ft.A×2 | is.A×3, cg.A×3 |
| CMP | compute-intensive | P, C, ep.A, bt.W×2 | bt.W×2, ep.A |
| CRY | crypto-intensive | P, C(12 GiB), ep.A, mg.A×3 | AES-GCM 12 GiB, cg.A×3 |
| DOM | W1 jobs, different trust-domain assignment | P, ep.A, is.A×3 | C, mg.A×3, cg.A×3 |

- **Reused:** W2 (sp/bt/lu/ft) and old W1, the 2026-11 exhaustive oracles (pinned placements only, 2 repetitions).
- **D environments:** MIX, CMP and MEM use the job mixes of W1, CMP and MEM, with the L1 variant of P and the 8 GiB
  `aead_bench` C.

### A.3 Security mechanisms and requirements
**S1: Spectre V1 in P.**
- Admitted builds: GCC 13 per-site LFENCE / index masking (`build_spectre.py` structural check), and the new
  compiler-generated builds of Experiment B after inspection.
- Unprotected builds are never executed.

**S2: AES-GCM.**
- Only AES-NI or constant-time implementations are admitted. Each passes GCM test cases 3 and 4 before timing.
- The order-independent tag digest over the full work must equal that of every other implementation and thread count.
  It does at every request size, on both lab hosts.
- `OPENSSL_ia32cap` only clears bits (never empty). The T-table path is never used.

**S3: SMT isolation of the two trust domains.** Enforced by the unchanged `extended_experiment/scripts/xworker.py`.
- pinned / partition: pre-launch affinity check, an independent checker, and affinity read-back.
- coresched: one core-scheduling cookie per domain, read back for every process.
- No trial in this campaign was rejected or invalidated by these checks.
- The runtime monitor's cross-domain rule is known to be unsound under coresched (earlier finding). It is reported but
  not used.
- Neither affinity nor core scheduling isolates the LLC or memory bandwidth, and no cache side-channel isolation is
  claimed.

### A.4 Optimization variables
| layer | Experiment A | Experiment D |
|---|---|---|
| app / compiler | p_cfg ∈ {cfg00 all-LFENCE, cfg01, cfg03, cfg07, cfg15 all-mask}: masks the k hottest sites; LFENCE share of protected executions 100 / 47 / 20 / 7 / 0 % | gcc_lfence (cfg00), gcc_mixed (cfg07), icx_mask |
| crypto | – | OpenSSL @ 16 KiB requests, OpenSSL @ 256 KiB (batching), OpenSSL no-AVX @ 16 KiB |
| OS | all distinct pinned placements (12; 9 for DOM), partition B=1/B=2, Linux core scheduling | part2, 4 pinned placements varying P's and C's SMT sibling, core scheduling |

### A.5 Measurement protocol
- Full factorial, 3 repetitions per configuration, in random order within each scenario or environment. Every
  repetition must be valid (job self-verification, affinity and cookie read-back, no host flag).
- Repetition CV:
  - A: median 0.16–0.36 %, p90 1.1–2.0 %;
  - D: median 0.23–0.42 %, p90 1.7–3.0 %;
  - screens: median 0.3–0.4 %.
- Screens (B, C): one SMT core pair plus a second core. The measured job has fixed work; the co-runner loops on the SMT
  sibling, or on the other core (shared LLC and memory, but no SMT sharing). 3 repetitions each.
- Confirmation: every distinct configuration selected by any method, plus the landscape runner-up, re-measured
  6 times in one interleaved block across all scenarios.

### A.6 Optimization methods
All methods run on the same measured landscape, f = the mean makespan.

**Conservative baseline (a0, c0, o0).**
- a0 = all-LFENCE build;
- c0 = OpenSSL @ 16 KiB;
- o0 = static domain partitioning with 2 physical cores per domain.
- The reused oracles have no partition data, so their o0 is the original reference placement (P | C | E+M | I+G).

**Methods.**

| method | definition |
|---|---|
| independent | each layer tuned with all others at baseline; the per-layer choices are then combined |
| sequential (each order) | tune one layer at a time; already-tuned layers stay at their chosen values, untuned ones at baseline |
| pairwise joint (D) | argmin over two layers, third at baseline |
| full joint | argmin over the full grid |

**Uncertainty.**
- Each method is re-run on 2,000 bootstrap landscapes (repetitions resampled per configuration). Reported: the gap to
  the joint choice with its 95 % CI, and P(gap > 1 %).
- Two-way or three-way type-I ANOVA with F-tests. Each term's share of the explained SS is compared with its noise
  expectation, df × MS_resid / SS_explained.
- Rank reversals, i.e. the preferred level of one layer for each level of another.
- The critical (last-finishing) job.

---

## B. Main results

### B.1 Experiment A: generalization across workload environments (Ookay)
1,065 valid repetitions in the 5 new landscapes; the 2 reused oracles were re-analyzed with the same code.

**Table A1.** Makespan; improvement over the baseline; gap to the joint choice [95 % bootstrap CI]. [measured]

| scenario | baseline (s) | independent | seq OS→app | seq app→OS | joint (config) |
|---|---|---|---|---|---|
| W1 | 7.252 (cfg00 + partition B=2) | 4.855 s, +33.1 %, gap 5.2 % [4.2, 7.7] | 4.839 s, +33.3 %, gap 4.8 % [4.0, 6.1] | 4.615 s, +36.4 %, gap 0.0 % [0.0, 4.7] | 4.615 s, +36.4 % (cfg07 + coresched) |
| MEM | 10.044 (cfg00 + partition B=2) | 5.699 s, +43.3 %, gap 1.5 % [1.0, 3.3] | 5.699 s, +43.3 %, gap 1.5 % [0.9, 2.7] | 5.699 s, +43.3 %, gap 1.5 % [0.0, 1.9] | 5.612 s, +44.1 % (cfg15 + P \| C+M \| E \| I+G) |
| CMP | 6.921 (cfg00 + partition B=2) | 5.312 s, +23.3 %, gap 24.1 % [22.4, 27.7] | 5.308 s, +23.3 %, gap 24.1 % [22.1, 26.7] | 4.402 s, +36.4 %, gap 2.9 % [0.0, 6.9] | 4.278 s, +38.2 % (cfg15 + coresched) |
| CRY | 7.298 (cfg00 + partition B=2) | 5.141 s, +29.6 %, gap 9.6 % [8.7, 20.9] | 5.140 s, +29.6 %, gap 9.5 % [8.7, 20.5] | 4.727 s, +35.2 %, gap 0.7 % [0.0, 5.3] | 4.692 s, +35.7 % (cfg15 + coresched) |
| DOM | 6.520 (cfg00 + partition B=2) | 5.348 s, +18.0 %, gap 21.6 % [21.4, 26.7] | 5.348 s, +18.0 %, gap 21.6 % [21.3, 25.2] | 4.398 s, +32.5 %, gap 0.0 % [0.0, 0.4] | 4.398 s, +32.5 % (cfg03 + P+I \| E \| C+G \| M) |
| W1_old_oracle | 6.353 (cfg00 + P \| C \| E+M \| I+G) | 5.659 s, +10.9 %, gap 19.5 % [1.2, 19.6] | 5.659 s, +10.9 %, gap 19.5 % [1.2, 19.6] | 4.798 s, +24.5 %, gap 1.3 % [0.0, 1.6] | 4.736 s, +25.4 % (cfg07 + P+M \| C+E \| I \| G) |
| W2_old_oracle | 6.947 (cfg00 + P \| C \| E+M \| I+G) | 6.330 s, +8.9 %, gap 9.9 % [9.2, 13.4] | 6.323 s, +9.0 %, gap 9.8 % [9.2, 10.3] | 5.757 s, +17.1 %, gap 0.0 % [0.0, 0.8] | 5.757 s, +17.1 % (cfg07 + P+M \| C+E \| I \| G) |

**Table A2. Interaction analysis.** [measured]

| scenario | app share | OS share | app×OS share (noise expectation) | F-test p | partial η² app×OS | largest 2×2 contrast (% of mean, 95 % CI) | distinct best app over OS levels | distinct best OS over app levels | rep CV median / p90 |
|---|---|---|---|---|---|---|---|---|---|
| W1 | 80.7 % | 10.1 % | 9.2 % (0.10 %) | 2e-93 | 0.97 | 34.1 [33.8, 34.3] | 2 (cfg07, cfg15) | 3 | 0.18 / 1.12 % |
| MEM | 91.4 % | 6.0 % | 2.6 % (0.09 %) | 2e-55 | 0.91 | 26.9 [24.7, 28.9] | 2 (cfg07, cfg15) | 3 | 0.36 / 1.46 % |
| CMP | 80.3 % | 9.1 % | 10.6 % (0.19 %) | 2e-77 | 0.95 | 33.6 [32.3, 36.0] | 3 (cfg03, cfg07, cfg15) | 3 | 0.25 / 1.98 % |
| CRY | 85.0 % | 7.9 % | 7.1 % (0.17 %) | 7e-69 | 0.94 | 29.6 [29.0, 30.3] | 3 (cfg03, cfg07, cfg15) | 3 | 0.16 / 1.22 % |
| DOM | 77.0 % | 13.2 % | 9.9 % (0.24 %) | 7e-50 | 0.94 | 32.6 [32.1, 33.1] | 4 (cfg01, cfg03, cfg07, cfg15) | 4 | 0.19 / 1.88 % |
| W1_old_oracle | 79.3 % | 10.8 % | 10.0 % (0.11 %) | 2e-41 | 0.98 | 33.1 [32.3, 33.9] | 2 (cfg07, cfg15) | 4 | 0.22 / 0.92 % |
| W2_old_oracle | 39.5 % | 32.6 % | 27.9 % (0.60 %) | 3e-33 | 0.97 | 23.1 [22.3, 23.9] | 2 (cfg07, cfg15) | 2 | 0.30 / 0.67 % |

\*The 2×2 contrast is the largest one, selected on the same data, so its CI shows magnitude, not significance.

**Table A3. Best OS policy for each mitigation level.** [measured]

| scenario | cfg00 | cfg01 | cfg03 | cfg07 | cfg15 |
|---|---|---|---|---|---|
| W1 | P \| C+M \| E \| I+G | P \| C+E \| M \| I+G | P \| C+E \| M \| I+G | coresched | coresched |
| MEM | partition B=1 | P \| C+E \| M \| I+G | P \| C+M \| E \| I+G | partition B=1 | P \| C+M \| E \| I+G |
| CMP | P \| C+E \| M \| I+G | coresched | coresched | P+M \| C+E \| I \| G | coresched |
| CRY | P \| C+M \| E \| I+G | partition B=1 | coresched | coresched | coresched |
| DOM | P \| E+I \| C+M \| G | coresched | P+I \| E \| C+G \| M | P+I \| E \| C+M \| G | P+I \| E \| C+G \| M |

W1 re-measured against the 2026-11 oracle: 60 common cells, r = 0.9987, median ratio 1.003. The landscape is
reproducible across sessions.

**Critical-job changes** (Table A1b in `results/tables.md`).
- At the baseline, P is the critical job in every scenario.
- At the joint optimum the critical job is an NPB job: M in W1, G in MEM and DOM, E in CMP, M in CRY. All jobs then
  finish within 0.2–0.8 s of each other.
- Independent tuning leaves an unbalanced batch. In CMP, G is critical at 5.31 s while P finishes at 2.95 s, because
  the OS choice tuned at the LFENCE baseline isolates P on its own core and forces both domain-B jobs onto one core.

### B.2 Experiment B: application and compiler-level Spectre-V1 mitigations (Upgrade screen)

**Builds and admission.** [structural, measured]
- 7 builds of the same source:
  - GCC 13: cfg00 LFENCE, cfg07 (sites 0–2 mask, site 3 LFENCE), cfg15 mask. These are byte-identical to the Ookay
    builds used in A.
  - Intel icx 2024.1 (LLVM-based): cfg00, cfg15.
  - icx `-mspeculative-load-hardening` (SLH) on the unprotected source.
  - icx SLH with `-mllvm -x86-slh-lfence`.
- **Structural check** (`scripts/validate_builds.py`, `results/build_validation.json`): every build satisfies its rule
  at all 4 sites.
  - LFENCE between the bounds branch and the load.
  - mask: `sbb`/`and` before the load, no LFENCE.
  - SLH: predicate state read from RSP at entry and set by a cmov on the in-bounds edge. The loaded value is
    OR-poisoned before any use; the state is merged back into RSP before calls and returns; return addresses are
    checked.
    - The caller is also hardened: 14 cmov and 5 `or rsp` in the main loop, and loaded indices are hardened.
  - SLH-LFENCE: LFENCE on every conditional edge (10 in the main loop).
- **Functional check:** every build passes `--check` on both lab hosts and gives an identical output checksum.
- **Threat model.** All of them stop a mis-speculated out-of-bounds load from feeding a dependent, cache-transmitting
  access.
  - LFENCE: the load does not issue.
  - mask: the index is clamped.
  - SLH: the value is poisoned.
  - SLH also covers every other branch, load and return (a broader guarantee).
  - Evidence is structural only. BINSEC/Haunted cannot analyze x86-64, and no attack was run.
- GCC has no automatic V1 hardening (`-mharden-sls` is straight-line speculation), and MSVC `/Qspectre` is not
  available.

**Table B1.** 300M iterations, 3 repetitions. [measured]
- "Own" = time with the co-runner on the SMT sibling ÷ time with it on another core.
- "Imposed" = the same ratio for the co-runner's completed loop instances. "–" means no loop instance completed before
  the fast build finished.

| build | solo (s) | own slowdown with sibling ep / mg / cg / AES | imposed on sibling mg / cg / AES | fastest? |
|---|---|---|---|---|
| gcc13_L1_cfg00 | 2.865 | 1.23 / 1.25 / 1.26 / 1.25 | 1.28 / 1.32 / 1.46 | |
| gcc13_L1_cfg15 | 1.101 | 1.55 / 1.57 / 1.58 / 1.58 | – / 1.41 / 1.81 | |
| gcc13_L1_cfg07 | 1.027 | 1.40 / 1.38 / 1.39 / 1.41 | – / – / 1.78 | |
| icx_lfence | 2.760 | 1.29 / 1.28 / 1.29 / 1.32 | 1.26 / 1.30 / 1.42 | |
| icx_mask | 1.019 | 1.12 / 1.30 / 1.23 / 1.28 | – / – / 1.86 | |
| icx_slh | 2.448 | 1.07 / 1.09 / 1.08 / 1.06 | 1.39 / 1.34 / 1.85 | |
| icx_slhlf | 8.880 | 1.16 / 1.19 / 1.20 / 1.17 | 1.25 / 1.29 / 1.39 | |

- Bootstrap 95 % CIs for "own":
  - gcc cfg15: 1.54–1.63;
  - icx_mask: 1.10–1.32;
  - gcc cfg07: 1.37–1.44;
  - icx_slh: 1.05–1.09;
  - gcc cfg00: 1.22–1.27.
- ANOVA on slowdown when sharing the core: build 97.4 %, co-runner 1.1 %, build × co-runner 1.5 % (noise expectation
  0.19 %, p = 2e-9).
- **Interpretation.**
  - Different mitigation implementations interact differently with the SMT sibling. [measured]
  - The same masking mitigation is far more SMT-sensitive from GCC than from icx. Solo cost differs by only 8 %. With a
    busy sibling it differs by 30–45 %. [measured]
  - Why the GCC build is more sensitive is not determined. Code layout and branch structure differ (58 versus 63
    instructions in the loop) [structural]; resource contention is a [hypothesis] without counters.
  - SLH is nearly SMT-insensitive. Its long dependency chains (cmov plus OR on every load) leave issue slots idle,
    which the sibling can use; yet the sibling is slowed most [hypothesis].
  - LFENCE serialization frees issue slots for the sibling, the mechanism behind the original W1 finding. Consistent
    with this, LFENCE builds impose the smallest slowdown on their sibling (×1.26–1.46). [measured; mechanism a
    hypothesis]
- **Elimination for D** (registered rule: ≥ 10 % slower than the best in every condition):
  - eliminated: SLH, SLH-LFENCE, the LFENCE builds and GCC mask;
  - survivors: icx_mask and gcc cfg07;
  - gcc cfg00 is kept as the baseline level.
  - The rule judges only the mitigated job's own time, so SLH's distinctive SMT profile was not carried into the
    batch experiment (§E).

### B.3 Experiment C: cryptographic implementation and execution strategy (Upgrade screen)
**Implementations** (`src/aead_bench.c`, fixed work = 8 GiB, one GCM encryption per request):
- OpenSSL 3.0 default (AES-NI + AVX "stitched" GCM);
- OpenSSL with the AVX capability bit cleared (AES-NI CTR + PCLMUL GHASH);
- Intel IPP-Crypto 2025.3, statically linked; reports CPU dispatch "l9" (AVX2) on Kaby and Coffee Lake;
- BearSSL 0.6 x86ni (AES-NI + PCLMUL);
- BearSSL 0.6 ct64 (constant-time bitsliced software AES and ctmul64 GHASH). Tarball sha256 6705bba1…ff14 matches the
  published release hash.

**Strategies:**
- request size 1 KiB / 16 KiB / 256 KiB (the same total bytes);
- 1 thread, or 2 threads processing interleaved requests concurrently (on SMT siblings or on two cores).

**Validation:** test cases 3 and 4 pass, and digests are identical across implementations and thread counts.
Implementation identity:
- BearSSL: selected explicitly; refuses to run if AES-NI is unavailable.
- IPP: reports its dispatched code path.
- OpenSSL: steered through the documented capability mask. Path identity is not observed directly (perf denied).

Intel Multi-Buffer Crypto (`crypto_mb`) is installed, but its multi-buffer API in this version does not provide
AES-GCM, so it was not used.

**Table C1.** Time in seconds for 8 GiB. [measured]

| implementation | solo 1 KiB / 16 KiB / 256 KiB req | 2 threads: SMT siblings / two cores | with sibling P-LFENCE / P-mask / ep.A / mg.A | own SMT slowdown pl / pm / ep / mg | slowdown imposed on P-LFENCE (sibling) |
|---|---|---|---|---|---|
| ossl | 3.14 / 1.38 / 1.27 | 1.37 / 0.72 | 2.02 / 2.57 / 2.40 / 2.51 | 1.45 / 1.84 / 1.72 / 1.77 | 1.274 |
| ossl_noavx | 3.65 / 2.23 / 2.09 | 2.01 / 1.13 | 2.37 / 2.62 / 2.72 / 2.74 | 1.06 / 1.17 / 1.22 / 1.21 | 1.247 |
| ipp | 3.63 / 2.98 / 2.93 | 2.73 / 1.51 | 4.18 / 4.93 / 4.46 / 4.52 | 1.36 / 1.62 / 1.47 / 1.47 | 1.239 |
| bssl_ni | 3.43 / 2.72 / 2.78 | 2.25 / 1.40 | 3.13 / 3.59 / 3.64 / 3.82 | 1.13 / 1.30 / 1.30 / 1.37 | 1.261 |
| bssl_ct64 | – / 132 (extrap.) / – | – | – | – | 1.271 |

- OpenSSL default is fastest in all 8 co-run conditions.
- ANOVA (implementation × co-runner, sibling): implementation 93 %, co-runner 5 %, interaction 1.4 % (noise 0.04 %).
  The interaction is real but small.

**Findings.**
- **OpenSSL without AVX is an SMT-friendly alternative.** [measured]
  - It is 1.6× slower solo but almost unaffected by an LFENCE sibling (×1.06 versus ×1.45).
  - Next to a mask-protected P or mg.A it is within 2–9 % of OpenSSL default.
  - It is the only alternative not dominated by ≥ 10 % in every condition.
- **Two concurrent requests on SMT siblings give OpenSSL default no speed-up** (1.37 s versus 1.38 s single-thread).
  The stitched AES-NI + AVX kernel already saturates the core. The no-AVX path gains 10 %, IPP 8 %, BearSSL-NI 17 %.
  [measured]
- **Request batching.** [measured]
  - 1 KiB requests cost 2.3× more than 16 KiB (per-request setup).
  - 256 KiB is 8 % faster than 16 KiB.
  - The request size of a co-running OpenSSL service changes P's time by only 2–6 %.
- **IPP-Crypto, BearSSL-NI and BearSSL-ct64 are dominated** by 40–120 % (ct64 about 96×) in every condition on this
  microarchitecture. They were eliminated from D. [negative]

### B.4 Experiment D: three-layer joint optimization (Ookay)
- 3 app × 3 crypto × 6 OS × 3 environments = 162 configurations, × 3 repetitions = 1,458 valid repetitions, 0 invalid.
- 11 methods per environment.

**Table D1.** Makespan; improvement over the baseline; gap to the full joint choice [95 % CI]. [measured]

| method | MIX | CMP | MEM |
|---|---|---|---|
| baseline | gcc_lfence/ossl@16384/part2: 7.105, +0.0 %, gap 51.9 % [46.7, 55.0] | gcc_lfence/ossl@16384/part2: 7.083, +0.0 %, gap 57.1 % [55.1, 63.0] | gcc_lfence/ossl@16384/part2: 7.139, +0.0 %, gap 23.4 % [20.5, 28.3] |
| independent | icx_mask/ossl@16384/pl11: 5.701, +19.8 %, gap 21.9 % [21.5, 22.8] | icx_mask/ossl@262144/pl11: 5.319, +24.9 %, gap 17.9 % [16.6, 22.5] | gcc_mixed/ossl@16384/pl11: 6.958, +2.5 %, gap 20.3 % [0.0, 24.3] |
| seq:app→crypto→os | icx_mask/ossl@16384/coresched: 4.713, +33.7 %, gap 0.7 % [0.0, 2.4] | icx_mask/ossl_noavx@16384/part2: 4.664, +34.2 %, gap 3.4 % [0.1, 7.2] | gcc_mixed/ossl@262144/coresched: 5.784, +19.0 %, gap 0.0 % [0.0, 4.9] |
| seq:app→os→crypto | icx_mask/ossl@262144/coresched: 4.678, +34.2 %, gap 0.0 % [0.0, 1.7] | icx_mask/ossl@16384/coresched: 4.510, +36.3 %, gap 0.0 % [0.0, 3.4] | gcc_mixed/ossl@262144/coresched: 5.784, +19.0 %, gap 0.0 % [0.0, 5.0] |
| seq:crypto→app→os | icx_mask/ossl@16384/coresched: 4.713, +33.7 %, gap 0.7 % [0.0, 2.3] | icx_mask/ossl@262144/coresched: 4.649, +34.4 %, gap 3.1 % [0.0, 6.9] | gcc_mixed/ossl@16384/coresched: 5.923, +17.0 %, gap 2.4 % [0.0, 5.5] |
| seq:crypto→os→app | icx_mask/ossl@16384/pl11: 5.701, +19.8 %, gap 21.9 % [21.5, 22.7] | icx_mask/ossl@262144/pl11: 5.319, +24.9 %, gap 17.9 % [16.6, 22.3] | gcc_mixed/ossl@16384/pl11: 6.958, +2.5 %, gap 20.3 % [0.0, 23.3] |
| seq:os→app→crypto | icx_mask/ossl@16384/pl11: 5.701, +19.8 %, gap 21.9 % [21.5, 22.6] | icx_mask/ossl@262144/pl11: 5.319, +24.9 %, gap 17.9 % [16.5, 22.2] | gcc_mixed/ossl@262144/pl11: 6.953, +2.6 %, gap 20.2 % [0.0, 23.2] |
| seq:os→crypto→app | icx_mask/ossl@16384/pl11: 5.701, +19.8 %, gap 21.9 % [21.5, 22.6] | icx_mask/ossl@262144/pl11: 5.319, +24.9 %, gap 17.9 % [16.6, 22.3] | gcc_mixed/ossl@16384/pl11: 6.958, +2.5 %, gap 20.3 % [0.0, 23.3] |
| pair:app+crypto | icx_mask/ossl@16384/part2: 4.808, +32.3 %, gap 2.8 % [1.6, 3.9] | icx_mask/ossl_noavx@16384/part2: 4.664, +34.2 %, gap 3.4 % [1.9, 7.2] | icx_mask/ossl@262144/part2: 5.918, +17.1 %, gap 2.3 % [0.4, 5.1] |
| pair:app+os | icx_mask/ossl@16384/coresched: 4.713, +33.7 %, gap 0.7 % [0.0, 1.8] | icx_mask/ossl@16384/coresched: 4.510, +36.3 %, gap 0.0 % [0.0, 2.2] | icx_mask/ossl@16384/coresched: 5.898, +17.4 %, gap 2.0 % [0.0, 5.2] |
| pair:crypto+os | gcc_lfence/ossl@16384/pl11: 6.365, +10.4 %, gap 36.1 % [35.7, 36.9] | gcc_lfence/ossl@262144/pl11: 6.285, +11.3 %, gap 39.4 % [37.6, 44.4] | gcc_lfence/ossl@262144/coresched: 6.874, +3.7 %, gap 18.8 % [15.5, 23.1] |
| joint | icx_mask/ossl@262144/coresched: 4.678, +34.2 %, gap 0.0 % [0.0, 0.0] | icx_mask/ossl@16384/coresched: 4.510, +36.3 %, gap 0.0 % [0.0, 0.0] | gcc_mixed/ossl@262144/coresched: 5.784, +19.0 %, gap 0.0 % [0.0, 0.0] |

**Table D2. Three-way ANOVA.** Share of explained SS (noise expectation), F-test p. [measured]

| term | MIX | CMP | MEM |
|---|---|---|---|
| app | 83.6 % (0.01 %), p=3.1e-133 | 87.6 % (0.02 %), p=9.1e-109 | 50.6 % (0.02 %), p=1.2e-86 |
| crypto | 0.0 % (0.01 %), p=0.0037 | 0.0 % (0.02 %), p=0.14 | 0.0 % (0.02 %), p=0.14 |
| os | 4.8 % (0.01 %), p=6.5e-65 | 6.2 % (0.04 %), p=2.8e-47 | 21.6 % (0.06 %), p=5.4e-65 |
| app×crypto | 0.0 % (0.01 %), p=0.66 | 0.0 % (0.03 %), p=0.91 | 0.1 % (0.05 %), p=0.28 |
| app×os | 11.5 % (0.03 %), p=1.3e-81 | 5.9 % (0.08 %), p=3.2e-43 | 27.4 % (0.12 %), p=3.3e-67 |
| crypto×os | 0.0 % (0.03 %), p=0.28 | 0.1 % (0.08 %), p=0.19 | 0.2 % (0.12 %), p=0.15 |
| app×crypto×os | 0.0 % (0.05 %), p=0.93 | 0.1 % (0.16 %), p=1 | 0.2 % (0.25 %), p=0.65 |
| rep CV median / p90 | 0.42 / 1.66 % | 0.23 / 2.14 % | 0.41 / 2.99 % |

**Findings.**
- **Pairwise versus full joint.**
  - The app + OS pair reaches the full 3-layer optimum within 0–2.0 % (CIs include 0 in all three environments).
  - The app + crypto pair is 2.3–3.4 % short. The crypto + OS pair is 19–39 % short, because it keeps the all-LFENCE
    build.
  - Adding the crypto layer gives no statistically supported benefit. [negative]
- **Order sensitivity.** [measured]
  - Every order that tunes OS before app ends 18–22 % short (all three environments).
  - Orders that tune app before OS end within 0–3.4 %.
  - The crypto position only matters through noise-level crypto picks, which can steer the later OS step (CMP:
    app→crypto→os picks no-AVX, then stays at partition, 3.4 % short).
- **Interactions.**
  - app × OS is 5.9–27.4 % of explained variance (p < 1e-40).
  - Every term involving crypto is ≤ 0.2 % of explained SS. All crypto interactions have p ≥ 0.15, and there is no
    three-way interaction (p ≥ 0.65).
  - One crypto term is statistically detectable: the crypto main effect in MIX (p = 0.004, 0.03 % of SS). Averaged
    over the grid, ossl_noavx is 0.6 % slower than ossl@16384 (5.797 s vs 5.759 s). That is detectable but practically
    negligible, and it never changes the best configuration. In CMP and MEM the crypto main effect is not significant
    (p = 0.14).
- **Mechanism.** [measured]
  - The crypto strategy does change the crypto job's own time: 256 KiB is fastest, no-AVX 20–40 % slower inside the
    batch. It moves P's time by only ±3 %, even when P and C share a core.
  - C finishes after 1.7–3.1 s, while makespans are 4.5–7.3 s, so C never reaches the critical path and its strategy
    cannot change the makespan. The crypto layer would matter only for a batch whose critical path runs through the
    crypto service; in this campaign that never happened.
- **D-MEM versus A-MEM.** With the small-input (L1) P, the memory-intensive mix shows the strongest app × OS interaction
  of D (27.4 %). Independent tuning gains only 2.5 % over the baseline, against 19.0 % for joint.
  - With the large-input (LLC) P in A-MEM, the gap was only 1.5 %. There, P's mitigation cost (3.8× LFENCE/mask)
    dominates every other effect, and the memory-bound NPB jobs set the floor whatever the placement.
  - The value of joint optimization therefore depends on the application's input size, not only on the co-runner mix.

### B.5 Hardware generalization (solo, no SMT)
**Table HW1. Solo time relative to icx_mask.** [measured]

| CPU | gcc13_L1_cfg00 | icx_lfence | icx_slh | icx_slhlf | gcc13_L1_cfg07 | gcc13_L1_cfg15 | icx_mask |
|---|---|---|---|---|---|---|---|
| coffeelake (Upgrade) | 2.81 | 2.71 | 2.40 | 8.72 | 1.01 | 1.08 | 1 (1.02 s) |
| genoa | 4.13 | 4.18 | 2.72 | 15.80 | 0.99 | 1.04 | 1 (1.73 s) |
| icelake_8358 | 4.11 | 3.94 | 3.18 | 13.06 | 1.13 | 1.02 | 1 (0.93 s) |
| sapphirerapids | 4.00 | 4.00 | 3.28 | 13.63 | 0.97 | 0.98 | 1 (0.81 s) |

**Table HW2. AES-128-GCM throughput, Gbit/s, 1 thread, 16 KiB.** [measured]

| CPU | ossl | ossl_noavx | ipp | bssl_ni | bssl_ct64 |
|---|---|---|---|---|---|
| coffeelake (Upgrade) | 46.4 | 28.6 | 21.5 | 23.5 | 0.5 |
| genoa | 45.3 | 16.1 | 47.8 | 15.5 | 0.2 |
| icelake_8358 | 90.0 | 31.7 | 96.0 | 25.4 | 0.4 |
| sapphirerapids | 145.8 | 35.8 | 154.4 | 30.2 | 0.8 |

- LFENCE costs about 4× masking on Zen 4, Ice Lake-SP and Sapphire Rapids, versus 2.7–2.8× on Coffee Lake.
- SLH costs 2.4–3.3×.
- SLH-LFENCE (LFENCE on every conditional edge) costs 8.7–15.8×.
- On the AVX-512/VAES CPUs, IPP-Crypto is the fastest AES-GCM. On Coffee Lake (AVX2) OpenSSL is 2.2× faster than IPP.
- Caveats:
  - The Hazel nodes run OpenSSL 3.5 (lab hosts: 3.0), so the OpenSSL numbers mix library version and CPU.
  - The no-AVX mask does not necessarily pin the same code path on AVX-512 CPUs (identity not observed).

### B.6 Confirmation block (winner's curse)
All 46 method-chosen configurations plus the runner-ups were re-measured 6 times each: 276 trials in one random
interleaved order across all 8 landscapes, 19:49–20:21, all valid, no host-gate discard. [measured]

**Table CF1.** Fresh gap to the joint choice, with a 95 % bootstrap CI over the fresh repetitions.

| scenario | joint: landscape → fresh (drift) | independent | OS-first | app-first | app+OS pair | joint vs. best confirmed | best confirmed |
|---|---|---|---|---|---|---|---|
| W1 | 4.615 → 4.676 s (+1.3 %) | 5.1 % [3.3, 7.0] | 4.3 % [2.6, 5.9] | 0.0 % [-2.1, 2.1] | – | +0.0 % | app=7_os=coresched |
| MEM | 5.612 → 5.635 s (+0.4 %) | 1.7 % [0.9, 2.5] | 1.7 % [0.9, 2.5] | 1.7 % [0.9, 2.5] | – | +0.0 % | app=15_os=pl10 |
| CMP | 4.278 → 4.521 s (+5.7 %) | 17.8 % [15.9, 20.4] | 17.2 % [15.4, 19.9] | 1.9 % [-0.2, 4.4] | – | +7.7 % | app=7_os=pl07 |
| CRY | 4.692 → 4.965 s (+5.8 %) | 3.7 % [-2.9, 7.8] | 4.0 % [-2.7, 8.2] | -3.2 % [-9.9, 1.6] | – | +3.4 % | app=7_os=coresched |
| DOM | 4.398 → 4.406 s (+0.2 %) | 21.8 % [21.1, 22.7] | 21.8 % [21.1, 22.7] | 0.0 % [-0.4, 0.4] | – | +0.0 % | app=3_os=pl03 |
| D_MIX | 4.678 → 4.776 s (+2.1 %) | 19.5 % [16.4, 21.6] | 19.5 % [16.4, 21.6] | 0.0 % [-3.0, 3.1] | -1.2 % [-3.9, 1.2] | +1.2 % | app=icx_mask_crypto=ossl@16384_os=coresched |
| D_CMP | 4.510 → 4.593 s (+1.8 %) | 16.2 % [14.4, 18.3] | 16.2 % [14.5, 18.3] | 0.0 % [-2.2, 2.3] | 0.0 % [-2.3, 2.3] | +0.4 % | app=gcc_mixed_crypto=ossl@16384_os=coresched |
| D_MEM | 5.784 → 5.774 s (-0.2 %) | 20.4 % [17.2, 23.1] | 20.3 % [17.2, 23.0] | 0.0 % [-3.5, 3.7] | -0.2 % [-3.6, 3.0] | +1.4 % | app=gcc_mixed_crypto=ossl@16384_os=coresched |

**What holds.**
- The joint-versus-independent gap is confirmed on fresh data:
  - W1 5.1 % [3.3, 7.0], MEM 1.7 % [0.9, 2.5], DOM 21.8 %, CMP 17.8 %;
  - D-MIX, D-CMP, D-MEM 16–20 %.
  - The OS-first sequential gaps are confirmed the same way.
- App-first sequential and app+OS pairwise reach the joint choice within CI everywhere.
- Full 3-layer joint does not beat app+OS pairwise on fresh data in any D environment (−1.2 to 0.0 %). The negative
  crypto result stands.
- Every method's non-joint choice drifts by only −0.2 to +2.9 %. Pinned placements and partitions reproduce tightly.

**Winner's curse: where it bit.** [measured]
- The joint choice is the minimum of a noisy landscape, and drifted up by +5.7 % in CMP and +5.8 % in CRY. In the
  other landscapes the drift was −0.2 to +2.1 %.
- **CMP.** The fresh best is the landscape runner-up: cfg07 with the pinned placement P+M | C+E | I | G, at 4.19 s
  (landscape 4.32 s), 7.7 % faster than the joint choice cfg15 + coresched (fresh 4.52 s).
  - The conclusion "joint ≫ independent" holds against either configuration (independent is 27 % behind the best
    confirmed).
  - The identity of the CMP optimum is not robust.
- **CRY.** cfg15 + coresched includes one 5.79 s outlier; its other five repetitions average 4.80 s. App-first's cfg07 +
  coresched (4.80 s) is the best confirmed.
  - The independent gap to the joint choice is no longer significant (3.7 %, CI [−2.9, 7.8]). Measured against the best
    confirmed configuration, however, independent is 7.2 % behind.
  - CRY's joint-versus-independent result is therefore "supported, weaker than the landscape suggested".
- **Cause: core scheduling is noisier than static placement.** [measured]
  - Fresh coefficient of variation: median 2.6 % (p90 4.1 %) for coresched configurations, against 0.5 % (p90 1.5 %)
    for pinned and partition configurations.
  - With only 3 repetitions, a lucky coresched cell easily wins the landscape argmin.
  - Mechanism [hypothesis]: under coresched, the kernel scheduler decides co-location at run time (and forces idle
    siblings when cookies differ), so the pairing, and therefore the critical job, varies between runs. Static
    affinity fixes the pairing.
- **Implications.**
  - Optimum identities involving coresched should be read as "coresched is in the top group", not as a unique
    argmin.
  - Agent evaluations in these environments should use at least 6 repetitions for coresched configurations, or
    re-measure the final choice.

---

## C. Cross-layer interaction analysis

**Which layers interact.**
- **Application mitigation × OS placement:** a strong, reproducible interaction in all 7 A landscapes and all 3 D
  environments.
  - 2.6–27.9 % of explained variance, 27–420× the noise expectation.
  - Largest 2×2 contrasts of 23–34 % of the mean makespan.
  - Rank reversals in both directions.
- **Compiler × SMT co-location:** a real but smaller interaction (B: 1.5 % of slowdown variance, p = 2e-9). The SMT
  penalty of the same mitigation differs ×1.3 between compilers.
- **Crypto implementation × co-runner:** real in isolation (C: 1.4 %, p = 3e-14). It vanishes at system level (D)
  because the crypto job is off the critical path.

**When joint optimization is beneficial.** In every landscape the best and worst cases are set by **whether the
conservative baseline makes one job critical**.
- The all-LFENCE P is the critical job at the baseline (6.5–10 s versus 4–5.5 s for the others).
- Tuning the OS at that baseline therefore isolates P: its own physical core, or a partition that keeps it from
  sharing.
- Once P is mitigated cheaply (2.3–3.3 s), that placement wastes a core and forces other jobs to share, so the
  critical job moves to an NPB job.
- The joint optimum instead co-locates P (DOM, D) or uses core scheduling (W1, CMP, CRY, D) to balance the batch.

**Benefit by scenario** (gap of independent tuning to joint):
- compute-heavy CMP: 24 %;
- DOM, where the domain assignment allows P to pair with an integer job: 22 %;
- D-MIX: 22 %; D-MEM: 20 %; D-CMP: 18 %;
- CRY: 10 %; W1: 5 %;
- A-MEM: 1.5 %. Large P input: the mitigation dominates and memory-bound jobs set the floor.

**When independent or sequential optimization is sufficient.**
- App-first sequential optimization matched the joint optimum, or came within 0.7–3.4 %, in all 10 landscapes (the
  best app-first order is exact in 6 of 10; the D order app→crypto→os is 3.4 % short in CMP).
  - It works because the mitigation main effect dominates (40–91 % of variance) and the OS step is then tuned for the
    actual critical job.
  - This is a property of these landscapes (a cheap mitigation is always strongly preferred), not a general guarantee.
    It is not exact either: CMP 2.9 %, MEM 1.5 %, old W1 1.3 %, CRY 0.7 %.
- Independent tuning is sufficient only in A-MEM (1.5 %).

**Dependence on workloads and hardware.**
- **Workloads.** The interaction is strongest when:
  - the co-runners are compute-bound (CMP);
  - the trust-domain assignment lets P share a core with a complementary job (DOM);
  - the mitigated application is small (D-MEM versus A-MEM).
- **Hardware.** The relative costs that create the trade-off differ across microarchitectures (LFENCE/mask ratio
  2.7–4.2×; SLH 2.4–3.3×; AES-GCM library ranking flips with VAES). The same optimization would therefore likely
  pick different configurations on Zen 4 or Sapphire Rapids. SMT co-run behaviour there is untested.

**Architectural reasons supported by the measurements.**
1. **LFENCE serializes P's own pipeline.** It makes P the critical job (solo ×2.7–4.2), but leaves more of the core to
   the SMT sibling: for the same co-runner, LFENCE builds slow their sibling less than mask builds do (cg: ×1.30–1.32 versus ×1.41;
   AES: ×1.42–1.46 versus ×1.78–1.86). [measured]
   - That is why a partially LFENCE-protected P paired with an integer job (DOM, cfg03 with is.A) beats both all-mask
     and all-LFENCE when P must share a core. [measured]
   - The resource-level explanation (issue slots or ports freed by LFENCE) is a [hypothesis]; no counters were
     available.
2. **Core scheduling lets same-domain jobs spread over idle siblings while keeping domains apart.** In W1, CMP, CRY and
   D the joint optimum uses it once P is cheap. It wins because the batch has more jobs than cores, and static
   placements force fixed pairs. [measured]
3. **Memory-bound co-runners (mg/cg/is/ft) set a makespan floor that placement cannot remove** (A-MEM: critical job G or
   M at about 5.6 s in every good configuration). [measured]

---

## D. Figures
| file | content |
|---|---|
| `figures/fig1_A_methods.png` / `.pdf` | joint vs. independent vs. sequential across workload scenarios (improvement over baseline, 95 % CI) |
| `figures/fig2_A_interaction.png` | interaction plots: makespan vs. LFENCE share for partition, coresched and the strongest crossing pinned pair, per scenario |
| `figures/fig3_B_mitigations_smt.png` | mitigation builds: own SMT slowdown vs. slowdown imposed on the sibling (point size = solo time) |
| `figures/fig4_C_crypto.png` | AES-GCM implementations: solo and with sibling co-runners |
| `figures/fig5_D_methods.png` | three-layer: independent, worst/best sequential, best pairwise, full joint |
| `figures/fig6_D_order_pairwise.png` | gap to the full joint optimum for every sequential order and pairwise method |
| `figures/fig7_hw_mitigation_cost.png` | hardware generalization of mitigation costs |

---

## E. Research conclusions

1. **Do the original cross-layer findings generalize across workloads? Yes, with one informative exception.**
   - Joint optimization beats independent tuning in all 5 new A scenarios and all 3 D environments.
     - Strongly in CMP and DOM (22–24 %) and in D-MIX, D-CMP and D-MEM (18–22 %); moderately in CRY (10 %) and W1 (5 %).
     - Barely in MEM with a large-input application (1.5 %).
   - The optimal mitigation depends on the placement and vice versa, with rank reversals in every scenario.
   - The original W1 landscape replicates (r = 0.999).
   - Fresh confirmation (§B.6) reproduces every gap except CRY. CRY's gap is significant only against the best
     confirmed configuration (7.2 %). In CMP the exact optimum changes (winner's curse under core scheduling), but
     the gap does not.
   - **[negative]** App-first sequential optimization is nearly as good as joint in every landscape. The cross-layer
     value lies mostly in the order and in conditioning the OS choice on the mitigation.
2. **Do alternative application-level mechanisms introduce new optimization interactions? Partly.**
   - The compiler is a real SMT-relevant variable: the same masking costs ×1.12–1.30 or ×1.55–1.58 under SMT sharing,
     depending on the compiler.
   - LLVM SLH has a distinctive profile: least SMT-sensitive, most harmful to its sibling.
   - However, SLH (2.4× solo cost) and compiler LFENCE variants are dominated in every co-run condition, so they never
     enter an optimum. In D, the icx-versus-GCC choice flips with OS and crypto levels, but the differences are small
     (the app layer's D variance is dominated by LFENCE versus the rest).
   - Open question: the elimination rule ignored the sibling's benefit. SLH or LFENCE paired with a sibling-heavy job,
     where P is not critical, was not tested in a batch.
3. **Can cryptographic execution strategies provide meaningful additional optimization opportunities? Not in these
   environments.** [negative]
   - In isolation they differ by up to 96× in speed and ×1.06–1.84 in SMT sensitivity. OpenSSL no-AVX is a genuine
     SMT-friendly alternative, and 2-thread concurrency gains nothing on SMT siblings for OpenSSL default.
   - At system level the crypto service never reached the critical path. Crypto terms in D are ≤ 0.2 % of variance. Only
     one is statistically detectable (MIX main effect, 0.6 %), and it is practically negligible.
   - The fastest library is microarchitecture-dependent (OpenSSL on AVX2, IPP-Crypto on AVX-512/VAES), so the
     crypto choice is a hardware-portability decision more than a co-optimization one here.
4. **Does jointly optimizing three layers help beyond two-layer optimization? No, not measurably.** [negative]
   - Full 3-layer joint optimization equals app+OS pairwise optimization within noise in all three D environments (gaps
     0–2.0 %, CIs including 0).
   - The three-way interaction is null. Per the brief, the strongest two-layer experiments (A) carry the conclusions.
5. **Under what architectural conditions is joint optimization worthwhile?** When all of the following hold:
   - (a) a security mechanism changes which job is critical: LFENCE-heavy P at the conservative baseline;
   - (b) the batch has more runnable jobs than physical cores, so SMT sharing is unavoidable and placement decides who
     shares;
   - (c) the mitigation changes the job's SMT behaviour as a sibling (LFENCE frees the core; masks and SLH compete);
   - (d) the co-runners are not all memory-bound, otherwise a memory floor caps every configuration.
   - Large-input, memory-bound applications (A-MEM) and non-critical services (the crypto job in D) are cases where
     per-layer tuning is enough.
6. **Which environments should be used to evaluate the agentic framework next?**
   - **CMP and DOM (A):** largest joint-vs-independent gaps (22–24 %), clear reversals, low noise (CV 0.2 %). OS-first
     and independent baselines fail by over 20 %, while the full landscape is small (55 or 75 configurations) and known
     exhaustively, which gives ground truth for agent evaluation.
   - **D-MEM:** the strongest interaction (27 %), and the independent method gains only 2.5 %.
   - **A-MEM:** a negative control, where joint optimization should not help.
   - Not recommended: a 3-layer agent space with the current crypto layer (no signal), and further enlargement of the
     OS space (the earlier 4x revision also failed C3).
   - Use ≥ 6 repetitions, or a fresh re-measurement, for core-scheduling configurations: their run-to-run CV is about
     5× that of static placement (§B.6).
   - An agent's advantage should be measured against **app-first sequential optimization**, the strongest cheap
     baseline here, not only against independent tuning.

---

## F. Reproducibility
- **Code:** `scripts/`.
  - `camp.py`: scenarios, OS levels, trial construction, host gate, resumable runner.
  - `cworker.py`: lab-host worker; uses `xworker.py` unchanged.
  - `screen.py`: B/C screens.
  - `validate_builds.py`: structural mitigation check.
  - `factorial.py`: method definitions, bootstrap, ANOVA.
  - `analyze_A.py`, `analyze_D.py`, `analyze_screens.py`, `confirm.py`, `make_tables.py`, `figures.py`, `fill_report.py`.
  - `run_after_A.sh`, `run_confirm.sh`: drivers.
  - `slurm/hwgen.sbatch`.
- **Sources:**
  - `src/aead_bench.c`;
  - `src/spectre_v1_bench.c`, a copy of the project source (the icx builds use `-Wno-unknown-attributes
    -Wno-unused-function` because the GCC-only `noipa` attribute is ignored by icx);
  - build flags and versions in `build/spectre_obj/flags.txt` and `icx_version.txt`; binary hashes in
    `results/build_sha256.txt`;
  - BearSSL 0.6 in `third_party/dl/`.
- **Raw data** (append-only JSONL, every trial with mapping, affinity and cookie read-back, per-job output tails):
  - `raw/A.jsonl`, `raw/D.jsonl`, `raw/B_screen_upgrade.jsonl`, `raw/C_screen_upgrade.jsonl`, `raw/confirm.jsonl`,
    `raw/calibration.jsonl`, `raw/hwgen/*.out`.
- **Validation records:** `results/build_validation.json`, `results/validation_upgrade.txt`,
  `results/validation_ookay.txt`.
- **Logs:** `logs/` (hardware ledger, host-gate samples, run logs).
- **Reproduce the analysis:**
  ```
  cd scripts
  V=/gpfs_common/share04/ece592f26/hlee58/venv-xl/bin/python
  $V analyze_A.py && $V analyze_D.py && $V analyze_screens.py upgrade
  $V confirm.py analyze && $V make_tables.py && $V figures.py && $V fill_report.py   # REPORT.md = docs/REPORT_template.md + results/tables.md
  ```
- **Reproduce the measurements** (controller on the Hazel login node, all execution on the lab hosts):
  `camp.py run A`; `screen.py B|C --host upgrade`; `camp.py run D`; `camp.py run confirm --reps 6`.

### Unfinished or not done
- SMT co-run experiments on a non-Skylake microarchitecture: no authorized SMT machine was available. The Hazel
  results are solo only.
- SLH and LFENCE builds in batch experiments (eliminated by the registered screen rule).
- Two-thread crypto concurrency in batches (the job structure would change).
- Optional §7 components (NUMA/LLC-domain placement, phase-aware scheduling): not attempted. Ookay and Upgrade have a
  single LLC domain, and the brief placed these last.
