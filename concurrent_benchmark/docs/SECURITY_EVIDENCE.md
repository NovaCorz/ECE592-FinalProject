# Security evidence: what is checked, and at what strength

Three levels are kept separate throughout: **structural/compliance checks** (the configuration is what
it claims to be), **empirical security evidence** (an attack/leakage experiment), and **established
guarantees** (proof or vendor-documented property). This project produced no empirical leakage evidence
(no attacks were run, by design) and proves nothing; it relies on established mitigation patterns and
verifies that they are the ones actually deployed.

| Req. | Requirement | Check performed | Strength | Status |
|---|---|---|---|---|
| S1 | every Spectre-V1 site protected by LFENCE or CMP/SBB index mask | `build_spectre.py`: for all 85 binaries, marker strictly between bounds branch and protected load, no foreign marker; `run_workload` instruction-identical across configs; `--check` functional suite (all valid indices + boundary/`SIZE_MAX` invalid indices) | structural | pass for cfg 0–15 of every variant, on Hazel GCC 11.5 and lab GCC 12.3/13.3 builds |
| S1′ | LFENCE vs masking are *equivalent* in security | none | — | **not established.** Both are vendor-documented Spectre-V1 patterns (Intel guidance; Linux `array_index_nospec`), but their equivalence for this code under every µarch is not shown. Masking with CMP/SBB relies on no value speculation of the flags result; LFENCE relies on dispatch serialization (AMD: requires LFENCE-serializing MSR default, which Linux sets). |
| S2 | AES path is constant-time (AES-NI/VAES or vpaes), never table-based | NIST GCM KAT before timing; identical output digest across paths; on Hazel `perf record` + disassembly of hot regions (`results/raw/aes_identity/`): default = `vaesenc %zmm` (VAES-512), `aesni_noavx512` = `vaesenc %xmm` + `vpclmullqhqdq`, `vpaes` = SSE xmm code in a separate region (no `pshufb` seen in the sampled window: consistent, not conclusive). Negative control (AES-NI+SSSE3 masked) executes `AES_encrypt` + scalar xor/rol code, showing the check detects the forbidden path | structural/dynamic identity on Hazel | pass on Hazel (OpenSSL 3.5.1). **Lab hosts (OpenSSL 3.0.x): path identity not observed (perf denied)** → recorded as *insufficient evidence* for path identity; KAT/digest and throughput (AES-NI 32 Gb/s vs vpaes 4.5 Gb/s, Ookay) are consistent with the intended paths |
| S3 | jobs of different trust domains never share a physical core (SMT) / an L3 domain (Hazel CCX policy) | worker: sysfs sibling and L3 maps of the actual allocation; policy check before launch; `/proc/<pid>/status` affinity read-back of every launched process; `affinity_ok`, `violations` stored per trial | compliance among our own processes | 0 violations, 0 affinity mismatches in all campaigns. Does **not** establish isolation from other users' processes (no exclusive allocation; Upgrade CPUs 2–5 were outside our cpuset and possibly in use) or confidentiality against any attacker |
| C | correctness | NPB `Verification = SUCCESSFUL`, AES KAT, Spectre `--check` + output checksum, exit status | functional | all accepted trials pass; failing trials are retained and excluded (e.g. `calib_*` v1 perf-path bug, static OpenMP NPB segfaults during lab bring-up) |

The optimizers (LLM or conventional) cannot alter S1–S3: the controller accepts only p_cfg ∈ 0..15,
aes ∈ {aesni, vpaes}, and placements whose domains it assigns itself from the fixed job table.

## Correction (2026-11-28): the `vpaes` setting is NOT a constant-time-only path (S2 violated)
The S2 row above ("vpaes = SSE xmm code ... consistent, not conclusive") is **superseded**.

**Method.** A ptrace single-step trace of one `gcm()` call in our own child process (`src/dudect_gcm.c identify`).
It counts executed AES-NI, PCLMUL and PSHUFB instructions and calls to the exported entry points of OpenSSL's
table-based AES (`AES_encrypt`, `AES_set_encrypt_key`). Raw output:
- `results/raw/dudect_ookay/identify_v2.txt` (Ookay, OpenSSL 3.0.13);
- `results/raw/dudect_hazel/identify_*` (Genoa and Sapphire Rapids, OpenSSL 3.5.1).

**Result.** On all three platforms, with `OPENSSL_ia32cap=~0x200000000000000` (AES-NI masked):
- each GCM message calls `AES_set_encrypt_key` once (T-table key expansion);
- `AES_encrypt` is called 2× per 16 KiB message and 6× per 64-byte message;
- the bulk of a 16 KiB message runs through an SSSE3 path (11,345 `pshufb`).

The AES-NI setting never calls either table entry point.

**Consequences.**
- All 192 `vpaes` configurations of the 384-config space violate S2 as stated ("never table-based").
- None of the reference, independent, sequential or joint-optimum configurations uses `vpaes`. Their S2 status
  (AES-NI executed, no table calls) is *established by executed-instruction tracing*, which is stronger than the
  earlier dispatch-only argument.

See SECURITY_VALIDATION_REPORT.md §2.
