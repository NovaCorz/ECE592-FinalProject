# Incidents (extended experiment)

## 2026-12-05 ~04:40 EST: accidental execution of a non-approved AES path (own benchmark, test data)
- What: a manual sanity loop on Ookay (`for s in "" "~0x1000000000000000"; do OPENSSL_ia32cap=$s ... crypto_bench gcm 256`)
  set `OPENSSL_ia32cap` to the EMPTY string in its first iteration. OpenSSL treats an empty value as capability
  vector 0, so AES-NI was disabled and the generic table-based AES path ran (1.99 s for 256 MiB, 1.0 Gbps, against
  ~0.09-0.12 s with AES-NI). The same happened for one `chacha` line (generic C path, 4.2 Gbps; ChaCha20 has no
  table lookups).
- Scope: one 2-second run of our own benchmark, pinned to cpu0, fixed public test key/data, no co-runner, no
  measurement or attack. Nothing was recorded as an experimental result.
- Cause: shell loop, not the experiment code. `xworker.py` removes the variable (`env.pop`) for default dispatch and
  never sets it to an empty value.
- Relevance: an empty/garbled OPENSSL_ia32cap silently selects the T-table path with correct KAT output: a real
  configuration hazard. S2 path-identity evidence (not KAT) is what detects it.
