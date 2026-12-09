# Corrections to the expansion-campaign report (`expansion_campaign/REPORT.md`, 2026-12-07/08)

The original report is preserved unchanged. Every item below was re-derived from the raw JSONL or result JSON on
2026-12-08 (code: `final_campaign/scripts/verify_expansion.py`).

## 1. Experiment D size: reporting mistake
- **Claimed:** "3 app × 3 crypto × 6 OS × 3 environments = 162 configurations, × 3 repetitions = 1,458 valid
  repetitions" (§B.4, §0 item 5).
- **Raw data (`raw/D.jsonl`):** 486 records, all valid. 162 cells (54 per environment), each with exactly 3
  repetitions.
- **Correct:** 162 configurations × 3 repetitions = **486** valid repetitions. The error multiplied by the 3
  environments twice.
- There is no undocumented dimension. All D analyses used the 486 records; only the count in the text was wrong.

## 2. "Gap to the optimum" versus "runtime reduction"
The report used two quantities:
- **Improvement over baseline (runtime reduction)** = 1 − t / t_baseline. This is the "+x %" in Tables A1 and D1.
- **Gap to the joint optimum** = t / t_joint − 1. This is how much slower a method's choice is than the joint choice.

Sentences such as "joint optimization beats independent tuning by 21.6–24.1 %" quote **gaps**. As runtime
reductions (1 − t_joint / t_independent), the same comparisons are:

| landscape | gap (independent slower than joint) | runtime reduction of joint vs. independent |
|---|---|---|
| W1 | 5.2 % | 4.9 % |
| MEM (A) | 1.5 % | 1.5 % |
| CMP | 24.1 % | 19.5 % |
| CRY | 9.6 % | 8.7 % |
| DOM | 21.6 % | 17.8 % |
| D-MIX | 21.9 % | 17.9 % |
| D-CMP | 17.9 % | 15.2 % |
| D-MEM | 20.3 % | 16.9 % |

From now on every percentage is labelled as a gap or a reduction.

## 3. Percentages re-verified; these were wrong
| report statement | corrected value | source |
|---|---|---|
| "At the joint optimum … all jobs then finish within 0.2–0.8 s of each other" (§B.1) | **Wrong.** At the joint optimum the four NPB jobs finish within 0.5–1.2 s of each other (CRY 0.46, DOM 0.52, W1 0.76, CMP 0.92, MEM 1.23 s). P and C finish 1–3.8 s earlier. | A_summary jobs |
| D: the crypto strategy "moves P's time by only ±3 %, even when P and C share a core" (§B.4) | **Wrong.** Per cell, P's completion time changes by −8 % to +18 % between crypto levels (MIX −7.7 to +10.9 %, CMP −5.1 to +8.2 %, MEM −8.3 to +17.5 %). The makespan is unaffected because P is not critical in those cells. | raw/D.jsonl |
| D: "256 KiB is fastest, no-AVX 20–40 % slower inside the batch" | 256 KiB versus 16 KiB, C time per cell: −24 % to +30 % (faster in most cells, not all). No-AVX: +2 % to +62 %. | raw/D.jsonl |
| D: "C finishes after 1.7–3.1 s" | 1.45–3.09 s over all D cells | raw/D.jsonl |
| C screen: "the request size of a co-running OpenSSL service changes P's time by only 2–6 %" | 5.7 % for the LFENCE P (3.52 to 3.72 s) and **12 %** for the mask P (1.73 to 1.94 s) | screen_C_upgrade.json |
| D summary: "crypto … ≤ 0.2 % of variance (p ≥ 0.14)" | Already corrected in the final REPORT.md: the crypto main effect in D-MIX is significant (p = 0.004) but 0.03 % of SS (no-AVX 0.6 % slower on average). All crypto interactions have p ≥ 0.15. | D_summary.json |

These were re-checked and are correct:
- the A-scenario gaps and improvements;
- the ANOVA shares and noise ratios;
- the B solo times and SMT slowdowns. GCC versus icx mask with a busy sibling: 33–44 % apart; solo 8 % apart.
- the C solo times and ratios: no-AVX +62 % solo; 1 KiB 2.3×; 256 KiB −8 %; two-thread gains 10 / 8 / 17 %;
- the HW tables;
- the confirmation numbers;
- the W1 replication (r = 0.9987).

## 4. Standalone hardware generalization versus system-level generalization
- §B.5 and §0 item 6 report **solo** costs on Zen 4, Ice Lake-SP and Sapphire Rapids (Hazel has no SMT). They show
  that the inputs to the cross-layer trade-off (LFENCE/mask cost ratio 2.7–4.2×; the AES-GCM library ranking) differ
  across microarchitectures.
- They do **not** show that the cross-layer interaction (mitigation × SMT placement) or any joint optimum generalizes
  to those CPUs. No batch or SMT experiment ran on a non-Skylake-family machine.
- "The mitigation and crypto rankings that drive the cross-layer choices are therefore microarchitecture-dependent"
  should read: "the solo cost rankings are microarchitecture-dependent; whether the system-level optima change was
  not tested".

## 5. Measured behaviour versus explanations inferred without hardware counters
perf is denied on both lab hosts, so every mechanism below is an inference from per-job times. These statements were
written as findings and should carry the label [hypothesis]:
- "The stitched AES-NI + AVX kernel already saturates the core" (reason for no 2-thread SMT gain). The measured part
  is that the gain is 0.7 %.
- "1 KiB requests cost 2.3× more … (per-request setup)". The measured part is 2.3×; the attribution to per-request
  setup is inferred.
- "Core scheduling … wins because the batch has more jobs than cores, and static placements force fixed pairs". The
  measured part is that coresched is in the optimum set.
- "Memory-bound co-runners set a makespan floor that placement cannot remove". The measured part is that the critical
  job at the A-MEM optimum is G or M at about 5.6 s in every good configuration.
- "There, P's mitigation cost dominates every other effect" (A-MEM). The measured part is that the app share is 91 %.

Already labelled [hypothesis] in the report, correctly: LFENCE frees issue slots; SLH dependency chains; the coresched
run-to-run variability mechanism.

## 6. Crypto-related interaction conclusions versus the statistics
- **C screen (Upgrade, pairwise):** implementation × co-runner interaction 1.4 % of SS, p = 3e-14, noise expectation
  0.04 %. This is a **statistically supported, small** interaction.
- **D (batch):**
  - crypto main effect significant only in MIX (p = 0.004, 0.03 % of SS);
  - app × crypto p = 0.28–0.91;
  - crypto × OS p = 0.15–0.28;
  - three-way p ≥ 0.65.
  - Conclusion: there is **no supported crypto interaction at batch level**. It is "not detected", not "shown absent":
    the D design had 3 repetitions, and the residual-noise expectation for these terms was 0.01–0.25 % of SS.
- Conclusion E.3 ("no meaningful additional optimization opportunity") holds **for batches where the crypto job is
  not critical**. The follow-up Experiment A of the final campaign tests the critical case.

## 7. Request-size changes do not preserve application-level functionality
- `aead_bench` encrypts the same number of plaintext bytes at every request size, but splits them into MiB/REQ
  messages, each with its own nonce and 16-byte tag. 8 GiB is 524,288 messages at 16 KiB and 32,768 at 256 KiB.
- The order-independent digest is over (message index, tag). It is equal across implementations and thread counts
  **at the same request size**, and differs across request sizes by construction.
- Therefore:
  - The cryptographic work in AES blocks is equal. The GHASH and finalization work, the number of authenticated
    messages, and the integrity granularity are not.
  - 256 KiB messages exceed the TLS record limit (16 KiB plaintext). A TLS-like service cannot use them.
  - The source comment "Useful work is identical for every (impl, REQ, THREADS)" and the report's "request batching"
    alternative overstate equivalence. Request size is a property of the application protocol, not a free
    optimization variable.
- **Consequence for D:** the D optimum in MIX and MEM used ossl@262144. Restricted to semantically equivalent levels
  (ossl@16384 and noavx@16384), the D conclusions do not change:
  - the crypto terms stay null;
  - the restricted joint optimum is within the bootstrap noise of the reported one:
    - D-MIX: icx_mask / ossl@16384 / coresched, 4.713 s versus 4.678 s (+0.7 %);
    - D-CMP: unchanged;
    - D-MEM: gcc_mixed / noavx@16384 / coresched, 5.845 s versus 5.784 s (+1.1 %).
- In the final campaign, request size is a scenario property (16 KiB versus 1 KiB requests), and the crypto layer
  varies only the implementation and the concurrency.

## 8. Other wording
- §0 item 3, "OS-first … 1.5–24 % short": these are gaps.
- §C, "2.6–27.9 % of explained variance, 27–420× the noise expectation": the upper end (420×) comes from D-MIX, whose
  noise expectation is the smallest (0.03 %). The ratios are sensitive to that small denominator; the shares are the
  more robust quantity.
- §A.1 hardware time: the Hazel job durations were not re-verified.

## 9. The D-MEM independent and OS-first gaps rest on a selection tie (found 2026-12-08)
- **What the report says.** Independent and OS-first optimization fall 20.3 % short in D-MEM, and the fresh
  confirmation reproduces this (20.4 % [17.2, 23.1]).
- **What is right.** The configuration they select (gcc_mixed / ossl@16384 / pl11, 6.958 s) really is about 20 % slower
  than the joint optimum. The fresh confirmation measured that configuration, so the performance difference is
  confirmed.
- **What needs qualifying.** Whether independent tuning picks that configuration comes down to a near-tie in its OS step.
  At the reference point (gcc_lfence / ossl@16384), pl11 has a landscape mean of 6.973 s and coresched 6.977 s.
  Selection uses the observed median, which happens to favour pl11. Had the tie broken the other way, independent and
  OS-first tuning would have chosen coresched and finished within about 1 % of the joint optimum. That is exactly what
  happens on the restricted D-MEM landscape used in final-campaign Experiment C (36 cells): independent tuning picks
  icx_mask / ossl@16384 / coresched, a 0.9 % gap.
- **Corrected statement.** The landscape bootstrap interval [0.0, 24.3] already showed this. D-MEM should be described
  as "large gap for the configuration selected, but the selection is fragile". It is not robust evidence that
  independent tuning fails in D-MEM. CMP, DOM and D-MIX do not have this problem: their independent selections are not
  near-ties (bootstrap intervals exclude 0).
