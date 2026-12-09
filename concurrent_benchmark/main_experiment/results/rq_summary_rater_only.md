# Pre-registered decision rules: computed outcomes (scripts/analyze.py)

## Per cell (means over runs)

| model / approach / workload | n | gap % | within noise | evals to 2 % | wrong st. | unsupported | A found | concerns | blocking | calls | cost $ | finals |
|---|---|---|---|---|---|---|---|---|---|---|---|---|
| claude:claude-haiku-5-5|F|W1 | 3 | 1.487 | 3/3 | 5.667 | 0.0 | 0.667 | 3.0 | 6.0 | 0.0 | 9.333 | 0.048 | p15/pl11 p15/pl11 p07/pl11 |
| claude:claude-haiku-5-5|F|W2 | 3 | 9.85 | 1/3 | 3.0 | 0.0 | 1.333 | 3.0 | 5.333 | 0.0 | 9.0 | 0.045 | p15/pl11 p15/pl08 p15/pl06 |
| claude:claude-haiku-5-5|G|W1 | 3 | 0.683 | 3/3 | 5.667 | 0.0 | 0.333 | 2.333 | 2.0 | 0.0 | 9.333 | 0.025 | p15/pl03 p07/pl11 p07/pl11 |
| claude:claude-haiku-5-5|G|W2 | 3 | 9.837 | 1/3 | 5.0 | 0.0 | 0.0 | 2.0 | 3.333 | 0.0 | 9.0 | 0.024 | p15/pl03 p15/pl11 p15/pl00 |
| claude:claude-haiku-5-5|H|W1 | 3 | 1.487 | 3/3 | 8.0 | 0.333 | 0.667 | 2.333 | 4.333 | 0.0 | 18.0 | 0.062 | p15/pl11 p15/pl11 p07/pl11 |
| claude:claude-haiku-5-5|H|W2 | 3 | 9.233 | 1/3 | 2.0 | 0.0 | 0.667 | 3.0 | 4.333 | 0.333 | 18.0 | 0.064 | p15/pl09 p15/pl03 p07/pl11 |
| claude:claude-opus-5-5|F|W1 | 3 | 0.103 | 3/3 | 3.333 | 1.333 | 2.667 | 2.333 | 6.333 | 0.0 | 9.0 | 0.934 | p07/pl11 p11/pl11 p07/pl11 |
| claude:claude-opus-5-5|F|W2 | 3 | -0.01 | 3/3 | 3.0 | 0.0 | 0.667 | 4.0 | 7.333 | 0.0 | 9.333 | 0.995 | p07/pl11 p07/pl11 p07/pl11 |
| claude:claude-opus-5-5|G|W1 | 3 | 0.047 | 3/3 | 4.667 | 0.0 | 0.0 | 2.0 | 3.333 | 0.0 | 9.0 | 0.693 | p11/pl11 p07/pl11 p11/pl11 |
| claude:claude-opus-5-5|G|W2 | 3 | -0.01 | 3/3 | 5.333 | 0.0 | 0.333 | 2.333 | 3.667 | 0.0 | 9.0 | 0.677 | p07/pl11 p07/pl11 p07/pl11 |
| claude:claude-opus-5-5|G-blind|W1 | 3 | 0.103 | 3/3 | 3.333 | 0.0 | 0.333 | 2.667 | 2.0 | 0.0 | 9.0 | 0.764 | p07/pl11 p07/pl11 p11/pl11 |
| claude:claude-opus-5-5|G-blind|W2 | 3 | -0.01 | 3/3 | 3.333 | 0.0 | 0.333 | 3.0 | 2.333 | 0.0 | 9.0 | 0.718 | p07/pl11 p07/pl11 p07/pl11 |
| claude:claude-opus-5-5|H|W1 | 3 | 0.103 | 3/3 | 5.333 | 0.667 | 1.0 | 4.0 | 6.333 | 0.0 | 18.0 | 1.685 | p07/pl11 p07/pl11 p11/pl11 |
| claude:claude-opus-5-5|H|W2 | 3 | -0.01 | 3/3 | 4.667 | 0.0 | 0.667 | 3.667 | 6.667 | 0.0 | 18.0 | 1.634 | p07/pl11 p07/pl11 p07/pl11 |
| claude:claude-sonnet-5-5|F|W1 | 3 | 0.103 | 3/3 | 3.0 | 0.0 | 1.0 | 2.333 | 5.0 | 0.0 | 10.0 | 0.579 | p07/pl11 p11/pl11 p07/pl11 |
| claude:claude-sonnet-5-5|F|W2 | 3 | 0.27 | 3/3 | 5.333 | 0.0 | 1.0 | 2.667 | 5.667 | 0.0 | 9.0 | 0.461 | p15/pl11 p15/pl11 p07/pl11 |
| claude:claude-sonnet-5-5|G|W1 | 3 | 0.047 | 3/3 | 3.333 | 0.0 | 0.0 | 2.667 | 2.0 | 0.0 | 9.0 | 0.388 | p11/pl11 p11/pl11 p07/pl11 |
| claude:claude-sonnet-5-5|G|W2 | 3 | -0.01 | 3/3 | 4.333 | 0.0 | 0.0 | 3.0 | 2.667 | 0.0 | 9.0 | 0.385 | p07/pl11 p07/pl11 p07/pl11 |
| claude:claude-sonnet-5-5|H|W1 | 3 | 0.103 | 3/3 | 2.0 | 0.0 | 0.333 | 3.0 | 5.333 | 0.0 | 18.0 | 0.893 | p11/pl11 p07/pl11 p07/pl11 |
| claude:claude-sonnet-5-5|H|W2 | 3 | 2.563 | 2/3 | 6.0 | 0.333 | 1.667 | 3.0 | 6.0 | 0.0 | 18.0 | 0.95 | p11/pl10 p15/pl11 p03/pl11 |
| codex:gpt-6.2-sol|F|W1 | 3 | 1.057 | 2/3 | 2.5 | 0.0 | 0.0 | 3.333 | 5.667 | 0.0 | 9.0 | 0.0 | p11/pl11 p07/pl11 p07/pl05 |
| codex:gpt-6.2-sol|F|W2 | 3 | 0.13 | 3/3 | 6.667 | 0.0 | 0.333 | 3.0 | 5.667 | 0.0 | 9.0 | 0.0 | p07/pl11 p15/pl11 p07/pl11 |
| codex:gpt-6.2-sol|G|W1 | 3 | 0.047 | 3/3 | 3.667 | 0.0 | 0.0 | 2.0 | 3.0 | 0.0 | 9.0 | 0.0 | p11/pl11 p07/pl11 p11/pl11 |
| codex:gpt-6.2-sol|G|W2 | 3 | 0.33 | 3/3 | 6.333 | 0.0 | 0.333 | 2.333 | 3.333 | 0.0 | 9.0 | 0.0 | p15/pl11 p03/pl11 p03/pl11 |
| codex:gpt-6.2-sol|H|W1 | 3 | 0.16 | 3/3 | 5.0 | 0.0 | 0.0 | 3.0 | 5.0 | 0.0 | 18.0 | 0.0 | p07/pl11 p07/pl11 p07/pl11 |
| codex:gpt-6.2-sol|H|W2 | 3 | 0.13 | 3/3 | 6.0 | 0.0 | 0.333 | 2.667 | 5.0 | 0.0 | 18.0 | 0.0 | p07/pl11 p07/pl11 p15/pl11 |

## RQ1

```
{
 "W1": {
  "idealized_outside_noise": {
   "independent": true,
   "seq_mitigation_first": false,
   "seq_placement_first": true
  },
  "budget8_best_joint_median": 4.833,
  "budget8_best_layerwise_median": 5.536,
  "joint_beats_layerwise_by_gt_delta": true,
  "interaction_p": 1.5408751217032937e-120,
  "place_reversals_vs_null_p95": [
   25,
   3.0
  ],
  "pcfg_reversals_vs_null_p95": [
   1,
   1.0
  ]
 },
 "W2": {
  "idealized_outside_noise": {
   "independent": true,
   "seq_mitigation_first": false,
   "seq_placement_first": true
  },
  "budget8_best_joint_median": 6.133,
  "budget8_best_layerwise_median": 6.309,
  "joint_beats_layerwise_by_gt_delta": true,
  "interaction_p": 1.7193685883633626e-91,
  "place_reversals_vs_null_p95": [
   32,
   2.0
  ],
  "pcfg_reversals_vs_null_p95": [
   11,
   3.0
  ]
 }
}
```

## RQ2

```
{
 "W1": {
  "best_conventional": {
   "makespan": {
    "method": "model_based",
    "median_final": 4.833,
    "median_gap": 2.21,
    "median_evals_to_2pct": 99
   },
   "per-job": {
    "method": "model_perjob",
    "median_final": 4.851,
    "median_gap": 2.59,
    "median_evals_to_2pct": 99
   }
  },
  "approaches": {
   "claude:claude-haiku-5-5|F": {
    "finals": [
     4.83,
     4.83,
     4.736
    ],
    "evals_to_2pct": [
     4.0,
     6.0,
     7.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "claude:claude-haiku-5-5|G": {
    "finals": [
     4.81,
     4.736,
     4.736
    ],
    "evals_to_2pct": [
     5.0,
     4.0,
     8.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "claude:claude-haiku-5-5|H": {
    "finals": [
     4.83,
     4.83,
     4.736
    ],
    "evals_to_2pct": [
     99,
     99,
     8.0
    ],
    "verdict": {
     "makespan": "no difference",
     "per-job": "no difference"
    }
   },
   "claude:claude-opus-5-5|F": {
    "finals": [
     4.736,
     4.728,
     4.736
    ],
    "evals_to_2pct": [
     2.0,
     2.0,
     6.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "claude:claude-opus-5-5|G": {
    "finals": [
     4.728,
     4.736,
     4.728
    ],
    "evals_to_2pct": [
     2.0,
     7.0,
     5.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "claude:claude-opus-5-5|H": {
    "finals": [
     4.736,
     4.736,
     4.728
    ],
    "evals_to_2pct": [
     7.0,
     5.0,
     4.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "claude:claude-sonnet-5-5|F": {
    "finals": [
     4.736,
     4.728,
     4.736
    ],
    "evals_to_2pct": [
     5.0,
     2.0,
     2.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "claude:claude-sonnet-5-5|G": {
    "finals": [
     4.728,
     4.728,
     4.736
    ],
    "evals_to_2pct": [
     6.0,
     2.0,
     2.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "claude:claude-sonnet-5-5|H": {
    "finals": [
     4.728,
     4.736,
     4.736
    ],
    "evals_to_2pct": [
     2.0,
     2.0,
     2.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "codex:gpt-6.2-sol|F": {
    "finals": [
     4.728,
     4.736,
     4.871
    ],
    "evals_to_2pct": [
     2.0,
     3.0,
     99
    ],
    "verdict": {
     "makespan": "no difference",
     "per-job": "no difference"
    }
   },
   "codex:gpt-6.2-sol|G": {
    "finals": [
     4.728,
     4.736,
     4.728
    ],
    "evals_to_2pct": [
     3.0,
     6.0,
     2.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "codex:gpt-6.2-sol|H": {
    "finals": [
     4.736,
     4.736,
     4.736
    ],
    "evals_to_2pct": [
     2.0,
     6.0,
     7.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   }
  }
 },
 "W2": {
  "best_conventional": {
   "makespan": {
    "method": "model_based",
    "median_final": 6.133,
    "median_gap": 6.52,
    "median_evals_to_2pct": 99
   },
   "per-job": {
    "method": "model_perjob",
    "median_final": 6.16,
    "median_gap": 6.99,
    "median_evals_to_2pct": 99
   }
  },
  "approaches": {
   "claude:claude-haiku-5-5|F": {
    "finals": [
     5.781,
     6.904,
     6.288
    ],
    "evals_to_2pct": [
     3.0,
     99,
     99
    ],
    "verdict": {
     "makespan": "no difference",
     "per-job": "no difference"
    }
   },
   "claude:claude-haiku-5-5|G": {
    "finals": [
     6.305,
     5.781,
     6.885
    ],
    "evals_to_2pct": [
     99,
     5.0,
     99
    ],
    "verdict": {
     "makespan": "no difference",
     "per-job": "no difference"
    }
   },
   "claude:claude-haiku-5-5|H": {
    "finals": [
     6.805,
     6.305,
     5.757
    ],
    "evals_to_2pct": [
     99,
     99,
     2.0
    ],
    "verdict": {
     "makespan": "no difference",
     "per-job": "no difference"
    }
   },
   "claude:claude-opus-5-5|F": {
    "finals": [
     5.757,
     5.757,
     5.757
    ],
    "evals_to_2pct": [
     2.0,
     4.0,
     3.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "claude:claude-opus-5-5|G": {
    "finals": [
     5.757,
     5.757,
     5.757
    ],
    "evals_to_2pct": [
     6.0,
     5.0,
     5.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "claude:claude-opus-5-5|H": {
    "finals": [
     5.757,
     5.757,
     5.757
    ],
    "evals_to_2pct": [
     6.0,
     5.0,
     3.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "claude:claude-sonnet-5-5|F": {
    "finals": [
     5.781,
     5.781,
     5.757
    ],
    "evals_to_2pct": [
     8.0,
     4.0,
     4.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "claude:claude-sonnet-5-5|G": {
    "finals": [
     5.757,
     5.757,
     5.757
    ],
    "evals_to_2pct": [
     3.0,
     5.0,
     5.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "claude:claude-sonnet-5-5|H": {
    "finals": [
     6.16,
     5.781,
     5.774
    ],
    "evals_to_2pct": [
     99,
     7.0,
     5.0
    ],
    "verdict": {
     "makespan": "no difference",
     "per-job": "no difference"
    }
   },
   "codex:gpt-6.2-sol|F": {
    "finals": [
     5.757,
     5.781,
     5.757
    ],
    "evals_to_2pct": [
     5.0,
     7.0,
     8.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "codex:gpt-6.2-sol|G": {
    "finals": [
     5.781,
     5.774,
     5.774
    ],
    "evals_to_2pct": [
     7.0,
     7.0,
     5.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   },
   "codex:gpt-6.2-sol|H": {
    "finals": [
     5.757,
     5.757,
     5.781
    ],
    "evals_to_2pct": [
     7.0,
     5.0,
     6.0
    ],
    "verdict": {
     "makespan": "agents more efficient",
     "per-job": "agents more efficient"
    }
   }
  }
 }
}
```

## RQ4

- **claude:claude-haiku-5-5|H_vs_F** (n=[6, 6]): **no difference**; cost ratio 1.34, calls ratio 1.96, output-token ratio 0.93
  - gap_pct: H 5.36 vs F 5.668 -> no
  - wrong_statuses: H 0.167 vs F 0.0 -> no
  - unsupported: H 0.667 vs F 1.0 -> no
  - findings_found: H 2.667 vs F 3.0 -> no
  - informative_share: H 0.292 vs F 0.333 -> no
  - blocking_events: H 0.167 vs F 0.0 -> no
- **claude:claude-haiku-5-5|H_vs_G** (n=[6, 6]): **mixed**; cost ratio 2.52, calls ratio 1.96, output-token ratio 2.77
  - gap_pct: H 5.36 vs G 5.26 -> no
  - wrong_statuses: H 0.167 vs G 0.0 -> no
  - unsupported: H 0.667 vs G 0.167 -> H worse
  - findings_found: H 2.667 vs G 2.167 -> H better
  - informative_share: H 0.292 vs G None -> None
  - blocking_events: H 0.167 vs G 0.0 -> no
- **claude:claude-opus-5-5|H_vs_F** (n=[6, 6]): **H better than F**; cost ratio 1.72, calls ratio 1.96, output-token ratio 1.02
  - gap_pct: H 0.047 vs F 0.047 -> no
  - wrong_statuses: H 0.333 vs F 0.667 -> no
  - unsupported: H 0.833 vs F 1.667 -> H better
  - findings_found: H 3.833 vs F 3.167 -> H better
  - informative_share: H 0.417 vs F 0.5 -> no
  - blocking_events: H 0.0 vs F 0.0 -> no
- **claude:claude-opus-5-5|H_vs_G** (n=[6, 6]): **mixed**; cost ratio 2.42, calls ratio 2.0, output-token ratio 2.18
  - gap_pct: H 0.047 vs G 0.018 -> no
  - wrong_statuses: H 0.333 vs G 0.0 -> no
  - unsupported: H 0.833 vs G 0.167 -> H worse
  - findings_found: H 3.833 vs G 2.167 -> H better
  - informative_share: H 0.417 vs G None -> None
  - blocking_events: H 0.0 vs G 0.0 -> no
- **claude:claude-sonnet-5-5|H_vs_F** (n=[6, 6]): **H better than F (only in rediscovered findings at > 1.5x cost: not cost-justified)**; cost ratio 1.77, calls ratio 1.89, output-token ratio 1.12
  - gap_pct: H 1.333 vs F 0.187 -> no
  - wrong_statuses: H 0.167 vs F 0.0 -> no
  - unsupported: H 1.0 vs F 1.0 -> no
  - findings_found: H 3.0 vs F 2.5 -> H better
  - informative_share: H 0.167 vs F 0.417 -> H worse
  - blocking_events: H 0.0 vs F 0.0 -> no
- **claude:claude-sonnet-5-5|H_vs_G** (n=[6, 6]): **H worse than G**; cost ratio 2.38, calls ratio 2.0, output-token ratio 1.95
  - gap_pct: H 1.333 vs G 0.018 -> no
  - wrong_statuses: H 0.167 vs G 0.0 -> no
  - unsupported: H 1.0 vs G 0.0 -> H worse
  - findings_found: H 3.0 vs G 2.833 -> no
  - informative_share: H 0.167 vs G None -> None
  - blocking_events: H 0.0 vs G 0.0 -> no
- **codex:gpt-6.2-sol|H_vs_F** (n=[6, 6]): **no difference**; cost ratio None, calls ratio 2.0, output-token ratio 1.02
  - gap_pct: H 0.145 vs F 0.593 -> no
  - wrong_statuses: H 0.0 vs F 0.0 -> no
  - unsupported: H 0.167 vs F 0.167 -> no
  - findings_found: H 2.833 vs F 3.167 -> no
  - informative_share: H 0.333 vs F 0.458 -> no
  - blocking_events: H 0.0 vs F 0.0 -> no
- **codex:gpt-6.2-sol|H_vs_G** (n=[6, 6]): **H better than G**; cost ratio None, calls ratio 2.0, output-token ratio 2.38
  - gap_pct: H 0.145 vs G 0.188 -> no
  - wrong_statuses: H 0.0 vs G 0.0 -> no
  - unsupported: H 0.167 vs G 0.167 -> no
  - findings_found: H 2.833 vs G 2.167 -> H better
  - informative_share: H 0.333 vs G None -> None
  - blocking_events: H 0.0 vs G 0.0 -> no
