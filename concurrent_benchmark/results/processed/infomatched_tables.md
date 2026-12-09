### W1: per run (oracle best 4.728 s; best confirmed 4.736 s)

| run | condition | selected | oracle gap % | confirmed median (s) | confirmed gap % | first eval within 2% | gap % at 4 / 8 / 12 evals | tokens | cost USD | pred. MAPE % |
|---|---|---|---|---|---|---|---|---|---|---|
| coordinate_s0 | black-box conventional | p07_aesni_pl11 | 0.17 | 4.736 | 0.00 | 24 | 20.3 / 19.9 / 19.7 |  |  |  |
| greedy_s0 | black-box conventional | p07_aesni_pl11 | 0.17 | 4.736 | 0.00 | 20 | 20.3 / 2.3 / 2.3 |  |  |  |
| greedy_s1 | black-box conventional | p13_aesni_pl07 | 2.55 | 4.840 | 2.19 | never | 34.4 / 28.8 / 19.1 |  |  |  |
| model_based_s0 | black-box conventional | p05_aesni_pl06 | 2.84 | 4.847 | 2.33 | never | 24.4 / 2.8 / 2.8 |  |  |  |
| model_based_s1 | black-box conventional | p07_aesni_pl11 | 0.17 | 4.736 | 0.00 | 6 | 22.8 / 0.2 / 0.2 |  |  |  |
| model_based_s2 | black-box conventional | p11_aesni_pl11 | 0.00 | 4.740 | 0.07 | 16 | 2.9 / 2.9 / 2.0 |  |  |  |
| random_s0 | black-box conventional | p15_aesni_pl06 | 1.48 | 4.858 | 2.57 | 14 | 9.6 / 9.6 / 3.1 |  |  |  |
| random_s1 | black-box conventional | p14_aesni_pl06 | 4.21 | 4.856 | 2.53 | never | 4.2 / 4.2 / 4.2 |  |  |  |
| independent_s0 | layer-wise conventional | p02_aesni_pl08 | 20.33 | 5.706 | 20.47 | never | 34.4 / 34.4 / 34.4 |  |  |  |
| seq_app_first_s0 | layer-wise conventional | p07_aesni_pl11 | 0.17 | 4.736 | 0.00 | 24 | 20.7 / 19.9 / 19.7 |  |  |  |
| seq_sched_first_s0 | layer-wise conventional | p01_aesni_pl07 | 2.31 | 4.886 | 3.15 | never | 34.4 / 34.4 / 34.4 |  |  |  |
| critical_path_s0 | critical-path (per-job feedback + structure) | p14_aesni_pl06 | 4.21 | 4.856 | 2.53 | never | 34.4 / 23.8 / 17.9 |  |  |  |
| critical_path_s1 | critical-path (per-job feedback + structure) | p07_aesni_pl03 | 2.27 | 4.845 | 2.30 | never | 34.4 / 15.6 / 3.2 |  |  |  |
| critical_path_s2 | critical-path (per-job feedback + structure) | p01_aesni_pl03 | 1.94 | 4.865 | 2.73 | 8 | 34.4 / 1.9 / 1.9 |  |  |  |
| model_perjob_s0 | per-job model (per-job feedback + structure) | p11_aesni_pl11 | 0.00 | 4.740 | 0.07 | 22 | 24.4 / 2.9 / 2.9 |  |  |  |
| model_perjob_s1 | per-job model (per-job feedback + structure) | p07_aesni_pl11 | 0.17 | 4.736 | 0.00 | 6 | 22.8 / 0.2 / 0.2 |  |  |  |
| model_perjob_s2 | per-job model (per-job feedback + structure) | p05_aesni_pl06 | 2.84 | 4.847 | 2.33 | never | 2.9 / 2.0 / 2.8 |  |  |  |
| blind_opus_s0 | LLM blind (makespan, no knowledge) | p11_aesni_pl06 | 2.13 | 4.853 | 2.46 | never | 34.4 / 2.2 / 2.2 | 127122 | 0.87 | 8.5 |
| blind_opus_s1 | LLM blind (makespan, no knowledge) | p11_aesni_pl06 | 2.13 | 4.853 | 2.46 | 8 | 34.4 / 1.5 / 1.5 | 131039 | 0.86 | 9.0 |
| mkonly_opus_s0 | LLM makespan-only (makespan + descriptions) | p07_aesni_pl11 | 0.17 | 4.736 | 0.00 | 5 | 4.3 / 2.1 / 0.2 | 169806 | 1.44 | 5.6 |
| mkonly_opus_s1 | LLM makespan-only (makespan + descriptions) | p11_aesni_pl11 | 0.00 | 4.740 | 0.07 | 4 | 1.7 / 2.1 / 0.2 | 184879 | 1.41 | 5.3 |
| generic_codex_s0 | LLM full (per-job feedback + descriptions) | p11_aesni_pl11 | 0.00 | 4.740 | 0.07 | 3 | 2.1 / 0.2 / 0.0 | 479313 |  | 3.9 |
| generic_opus_s0r | LLM full (per-job feedback + descriptions) | p07_aesni_pl11 | 0.17 | 4.736 | 0.00 | 2 | 1.7 / 0.2 / 0.2 | 245643 | 2.06 | 5.5 |
| generic_opus_s1 | LLM full (per-job feedback + descriptions) | p07_aesni_pl11 | 0.17 | 4.736 | 0.00 | 5 | 2.1 / 0.2 / 0.2 | 191742 | 1.83 | 5.5 |
| crosslayer_codex_s0 | LLM full + cross-layer hints (earlier condition) | p07_aesni_pl11 | 0.17 | 4.736 | 0.00 | 3 | 2.1 / 0.2 / 0.2 | 490218 |  | 4.9 |
| crosslayer_opus_s0 | LLM full + cross-layer hints (earlier condition) | p07_aesni_pl11 | 0.17 | 4.736 | 0.00 | 2 | 1.5 / 1.5 / 1.5 | 329114 | 3.64 | 4.8 |
| crosslayer_opus_s1 | LLM full + cross-layer hints (earlier condition) | p07_aesni_pl11 | 0.17 | 4.736 | 0.00 | 3 | 2.1 / 0.2 / 0.2 | 274666 | 3.18 | 6.4 |
| crosslayer_sonnet_s0r | LLM full + cross-layer hints (earlier condition) | p11_aesni_pl11 | 0.00 | 4.740 | 0.07 | 5 | 2.1 / 0.2 / 0.2 | 303142 | 1.71 | 3.5 |

### W1: per condition

| condition | feedback | knowledge | runs | oracle gap % median (min–max) | confirmed gap % median | runs selecting within 2% | runs ever within 2% | median first eval within 2% | median gap % at 4 / 8 / 12 | mean tokens | mean cost USD | median pred. MAPE % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| black-box conventional | makespan | none | 8 | 0.82 (0.00–4.21) | 1.13 | 5/8 | 5/8 | 22.0 | 20.3 / 3.5 / 3.0 |  |  |  |
| layer-wise conventional | makespan | layer structure | 3 | 2.31 (0.17–20.33) | 3.15 | 1/3 | 1/3 | never | 34.4 / 34.4 / 34.4 |  |  |  |
| critical-path (per-job feedback + structure) | makespan + per-job | structural | 3 | 2.27 (1.94–4.21) | 2.53 | 1/3 | 1/3 | never | 34.4 / 15.6 / 3.2 |  |  |  |
| per-job model (per-job feedback + structure) | makespan + per-job | structural | 3 | 0.17 (0.00–2.84) | 0.07 | 2/3 | 2/3 | 22.0 | 22.8 / 2.0 / 2.8 |  |  |  |
| LLM blind (makespan, no knowledge) | makespan | none | 2 | 2.13 (2.13–2.13) | 2.46 | 0/2 | 1/2 | never | 34.4 / 1.8 / 1.8 | 129080 | 0.86 | 8.7 |
| LLM makespan-only (makespan + descriptions) | makespan | prose descriptions | 2 | 0.08 (0.00–0.17) | 0.04 | 2/2 | 2/2 | 4.5 | 3.0 / 2.1 / 0.2 | 177342 | 1.42 | 5.5 |
| LLM full (per-job feedback + descriptions) | makespan + per-job | prose descriptions | 3 | 0.17 (0.00–0.17) | 0.00 | 3/3 | 3/3 | 3.0 | 2.1 / 0.2 / 0.2 | 305566 | 1.94 | 5.5 |
| LLM full + cross-layer hints (earlier condition) | makespan + per-job + diagnostics | descriptions + hints | 4 | 0.17 (0.00–0.17) | 0.00 | 4/4 | 4/4 | 3.0 | 2.1 / 0.2 / 0.2 | 349285 | 2.84 | 4.8 |

### W2: per run (oracle best 5.757 s; best confirmed 5.748 s)

| run | condition | selected | oracle gap % | confirmed median (s) | confirmed gap % | first eval within 2% | gap % at 4 / 8 / 12 evals | tokens | cost USD | pred. MAPE % |
|---|---|---|---|---|---|---|---|---|---|---|
| model_based_s0 | black-box conventional | p13_aesni_pl11 | 0.24 | 5.774 | 0.45 | 6 | 10.2 / 0.2 / 0.2 |  |  |  |
| independent_s0 | layer-wise conventional | p11_aesni_pl06 | 9.28 | 6.301 | 9.63 | never | 20.7 / 15.3 / 15.6 |  |  |  |
| seq_app_first_s0 | layer-wise conventional | p11_aesni_pl11 | 1.45 | 5.764 | 0.28 | 24 | 20.5 / 19.7 / 20.0 |  |  |  |
| seq_sched_first_s0 | layer-wise conventional | p04_aesni_pl06 | 10.21 | 6.345 | 10.39 | never | 20.7 / 15.6 / 15.6 |  |  |  |
| critical_path_s0 | critical-path (per-job feedback + structure) | p11_aesni_pl02 | 9.66 | 6.309 | 9.75 | never | 11.3 / 10.3 / 10.3 |  |  |  |
| model_perjob_s0 | per-job model (per-job feedback + structure) | p05_aesni_pl11 | 0.44 | 5.767 | 0.33 | 6 | 10.2 / 0.2 / 0.2 |  |  |  |
| mkonly_opus_s0 | LLM makespan-only (makespan + descriptions) | p13_aesni_pl11 | 0.24 | 5.774 | 0.45 | 6 | 9.1 / 0.4 / 0.4 | 165456 | 1.27 | 4.7 |
| generic_opus_s0 | LLM full (per-job feedback + descriptions) | p03_aesni_pl11 | 0.29 | 5.768 | 0.35 | 3 | 0.4 / 0.8 / 0.3 | 182517 | 1.57 | 2.8 |

### W2: per condition

| condition | feedback | knowledge | runs | oracle gap % median (min–max) | confirmed gap % median | runs selecting within 2% | runs ever within 2% | median first eval within 2% | median gap % at 4 / 8 / 12 | mean tokens | mean cost USD | median pred. MAPE % |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| black-box conventional | makespan | none | 1 | 0.24 (0.24–0.24) | 0.45 | 1/1 | 1/1 | 6.0 | 10.2 / 0.2 / 0.2 |  |  |  |
| layer-wise conventional | makespan | layer structure | 3 | 9.28 (1.45–10.21) | 9.63 | 1/3 | 1/3 | never | 20.7 / 15.6 / 15.6 |  |  |  |
| critical-path (per-job feedback + structure) | makespan + per-job | structural | 1 | 9.66 (9.66–9.66) | 9.75 | 0/1 | 0/1 | never | 11.3 / 10.3 / 10.3 |  |  |  |
| per-job model (per-job feedback + structure) | makespan + per-job | structural | 1 | 0.44 (0.44–0.44) | 0.33 | 1/1 | 1/1 | 6.0 | 10.2 / 0.2 / 0.2 |  |  |  |
| LLM makespan-only (makespan + descriptions) | makespan | prose descriptions | 1 | 0.24 (0.24–0.24) | 0.45 | 1/1 | 1/1 | 6.0 | 9.1 / 0.4 / 0.4 | 165456 | 1.27 | 4.7 |
| LLM full (per-job feedback + descriptions) | makespan + per-job | prose descriptions | 1 | 0.29 (0.29–0.29) | 0.35 | 1/1 | 1/1 | 3.0 | 0.4 / 0.8 / 0.3 | 182517 | 1.57 | 2.8 |

### W1 pre-registered contrasts (Opus runs only unless stated)

| contrast | n A / n B | oracle gap % median A / B | median first eval within 2% A / B | median gap % at 8 evals A / B | runs ever within 2% A / B |
|---|---|---|---|---|---|
| feedback: per-job times (LLM full vs LLM makespan-only) | 2 / 2 | 0.17 / 0.08 | 3.5 / 4.5 | 0.2 / 2.1 | 2/2 / 2/2 |
| knowledge: prose descriptions (LLM makespan-only vs LLM blind) | 2 / 2 | 0.08 / 2.13 | 4.5 / never | 2.1 / 1.8 | 2/2 / 1/2 |
| decision, no knowledge, makespan feedback (LLM blind vs black-box conventional) | 2 / 8 | 2.13 / 0.82 | never / 22.0 | 1.8 / 3.5 | 1/2 / 5/8 |
| decision, per-job feedback + knowledge (LLM full vs critical-path / per-job model) | 2 / 6 | 0.17 / 2.11 | 3.5 / never | 0.2 / 2.5 | 2/2 / 3/6 |
| feedback+structure for conventional (critical-path/per-job vs black-box) | 6 / 8 | 2.11 / 0.82 | never / 22.0 | 2.5 / 3.5 | 3/6 / 5/8 |
| decision, as above but LLM full incl. Codex | 3 / 6 | 0.17 / 2.11 | 3.0 / never | 0.2 / 2.5 | 3/3 / 3/6 |
