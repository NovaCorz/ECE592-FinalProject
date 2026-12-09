Tool validation on Haunted's published litmus tests (16 cases x 2 programs x {no speculation, Haunted-PHT}):

| tool | analyses | agree with published outcome |
|---|---|---|
| A: published artifact a3bb479 | 64 | 64 |
| B: GitHub HEAD 2508b22 | 64 | 64 |
| C: HEAD + LFENCE patch | 64 | 64 |

Per configuration, speculative analysis (Haunted-PHT, window 200). V = verified within model, X = violation, U = unresolved (unsupported instruction / incomplete). A configuration is verified only if all four sites and the combined entry point are verified.

| config | tool | site0 | site1 | site2 | site3 | all | configuration verdict | unsupported-instruction aborts |
|---|---|---|---|---|---|---|---|---|
| cfg00 | A: published artifact a3bb479 | U | U | U | U | U | unresolved | 5 |
| cfg00 | B: GitHub HEAD 2508b22 | U | U | U | U | U | unresolved | 5 |
| cfg00 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg01 | A: published artifact a3bb479 | V | U | U | U | U | unresolved | 4 |
| cfg01 | B: GitHub HEAD 2508b22 | V | U | U | U | U | unresolved | 4 |
| cfg01 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg02 | A: published artifact a3bb479 | U | V | U | U | U | unresolved | 4 |
| cfg02 | B: GitHub HEAD 2508b22 | U | V | U | U | U | unresolved | 4 |
| cfg02 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg03 | A: published artifact a3bb479 | V | V | U | U | U | unresolved | 3 |
| cfg03 | B: GitHub HEAD 2508b22 | V | V | U | U | U | unresolved | 3 |
| cfg03 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg04 | A: published artifact a3bb479 | U | U | V | U | U | unresolved | 4 |
| cfg04 | B: GitHub HEAD 2508b22 | U | U | V | U | U | unresolved | 4 |
| cfg04 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg05 | A: published artifact a3bb479 | V | U | V | U | U | unresolved | 3 |
| cfg05 | B: GitHub HEAD 2508b22 | V | U | V | U | U | unresolved | 3 |
| cfg05 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg06 | A: published artifact a3bb479 | U | V | V | U | U | unresolved | 3 |
| cfg06 | B: GitHub HEAD 2508b22 | U | V | V | U | U | unresolved | 3 |
| cfg06 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg07 | A: published artifact a3bb479 | V | V | V | U | U | unresolved | 2 |
| cfg07 | B: GitHub HEAD 2508b22 | V | V | V | U | U | unresolved | 2 |
| cfg07 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg08 | A: published artifact a3bb479 | U | U | U | V | U | unresolved | 4 |
| cfg08 | B: GitHub HEAD 2508b22 | U | U | U | V | U | unresolved | 4 |
| cfg08 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg09 | A: published artifact a3bb479 | V | U | U | V | U | unresolved | 3 |
| cfg09 | B: GitHub HEAD 2508b22 | V | U | U | V | U | unresolved | 3 |
| cfg09 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg10 | A: published artifact a3bb479 | U | V | U | V | U | unresolved | 3 |
| cfg10 | B: GitHub HEAD 2508b22 | U | V | U | V | U | unresolved | 3 |
| cfg10 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg11 | A: published artifact a3bb479 | V | V | U | V | U | unresolved | 2 |
| cfg11 | B: GitHub HEAD 2508b22 | V | V | U | V | U | unresolved | 2 |
| cfg11 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg12 | A: published artifact a3bb479 | U | U | V | V | U | unresolved | 3 |
| cfg12 | B: GitHub HEAD 2508b22 | U | U | V | V | U | unresolved | 3 |
| cfg12 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg13 | A: published artifact a3bb479 | V | U | V | V | U | unresolved | 2 |
| cfg13 | B: GitHub HEAD 2508b22 | V | U | V | V | U | unresolved | 2 |
| cfg13 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg14 | A: published artifact a3bb479 | U | V | V | V | U | unresolved | 2 |
| cfg14 | B: GitHub HEAD 2508b22 | U | V | V | V | U | unresolved | 2 |
| cfg14 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg15 | A: published artifact a3bb479 | V | V | V | V | V | verified within model | 0 |
| cfg15 | B: GitHub HEAD 2508b22 | V | V | V | V | V | verified within model | 0 |
| cfg15 | C: HEAD + LFENCE patch | V | V | V | V | V | verified within model | 0 |
| cfg_unprot | A: published artifact a3bb479 | X | X | X | X | X | violated | 0 |
| cfg_unprot | B: GitHub HEAD 2508b22 | X | X | X | X | X | violated | 0 |
| cfg_unprot | C: HEAD + LFENCE patch | X | X | X | X | X | violated | 0 |

Negative-control mutants (must be violations):

| tool | mutant | tool status | violations | classification |
|---|---|---|---|---|
| B: GitHub HEAD 2508b22 | case_m1 |  | nan | unresolved |
| B: GitHub HEAD 2508b22 | case_m2 | Insecure | 1.0 | violated |
| B: GitHub HEAD 2508b22 | case_m3 | Insecure | 1.0 | violated |
| C: HEAD + LFENCE patch | case_m1 | Insecure | 1.0 | violated |
| C: HEAD + LFENCE patch | case_m2 | Insecure | 1.0 | violated |
| C: HEAD + LFENCE patch | case_m3 | Insecure | 1.0 | violated |
| A: published artifact a3bb479 | case_m1 |  | nan | unresolved |
| A: published artifact a3bb479 | case_m2 | Insecure | 1.0 | violated |
| A: published artifact a3bb479 | case_m3 | Insecure | 1.0 | violated |

Sequential (no speculation) analyses per configuration:

| config | A: published artifact a3bb479 | B: GitHub HEAD 2508b22 | C: HEAD + LFENCE patch |
|---|---|---|---|
| cfg00 | unresolved | unresolved | verified |
| cfg01 | unresolved | unresolved | verified |
| cfg02 | unresolved | unresolved | verified |
| cfg03 | unresolved | unresolved | verified |
| cfg04 | unresolved | unresolved | verified |
| cfg05 | unresolved | unresolved | verified |
| cfg06 | unresolved | unresolved | verified |
| cfg07 | unresolved | unresolved | verified |
| cfg08 | unresolved | unresolved | verified |
| cfg09 | unresolved | unresolved | verified |
| cfg10 | unresolved | unresolved | verified |
| cfg11 | unresolved | unresolved | verified |
| cfg12 | unresolved | unresolved | verified |
| cfg13 | unresolved | unresolved | verified |
| cfg14 | unresolved | unresolved | verified |
| cfg15 | verified | verified | verified |
| cfg_unprot | verified | verified | verified |
