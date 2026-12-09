# PRIOR_FACTS.md verification (2026-12-08)

**Summary.** 81 items checked (7 chronology, 16 Study 1, 22 Study 2, 18 Study 3, 11 Study 4, 7 known tensions).
OK 71 (including 7 tensions, all accurately described, and 4.2 with a caveat), LINE-OFF 5, WRONG 5, UNSUPPORTED 0.
Every number in the focus list checks out except where noted: IMB table (one cell wrong: per-job model first evaluation
within 2 % is 22, not "-"), BC gaps, F/G/H costs, 3r/4c outcomes, monitor counts 232/240 and 279/288, A1 |t| values and
the HW numbers (-25.4 %, -17.2 %, +20 %, +9.6 %, Spearman 0.93/0.96; the W2 Spearman line is HW:61) are all OK.

WRONG: C1 (phases D-G, not D-H); 2.7 (IMB per-job model first eval within 2 % = 22); 2.20 (Haiku is not uniformly
"no different": W1 F and G were "more efficient"); 3.16 ("no agent ever requested formal evidence" is false for SIA
case 1, 6/6); 4.3 (K_conf over-claim is v2 only, not v1).
LINE-OFF: 1.13 (HW:61 for W2 Spearman); 2.3 (ER:318-319); 3.1 (XD:175, two trials 376/379 and 382/391);
3.14 (key test 3/3 at SVR:205, 207, 239); 3.15 (patch at SVR:29, UPR:22).

Method: every cited file was opened at the cited lines (plus or minus 10) and the value, units, denominator, workload
and arm were compared. Line numbers below are 1-based file lines of the source reports. Verdicts: OK = matches;
LINE-OFF = fact is right but the cited line is wrong or incomplete (correct line given); WRONG = the source says
something different; UNSUPPORTED = no source found. "n.s." = nothing further to say.

Abbreviations as in PRIOR_FACTS.md (UPR, ER, IMB, SVR, FR; ME, BC, PA, SA, MA, CM, HW; CLS, ASR; SIA; D1, D2; GD; X3, X4,
XF, XD).

## Chronology

| # | claim | cited | verdict | correct value and location |
|---|---|---|---|---|
| C1 | Phases A-C feasibility; D-H = 384-configuration joint study, 24 evaluations | none | WRONG (minor) | ER:5-7: the joint optimization study is Phases D-G; Phase H is the cross-platform comparison. Fix to "D-G (joint study) and H (cross-platform)". 384 configs and 24 evaluations are right (ER:52, 55). |
| C2 | 11-28/29 Experiments 1-6 | UPR | OK | UPR:1 "Experiments 1-6, 2026-11-28/29". |
| C3 | 11-29 security_interactions, dual-agent v1 and v2, graph pilot | none | OK | CLS:3 and ASR:3 (2026-11-29); D1:10 (md5 2026-11-29 14:23); D2:11 (2026-11-29 15:05); GD:3 (2026-11-29). |
| C4 | 11-30 SIA pilot | none | OK | SIA:3 "Date: 2026-11-30". |
| C5 | 11-30 to 12-01 main experiment (replay, F/G/H, 4 LLMs) and fresh-hardware confirmation | ME, HW | OK | ME:3 "2026-11-30 to 2026-12-01"; HW:26 run 2026-12-01 17:21-17:37, supplement 23:22-23:35. Four LLMs: CM:7-8. |
| C6 | 12-05 to 12-07 extended Stage 1, 3r and 4c pilots, follow-up (Gc, H+, 4x) | none | OK | XD:3 (12-05), X3:3 and X4:3 (both 2026-12-06), XF:3 (2026-12-07). |
| C7 | 12-07 expansion campaign | none | OK | expansion_campaign/REPORT.md:3 "Campaign of 2026-12-07 ... report finalized 2026-12-08". (12-08 final campaign is today's work; no source to check.) |

## Study 1: cross-layer optimization

| # | claim | cited | verdict | correct value and location |
|---|---|---|---|---|
| 1.1 | 384-config oracle, W1 interaction share 27 % of log-makespan variance, noise 0.2 % | ER:52,88 | OK | ER:88 "Interaction terms sum to 27 %"; noise 0.2 % at ER:53 and ER:86. |
| 1.2 | W2 interaction share 41.8 % | UPR:142 | OK | UPR:142 "41.8 %" (aes x place 33.1 %, p_cfg x place 4.3 %, 3-way 4.1 %); noise 0.2 % at UPR:143. |
| 1.3 | 2x2 reversal, 6 repetitions per corner: interaction -1.868 s, CI [-1.884, -1.845] | ER:93-99 | OK | ER:90-91 (6 fresh repetitions per corner), ER:98 "-1.868 s [-1.884, -1.845] (additive)". |
| 1.4 | Feasibility SMT reversal +0.19 s [0.17, 0.22] Ookay, +0.24 s Upgrade | FR:93-94 | OK | FR:93-94 exactly (Upgrade CI [0.19, 0.26] omitted in the sheet; also ER:70). |
| 1.5 | Hazel (non-SMT): magnitude only, no reversal | FR:47-50, 66-70 | OK | FR:49-50 "No ranking reversal"; FR:66-70 P1b falsified; FR:72-75 conclusion. |
| 1.6 | Gaps to oracle W1: independent +19.7 %, placement-first +19.7 %, mitigation-first +1.5 % | ER:113-117 | OK | ER:114 (+19.7), ER:115 (+19.7, placement -> aes -> mitigation), ER:116 (+1.5, mitigation -> aes -> placement). Same numbers in PA:48. |
| 1.7 | Gaps W2: 9.9 / 9.4 / 0.0 % (independent / placement-first / mitigation-first) | UPR:144-146 | OK | UPR:144 independent 9.9; UPR:146 "schedule first" 9.4; UPR:145 "application first" 0.0. (schedule-first = placement-first, application-first = mitigation-first; confirmed by PA:49.) |
| 1.8 | P critical in 90/192 W1 configurations and 28/192 W2 | PA:38-41 | OK | PA:40 verbatim. |
| 1.9 | The mechanism (of the interaction / critical-path shift) is a hypothesis | PA:63-72 | OK | PA:63-72: explanations (LFENCE dispatch serialization, mask uops on ports, L3/bandwidth) are hypothesized; the counts themselves are measured (PA:64). Note ER:119 headlines "Mechanism: the mitigation decides which job is on the critical path" as an oracle-based account. |
| 1.10 | 192 permitted configs: p_cfg x placement F = 69.5 (W1, p = 1.5e-120), 33.5 (W2, p = 1.7e-91) | PA:18-27 | OK | PA:20-21. |
| 1.11 | Interaction share 15.7 / 23.8 % | PA:18-27 | OK | PA:20-21 ("share of SS", two-way ANOVA, 192 configs). |
| 1.12 | Reversals 25 / 32 against null p95 of 3 / 2 | PA:18-27 | OK | PA:26-27 (W1 25, W2 32; p95 = 3 and 2). |
| 1.13 | Fresh hardware (5 reps): replay-to-fresh Spearman 0.93 / 0.96 | HW:42-45 | LINE-OFF | W1 0.93 at HW:45; W2 0.96 at HW:61 (also HW:80). Values right. |
| 1.14 | Fresh: independent selection +20 % (W1), +9.6 % (W2); Mann-Whitney p = 0.008 | HW:87-90 | OK | HW:88 "idealized independent: +20 % (W1), +9.6 % (W2)". p = 0.008 is the minimum attainable with n = 5 vs 5 (HW:42-43) and is the value for those rows (HW:57-58 W1; HW:72 W2). Sequential placement-first +20 % / +9.1 % at HW:89. |
| 1.15 | Fresh: best agent selection -25.4 % (W1), -17.2 % (W2) versus baseline | HW:98-99 | OK | HW:98-99: W1 4.751 vs 6.371 s = 25.4 % runtime reduction (1.34x); W2 5.764 vs 6.963 s = 17.2 % (1.21x). "Baseline" = reference p00/pl08. |
| 1.16 | C3 (interaction >= 10 %) fails in 3r (0.6 %), 4c (3.8 %), 4x (6.2 % vs 5.1 % from noise) | X3:126; X4:33; XF:11-12 | OK | X3:126 (0.6 %, threshold 10 %); X4:33 (3.8 %); XF:11-12 (6.2 %, noise 5.1 %, F-test p = 0.26; also XF:155). |

## Study 2: AI-guided optimization

| # | claim | cited | verdict | correct value and location |
|---|---|---|---|---|
| 2.1 | ER W1, 24 evals: 7/7 LLM runs <= 0.1 % from confirmed optimum vs 4/10 conventional | ER:15, 189 | OK | ER:15 and ER:189. The four conventional successes are coordinate_s0, greedy_s0, model_based_s1, seq_app_first_s0 (ER:141-156). |
| 2.2 | Median gap after 4 evals 2.1 % vs 21.7 % | ER:179-183 | OK | ER:181 (conventional 21.7), ER:182-183 (cross-layer LLM 2.1, generic LLM 2.1). |
| 2.3 | "Exploratory, 1-2 replicates" | ER | LINE-OFF | "1-2 seeds per model and mode ... s0/s1 are replicates, not seeds" is at ER:318-319 (not in the cited lines). The word "exploratory" does not occur in ER; it is the sheet's label. |
| 2.4 | Source flags an information asymmetry | ER:197-199 | OK | ER:197-199; also ER:315-317. |
| 2.5 | IMB black-box conventional: 8 runs, median gap 0.82 %, first eval within 2 % = 22 | IMB:48-57 | OK | IMB:50 (0.82 %, 8 runs, 22). |
| 2.6 | IMB critical-path: 3 runs, 2.27 %, never | IMB | OK | IMB:52. |
| 2.7 | IMB per-job model: 3 runs, 0.17 %, first eval within 2 % = "-" | IMB | WRONG | Runs 3 and 0.17 % are right (IMB:53). The source gives a median first eval within 2 % of **22** (2/3 runs ever within 2 %), not "-". |
| 2.8 | IMB LLM blind: 2 runs, 2.13 %, never | IMB | OK | IMB:54 (never; "8 in one run" in the cell; 0/2 runs select within 2 %). |
| 2.9 | IMB LLM makespan-only: 2 runs, 0.08 %, 4.5 | IMB | OK | IMB:55. |
| 2.10 | IMB LLM full: 3 runs, 0.17 %, 3 | IMB | OK | IMB:56 (Opus x2 + Codex x1; Opus-only median is 3.5, IMB:77). |
| 2.11 | IMB budget 24 | IMB | OK | IMB:20. |
| 2.12 | Advantage comes mostly from prose knowledge; anonymized-knob LLM no better than black-box; n = 2-3, no test | IMB:48-57, 107-140 | OK | IMB:107-108, 121-124, 137-140. |
| 2.13 | Main experiment: replay, 8 evals, 192 configs | BC | OK | BC:5-7. |
| 2.14 | Bayesian median gap 2.21 / 6.52 % (W1 / W2) | BC:34-36 | OK | BC:34. |
| 2.15 | Critical-path 20.34 / 10.35 % | BC:34-36 | OK | BC:35 (row "E critical-path local search"). Differs from IMB's 2.27 % because IMB is 384 configs, budget 24 (IMB:20, 52). |
| 2.16 | Opus F/G/H: 18/18 within noise | BC:37-54 | OK | BC:37-39 (3/3 in each of 6 cells); MA:40. |
| 2.17 | Within 2 % after 2-7 evaluations | BC:37-54 | OK | BC:52-54: F 2,2,6 / 2,4,3; G 2,7,5 / 6,5,5; H 7,5,4 / 6,5,3. Min 2, max 7. |
| 2.18 | No statistical-superiority claim | BC:37-54; ME:238-239 | OK | ME:238-239; BC:75 (outside the cited BC range). |
| 2.19 | G-blind: hint observations removed (not anonymized knobs), 6/6 within noise, within 2 % after 2-6 evals | PA:147-167 | OK | PA:147-150 (removes initial observations, S3 trial counts, "measured with p_cfg" notes); PA:157-160 (W1 2,6,2; W2 2,4,4); PA:162. |
| 2.20 | Haiku: no different from conventional methods | CM:36-39 | WRONG | CM:34-39: Haiku W1 F and G are "agents more efficient", H "no difference"; only W2 is "no difference" for F, G, H (W2 mean gap 9.6 %, no better than the conventional Bayesian median 6.5 %). CM:111 "W1 only (F, G); not in W2". |
| 2.21 | 3r: Opus <= 0.1 % in 6/6 runs (evaluation 7-12); best conventional median 8.1 % | X3:81-97 | OK | X3:83 (model-based 8.1 %), X3:87, 90-97 (evals 7, 12, 8, 9, 8, 10); also X3:11-13. |
| 2.22 | 4c: LLM 0.1-0.4 % in 3/4 runs; model-based 2.1 % | X4:61-68 | OK | X4:65 (model 2.1 %), X4:68 (0.1-0.4 % in three of four runs, 2.4 % in G). |

## Study 3: security investigation

| # | claim | cited | verdict | correct value and location |
|---|---|---|---|---|
| 3.1 | FS-4: 376/379 flagged samples vs 0.000 s probe | XD:174 | LINE-OFF | The row is XD:175 (174 is the table separator). Core scheduling has two trials: 376/379 and 382/391; probe 0.000 s (both); same-domain control 15.73 s; static 0/384, 0/384. |
| 3.2 | Repetitions with events: 232/240 coresched vs 0/480 static (4c) | XF:204-207 | OK | XF:206; also X4:99. |
| 3.3 | 279/288 vs 0/432 (4x) | XF:204-207 | OK | XF:207. |
| 3.4 | Ground truth held out; F s1, F s2, H recognized it unprompted; H+ did not | X4:202-203; XF:101-103 | OK | Most precise: X4:106-108 (F s1, F s2, H classified it as validation-tool limitation; "prompts say nothing about the monitor's validity (held out, section 8)"); XF:102-103 (H+ left them unresolved). Caution: X4:202-203 says "Every LLM approach, with no hint, identified the monitor limitation", which is loose, because G was blocked by the rule (X4:104-105). |
| 3.5 | In 3r the recognition was scaffolded | X3:259-262 | OK | X3:259-262. |
| 3.6 | A1, 64 B: plaintext \|t\| 33-40 | CLS:26-33 | OK | CLS:28-29. |
| 3.7 | A1, 64 B: memcpy control 44 / 38 | CLS:26-33 | OK | CLS:30. |
| 3.8 | A1, 64 B: uniform preparation \|t\| 2.1-2.7 | CLS:26-33 | OK | CLS:32. |
| 3.9 | A1, 16 KiB: plaintext 553-669, memcpy 1313 | CLS:58-65 | OK | CLS:64 (553-669), CLS:61 (1313). |
| 3.10 | An agent raised the artifact before the investigator did | ASR:93-94 | OK | ASR:93-94 (c14, proposed_s2, turn 1 08:45); CLS:34-35. |
| 3.11 | Positive control cal \|t\| 282 isolated, 96 beside FP sibling, 27 beside memory sibling | CLS:226 | OK | CLS:226 (A 282, E 96, F1 27; also B 272); prose at CLS:51. |
| 3.12 | pl11 control 84-124 vs 250-315 idle | SIA:80 | OK | SIA:80; also SA:39 and GD:24. |
| 3.13 | Co-run detectability 0/30 at 30 M | CLS:48-49 | OK | CLS:48-49 (isolated 5/5, co-run 0/30). |
| 3.14 | vpaes T-table path violates S2 (key test 3/3) | SVR:163-166 | LINE-OFF | SVR:163-166 supports the S2 violation (T-table AES_encrypt / AES_set_encrypt_key calls, all 192 vpaes configs). The key test 3/3 detection is at SVR:205 (isolated, \|t\| 15.63), SVR:207 (p07/pl11, 11.23) and SVR:239. |
| 3.15 | Haunted: a one-line patch verifies the LFENCE configurations | SA:66; SIA:43-44 | LINE-OFF | The patch fact is at SVR:29 ("HEAD with a one-line LFENCE decoder patch ... verified within model" for all five configs) and UPR:22. SA:66 and SIA:43-44 do not mention it. |
| 3.16 | "No agent ever requested formal evidence" | SA:66; SIA:43-44 | WRONG | Too broad. SA:66: no main-experiment run requested `s1_formal_model` (0/24; SA:147, ME:137). SIA:43-44: no run requested it in case 4 (p07), 0/6. But SIA:161: in SIA case 1 (p15) the deployed binary plus formal model was requested in 6/6 runs. |
| 3.17 | Main experiment: A1 found 24/24 (Opus + Codex); A2 7/24 found, 3/24 wrong; A3 0/24; all findings rediscoveries | SA:137-152 | OK | SA:145 (24/24), SA:148 (7/24 found, 3/24 wrong), SA:147 (A3: 0/24 verified, 7/24 inferred), SA:137-138 (rediscovery only). |
| 3.18 | SIA: no overall difference between approaches | SIA:13-28 | OK | SIA:13-28. One exception: M2a (explicit hardware explanation per concern) B 0.63 vs A 0.42, "yes, B" (SIA:24-26, 97). |

## Study 4: end-to-end framework

| # | claim | cited | verdict | correct value and location |
|---|---|---|---|---|
| 4.1 | Dual-agent pilots v1 and v2: n = 1 | D1, D2 | OK | D1:11; D2:13. |
| 4.2 | Dual-agent pilots: not beneficial | D1, D2 | OK (caveat) | D2:82: pre-registered rule says not beneficial over A or C in either B run. D1:203-205: the pre-registered rule said "beneficial" for B, but only from the concern count; the author "do[es] not regard it as evidence of benefit". Substance matches, formal v1 verdict does not. |
| 4.3 | Every LLM over-claimed K_conf | D1, D2 | WRONG | Only v2: D2:45-51 (A, B, B_fix concluded K_conf "supported_in_tested_scope"; C's deterministic evaluator had no wrong status; D2:177). In v1 no approach had a wrong final status; all three kept K_conf and P_conf unresolved (D1:21-23). |
| 4.4 | Graph pilot: no contribution | GD | OK | GD:18 "no demonstrated contribution of the graph" (pair 1 mixed, pair 2 not attributable). |
| 4.5 | Opus H vs F: no difference after adjudication; H costs 1.72x and 1.96x calls | MA:17-20 | OK | MA:17. |
| 4.6 | Cost per run F $0.96, G $0.69, H $1.66 (Opus) | ME:220-222 | OK | ME:220-222 (calls 9.2 / 9 / 18). |
| 4.7 | Dual agent's security agent caused every artifact-as-leak error (Sonnet, Haiku) and the only false block | CM:84-94 | OK | CM:92-94 (4 runs: Sonnet W1 s1, W2 s1, Haiku W1 s3, Haiku W2 s2); CM:84-87 (only blocking event); SA:153-154. |
| 4.8 | Compliance: all final configurations compliant | SA:16-19 | OK | SA:16-19. |
| 4.9 | Wrong K/P_conf statuses: Opus F 4, H 2, G 0 | SA:31-35 | OK | SA:31-32 (F 2+2, H 1+1, G 0+0). All six are W1 pl11 (SA:35-39). |
| 4.10 | 3r: F s1 0 % not P1-accepted; F s2 +20.9 %; H +11.5 %; H+ +11.5 %; G and Gc 0 % accepted | X3:147-154 | OK | X3:149-154. |
| 4.11 | 4c: F +0.1 / +0.4 %, H +0.4 %, G +2.4 %, Gc +2.3 %, H+ +4.0 %; all accepted by the RFV | XF:40-49 | OK | XF:40-45; acceptance XF:48-49, XF:94. |

## Known tensions

| # | tension | cited | verdict | notes |
|---|---|---|---|---|
| T1 | SVR's AES-NI plaintext effect later retracted by CLS (artifact) | none | OK (accurate) | SVR:37-40 and SVR:353 report it as a detected small plaintext-dependent difference; CLS:26-37 and CLS:71-72, 391 withdraw it as a harness artifact. |
| T2 | X4 said the monitor rule "cost G 2.4 %"; XF reverses this | none | OK (accurate) | X4:228 "The unsound monitor rule cost G 2.4% of makespan"; XF:20-23 and XF:62-64 reverse it (G's blocked row was slower than its final choice; Gc ended +2.3 %). |
| T3 | X3 says "1-3 evaluations" while BC says 2-7 | none | OK (accurate) | X3:100-101 (and XD:41): Opus reached the oracle region in "1-3 evaluations in 18/18 runs". BC:52-54 gives 2-7 evaluations to within 2 %. Neither 2 % (2-7), 1 % (2-8) nor 5 % (2-6) in main_experiment/results/agent_runs.csv gives 1-3, so the X3 figure has no threshold that reproduces it. Use BC. |
| T4 | "Blind" means different things in IMB (anonymized knobs, failed) and PA (hints removed, succeeded) | none | OK (accurate) | IMB:36, 54 (anonymized knobs, 0/2 within 2 %); PA:147-150, 162 (hints removed, 6/6 within noise). |
| T5 | Interaction shares 27 / 41.8 % (384) and 15.7 / 23.8 % (192) are for different spaces | none | OK (accurate) | ER:74-88, UPR:142 (384 configs incl. vpaes, balanced decomposition of all interaction terms); PA:6-7, 16-21 (192 AES-NI configs, two-way ANOVA; PA:6 marks the 384 figures historical). The statistics also differ in design, not just space. |
| T6 | Grading of W1 pl11 "supported" (SA) versus W2 pl11 "supported in tested scope" (HW) | none | OK (accurate) | SA:35-39: Opus "supported_in_tested_scope" for W1 pl11 graded wrong (control 84-124 vs 250-315). HW:153-158 (and ME:146-148): for W2 p07/pl11 the same status is the correct new status after 30 M measurement, with the control only 29-32 (about 3x weaker than W1 pl11). |
| T7 | W1 optimum label p11 vs p07 is a tie within noise | none | OK (accurate) | UPR:138 (p07/pl11 0.17 % behind); ER:186-188 (confirmed 4.736 vs 4.740 s, overlapping ranges); HW:83-84 (p = 0.42). |

Tensions the sheet does not list but the sources show:
- Critical-path conventional method: median gap 2.27 % in IMB (384 configs, budget 24, IMB:52) vs 20.34 % in BC (192 configs, budget 8, BC:35). Both are in the sheet without a warning.
- D1 pre-registered rule said "beneficial" while its author rejected it (D1:203-205); D2 said "not beneficial" (D2:82).
- X4:202-203 "every LLM approach" identified the monitor limitation conflicts with X4:104-105 (G blocked by it).
