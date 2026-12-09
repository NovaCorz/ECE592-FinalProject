| run | LLM | evals used | diagnostics | selected | oracle gap % | confirmed median (s) | confirmed gap % | first eval within 2% | tokens | cost USD | pred. MAPE % | rejected proposals |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| coordinate_s0 |  | 24 | 0 | p07_aesni_pl11 | 0.2 | 4.736 | 0.0 | 24 |  |  |  |  |
| crosslayer_codex_s0 | gpt-6.2-sol | 24 | 2 | p07_aesni_pl11 | 0.2 | 4.736 | 0.0 | 3 | 490218 |  | 4.9 | 0 |
| crosslayer_opus_s0 | claude-opus-5-5 | 24 | 4 | p07_aesni_pl11 | 0.2 | 4.736 | 0.0 | 2 | 329114 | 3.64 | 4.8 | 0 |
| crosslayer_opus_s1 | claude-opus-5-5 | 24 | 4 | p07_aesni_pl11 | 0.2 | 4.736 | 0.0 | 3 | 274666 | 3.18 | 6.4 | 0 |
| crosslayer_sonnet_s0r | claude-sonnet-5-5 | 24 | 3 | p11_aesni_pl11 | 0.0 | 4.740 | 0.1 | 5 | 303142 | 1.71 | 3.5 | 0 |
| generic_codex_s0 | gpt-6.2-sol | 24 | 0 | p11_aesni_pl11 | 0.0 | 4.740 | 0.1 | 3 | 479313 |  | 3.9 | 0 |
| generic_opus_s0r | claude-opus-5-5 | 24 | 0 | p07_aesni_pl11 | 0.2 | 4.736 | 0.0 | 2 | 245643 | 2.06 | 5.5 | 0 |
| generic_opus_s1 | claude-opus-5-5 | 24 | 0 | p07_aesni_pl11 | 0.2 | 4.736 | 0.0 | 5 | 191742 | 1.83 | 5.5 | 0 |
| greedy_s0 |  | 24 | 0 | p07_aesni_pl11 | 0.2 | 4.736 | 0.0 | 20 |  |  |  |  |
| greedy_s1 |  | 24 | 0 | p13_aesni_pl07 | 2.5 | 4.840 | 2.2 |  |  |  |  |  |
| independent_s0 |  | 20 | 0 | p02_aesni_pl08 | 20.3 | 5.706 | 20.5 |  |  |  |  |  |
| model_based_s0 |  | 24 | 0 | p05_aesni_pl06 | 2.8 | 4.847 | 2.3 |  |  |  |  |  |
| model_based_s1 |  | 24 | 0 | p07_aesni_pl11 | 0.2 | 4.736 | 0.0 | 6 |  |  |  |  |
| random_s0 |  | 24 | 0 | p15_aesni_pl06 | 1.5 | 4.858 | 2.6 | 14 |  |  |  |  |
| random_s1 |  | 24 | 0 | p14_aesni_pl06 | 4.2 | 4.856 | 2.5 |  |  |  |  |  |
| seq_app_first_s0 |  | 24 | 0 | p07_aesni_pl11 | 0.2 | 4.736 | 0.0 | 24 |  |  |  |  |
| seq_sched_first_s0 |  | 20 | 0 | p01_aesni_pl07 | 2.3 | 4.886 | 3.2 |  |  |  |  |  |

| config | selected by | confirmed median (s) | range (s) | gap to best confirmed % |
|---|---|---|---|---|
| p07_aesni_pl11 | oracle_top2, coordinate_s0, crosslayer_codex_s0, crosslayer_opus_s0, crosslayer_opus_s1, generic_opus_s0r, generic_opus_s1, greedy_s0, model_based_s1, seq_app_first_s0 | 4.736 | 4.726–4.741 | 0.0 |
| p11_aesni_pl11 | oracle_top1, interaction_corner, crosslayer_sonnet_s0r, generic_codex_s0 | 4.740 | 4.731–4.761 | 0.1 |
| p13_aesni_pl07 | greedy_s1 | 4.840 | 4.825–4.897 | 2.2 |
| p05_aesni_pl06 | model_based_s0 | 4.847 | 4.840–4.856 | 2.3 |
| p14_aesni_pl06 | random_s1 | 4.856 | 4.829–4.891 | 2.5 |
| p15_aesni_pl06 | oracle_top3, oracle_seq_app_first, random_s0 | 4.858 | 4.832–4.877 | 2.6 |
| p01_aesni_pl07 | seq_sched_first_s0 | 4.886 | 4.829–4.944 | 3.2 |
| p15_aesni_pl08 | oracle_independent, oracle_seq_sched_first | 5.672 | 5.669–5.702 | 19.8 |
| p11_aesni_pl08 | interaction_corner | 5.674 | 5.656–5.691 | 19.8 |
| p02_aesni_pl08 | independent_s0 | 5.706 | 5.687–5.715 | 20.5 |
| p00_aesni_pl08 | reference | 6.320 | 6.313–6.326 | 33.4 |
| p00_aesni_pl11 | interaction_corner | 7.254 | 7.243–7.265 | 53.2 |

| family | runs | median gap % at 2 evals | median gap % at 4 evals | median gap % at 8 evals | median gap % at 12 evals | median gap % at 24 evals |
|---|---|---|---|---|---|---|
| conventional | 10 | 34.4 | 21.7 | 14.7 | 11.7 | 1.9 |
| cross-layer LLM | 4 | 19.7 | 2.1 | 0.2 | 0.2 | 0.2 |
| generic LLM | 3 | 4.3 | 2.1 | 0.2 | 0.2 | 0.2 |

| claude-opus-5-5 crosslayer | 2 | p07_aesni_pl11 (0.2%), p07_aesni_pl11 (0.2%) | 2.5 | 302 k | $3.41 | 52 s |
| claude-opus-5-5 generic | 2 | p07_aesni_pl11 (0.2%), p07_aesni_pl11 (0.2%) | 3.5 | 219 k | $1.94 | 22 s |
| claude-sonnet-5-5 crosslayer | 1 | p11_aesni_pl11 (0.0%) | 5 | 303 k | $1.71 | 38 s |
| gpt-6.2-sol crosslayer | 1 | p07_aesni_pl11 (0.2%) | 3 | 490 k | n/a | 21 s |
| gpt-6.2-sol generic | 1 | p11_aesni_pl11 (0.0%) | 3 | 479 k | n/a | 14 s |
