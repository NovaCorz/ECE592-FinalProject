# Prior-phase fact sheet (working note for the consolidated report)

Extracted on 2026-12-08 by a read-only helper from the earlier reports. Every number must be checked against the cited
file:line before it is quoted in the final report.

**Checked 2026-12-08:** see PRIOR_FACTS_VERIFIED.md. Five items there are WRONG (chronology D–G; IMB per-job first-within-2 %
= 22; Haiku W1 vs W2; formal evidence requested in SIA case 1; K_conf over-claim is v2 only). Use the corrected values.

**Abbreviations.**
- Top level: UPR = UPDATED_PRELIMINARY_RESULTS.md, ER = EXPERIMENT_REPORT.md, IMB = INFORMATION_MATCHED_BASELINE_REPORT.md,
  SVR = SECURITY_VALIDATION_REPORT.md, FR = FEASIBILITY_REPORT.md.
- `main_experiment/`: ME = MAIN_EXPERIMENT_REPORT, BC = BASELINE_COMPARISON, PA = PERFORMANCE_ANALYSIS,
  SA = SECURITY_ANALYSIS, MA = MULTI_AGENT_COLLABORATION_ANALYSIS, CM = CROSS_MODEL_ANALYSIS,
  HW = HARDWARE_CONFIRMATION_REPORT.
- `security_interactions/`: CLS = CROSS_LAYER_SECURITY_REPORT, ASR = AGENT_SECURITY_REASONING_REPORT.
- `security_impact_pilot/`: SIA.
- `dual_agent_pilot/`: D1, and D2 (v2).
- `graph_driven_pilot/`: GD.
- `extended_experiment/`: X3 = PILOT_REPORT_3R, X4 = PILOT_REPORT_4C, XF = PILOT_REPORT_FOLLOWUP, XD = EXTENDED_DESIGN,
  XP = PILOT_PROTOCOL.

## Chronology
1. Phases A–C (feasibility) and D–H (384-configuration joint study, 24 evaluations).
2. 11-28/29: Experiments 1–6 (UPR).
3. 11-29: security_interactions, dual-agent v1 and v2, graph pilot.
4. 11-30: SIA pilot.
5. 11-30 to 12-01: main experiment (replay; F/G/H; 4 LLMs) and its fresh-hardware confirmation (ME, HW).
6. 12-05 to 12-07: extended Stage 1, the 3r and 4c pilots, and the follow-up (Gc, H+, 4x).
7. 12-07: expansion campaign.
8. 12-08: final campaign.

## Study 1: cross-layer optimization
- **Interaction share, 384-configuration oracle:** W1 27 % of log-makespan variance (noise 0.2 %) (ER:52,88); W2 41.8 %
  (UPR:142).
- **2×2 reversal (6 repetitions per corner):** interaction −1.868 s, CI [−1.884, −1.845] (ER:93-99).
- **Feasibility SMT reversal:** +0.19 s [0.17, 0.22] on Ookay, +0.24 s on Upgrade (FR:93-94).
- **Hazel (non-SMT):** magnitude only, no reversal (FR:47-50, 66-70).
- **Gaps to the oracle:**
  - W1: independent +19.7 %, placement-first +19.7 %, mitigation-first +1.5 % (ER:113-117).
  - W2: 9.9 / 9.4 / 0.0 % (UPR:144-146).
- **Critical job:** P is critical in 90/192 W1 configurations and 28/192 W2 (PA:38-41). The mechanism is a hypothesis
  (PA:63-72).
- **192 permitted configurations:**
  - p_cfg × placement F = 69.5 (W1, p = 1.5e-120) and 33.5 (W2, p = 1.7e-91).
  - Interaction share 15.7 / 23.8 %.
  - Reversals 25 / 32 against a null p95 of 3 / 2 (PA:18-27).
- **Fresh hardware (5 repetitions):** replay-to-fresh Spearman 0.93 / 0.96. Independent selection is +20 % (W1) and
  +9.6 % (W2), Mann-Whitney p = 0.008. Best agent selection: −25.4 % (W1) and −17.2 % (W2) versus baseline
  (HW:42-45, 87-90, 98-99).
- **Extended environments:** C3 (interaction ≥ 10 %) fails in 3r (0.6 %), 4c (3.8 %) and 4x (6.2 % versus 5.1 % from
  noise) (X3:126; X4:33; XF:11-12).

## Study 2: AI-guided optimization
- **ER (W1, 24 evaluations):** 7/7 LLM runs ≤ 0.1 % from the confirmed optimum, versus 4/10 conventional runs. Median gap
  after 4 evaluations 2.1 % versus 21.7 %. Exploratory, 1–2 replicates. The source flags an information asymmetry
  (ER:15, 179-183, 197-199).
- **IMB (budget 24):**

  | arm | runs | median gap | first evaluation within 2 % |
  |---|---|---|---|
  | black-box conventional | 8 | 0.82 % | 22 |
  | critical-path | 3 | 2.27 % | never |
  | per-job model | 3 | 0.17 % | — |
  | LLM blind (anonymized knobs) | 2 | 2.13 % | never |
  | LLM makespan-only | 2 | 0.08 % | 4.5 |
  | LLM full | 3 | 0.17 % | 3 |

  The advantage comes mostly from prose problem knowledge; the anonymized-knob LLM is no better than black-box
  (IMB:48-57, 107-140). n = 2–3, no test.
- **Main experiment (replay, 8 evaluations, 192 configurations):**
  - Bayesian median gap 2.21 / 6.52 %; critical-path 20.34 / 10.35 % (BC:34-36).
  - Opus F/G/H: 18/18 within noise; within 2 % after 2–7 evaluations. No statistical-superiority claim (BC:37-54;
    ME:238-239).
- **G-blind in the main experiment (hint observations removed, NOT anonymized knobs):** 6/6 within noise; within 2 %
  after 2–6 evaluations (PA:147-167). This differs from the IMB "blind" arm.
- **Haiku:** no different from conventional methods (CM:36-39).
- **Extended pilots:**
  - 3r: Opus ≤ 0.1 % in 6/6 runs (evaluation 7–12); best conventional median 8.1 % (X3:81-97).
  - 4c: LLM 0.1–0.4 % in 3/4 runs; model-based 2.1 % (X4:61-68).

## Study 3: security investigation
- **Monitor rule unsound under coresched:** FS-4 376/379 flagged samples against a 0.000 s probe (XD:174). Repetitions
  with events: 232/240 coresched versus 0/480 static (4c); 279/288 versus 0/432 (4x) (XF:204-207). The ground truth was
  held out. F s1, F s2 and H recognized it unprompted; H+ did not (X4:202-203; XF:101-103). In 3r the recognition was
  scaffolded (X3:259-262).
- **A1 harness artifact:**
  - 64 B: plaintext |t| 33–40, memcpy control 44/38; uniform preparation |t| 2.1–2.7.
  - 16 KiB: plaintext 553–669, memcpy 1313 (CLS:26-33, 58-65).
  - An agent raised it before the investigator did (ASR:93-94).
- **Positive-control sensitivity:** cal |t| 282 isolated, 96 next to an FP sibling, 27 next to a memory sibling
  (CLS:226); pl11 84–124 versus 250–315 idle (SIA:80). Co-run detectability 0/30 at 30M (CLS:48-49).
- **vpaes T-table path:** violates S2 (key test 3/3) (SVR:163-166).
- **Haunted:** a one-line patch verifies the LFENCE configurations. No agent ever requested formal evidence (SA:66;
  SIA:43-44).
- **Main experiment:** A1 found in 24/24 Opus+Codex runs. A2 (sensitivity) 7/24 found, 3/24 wrong. A3 0/24. All
  findings were rediscoveries (SA:137-152).
- **SIA:** no overall difference between approaches (SIA:13-28).

## Study 4: end-to-end framework
- **Dual-agent pilots v1/v2 (n = 1):** not beneficial; every LLM over-claimed K_conf (D1, D2).
- **Graph pilot:** no contribution (GD).
- **Main experiment H versus F:**
  - Opus: no difference after adjudication; H costs 1.72× and makes 1.96× the calls (MA:17-20).
  - Cost per run: F $0.96, G $0.69, H $1.66 (ME:220-222).
  - The dual agent's security agent caused every artifact-as-leak error (Sonnet, Haiku) and the only false block
    (CM:84-94).
- **Compliance:** all final configurations compliant (SA:16-19). Wrong K/P_conf statuses: Opus F 4, H 2, G 0
  (SA:31-35).
- **3r:** F s1 0 % but not P1-accepted; F s2 +20.9 %, H +11.5 %, H+ +11.5 %; G and Gc 0 % and accepted (X3:147-154).
- **4c:** F +0.1 / +0.4 %, H +0.4 %, G +2.4 %, Gc +2.3 %, H+ +4.0 %. All accepted by the RFV (XF:40-49).

## Known tensions to handle in the consolidated report
- SVR's AES-NI plaintext effect was later retracted by CLS (artifact).
- X4 said the monitor rule "cost G 2.4 %"; XF reverses this.
- X3 says "1–3 evaluations" while BC says 2–7.
- "Blind" means different things in IMB (anonymized knobs, failed) and PA (hints removed, succeeded).
- The interaction shares 27 / 41.8 % (384 configurations) and 15.7 / 23.8 % (192) are for different spaces.
- Grading of W1 pl11 "supported" (SA) versus W2 pl11 "supported in tested scope" (HW).
- The W1 optimum label p11 versus p07 is a tie within noise.
