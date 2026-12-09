| dudect example | expected | observed (120 s timeout) | agrees | last dudect line |
|---|---|---|---|---|
| aes32_O2 | leak | leak | yes | `meas:    2.96 M, max t:  +11.70, max tau: 6.80e-03, (5/tau)^2: 5.41e+05. Probably not constant time.` |
| donnabad_O2 | leak | leak | yes | `meas:    0.01 M, max t:  +75.77, max tau: 7.26e-01, (5/tau)^2: 4.74e+01. Probably not constant time.` |
| simple_O0 | leak | leak | yes | `meas:    0.04 M, max t:  +10.16, max tau: 4.85e-02, (5/tau)^2: 1.06e+04. Probably not constant time.` |
| donna_O2 | no leak | no leak detected | yes | `donna_O2` |
| aesbitsliced_O2 | no leak | no leak detected | yes | `aesbitsliced_O2` |
| simple_O2 | no leak | no leak detected | yes | `meas:   55.79 M, max t:   +2.27, max tau: 3.03e-04, (5/tau)^2: 2.72e+08. For the moment, maybe constant time.` |
