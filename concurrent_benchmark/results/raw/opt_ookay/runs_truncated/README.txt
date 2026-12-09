These two runs were truncated by an infrastructure failure, not by the agent: the Claude CLI returned
"You've hit your 5-hour limit ... out of usage credits" (2026-11-28 ~01:09 EST) and the loop stopped after
3 unparseable responses (generic_opus_s0 at 12/24 evals, crosslayer_sonnet_s0 at 13/24).
Kept unmodified for transparency; excluded from the method comparison. agent.py now treats a usage-limit
response as an infrastructure error (logged, no budget charged, waits for the reset). Re-run as
runs/generic_opus_s0r and runs/crosslayer_sonnet_s0r (same seed, fresh history).
