# Experiment D: registered design (2026-12-07 16:58 EST, after the B/C screens, before any D measurement)

## Elimination (rule from PROTOCOL.md, applied to raw screen results on Upgrade)
The rule: drop an alternative if it is ≥ 10 % slower than the best in every co-run condition and its
sibling-vs-other-core preference matches the best one's. All builds and implementations prefer the other core, so the
second clause never saves an alternative.

**Application layer.**

| build | screen result | decision |
|---|---|---|
| icx_mask | fastest in every condition | survives |
| gcc13 cfg07 | 11–20 % slower when sharing a core; within 10 % on a separate core | survives |
| gcc13 cfg15 (GCC mask) | 37–44 % slower when sharing a core | dominated |
| gcc13 cfg00 | 2.7–2.9× slower | dominated |
| icx_lfence | 2.7–2.9× slower | dominated |
| icx_slh | 2.2–2.4× slower | dominated |
| icx_slhlf | 8–9× slower | dominated |

- **Limitation of the rule.** It judges only the mitigated job's own time. SLH's distinct SMT profile (smallest own
  penalty, ×1.06–1.09, and a large penalty on its sibling) is reported from the screen but not carried into D.
- The conservative all-LFENCE GCC build `gcc_lfence` (cfg00) is kept as the **baseline level** a0, as in A.

**Crypto layer.**

| alternative | screen result | decision |
|---|---|---|
| OpenSSL default @ 16 KiB | fastest everywhere | survives; baseline level c0 (the existing service configuration) |
| OpenSSL default @ 256 KiB | about 8 % faster than @ 16 KiB solo | survives (batching strategy) |
| OpenSSL no-AVX | within 10 % of OpenSSL with mask-P or mg.A on the sibling; much lower SMT penalty | survives |
| OpenSSL @ 1 KiB | about 2.3× slower | dominated |
| IPP-Crypto 2025.3 | 40–100 % slower everywhere | dominated on this microarchitecture (fastest on the AVX-512/VAES Hazel CPUs, solo) |
| BearSSL x86ni | 40–100 % slower everywhere | dominated |
| BearSSL ct64 | about 12× slower | dominated |

- Concurrency with 2 threads is not carried into D. The job structure (one CPU per job in pinned placements) would
  change. It is reported from the screen.

## Design (Ookay)
| item | definition |
|---|---|
| app | gcc_lfence (a0), gcc_mixed (cfg07), icx_mask; P = 600M iterations |
| crypto | C = AES-128-GCM, 8 GiB; levels ossl@16384 (c0), ossl@262144, ossl_noavx@16384 |
| OS | part2 (o0); pl00 P+C\|E+M\|I+G; pl01 P+E\|C+M\|I+G; pl02 P+M\|C+E\|I+G; pl11 P\|C\|E+M\|I+G; coresched |
| environments (A-domain E, M \| B-domain I, G) | MIX = ep.A, mg.A×3 \| is.A×3, cg.A×3; CMP = ep.A, bt.W×2 \| bt.W×2, ep.A; MEM = mg.A×3, ft.A×2 \| is.A×3, cg.A×3 (P is the L1 variant in D) |

- 3 × 3 × 6 × 3 = 162 configurations × 3 repetitions, random order within each environment, plus a second pass for
  repetitions discarded by the host gate.
- Methods (PROTOCOL.md):
  - baseline (a0, c0, o0);
  - independent;
  - all 6 sequential orders;
  - the 3 pairwise-joint methods (third layer at baseline);
  - full joint.
- Bootstrap gaps; 3-way type-I ANOVA with F-tests and noise expectations.

## Deployment check before D
- The campaign binaries are copied to Ookay. `gcc13_L1_*` must be byte-identical to Ookay's own build
  (sha256 compared).
- `--check` is run for every Spectre build, and the KAT plus digest for every crypto level. Results go to
  `results/validation_ookay.txt`.
