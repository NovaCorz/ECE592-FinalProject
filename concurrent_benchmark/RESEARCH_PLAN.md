# Research plan: cross-layer performance–security co-optimization

## Questions
RQ1–RQ6 as stated in the project brief. The governing rule: establish experimentally whether
cross-layer interactions exist and matter **before** relying on an agent to exploit them.

## Layers studied
| Layer | Mechanism | Choices | Approved set / requirement |
|---|---|---|---|
| A1 application | Spectre-V1 bounds-check protection, 4 sites (from `../SpectrePoC`) | per site LFENCE or CMP/SBB index mask (16 configs) | every site protected; unprotected (cfg −1) is a timing reference only |
| A2 application | AES-128-GCM implementation (OpenSSL dispatch, `OPENSSL_ia32cap`) | AES-NI, VAES/AVX-512 (Hazel), SSSE3 `vpaes` | constant-time paths only; table-based AES excluded |
| B OS placement | user-level CPU affinity under a trust-domain policy | which same-domain jobs share an SMT core (lab hosts) or an L3 domain/CCX (Hazel) | cross-domain jobs never share a physical core (SMT policy) / an L3 domain (LLC policy) |

## Key environment finding (changes the plan)
All Hazel node types (Sapphire Rapids, Ice Lake 8358, Genoa, Turin) run with SMT **disabled in
firmware** (`/sys/devices/system/cpu/smt/control = notsupported`, one thread per core; probe jobs
2126864–2126867). SMT-sibling placement is therefore impossible on Hazel. The plan splits:
- **Hazel (Genoa, Turin):** Layer B = L3-domain (CCX, 8 cores / 32 MiB) trust isolation. User-mode
  PMU available (`perf_event_paranoid=2`) incl. Zen fill-source and MAB-occupancy events.
- **ECE lab Ookay (i7-7700, 4C/8T) and Upgrade (i7-8700, our cpuset holds 2 full cores):** Layer B =
  SMT-sibling placement. Timing only (`perf_event_paranoid=4`). User confirmed no reservation needed.

## Phases and status
| Phase | Content | Status |
|---|---|---|
| A feasibility | 2×(2–3)×2 factorials: mitigation × placement × table variant × partner | done: Hazel (Genoa, Turin), SMT on Ookay and Upgrade |
| B other combinations | AES implementation × SMT placement (partner role in SMT factorial) | done (lab) |
| C characterization | Zen counters (MLP, fill source) + pre-registered flip test (`docs/PREDICTIONS.md`) | done; P1b falsified |
| D problem | 384-config SMT problem on Ookay (`scripts/problem.py`) | defined |
| E agent | `scripts/agent.py`: generic vs cross-layer modes, Claude/Codex adapters | done |
| F baselines | `scripts/baselines.py`: independent, sequential ×2, coordinate, random, greedy, interaction-aware Bayesian linear model | done |
| oracle | `scripts/oracle.py` exhaustive 384 × 2 reps | done |
| G multi-LLM | Claude Opus 5.5 / Sonnet 5.5 (claude CLI), Codex CLI | done (see EXPERIMENT_REPORT §5, §8) |
| H cross-µarch | Genoa vs Turin (LLC), Kaby Lake vs Coffee Lake (SMT) | done |
| Exp 1 Spectre verification | BINSEC/Haunted on 32-bit recompilation; artifact, HEAD, HEAD+LFENCE patch | done: cfg15 verified (unmodified tools); all 16 with patched decoder; x86-64 binaries unresolved |
| Exp 2 AES timing | dudect, 8 conditions × {key, pt} × 3; identity by ptrace | done: vpaes calls T-table AES (S2 violated); AES-NI pt effect detected when isolated |
| Exp 3 isolation | independent checker, runtime monitor, live fault injection, audit | done: 0 violations outside deliberate injections |
| Exp 4 configurations | 5 configs × 6 reps with monitor | done |
| Exp 5 info-matched baselines | critical-path, per-job model, LLM blind, LLM makespan-only | done (W1) |
| Exp 6 W2 workload | pre-registered NPB SP/BT/LU/FT, oracle, 8 methods, confirmation | done |

## Protocol rules
Fixed work per job; every job verifies its own output; every launched process's affinity is read back
from `/proc`; trust-domain policy checked independently of any optimizer; predictions logged before
execution; trials randomized and rotated across physical cores/CCXs; raw JSONL preserved, failed runs
kept and labeled (e.g. `results/raw/calib_*/INVALID.txt`). Equal budgets: 24 hardware requests per
method (diagnostics count). Oracle results are never shown to online methods.

## Addendum (2026-11-29): cross-layer security investigation
Done in `security_interactions/`:
- matched-budget AES-NI timing under 7 placements;
- harness controls;
- agent security-reasoning comparison.
The plan above is unchanged; results are in `security_interactions/CROSS_LAYER_SECURITY_REPORT.md`.

