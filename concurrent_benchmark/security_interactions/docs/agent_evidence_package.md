# Evidence package (verbatim excerpts of the project's reports as of 2026-11-29, before the new study)

## Performance and security summary (SECURITY_VALIDATION_REPORT.md section 0)
## 0. Summary table: performance and security evidence for the five configurations

There is no combined security score. Each property is reported separately.

| | reference | independent | sequential (app-first) | joint optimum | joint alternative |
|---|---|---|---|---|---|
| configuration | p00 / AES-NI / pl 8 | p15 / AES-NI / pl 8 | p15 / AES-NI / pl 6 | p07 / AES-NI / pl 11 | p11 / AES-NI / pl 11 |
| makespan, earlier confirmation block (6 reps) [measured] | 6.320 s | 5.672 s | 4.858 s | 4.736 s | 4.740 s |
| makespan, new run with isolation monitor (6 reps) [measured] | 6.386 s | 5.709 s | 4.849 s | 4.749 s | 4.755 s |
| improvement vs reference (new run) | — | 10.6 % | 24.1 % | 25.6 % | 25.5 % |
| gap to joint optimum (new run) | 34.5 % | 20.2 % | 2.1 % | 0 | 0.1 % |
| **S1 Spectre-V1**, published Haunted artifact and GitHub HEAD (unmodified) [formal] | unresolved (LFENCE unsupported) | **verified within model** | **verified within model** | unresolved (site 3 is LFENCE) | unresolved (site 2 is LFENCE) |
| **S1**, HEAD with a one-line LFENCE decoder patch [formal, patched tool] | verified within model | verified within model | verified within model | verified within model | verified within model |
| S1 on the actual x86-64 performance binaries | unresolved (the tool decodes x86-32 only) | same | same | same | same |
| **S2** AES path identity (ptrace single-step, Ookay) [measured] | AES-NI executes; no T-table calls | same | same | same | same |
| **S2** dudect, key class test, 3 runs × ≤5 M [empirical] | 0/3 detect (max \|t\| 2.46) | 0/3 (2.72) | 0/3 (2.71) | 0/3 (3.07) | 0/3 (3.34) |
| **S2** dudect, plaintext class test [empirical] | 0/3 (3.42) | 0/3 (4.50) | 0/3 (1.82) | 0/3 (1.91) | 0/3 (2.12) |
| **S3** isolation: planned-policy violations / affinity read-back failures / runtime monitor affinity and cross-domain violations [measured] | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 | 0 / 0 / 0 / 0 |
| main limitation | S1 relies on the patched tool | — | — | S1 relies on the patched tool | S1 relies on the patched tool |

Every configuration shares one empirical finding, shown in the AES-NI **isolated** condition (§2.4). dudect
detects a plaintext-dependent timing difference in the AES-NI GCM call itself. The pre-registered verdict is 3/3
runs detecting. At 30 M measurements |t| reaches 30–42. The class means differ by under 1 TSC tick out of about
3,330.

**Best configuration under the strengthened requirements.** S2 must hold, which rules out vpaes because it calls
T-table AES. S3 must hold, which every configuration measured here satisfies.
- **Strict evidence (unmodified tools only):** S1 is verified only for p_cfg 15. The best fully supported
  configuration is **p15 / AES-NI / pl 6**. It is identical to the sequential optimum. Oracle makespan is 4.798 s,
  1.5 % above the joint optimum; in the new run it measured 4.849 s, 2.1 % above. The joint optima p07 and p11
  are **unresolved, not violated**.
- **Patched decoder evidence:** all 16 p_cfg settings are verified within the model, so the joint optimum
  p07/p11 / AES-NI / pl 11 stands.

## AES timing evidence (SECURITY_VALIDATION_REPORT.md sections 2.3-2.5)
### 2.3 Protocol (pre-registered)
- **Operation.** `gcm()` is copied verbatim from the benchmark: AES-128-GCM, 64 B message, fresh EVP context
  per call.
- **Classes.**
  - `key` test: fixed vs random synthetic key.
  - `pt` test: fixed vs random plaintext.
  - All inputs are synthetic, from `/dev/urandom` or splitmix64.
- **Measurement.** dudect's rdtsc plus 100 cropping percentiles plus a second-order test, in batches of 100 k.
- **Budget and stopping.** At most 5 M measurements per run; stop early at max |t| > 10.
- **Verdicts.**
  - per condition: ≥2/3 runs detecting = leakage detected; 1/3 = inconclusive; 0/3 = no leakage detected.
- **Placement.** dudect replaces job C on its assigned logical CPU. The other five jobs run in loop mode in the
  configuration's placement, under the isolation monitor.
- Driver: `scripts/dudect_campaign.py`. Analysis: `scripts/analyze_dudect.py`.

### 2.4 Results [empirical]
From `results/processed/dudect_summary.md`. CV is the median coefficient of variation of the cropped timing per
class.

| condition | test | runs detecting | verdict | max \|t\| over 3 runs | measurements / run (median) | mean time (TSC ticks) | CV % |
|---|---|---|---|---|---|---|---|
| AES-NI isolated | key | 0/3 | no leakage detected | 2.61 | 5.10 M | 3,334 | 41 |
| AES-NI isolated | pt | **3/3** | **leakage detected** | 10.08 | 3.00 M | 3,368 | 45 |
| reference p00/pl8 | key / pt | 0/3 / 0/3 | no leakage detected | 2.46 / 3.42 | 5.10 M | 3,748 | 33 / 37 |
| independent p15/pl8 | key / pt | 0/3 / 0/3 | no leakage detected | 2.72 / 4.50 | 5.10 M | 3,727 | 38 / 32 |
| sequential p15/pl6 | key / pt | 0/3 / 0/3 | no leakage detected | 2.71 / 1.82 | 5.10 M | 5,931 | 25 / 21 |
| joint p07/pl11 | key / pt | 0/3 / 0/3 | no leakage detected | 3.07 / 1.91 | 5.10 M | 5,910 | 22 / 48 |
| joint alt p11/pl11 | key / pt | 0/3 / 0/3 | no leakage detected | 3.34 / 2.12 | 5.10 M | 5,900 | 16 / 22 |
| vpaes isolated | key | **3/3** | **leakage detected** | 15.63 | 0.10 M (first batch) | 5,205 | 37 |
| vpaes isolated | pt | 2/3 | leakage detected | 10.23 | 4.30 M | 5,191 | 35 |
| vpaes in joint placement p07/pl11 | key | **3/3** | **leakage detected** | 11.23 | 1.50 M | 9,508 | 13 |
| vpaes in joint placement p07/pl11 | pt | 0/3 | no leakage detected | 2.98 | 5.10 M | 9,495 | 16 |
| harness positive control | leaky | 3/3 | leakage detected | 311.6 | 0.10 M | 3,678 | 43 |

Runtime monitor in all 51 runs: 0 cross-domain co-running, 0 affinity violations.

**Post-hoc follow-up** (not pre-registered; `scripts/dudect_posthoc.py`). This used 30 M measurements with no
early stop, AES-NI isolated, in `results/raw/dudect_ookay/posthoc_nostop.jsonl`.

| test | run 1 | run 2 | run 3 | max \|τ\| | class mean difference |
|---|---|---|---|---|---|
| pt (fixed vs random plaintext) | \|t\| = 30.4 | 42.1 | 34.1 | 0.006–0.008 | 0.2–0.8 ticks of ~3,330 |
| key (fixed vs random key) | 1.71 | 2.31 | 1.60 | ≤ 0.0004 | — |
| null control (both classes from the same random distribution) | 2.20 | 1.95 | 2.91 | ≤ 0.0005 | — |

- The plaintext effect grows with the number of measurements, as a real but small effect does. It appears only in
  the high cropping percentiles (test indices 79–81), not in the uncropped t (0.4–1.7) or the second-order test
  (< 1).
- The null control stays below 3. So the plaintext effect is not an artifact of how the harness prepares the two
  classes.

### 2.5 Interpretation
- **[empirical]** AES-NI shows **no key-dependent timing at a detectable level** in any of the 6 AES-NI conditions,
  using up to 5 M measurements per run (30 M for the isolated follow-up).
- **[empirical, negative]** The AES-NI GCM call **has a detectable plaintext-dependent timing difference** when run
  isolated. The effect is tiny: |τ| < 0.01, below 1 tick in the mean.
  - Its mechanism is unknown. **[hypothesis]** It sits in the non-AES part of the EVP/GCM path (buffer copy or
    GHASH tail handling) or in microarchitectural data-dependence; we have not tested this.
  - It is a property of the operation, not of any configuration: every configuration uses the same AES-NI path.
    It therefore does not change the ranking between configurations.
  - Under co-running it is not detected within 5 M measurements. **[hypothesis]** The higher mean time and
    co-runner noise lower the test's power. This does **not** show that co-running removes the leak.
- **[empirical, negative]** vpaes as configured leaks the key class, in agreement with the T-table calls in §2.1.
- **Not claimed.** "No leakage detected" is never read as constant-time. dudect measures only end-to-end
  timing of one call in our harness. It does not cover cache-line access patterns seen by a co-located
  attacker, or power and EM channels.


## Isolation evidence (SECURITY_VALIDATION_REPORT.md section 3.5)
### 3.5 Limits [limitation]
- The policy covers **our own processes only**. Other users' processes are not monitored, by design.
  Ookay is not exclusively allocated, so a foreign process could run on any sibling.
- A 20 ms sampling monitor can miss migrations shorter than the sampling period. The affinity mask is enforced by
  the kernel, which bounds what such a migration can do, but the monitor does not prove the absence of transient
  co-scheduling.
- Isolation of physical cores does not address shared L3, memory bandwidth, DRAM row buffers or the
  interconnect. No system-wide isolation and no protection against all microarchitectural channels is claimed.

