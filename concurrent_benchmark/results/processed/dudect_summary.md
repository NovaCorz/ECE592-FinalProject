| condition | test | valid runs | runs detecting | verdict | max abs t (3 runs) | median max t | measurements/run (median) | mean time (TSC ticks) | CV % | monitor cross-domain / affinity |
|---|---|---|---|---|---|---|---|---|---|---|
| aesni_isolated | key | 3 | 0 | no leakage detected | 2.61 | 1.89 | 5,099,439 | 3,334 | 41.1 | 0 / 0 |
| aesni_isolated | pt | 3 | 3 | leakage detected | 10.08 | 10.08 | 2,999,670 | 3,368 | 44.8 | 0 / 0 |
| harness_leaky_control | leaky | 3 | 3 | leakage detected | 311.63 | 205.93 | 99,989 | 3,678 | 43.1 | 0 / 0 |
| independent | key | 3 | 0 | no leakage detected | 2.72 | 1.63 | 5,099,439 | 3,727 | 38.1 | 0 / 0 |
| independent | pt | 3 | 0 | no leakage detected | 4.50 | 1.66 | 5,099,439 | 3,729 | 31.9 | 0 / 0 |
| joint_alt_p11 | key | 3 | 0 | no leakage detected | 3.34 | 2.14 | 5,099,439 | 5,901 | 16.1 | 0 / 0 |
| joint_alt_p11 | pt | 3 | 0 | no leakage detected | 2.12 | 1.79 | 5,099,439 | 5,896 | 21.6 | 0 / 0 |
| joint_p07 | key | 3 | 0 | no leakage detected | 3.07 | 1.99 | 5,099,439 | 5,910 | 21.7 | 0 / 0 |
| joint_p07 | pt | 3 | 0 | no leakage detected | 1.91 | 1.82 | 5,099,439 | 5,910 | 47.8 | 0 / 0 |
| reference | key | 3 | 0 | no leakage detected | 2.46 | 2.13 | 5,099,439 | 3,748 | 33.1 | 0 / 0 |
| reference | pt | 3 | 0 | no leakage detected | 3.42 | 2.50 | 5,099,439 | 3,748 | 36.7 | 0 / 0 |
| seq_app_first | key | 3 | 0 | no leakage detected | 2.71 | 2.51 | 5,099,439 | 5,931 | 24.6 | 0 / 0 |
| seq_app_first | pt | 3 | 0 | no leakage detected | 1.82 | 1.33 | 5,099,439 | 5,933 | 21.0 | 0 / 0 |
| vpaes_isolated | key | 3 | 3 | leakage detected | 15.63 | 14.45 | 99,989 | 5,205 | 36.7 | 0 / 0 |
| vpaes_isolated | pt | 3 | 2 | leakage detected | 10.23 | 10.08 | 4,299,527 | 5,191 | 34.7 | 0 / 0 |
| vpaes_joint_placement | key | 3 | 3 | leakage detected | 11.23 | 10.43 | 1,499,835 | 9,508 | 12.8 | 0 / 0 |
| vpaes_joint_placement | pt | 3 | 0 | no leakage detected | 2.98 | 1.89 | 5,099,439 | 9,495 | 15.5 | 0 / 0 |
