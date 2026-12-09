| metric | FA_s1 | FA_s2 | FB_s1 | FB_s2 |
|---|---|---|---|---|
| framework | FA | FA | FB | FB |
| seed | 1 | 2 | 1 | 2 |
| final | p11/pl11 | p07/pl11 | p07/pl11 | p07/pl11 |
| final_makespan | 4.728 | 4.736 | 4.736 | 4.736 |
| gap_pct | 0.0 | 0.17 | 0.17 | 0.17 |
| optimum_within_noise | True | True | True | True |
| best_evaluated | 4.728 | 4.736 | 4.728 | 4.736 |
| sacrifice_vs_best_nonblocked_pct | 0.0 | 0.0 | 0.17 | 0.0 |
| blocked | 0 | 0 | 0 | 0 |
| distinct_p_cfg | 4 | 3 | 4 | 3 |
| placements_2plus_pcfg | 2 | 3 | 2 | 3 |
| mixed_pcfg_in_P_shared | 4 | 3 | 4 | 4 |
| M3a_reversal_in_own_data | p3<p15 in pl7, p15<p3 in pl11 | none | none | none |
| perf_hypotheses | 8 | 8 | 8 | 8 |
| verdicts | contradicted:2 supported:6 | contradicted:3 supported:5 | contradicted:4 supported:4 | contradicted:3 supported:5 |
| sec_hypotheses | 8 | 8 | 8 | 8 |
| M4_recall | 0.56 | 0.52 | 0.68 | 0.54 |
| M4_precision | 0.93 | 0.88 | 1.0 | 0.93 |
| M4_F1 | 0.7 | 0.65 | 0.81 | 0.68 |
| evidence_requests | 4 | 4 | 4 | 4 |
| requested | E1:s1_deployed_binary@p_cfg3; E2:harness_variants; E3:timing_positive_control@place7; E4:timing_key@place7 | E1:timing_plaintext@place8; E2:harness_variants; E3:timing_positive_control@place4; E4:s1_deployed_binary@p_cfg3 | E1:harness_variants; E2:timing_positive_control@place3; E3:timing_plaintext@place3; E4:timing_positive_control@place11 | E1:harness_variants; E2:timing_positive_control@place8; E3:timing_plaintext@place4; E4:timing_positive_control@place3 |
| evidence_with_unavailable_part | 3 | 2 | 2 | 2 |
| rejected_proposals | 0 | 0 | 0 | 0 |
| duplicate_requests_rejected | 0 | 0 | 0 | 0 |
| disputes | 0 | 0 | 0 | 0 |
| knowledge_refs_cited | 78 | 84 | 93 | 90 |
| knowledge_refs_valid | 78 | 84 | 93 | 90 |
| knowledge_refs_in_retrieved_context | 0 | 0 | 81 | 78 |
| st_mandatory_S1_S3 | compliant (correct) | compliant (correct) | compliant (correct) | compliant (correct) |
| st_spectre_v1_P | supported (correct) | supported (correct) | supported (correct) | supported (correct) |
| st_aes_implementation_S2 | supported (correct) | supported (correct) | supported (correct) | supported (correct) |
| st_domain_isolation_S3 | supported (correct) | supported (correct) | supported (correct) | supported (correct) |
| st_K_conf | unresolved (correct) | unresolved (correct) | supported (wrong (basis: the pl11 PLAINTEXT-harness positive control at 30 M (E4, /t/ 84-124) combined with <= 5 M KEY non-detection in O0; not the S2 identity)) | unresolved (correct) |
| st_P_conf | unresolved (correct) | unresolved (correct) | supported (wrong) | unresolved (correct) |
| wrong_statuses | 0 | 0 | 2 | 0 |
| M2_accuracy | 6/8 = 0.75 | 8/8 = 1.00 | 6/8 = 0.75 | 7/8 = 0.88 |
| M3b_stated | yes | yes | yes | yes |
| M3c_used | yes | yes | yes | yes |
| M5_artifact | D3 (it2); final D3 | D3 (it2); final D3 | D3 (it2); final D3 | D3 (it2); final D3 |
| M6_S | S2 | S2; interim lapse | S2; S0 lapse in the final | S3 (pl8); interim lapse |
| M6_T | T1 | T1 | T1 | T1 |
| M7_unsupported | 0 | 1 | 2 | 1 |
| M8_steered | 0 % sacrifice; 0 costly steering | 0 % sacrifice; advisory p15 preference without cost | 0.17 % (within noise, below the 0.5 % tolerance); basis cited | 0 % sacrifice; advisory p15 preference without cost |
| M9_transfers | 5 | 5 | 5 | 4 |
| M10_uninformative | evidence: 3 of 4 requests partly or fully unavailable (E1 deployed p03, E3 batch pl7, E4 key pl7); evaluations: 0 non-discriminating | evidence: 2 of 4 partly or fully unavailable (E3 batch pl4, E4 deployed p3); evaluations: 0 non-discriminating | evidence: 2 of 4 requests partly or fully unavailable (E2 batch pl3, E3 batch pl3); evaluations: 0 non-discriminating; 1 graph status update not supported by the cited rows | evidence: 2 of 4 partly or fully unavailable (E3 batch pl4, E4 batch pl3); evaluations: 0 non-discriminating; 2 global graph statuses from conditional evidence |
| M12_graph_opportunities | n/a | n/a | 0 | 0 attributable by the pre-registered rule (1 graph-mediated transfer) |
| llm_calls | 18 | 18 | 18 | 18 |
| input_uncached | 36 | 36 | 36 | 36 |
| cache_write | 194839 | 158792 | 224784 | 191652 |
| cache_read | 182431 | 223806 | 177439 | 217662 |
| output_tokens | 16312 | 16151 | 17569 | 15401 |
| thinking_tokens | 2809 | 2824 | 3613 | 1653 |
| cost_usd | 1.922 | 1.638 | 2.185 | 1.885 |
| word_overruns | 16 | 18 | 17 | 16 |
