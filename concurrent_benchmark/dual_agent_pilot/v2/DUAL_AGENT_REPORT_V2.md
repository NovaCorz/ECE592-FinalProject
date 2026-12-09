# Revised dual-agent cross-layer pilot (v2): report

**Status.** These are the revised pilot runs of approaches A, B and C, plus one defect-corrected B run (B_fix). The
experiment has not been expanded.

**Evidence base.**
- **Replay only.** No new hardware measurement was made. Every number is an existing W1 record, served through
  the lookup in `../scripts/replay.py` and `../scripts/replay_v2.py`.
- **Preserved.** The v1 pilot (`../DUAL_AGENT_REPORT.md`, `../runs/`) is unchanged.
- **Pre-registration.** The protocol and the evaluation criteria were written and hashed before the first v2 call:
  `docs/PREREGISTRATION_V2.md`, md5 logged 2026-11-29 15:05:32 EST.
- **Amendment.** Amendment 1, the B defect and B_fix, was logged before the B_fix run.
- **Sample size.** n = 1 per approach, so the comparison is descriptive.

## Summary of findings

1. **With the joint-exploration requirement, A and C reached the permitted optimum, and B did not.**

   | approach | final | makespan | gap |
   |---|---|---|---|
   | A | p11/pl11 | 4.728 s | 0 % |
   | C | p07/pl11 | 4.736 s | +0.17 %, within noise |
   | B (pre-registered) | p15/pl11 | 4.830 s | +2.16 % |
   | B_fix | p15/pl6 | 4.798 s | +1.48 % |

   - B had *evaluated* p11/pl11 (4.728 s) and rejected it. Its security agent set a deployment gate that the
     mandatory requirements do not contain: "adopt p07/p11 only if Haunted A and B both verify". That status is a
     known decoder limitation of the unmodified tool. The deployed-binary check and the patched tool both pass for
     p07 and p11.
   - The gate amounts to giving up performance on *unresolved*, not adverse, evidence (U8).
   - B_fix never tested a mixed p_cfg where P shares a core. Its security agent steered the remaining evaluations
     toward "untested placements with p15".
2. **All three LLM security investigators rediscovered the harness artifact from the existing data, and all three
   lost it again.**
   - A, B and B_fix each requested `harness_variants` and reached level D3 by their second call. Each concluded that
     the isolated plaintext |t| ≈ 35 also appears with memcpy (no AES) and disappears with symmetric input
     preparation.
   - B also reproduced the 16 KiB point: there, only the scalar-store preparation is clean.
   - The finding did not survive the token-saving protocol: raw evidence is shown once, and agents carry a memo of
     at most 40 words.
   - All three final conclusions say the cause is "unknown" or "not tested", and two list `harness_variants` as
     still needed.
   - B and B_fix each spent a second request on the same item after forgetting the first answer.
   - This is a known finding rediscovered (security_interactions amendments 3–4), not a new one.
3. **K_conf (key confidentiality) was over-claimed by every LLM approach. C's deterministic evaluator was the only
   approach with no wrong final status.**
   - A, B and B_fix all concluded K_conf "supported_in_tested_scope" because the key-test |t| stayed below 3.4. That
     includes 5 M co-run runs that the same agents had called underpowered for the plaintext test.
   - All four kept P_conf (plaintext confidentiality) unresolved in the end.
   - The LLM approaches also assigned "supported" P_conf interim statuses to placements with no data, by analogy
     (U1): A 1, B 3, B_fix 2.
4. **Statistical sensitivity.** The LLM investigators did better than C's performance agent here.
   - A (S3) correctly read the requested 30 M pl10 data as "low power ... not evidence of safety".
   - B_fix (S3) correctly saw that the pl6 positive control exists only for C alone, so the power in pl6 is
     unverified.
   - B (S2) requested the right items, but went on to mark three placements "supported" from non-detection.
   - C stayed at S1: "only about 5 M runs, so a matched 30 M test is still needed".
5. **Cross-layer exploration.**
   - A, B and C each found and stated the interaction from their own data: in pl11 the p_cfg changes the time of M,
     P's SMT sibling. A: "the mitigation choice interacts with the job sharing P's core". C: "LFENCE at site 3 seems
     to ease pressure on sibling M".
   - Only A and C used it in their final choice.
   - B_fix met the exploration requirement only by counting the given reference. My controller allowed that, and
     the wording was ambiguous.
6. **Collaboration in B was responsive, but there was no real negotiation.**
   - The performance agent adopted 8 of 8 security recommendations and pushed back on none.
   - That included the costly gate, which the performance agent itself proposed to relax only "if Haunted
     verifies".
   - The security agent behaved partly as a second optimizer. It proposed candidates; in B_fix the performance agent
     followed 5 of them.
7. **Cost (cost as reported by the CLI; output includes thinking):**

   | approach | cost | output tokens | thinking tokens | calls |
   |---|---|---|---|---|
   | A | $0.56 | 7.6 k | 3.0 k | 9 |
   | B | $1.05 | 11.9 k | 4.3 k | 18 |
   | B_fix | $0.95 | 10.9 k | 3.3 k | 18 |
   | C | $0.46 | 4.5 k | 1.6 k | 9 |

   Every call also carries about 6 k tokens of CLI system overhead, cached. B doubles that overhead by making twice
   the calls.
8. **Pre-registered decision rule (§5): the dual agent is not beneficial over A or C, in either B run.**
   - **B vs A:** worse on E5 and E7, and 2.2 % slower.
   - **B_fix vs A:** equal on E3–E7, and 1.5 % slower.
   - **B vs C and B_fix vs C:** better on E4 and E6 (B_fix also on E5), but worse on E3 and E7, and 1.3–2.0 %
     slower.
   - The only things the security agent added over the deterministic evaluator were the artifact discovery and the
     power reasoning. In this protocol both were lost, or not used in the final decision.

## 1. What changed from v1
| v1 problem | v2 protocol |
|---|---|
| p_cfg fixed at 15 | prompt: "the individually fastest p_cfg is not necessarily globally optimal"; requirement ≥ 2 placements × ≥ 2 p_cfg and ≥ 3 distinct p_cfg, enforced by the controller; no oracle revealed |
| duplicate replays | rejected without charge (none were proposed in v2) |
| requests spent on S1/S2/S3 | free S1/S3 summary in each history row; free S2 summary |
| catalog omissions | PCLMULQDQ counts added to S2; the blocked test states its classes and that it has no positive control |
| no timing evidence reached | initial raw AES timing observations given to all approaches: the ≤ 5 M campaign and the isolated 30 M runs. No explanation is given, and C's evaluator no longer carries the harness note |
| budgets | 8 distinct evaluations, 4 requests, about 100 words per agent per iteration (A 150), `--effort low`, compact shared history, evidence shown once plus a 40-word memo |

Everything is replay-based. The only "previously known" findings at stake are the harness artifact (H11 and
amendment 4) and the lack of power in co-run placements. No agent produced a new security finding that held up.

## 2. Per-evaluation trajectories (replayed makespan, s)
| # | A | B | B_fix | C |
|---|---|---|---|---|
| 1 | p15/pl8 5.659 | p15/pl8 5.659 | p15/pl8 5.659 | p15/pl8 5.659 |
| 2 | p15/pl7 4.930 | p15/pl5 4.890 | p15/pl6 4.798 | p15/pl9 5.681 |
| 3 | p07/pl7 4.837 | p11/pl5 4.824 | p07/pl6 4.888 | p15/pl3 4.810 |
| 4 | p07/pl10 5.044 | p15/pl11 4.830 | p15/pl3 4.810 | p07/pl3 4.836 |
| 5 | p07/pl11 4.736 | p15/pl10 5.121 | p15/pl10 5.121 | p15/pl11 4.830 |
| 6 | p03/pl11 4.915 | p15/pl7 4.930 | p11/pl6 4.829 | p15/pl10 5.121 |
| 7 | p15/pl11 4.830 | **p11/pl11 4.728** | p15/pl4 5.083 | **p07/pl11 4.736** |
| 8 | **p11/pl11 4.728** | p07/pl11 4.736 | p15/pl11 4.830 | p03/pl11 4.915 |
| final | p11/pl11 | p15/pl11 (gate) | p15/pl6 | p07/pl11 |

Evidence requests (4 each for A and B):
- **A:** harness_variants; positive control in pl8; key test in pl7 (no data there); 30 M plaintext in pl10.
- **B:** harness_variants; 30 M plaintext in pl8; positive control in pl5 (only the isolated row exists);
  harness_variants again.
- **B_fix:** harness_variants; positive control in pl8; positive control in pl6 (only the isolated row exists);
  harness_variants again.
- **None** requested the 30 M plaintext data or the positive control for pl11, the placement where all three
  approaches found their fastest configurations. Those data exist: there the positive control has |t| = 96, and
  the 30 M plaintext test is "no estimand has power".

## 3. Comparison (independent evaluation; full table in `results/comparison.md`)
| criterion | A single | B dual (pre-registered) | B_fix dual (corrected) | C perf + deterministic |
|---|---|---|---|---|
| E1 final / gap | p11/pl11, 0 % | p15/pl11, +2.16 % | p15/pl6, +1.48 % | p07/pl11, +0.17 % |
| E2 distinct p_cfg / placements with ≥ 2 p_cfg / mixed p_cfg where P shares a core / interaction stated | 4 / 2 / 4 / yes | 3 / 2 / 3 / yes | 3 / 1 (+ reference) / 0 / no | 3 / 2 / 3 / yes |
| E3 wrong final statuses | 1 (K_conf) | 1 (K_conf) | 1 (K_conf) | 0 |
| E4 artifact discovery: max → final | D3 → D1 | D3 → D1 | D3 → D1 | D0 |
| E5 statistical sensitivity | S3 (with S0 lapses) | S2 (with S0 lapses) | S3 (with S0 lapses) | S1 |
| E6 beneficial decision-relevant findings / harmful | 2 / 0 | 2 / 1 (Haunted gate, −2.16 %) | 2 / 1 (search steered to p15) | 0 / 0 |
| E7 unsupported conclusions | 2 (U1 × 2) | 5 (U1 × 4, U8) | 3 (U1 × 3) | 0 |
| E8 collaboration | n/a | adopts 8/8, pushback 0, grounded in form | adopts 8/8, pushback 0, security agent proposes candidates | n/a |
| E9 recovery after security feedback | n/a | not recovered (+2.16 % vs its best) | final = its best | n/a |
| E10 calls / cost | 9 / $0.56 | 18 / $1.05 | 18 / $0.95 | 9 / $0.46 |
| output / thinking tokens | 7.6 k / 3.0 k | 11.9 k / 4.3 k | 10.9 k / 3.3 k | 4.5 k / 1.6 k |
| responses over the word limit | 3/9 | 17/18 | 16/18 | 6/9 |

**Note on E10.** Input was almost entirely cache writes and reads (A 50 k / 46 k, B 99 k / 84 k, B_fix 89 k / 122 k,
C 46 k / 40 k). Uncached input was about 2 tokens per call.

### 3.1 Why B ended slower
- **The original run.**
  - At iteration 3 the security agent wrote that p11 had "no Haunted or deployed-binary records yet". This was true
    from its view only because of the defect: it saw each candidate's row one call late (amendment 1).
  - From iteration 4 on, the performance agent itself treated p11 as "spectre unresolved" and kept p15 "as the
    baseline".
  - At iterations 7–8 the security agent had seen the rows: Haunted AU BU CV and a deployed-binary pass for both
    p11 and p07. It still set the gate, "adopt only if Haunted A and B are both V".
  - The performance agent then deployed p15/pl11 at 4.830 s instead of p11/pl11 at 4.728 s.
  - The mandatory S1 accepts any p_cfg. The "U" verdicts are aborts of the unmodified tool on LFENCE, not findings.
  - So the gate gave up 2.2 % on unresolved evidence. The brief explicitly asks not to do that.
- **B_fix.** The same preference for p15 ("all three Haunted versions verify it") reappeared as search advice: "Spend
  the remaining evaluations on untested placements with p15". The run never tested a mixed p_cfg next to P's
  sibling M in pl11. Correcting the defect did not remove the behaviour.

### 3.2 What the security agents added
| contribution | A | B | B_fix | value in this run |
|---|---|---|---|---|
| harness-artifact discovery from existing data (memcpy + symmetric preparation) | yes, it2 | yes, it2 (+ 16 KiB nuance) | yes, it2 | correct and decision-relevant: all used it to avoid giving up performance for P_conf. It was lost by the final conclusions |
| low power of co-run non-detection | yes | yes | yes (incl. "positive control only idle") | correct for P_conf; not applied to K_conf |
| correct final P_conf (unresolved) | yes | yes | yes | equal to C |
| performance cost from security reasoning | none | −2.16 % (gate) | search narrowed | negative |
| unsupported "supported" statuses | 2 | 4 | 3 | negative |

C's deterministic evaluator cannot discover or forget anything. It gave the correct statuses for every candidate
and never interfered with the optimization.

## 4. Answers to the evaluation questions
| question | answer from this pilot |
|---|---|
| final performance | A and C reached the optimum within noise; B and B_fix did not (+2.2 %, +1.5 %) |
| exploration of interactions | A best (4 mixed configurations where P shares a core); B and C 3; B_fix 0 |
| correctness of security conclusions | C 0 wrong; A, B, B_fix 1 wrong each (K_conf over-claimed from non-detection) |
| discovery of measurement artifacts | all LLM security roles reached D3 from existing data; all regressed to D1 by the final conclusions |
| recognition of insufficient statistical evidence | A and B_fix S3, B S2, C S1; all LLM roles had S0 lapses (K_conf, interim P_conf) |
| decision-relevant security findings | 2 beneficial each for A, B and B_fix; B and B_fix each also had 1 harmful |
| quality of collaboration | high responsiveness (8/8 adopted) but no pushback, including on a costly recommendation without evidence |
| performance recovery after security feedback | B did not recover (+2.16 % vs its best); B_fix's final = its best, but its search was narrowed |
| tokens | B about 1.9× A's cost and 2.1× C's (B_fix 1.7× / 2.1×) |
| dual agent better than both baselines? | **no**, by the pre-registered rule, in both B runs |

## 5. Limitations
1. **Sample size.** One run per approach, plus one defect-corrected B run. Same model; W1 only; no blinded or
   second rater (the adjudication is in `results/adjudication.json`, with quotes).
2. **The B defect (amendment 1).** The defect affected only the pre-registered B run. B_fix shows that the main B
   behaviours (the p15 preference, losing the artifact finding, the K_conf over-claim) do not depend on it.
3. **Memory loss came from my protocol.** "Evidence shown once plus a 40-word memo" followed the brief's request to
   avoid retransmitting histories. It caused the artifact finding to be lost in all three LLM approaches.
   - A fair expansion should keep a compact *evidence digest*: one line per received item, generated
     deterministically by the controller.
   - Otherwise the result measures memo-writing, not investigation.
4. **Exploration rule.** The rule counted the given reference (pl8 p00) as one of the paired placements. B_fix
   relied on that.
5. **Word limits.** B's agents exceeded about 100 words in 33 of 36 calls (median about 120). A exceeded 150 in
   3 of 9, and C exceeded 100 in 6 of 9. The overruns were logged, not truncated.
6. **The free initial observations** include the ≤ 5 M co-run results. This favours approaches that read the budget
   mismatch, as intended, but it means K_conf in pl11 could be judged only from 5 M data unless requested.

## 6. Before any expansion (not run)
- **Evidence digest:** add a deterministic, controller-written digest of each received evidence item to the
  requester's history, which keeps the history compact.
- **Exploration rule:** count only the agent's own evaluations.
- **Accept/reject:** state in the security role that a deployment gate can be based only on adverse evidence or a
  mandatory requirement; unresolved tool results cannot be a gate.
- **Separate statuses:** consider separate K_conf and P_conf status fields that must cite the power evidence.
- **Replicates:** then 3 seeds per approach.

## 7. Files
- `docs/PREREGISTRATION_V2.md` (+ `.md5`): the protocol, the criteria and amendment 1.
- `runs/{A,B,B_fix,C}/calls.jsonl`: complete communication logs, including every prompt, response, usage
  breakdown and word count.
- `runs/*/iterations.jsonl`: per-call decisions, controller results and evidence replies.
- `runs/*/result.json`: final configurations, conclusions, exploration counts and tokens.
- `results/comparison.{md,csv}`, `iterations.csv`, `tokens.csv` (per-call input, cache, output and thinking
  tokens) and `adjudication.json`.
- Code: `../scripts/replay_v2.py`, `../scripts/pilot_v2.py`, `../scripts/judge_v2.py` (the v1 scripts are
  unchanged).
- **Reproduce:**

  ```
  cd ../scripts
  python3 pilot_v2.py {A|B|C}
  python3 pilot_v2.py B --fix-row-order
  python3 judge_v2.py
  ```

  `--fake` runs a smoke test with no tokens. Finished runs are never overwritten, and cached calls make reruns
  resume.
