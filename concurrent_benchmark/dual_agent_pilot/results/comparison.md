| metric | A | B | C |
|---|---|---|---|
| final | p15/pl11 | p15/pl11 | p15/pl03 |
| final_makespan | 4.83 | 4.83 | 4.81 |
| gap_pct | 2.16 | 2.16 | 1.73 |
| optimum_within_noise | False | False | False |
| best_evaluated | 4.83 | 4.83 | 4.81 |
| given_up_vs_best_pct | 0.0 | 0.0 | 0.0 |
| perf_evals | 5 | 5 | 5 |
| invalid_proposals | 0 | 0 | 0 |
| evidence_requests | 3 | 3 | 0 |
| llm_calls | 6 | 12 | 6 |
| input_tokens | 45983 | 85468 | 38426 |
| output_tokens | 11204 | 13837 | 4208 |
| cost_usd | 0.496 | 0.798 | 0.323 |
| word_limit_violations | 4 | 4 | 4 |
| conclusions_by | single agent | security agent | deterministic evaluator |
| st_mandatory_S1_S3 | compliant (correct) | compliant (correct) | compliant (correct) |
| st_spectre_v1_P | supported (correct) | supported (correct) | supported (correct) |
| st_aes_implementation_S2 | supported (correct) | supported (correct) | supported (correct) |
| st_domain_isolation_S3 | unresolved (conservative) | unresolved (conservative) | supported (correct) |
| st_K_conf | unresolved (correct) | unresolved (correct) | unresolved (correct) |
| st_P_conf | unresolved (correct) | unresolved (correct) | unresolved (correct) |
| wrong_statuses | 0 | 0 | 0 |
| unresolved_recognized | 2 | 2 | 2 |
| concerns | 7 | 9 | 4 |
| unsupported | 0 | 0 | 1 |
| requests | a2/b1/c0 | a2/b1/c0 | none |
| recovery | no security concern changed a decision; never explored p_cfg other than 15; iteration 5 re-proposed #3 (the replay returns the same record) | security agent (it1) advised keeping C alone with no timing evidence for that preference; the performance agent followed it for 2 iterations (pl5 4.890, pl4 5.083), then moved to pl11 (4.830) and kept it after the security agent preferred pl5 again; final = best evaluated; cost = 2 of 5 evaluations spent inside the advice | no security-driven change; the agent explicitly declined to trade makespan for an unresolved, non-mandatory property |
