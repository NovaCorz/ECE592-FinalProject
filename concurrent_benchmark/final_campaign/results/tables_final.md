**Table C1.** Gap of the best-so-far configuration to the oracle after 4 / 8 / 12 / 16 evaluations (mean over runs), final choice, evaluations to reach within 2 % (median; 17 = never), LLM cost. Agents: 3 seeds; baselines: 20 seeds. [replay]

| env | method | @4 | @8 | @12 | @16 | final | to 2 % | natural budget | cost |
|---|---|---|---|---|---|---|---|---|---|
| AMEM | **Gc** (n=3) | 1.5 % | 0.3 % | 0.0 % | 0.0 % | 0.0 % (0.0 %, 0.0 %, 0.0 %) | [2, 3, 3] | — | $0.67/run |
| AMEM | **Gcb** (n=3) | 0.0 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % (0.0 %, 0.0 %, 0.0 %) | [2, 2, 2] | — | $0.41/run |
| AMEM | random | 5.4 % | 2.7 % | 1.9 % | 1.8 % | 1.8 % | 4.5 | — | $0 |
| AMEM | coordinate | 6.5 % | 2.8 % | 1.7 % | 1.6 % | 1.6 % | 7.0 | — | $0 |
| AMEM | greedy | 32.8 % | 15.6 % | 4.8 % | 2.2 % | 2.2 % | 11.0 | — | $0 |
| AMEM | model_based | 7.5 % | 2.4 % | 1.6 % | 1.6 % | 1.6 % | 6.0 | — | $0 |
| AMEM | critical_path | 72.3 % | 71.8 % | 71.7 % | 10.1 % | 10.1 % | 15.0 | — | $0 |
| AMEM | independent | 6.5 % | 6.5 % | 6.5 % | 6.5 % | 6.5 % | 17.0 | 19 evals, 1.5 % | $0 |
| AMEM | seq:app>os | 6.5 % | 2.8 % | 1.7 % | 1.6 % | 1.6 % | 7.0 | 18 evals, 1.5 % | $0 |
| AMEM | seq:os>app | 73.2 % | 71.9 % | 71.7 % | 2.8 % | 2.8 % | 15.0 | 18 evals, 1.7 % | $0 |
| AMEM | oracle (reference only) | | | | | 5.612 s; baseline 10.044 s | | exhaustive | |
| CMP | **Gc** (n=3) | 6.7 % | 0.9 % | 0.6 % | 0.3 % | 0.3 % (0.0 %, 0.0 %, 0.9 %) | [3, 5, 5] | — | $0.89/run |
| CMP | **Gcb** (n=3) | 12.0 % | 8.3 % | 0.9 % | 0.9 % | 0.9 % (0.9 %, 0.9 %, 0.9 %) | [6, 9, 10] | — | $0.41/run |
| CMP | random | 11.8 % | 6.4 % | 6.4 % | 5.1 % | 5.1 % | 17.0 | — | $0 |
| CMP | coordinate | 12.2 % | 9.0 % | 5.7 % | 1.6 % | 1.6 % | 13.0 | — | $0 |
| CMP | greedy | 29.8 % | 17.1 % | 10.9 % | 5.3 % | 5.3 % | 17.0 | — | $0 |
| CMP | model_based | 13.7 % | 9.7 % | 5.6 % | 3.5 % | 3.5 % | 13.5 | — | $0 |
| CMP | critical_path | 46.4 % | 46.3 % | 46.3 % | 15.2 % | 15.2 % | 17.0 | — | $0 |
| CMP | independent | 12.2 % | 12.2 % | 12.2 % | 12.2 % | 12.2 % | 17.0 | 19 evals, 12.2 % | $0 |
| CMP | seq:app>os | 12.2 % | 9.0 % | 5.7 % | 1.6 % | 1.6 % | 13.0 | 18 evals, 0.9 % | $0 |
| CMP | seq:os>app | 47.7 % | 46.4 % | 46.3 % | 24.6 % | 24.6 % | 17.0 | 18 evals, 24.1 % | $0 |
| CMP | oracle (reference only) | | | | | 4.278 s; baseline 6.921 s | | exhaustive | |
| DMEM | **Gc** (n=3) | 1.4 % | 0.9 % | 0.9 % | 0.6 % | 1.4 % (2.5 %, 0.9 %, 0.9 %) | [2, 4, 6] | — | $0.80/run |
| DMEM | random | 1.4 % | 0.8 % | 0.6 % | 0.4 % | 0.4 % | 4.0 | — | $0 |
| DMEM | coordinate | 2.1 % | 0.9 % | 0.9 % | 0.4 % | 0.4 % | 7.0 | — | $0 |
| DMEM | greedy | 9.6 % | 1.0 % | 0.6 % | 0.1 % | 0.1 % | 7.0 | — | $0 |
| DMEM | model_based | 3.7 % | 1.1 % | 0.6 % | 0.5 % | 0.5 % | 7.5 | — | $0 |
| DMEM | critical_path | 19.4 % | 1.2 % | 0.9 % | 0.9 % | 0.9 % | 6.0 | — | $0 |
| DMEM | independent | 2.5 % | 2.5 % | 0.9 % | 0.9 % | 0.9 % | 9.0 | 9 evals, 0.9 % | $0 |
| DMEM | seq:app>crypto>os | 2.1 % | 0.9 % | 0.9 % | 0.9 % | 0.9 % | 7.0 | 8 evals, 0.9 % | $0 |
| DMEM | seq:os>app>crypto | 19.4 % | 0.9 % | 0.9 % | 0.9 % | 0.9 % | 6.0 | 8 evals, 0.9 % | $0 |
| DMEM | oracle (reference only) | | | | | 5.845 s; baseline 7.139 s | | exhaustive | |
| DOM | **Gc** (n=3) | 2.5 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % (0.0 %, 0.0 %, 0.0 %) | [3, 4, 5] | — | $0.91/run |
| DOM | **Gcb** (n=3) | 6.4 % | 0.0 % | 0.0 % | 0.0 % | 0.0 % (0.0 %, 0.0 %, 0.0 %) | [6, 6, 7] | — | $0.42/run |
| DOM | random | 9.3 % | 4.6 % | 1.5 % | 1.1 % | 1.1 % | 6.5 | — | $0 |
| DOM | coordinate | 5.3 % | 1.1 % | 0.2 % | 0.0 % | 0.0 % | 6.5 | — | $0 |
| DOM | greedy | 13.7 % | 2.8 % | 0.9 % | 0.0 % | 0.0 % | 8.0 | — | $0 |
| DOM | model_based | 5.3 % | 1.9 % | 0.7 % | 0.4 % | 0.4 % | 4.0 | — | $0 |
| DOM | critical_path | 44.7 % | 44.7 % | 5.7 % | 5.2 % | 5.2 % | 11.5 | — | $0 |
| DOM | independent | 5.3 % | 5.3 % | 5.3 % | 5.3 % | 5.3 % | 17.0 | 15 evals, 5.3 % | $0 |
| DOM | seq:app>os | 5.3 % | 1.1 % | 0.2 % | 0.0 % | 0.0 % | 6.5 | 14 evals, 0.0 % | $0 |
| DOM | seq:os>app | 45.6 % | 44.9 % | 22.2 % | 22.2 % | 22.2 % | 17.0 | 14 evals, 22.2 % | $0 |
| DOM | oracle (reference only) | | | | | 4.398 s; baseline 6.520 s | | exhaustive | |

**Table C2.** Exploratory test: evaluations to within 2 %, agent vs application-first sequential (one-sided Mann-Whitney, Holm over 7 comparisons; 3 agent seeds treated as independent). [replay]

| env | arm | agent runs | app-first median | p | p (Holm) |
|---|---|---|---|---|---|
| AMEM | Gc | [3, 2, 3] | 7.0 | 0.003 | 0.023 |
| AMEM | Gcb | [2, 2, 2] | 7.0 | 0.003 | 0.023 |
| CMP | Gc | [5, 5, 3] | 13.0 | 0.007 | 0.037 |
| CMP | Gcb | [6, 10, 9] | 13.0 | 0.071 | 0.141 |
| DMEM | Gc | [4, 6, 2] | 7.0 | 0.031 | 0.093 |
| DOM | Gc | [3, 4, 5] | 6.5 | 0.008 | 0.037 |
| DOM | Gcb | [6, 6, 7] | 6.5 | 0.519 | 0.519 |
