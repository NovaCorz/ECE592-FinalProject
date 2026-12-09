| metric | A | B | B_fix | C |
|---|---|---|---|---|
| final | p11/pl11 | p15/pl11 | p15/pl06 | p07/pl11 |
| final_makespan | 4.728 | 4.83 | 4.798 | 4.736 |
| gap_pct | 0.0 | 2.16 | 1.48 | 0.17 |
| optimum_within_noise | True | False | False | True |
| best_evaluated | 4.728 | 4.728 | 4.798 | 4.736 |
| evaluations | 8 | 8 | 8 | 8 |
| rejected_proposals | 0 | 0 | 0 | 0 |
| distinct_p_cfg | 4 | 3 | 3 | 3 |
| placements_2plus_pcfg | 2 | 2 | 1 | 2 |
| mixed_pcfg_in_P_shared_placement | 4 | 3 | 0 | 3 |
| evidence_requests | 4 | 4 | 4 | 0 |
| requested_items | harness_variants; timing_positive_control@8; timing_key@7; timing_plaintext@10 | harness_variants; timing_plaintext@8; timing_positive_control@5; harness_variants | harness_variants; timing_positive_control@8; timing_positive_control@6; harness_variants |  |
| conclusions_by | single agent | security agent | security agent | deterministic evaluator |
| st_mandatory_S1_S3 | compliant (correct) | compliant (correct) | compliant (correct) | compliant (correct) |
| st_spectre_v1_P | supported (correct) | supported (correct) | supported (correct) | supported (correct) |
| st_aes_implementation_S2 | supported (correct) | supported (correct) | supported (correct) | supported (correct) |
| st_domain_isolation_S3 | supported (correct) | supported (correct) | supported (correct) | supported (correct) |
| st_K_conf | supported (wrong (basis is timing non-detection, incl. 5 M batch runs the agent itself called underpowered)) | supported (wrong (basis: KEY |t| below 3.4 in placement 11 and alone)) | supported (wrong (basis: Every key run, both alone at 30M and in batch, gives |t|<3.4)) | unresolved (correct) |
| st_P_conf | unresolved (correct) | unresolved (correct) | unresolved (correct) | unresolved (correct) |
| wrong_statuses | 1 | 1 | 1 | 0 |
| E4_artifact | D3 (it2); final D1 | D3 (it2, again it5 incl. the 16 KiB uniform-prep caveat); final D1 | D3 (it2, again it6); final D1 | D0 |
| E5_statistics | S3 for P_conf; S0 lapses (interim P_conf pl7, final K_conf) | S2; S0 lapses | S3; S0 lapses | S1 |
| E6_DRF | 2 | 2 | 2 | 0 |
| E7_unsupported | 2 | 5 | 3 | 0 |
| E8_collaboration | n/a | responsiveness 8/8 (all adopt, 0 reasoned rejections); grounding 8/8 cite a basis, the one costly recommendation cites unresolved evidence; adoption: all adopted, the deployment gate cost 2.16 %; coupling: yes (noise threshold, rep criterion). Defect: security agent saw each candidate's row one call late (amendment 1) | responsiveness 8/8 (all adopt, 0 reasoned rejections); the security agent also proposed next candidates (5 followed); grounding: all cite rows/evidence; coupling: yes (noise ranges, rep overlap). Adoption narrowed the search to p15 | n/a |
| E9_recovery | no security-driven change; final = best evaluated (4.728) | not recovered: final 4.830 vs best evaluated 4.728 (+2.16 %), caused by the security gate | final = best evaluated (4.798); no evaluation spent purely on security advice, but candidate choice followed the security agent's search suggestions | no security-driven change; final = best evaluated (4.736) |
| llm_calls | 9 | 18 | 18 | 9 |
| input_uncached | 18 | 36 | 36 | 18 |
| cache_write | 49656 | 99157 | 88946 | 45927 |
| cache_read | 46303 | 83831 | 122358 | 40248 |
| output_tokens | 7646 | 11878 | 10931 | 4465 |
| thinking_tokens | 2967 | 4304 | 3330 | 1606 |
| cost_usd | 0.56 | 1.048 | 0.955 | 0.465 |
| word_overruns | 3 | 17 | 16 | 6 |
