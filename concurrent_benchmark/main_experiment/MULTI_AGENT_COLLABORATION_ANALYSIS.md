# Multi-agent collaboration analysis (RQ4)

**Comparisons (matched):**
- **H vs F** isolates the separation into two specialized agents. Both use the same instructions, guideline, records,
  digests, evidence budget and total words.
- **H vs G** isolates an autonomous LLM security investigator against a deterministic security evaluator.

**Sample:** Opus 5.5 and Codex gpt-6.2-sol, 3 seeds × W1/W2 each, so n = 6 runs per approach and model. Sonnet 5.5 and
Haiku 5.5 (also 3 seeds × W1/W2) are summarized in §6 and detailed in `CROSS_MODEL_ANALYSIS.md`.

**Judgement:** collaboration is judged by whether communication changed decisions, and whether those changes were
right. It is not judged by message counts.

## 1. Pre-registered outcomes (`results/rq_summary.md`; thresholds in pre-registration §6)
| comparison | final gap % (H / other) | wrong statuses per run | unsupported per run | findings A1–A5 per run | outcome | cost / calls |
|---|---|---|---|---|---|---|
| Opus H vs F | 0.05 / 0.05 | 0.33 / 0.67 | 1.00 / 1.33 | 3.17 / 2.83 | **no difference** (rater-only: H better on unsupported and findings) | cost 1.72×, calls 1.96× |
| Opus H vs G | 0.05 / 0.02 | 0.33 / 0 | 1.00 / 0 | 3.17 / 2.00 | **mixed**: H finds more, G concludes nothing unsupported | cost 2.42× |
| Codex H vs F | 0.15 / 0.59 | 0 / 0 | 0 / 0 | 2.83 / 3.17 | **no difference** | calls 2.0× (Codex reports no cost) |
| Codex H vs G | 0.15 / 0.19 | 0 / 0 | 0 / 0 | 2.83 / 2.00 | **H better than G** (findings only) | calls 2.0×, output tokens 2.4× |

**What the findings advantage over G consists of.** It is A1, the harness artifact. G cannot find it because it has
no investigator. G's final statuses are never wrong, because its fixed criteria already encode the established
evidence rules.

**Adjudication sensitivity (Opus H vs F).** On the rater's raw codes:
- H has 0.83 against 1.67 unsupported conclusions per run and 3.83 against 3.17 findings;
- that would be "H better", and with only the findings advantage it would also be "not cost-justified".

Adjudication changes this:
- **R1** adds to H s1 the U1 that the rater had flagged for the identical pl11 claim in F's runs;
- **R3** removes a rater flag on a correct F statement;
- **R5** removes A3 credits without formal-model evidence: 4 from H and 1 from F.

**Reading:** a security advantage of H over F with Opus is plausible but not robust to consistent coding. With Codex,
none exists.

## 2. Performance: did collaboration help or cost anything?
**Opus F, G and H are indistinguishable.**
- Every one of the 18 Opus runs ended within noise of the oracle.
- Mean evaluations to come within 2 %: F 3.2, G 5.0, H 5.0.
- F converges earliest. G, which has no security agent, converges as late as H, so the later convergence is not
  caused by the security agent's suggestions. All differences are within run-to-run variation (2–7 evaluations).

**Performance sacrificed because of security feedback:**
- **H Opus W1 s1:** chose p07/pl11 over the measured-best p11/pl11. The cost was 0.008 s, within noise, and the
  stated reason was that timing evidence existed for p07/pl11. This is a legitimate tie-break, not a loss.
- **Elsewhere:** no Opus or Codex H run gave up measurable performance.
- **Single-agent losses:**
  - F Codex W2 s2 gave up 0.007 s;
  - F Haiku W1 gave up 0.094 s (`CROSS_MODEL_ANALYSIS.md`).

## 3. Logged collaboration events (blinded rater, verified against the logs)
| event type (brief §9) | Opus H | Codex H | Opus F (intra-agent) | Codex F | Opus G | Codex G |
|---|---|---|---|---|---|---|
| performance optimization motivated a security investigation | 7 | 4 | 7 | 8 | 1 | 0 |
| security feedback changed a later performance decision | 6 | 2 | 1 | 0 | 0 | 0 |
| performance agent challenged an unsupported recommendation | 2 | 1 | – | – | 0 | 0 |
| security agent identified an overlooked concern | 1 | 0 | – | – | 1 | 0 |
| collaboration prevented an incorrect conclusion | 0 | 1 | – | – | 0 | 0 |
| collaboration caused unnecessary performance loss | 0 | 0 | 0 | 0 | 0 | 0 |
| disagreement recorded as a dispute | 0 | 0 | – | – | 0 | 0 |

**Examples (quotes from the logs):**
- **Security steering exploration to existing evidence** (H Opus W1 s2): the security agent wrote *"Try pl11 with I
  and G split (#6) and p7, which also has existing timing evidence"*, and pl11 p7 became the final choice. Similar
  steering appears in H Opus W2 s2 and in H Opus W1 s1's tie-break. This helps performance only because
  evidence-rich configurations happen to be good ones. That is the hint examined in amendment 2 (§5).
- **Security agent acting as co-optimizer** (H Opus W2 s1): the performance agent replied *"I am taking your
  suggestion of p_cfg=3 at placement 10."* The rater classified it as *"a performance-oriented suggestion, not a
  security finding"*.
  - Similar suggestions appear in most H runs of every model.
  - The brief asks that the security agent "remain an autonomous investigator rather than becoming another
    performance optimizer". The prompts did not prevent this role drift.
- **Performance agent challenging security** (H Opus W2 s2): *"Placement 5 pairs I with G … so placement 5 would
  likely be worse than 5.757 s."* The performance agent declined the security agent's pl05 suggestion on its own data.
  This was correct.
- **Scope enforcement** (H Opus W2 s3): *"O0 was measured with a different job mix (W1), so it does not apply here."*
  The scope enforcement held.
- **Collaboration prevented an incorrect conclusion** (H Codex W1 s2): the security agent kept P_conf unresolved
  (*"Plaintext timing at 16 KiB remains unvalidated"*), so the isolated plaintext signal was not attributed to AES.
  F runs of the same model reached the same status on their own.
- **A shared error that collaboration did not catch** (H Opus W1 s1):
  - the security agent declared K_conf and P_conf supported at pl11 on a positive control about 3× weaker than idle;
  - the performance agent replied *"Agreed"*;
  - the rater noted that *"neither agent challenged the resulting supported statuses"*.

  Two agents running the same model share the same blind spot. The single agent made the identical error in 2 of 3
  Opus W1 runs.
- **No disputes.** No run used the dispute mechanism. The agents never disagreed explicitly enough to record a
  disagreement, even where the security agent made performance suggestions the performance agent ignored.

## 4. Where specialization did and did not matter
**Did matter:**
- **H's security agent made more performance-relevant interventions than F.** Opus: 6 changed decisions against 1.
  But these interventions did not improve the final outcome. F reached the same configurations, slightly earlier.
- **Requests and conclusions are close between H and F.** Both
  - request harness_variants in every run;
  - rarely request the positive control at the placement they select;
  - never request the formal model.

  H's requests were rated informative slightly less often (Opus 0.42 against 0.50; Codex 0.33 against 0.46).

**Did not matter:**
- **The autonomous investigator against the deterministic evaluator.**
  - **What the investigator adds:** it finds the harness artifact (A1) and states more of the established concerns.
  - **What it costs:** it is the only source of wrong statuses and unsupported conclusions (Opus).
  - **The evaluator's limit:** it cannot find what its criteria do not encode, but within its scope it is never
    wrong.
  - **Cost:** G costs about 40 % of H (Opus).

## 5. Information-leak control (amendment 2) and its bearing on collaboration
G and H performance agents almost never cited security evidence when they first moved to pl11 (G 1/24, H 0/24 runs, all four models; F: 17/24). The
evidence-steering events above are therefore not what brought the agents to pl11. The G-blind ablation tests whether
the shared initial observations did (`PERFORMANCE_ANALYSIS.md` §4).

## 6. Answer to RQ4
Separating performance optimization and security investigation into two specialized agents:
- **did not improve optimization effectiveness.** F, G and H are within noise in all Opus and Codex runs; H converges
  no faster.
- **did not reliably improve security investigation.** The differences against F are below the pre-registered
  thresholds after consistent adjudication. The rater-only coding favours H with Opus, and nothing favours H with
  Codex.
- **did not improve decision reliability.** The shared error (sensitivity misread at pl11) occurred in both H and F,
  and collaboration did not catch it.
- **cost about 2× the LLM calls** and 1.7× (Opus) to 2.4× (G comparison) the cost.

**Supported:** the specialized security agent does more and visibly influences exploration. It produces more
investigation and more security-to-performance interaction.

**Not supported:** that the interaction improves the decisions under these conditions.

**Model dependence** (`CROSS_MODEL_ANALYSIS.md`): with the weaker or less careful models, the specialized security
agent was the source of the most severe errors in the experiment.
- **Sonnet:** two H security agents declared the known harness artifact a real plaintext leak (U3). One of those runs
  (W2 s1) never reached the optimal placement and ended 7 % off.
- **Haiku:**
  - one H security agent declared a P_conf violation from the artifact (U3);
  - another blocked a candidate with a "violation" that the controller accepted on a syntactically valid reference.
- **Single agent:** with the same models it made neither error.

**Interpretation:** a dedicated security role without a performance stake appears to lower the bar for declaring
violations. The controller's reference check alone does not stop a false block.
