# Related work and novelty

Verification status: each entry below was located on 2026-11-27 via web search (arXiv / ACM / USENIX
listings). "Verified" means the paper exists and its abstract-level methodology was read; full texts
were not read unless stated. Claims about what prior work does *not* do are limited to what the
abstracts and listings show.

## 1. Agentic / LLM systems for microarchitectural security

| Work | What it actually does | Relation to this project |
|---|---|---|
| **uGen** (Dipta, Tiemann, Marin, Eisenbarth, Gulmezoglu; arXiv 2605.15503) | RAG + multi-agent LLM framework that *generates microarchitectural attack PoCs*; profiles where LLMs misplace attack primitives (GPT-4o, Claude Sonnet 4, Qwen3-Coder). | Offensive code generation. We do no attack generation; we optimize defensive configurations under fixed security constraints. |
| **ProcReverser** (Lyu et al.; arXiv 2611.20827) | Five-role multi-agent system for *black-box microarchitectural reverse engineering* of RISC-V cores (XuanTie C910, SiFive P550); turns property questions into experiments using hardware feedback. | Closest in "agent designs hardware experiments from measurements". Its goal is property discovery; ours is performance optimization across two security layers, with diagnostic experiments in service of that. |
| **µLAM** (ACM, 2025; DOI 10.1145/3676536.3676838) | GPT-3.5 assistant that detects/mitigates microarchitectural attacks at run time from HPC data and system specs. | Uses HPCs + LLM for security, but for attack detection, not cross-layer performance co-optimization. |
| **PRLBridge** (Li, Li, Fang; ACM TOSEM 2026, DOI 10.1145/3817605) | Legality-aware compiler↔LLM interface; the LLM proposes DNN-compiler schedule transformations in a constrained grammar, and the compiler checks legality, to obfuscate DNNs against reverse engineering. | Design pattern we share: the LLM proposes, an independent checker enforces legality. Ours enforces trust-domain placement + approved-mitigation sets instead of compiler legality. |

## 2. LLM-guided systems optimization with hardware feedback

| Work | What it actually does | Relation |
|---|---|---|
| **SchedCP / sched-agent** (arXiv 2509.01245, MLforSystems 2025) | MCP control plane + multi-agent LLM system that writes and deploys sched_ext eBPF Linux schedulers, with an Execution Verifier; reports up to 1.79x on kernel compile. | OS-layer only, needs root/sched_ext. Not security-constrained. We operate unprivileged (CPU affinity) and co-optimize with an application-layer defense. |
| **Reasoning Compiler** (Tang et al., NeurIPS 2025, arXiv 2506.01374) | LLM-proposed transformations inside MCTS for tensor-program compilation; claims sample-efficiency gains over TVM evolutionary search via "context-aware synergistic transformations". | Motivates our question of whether LLM context helps find *interacting* decisions. Single layer, no security constraints. |
| OpenTuner; Meta LLM Compiler (cited in the prior `secure_scheduling` study) | Measured-evaluator autotuning; LLM for compiler optimization. | Conventional/LLM search baselines. |

## 3. SMT security and contention

| Work | Finding | Relation |
|---|---|---|
| **SecSMT** (Taram, Ren, Venkat, Tullsen; USENIX Security 2022) | Comprehensive analysis of contention-based leakage in SMT pipelines; finds new high-bandwidth channels; shows secure SMT can retain much of SMT's performance. | Motivates trust-domain SMT isolation as a policy. Hardware-design focus; it does not study how *application-level* mitigations change the cost of SMT co-scheduling. |
| PortSmash ("Port Contention for Fun and Profit", ePrint 2018/1060); SMoTherSpectre (arXiv 1903.01843) | Port contention between SMT siblings leaks secrets; SMoTherSpectre combines it with speculation. | Justifies same-domain-only SMT sharing. |
| Milburn et al., "You Cannot Always Win the Race" (arXiv 2203.04277) | SMT sibling workloads widen the speculation window of the LFENCE/JMP (BTI) mitigation. | A security interaction between SMT and an LFENCE-based mitigation; ours is the *performance* interaction for Spectre-V1 LFENCE vs masking. |
| **SMTcheck** | **Not found.** Searches for this name (SMT safety, SMT side channels, solver-based checking) returned no matching paper. Treated as unverified; not cited as prior work. | — |
| Linux core scheduling (kernel docs) | Trust groups ("cookies") restrict SMT co-residency to mutually trusting tasks. | Our Layer B policy is a user-space affinity approximation of this. |

## 4. Spectre mitigation cost and targeted mitigation

| Work | Finding | Relation |
|---|---|---|
| **Beyond Over-Protection** (arXiv 2312.09770) | Extends Scam-V to check Spectre-PHT vulnerability and tunes SLH hardening per microarchitecture; some LLVM hardening is unnecessary on some Arm cores. | Platform-aware mitigation selection; single layer, and decides *whether* to protect. We keep protection fixed (every site protected by an approved pattern) and choose *which* pattern, jointly with placement. |
| Serberus (arXiv 2309.05174) | Layered mitigations (SLH+retpoline+SSBD) have non-additive overheads. | Evidence that mitigation costs interact *within* the application/compiler layer. We study interaction *across* the application and OS-placement layers. |
| Kernel Spectre mitigations evaluation (arXiv 2411.18094); LVI/LFENCE overhead reports | LFENCE-heavy hardening is very expensive. | Background for the LFENCE vs masking trade-off. |

## 5. Interference-aware placement and LLC isolation

Symbiotic jobscheduling (Snavely & Tullsen, ASPLOS 2000) and Paragon (Delimitrou & Kozyrakis) show
that co-runner choice matters and can be learned from measurements. CacheBar, CATalyst and related
work isolate LLC between security domains (page coloring, Intel CAT), at some performance cost. We
found no work that measures how the choice among *approved application-level Spectre-V1 mitigations*
changes the optimal *trust-domain-constrained* SMT or LLC-domain placement.

## 6. Novelty statement (scoped)

Prior work optimizes or analyzes each layer separately: mitigation selection (Beyond Over-Protection,
the earlier SpectrePoC study), SMT/LLC isolation (SecSMT, core scheduling, CacheBar), and LLM-driven
OS tuning (SchedCP). Within the searches above we found no study that (a) measures the
interaction between Spectre-V1 mitigation choice (LFENCE vs index masking) and trust-domain-constrained
placement on real hardware, (b) tests whether that interaction makes independent or sequential
optimization suboptimal, or (c) evaluates an LLM agent that forms and tests explicit cross-layer
interaction hypotheses against conventional interaction-aware optimizers under equal hardware budgets.
Using an LLM is not itself claimed as novel. Novelty is limited by search coverage: a full-text
literature review was not performed.

## Sources
- uGen: https://arxiv.org/abs/2605.15503
- ProcReverser: https://arxiv.org/abs/2611.20827
- µLAM: https://dl.acm.org/doi/10.1145/3676536.3676838
- PRLBridge: https://doi.org/10.1145/3817605
- SchedCP: https://arxiv.org/abs/2509.01245
- Reasoning Compiler: https://arxiv.org/abs/2506.01374
- SecSMT: https://usenix.org/conference/usenixsecurity22/presentation/taram
- PortSmash: https://eprint.iacr.org/2018/1060 ; SMoTherSpectre: https://arxiv.org/abs/1903.01843
- LFENCE/JMP race: https://arxiv.org/abs/2203.04277
- Beyond Over-Protection: https://arxiv.org/abs/2312.09770
- Serberus: https://arxiv.org/abs/2309.05174 ; Kernel mitigations: https://arxiv.org/abs/2411.18094
- CacheBar: https://www.cs.unc.edu/~ziqiao/papers/ccs2016.pdf ; CATalyst: https://cs.adelaide.edu.au/~yval/pdfs/LiuGYMRHL16.pdf
- Linux core scheduling: https://docs.kernel.org/admin-guide/hw-vuln/core-scheduling.html
