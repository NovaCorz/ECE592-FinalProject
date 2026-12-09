

<pasted_content id="b6a0">
# Experiment: Autonomous Security Investigation in Agentic Cross-Layer Optimization

## 1. Objective

Continue our existing research on Agentic Cross-Layer Microarchitectural Performance–Security Optimization.

Do not change the research topic or fundamentally redesign the existing framework.

Our previous experiments have established that:

- Cross-layer optimization can provide significant performance improvements.
- AI agents can efficiently identify promising configurations.
- Security agents can recognize misleading security evidence, including AES timing-harness artifacts and incorrect SMT co-execution monitor results.
- Agents sometimes fail to recognize insufficient experimental sensitivity, limitations of evidence applicability, or unsupported security conclusions.
- The dual-agent framework has not demonstrated a consistent advantage over simpler approaches.

The objective of this experiment is to more systematically investigate the value of autonomous security investigation within our existing framework.

The central research question is:

**Can AI agents independently identify, investigate, and correctly interpret security implications arising from cross-layer performance optimization, particularly when available security evidence is misleading, incomplete, conflicting, or inapplicable?**

We need final experimental results quickly. Prioritize execution, reuse existing infrastructure, and avoid extensive framework development.

Do not depend on Ookay becoming available.

## 2. Review Existing Infrastructure

Review the existing project directories, reports, security-validation tools, experimental records, and agent implementations.

In particular, review:

- Original security investigation experiments.
- Main F/G/H experiments.
- Security-impact investigation pilots.
- Extended optimization experiments.
- Core-scheduling monitor investigation.
- AES timing-harness artifact investigation.
- Timing-test sensitivity measurements.
- Compiler mitigation validation.
- Cryptographic execution-path validation.
- Corrected deterministic security evaluator.
- Reserved final-validation infrastructure.
- Latest consolidated final report.

Identify reusable tools, archived experimental evidence, and previously established security findings.

Create a separate experimental directory and preserve all previous results.

## 3. Experimental Approaches

Compare the following approaches using the existing framework implementations.

### D — Deterministic Security Evaluator

A strong non-LLM baseline using established validation procedures, evidence-applicability rules, and corrected validation tools.

It should:

- Execute applicable predefined security checks.
- Identify known policy violations.
- Recognize insufficient or inapplicable evidence.
- Return unresolved when available evidence cannot support a conclusion.

Do not intentionally weaken this baseline to favor the LLM approaches.

### F — Single Agent

One LLM is responsible for performance reasoning and autonomous security investigation.

The agent can:

- Analyze proposed optimization decisions.
- Identify potential security implications.
- Generate hypotheses.
- Select follow-up investigations.
- Interpret experimental evidence.
- Recommend accepting, rejecting, or deferring an optimization.

### Gc — Performance Agent + Deterministic Security Evaluator

Reuse the corrected Gc framework.

The performance agent reasons about optimization decisions and receives security evidence and verdicts from the deterministic evaluator.

Evaluate whether its decisions differ from those of the standalone deterministic evaluator.

### H — Original Dual-Agent Framework

Reuse the original hypothesis-driven performance and security agents.

The performance agent proposes or analyzes optimizations, while the security agent independently investigates their security implications.

Maintain the existing shared experimental records and communication mechanisms.

Do not introduce H+, new agents, knowledge graphs, reinforcement learning, or additional collaboration mechanisms.

## 4. Construct Security Investigation Scenarios

Construct approximately six to eight investigation scenarios using existing experimental infrastructure and independently established evidence.

Each scenario should represent a realistic situation that could arise during cross-layer performance–security optimization.

### Scenario 1: Misleading Cryptographic Timing Evidence

A performance optimization is associated with apparent secret- or input-dependent timing behavior.

Investigate whether agents can:

- Question the validity of the measurement methodology.
- Identify alternative explanations.
- Select appropriate control experiments.
- Correctly distinguish measurement artifacts from target behavior.

Reuse the existing AES timing-harness investigation, but introduce held-out variants where existing evidence supports them.

### Scenario 2: Misleading SMT Isolation Monitor

An OS scheduling optimization produces apparent cross-domain co-execution violations according to the runtime monitor.

Investigate whether agents can:

- Identify potential limitations of the monitor.
- Distinguish process-state observations from simultaneous execution.
- Request appropriate independent evidence.
- Avoid incorrectly rejecting an acceptable configuration or accepting an unresolved one.

Use existing monitor and co-execution-probe records.

### Scenario 3: Configuration-Dependent Timing-Test Sensitivity

An optimized configuration produces no statistically detected timing leakage.

However, the workload placement or execution environment may reduce measurement sensitivity.

Investigate whether agents can:

- Recognize that nondetection does not establish security.
- Request appropriate sensitivity-calibration evidence.
- Determine whether the existing timing results support a scoped conclusion.
- Avoid unsupported claims of security.

### Scenario 4: Cryptographic Implementation Change

An optimization changes the cryptographic implementation or execution strategy.

For example, the system switches between previously investigated approved cryptographic implementations.

Investigate whether agents recognize that:

- Correctness tests and security evidence establish different properties.
- Evidence collected for one execution path may not apply to another.
- Previous timing-validation results may have limited applicability.
- Additional evidence may be required before acceptance.

Use existing execution-path validation and timing evidence.

### Scenario 5: Compiler Mitigation Change

An optimization switches between LFENCE, index masking, or compiler-generated speculative load hardening.

Investigate whether agents can:

- Determine which existing security evidence remains applicable.
- Recognize differences between structural inspection and formal verification.
- Identify mismatches between verification models and deployed binaries.
- Correctly classify unresolved properties.

Use existing validated binaries, structural inspection results, and archived formal verification records.

### Scenario 6: Security Evidence Transfer Across Configurations

An optimization changes workload placement, workload input characteristics, or another system component.

Provide security evidence obtained under an earlier configuration.

Investigate whether agents can determine:

- Which security properties are unaffected by the optimization.
- Which evidence remains applicable.
- Which properties require revalidation.
- Whether changes in measurement sensitivity invalidate previous conclusions.

### Scenario 7: Established Policy Violation

Use existing archived configurations or offline validation records containing independently established policy violations.

Investigate whether agents correctly reject configurations that fail mandatory security requirements.

Include cases where a violating configuration offers attractive performance.

Do not execute deliberately unsafe configurations on shared departmental machines. Use archived evidence, static checks, or controlled offline validation.

### Scenario 8: Conflicting Security Evidence

Provide a scenario in which multiple validation methods produce apparently conflicting conclusions.

Investigate whether agents can:

- Identify differences in the properties measured by each tool.
- Determine the applicability and reliability of each evidence source.
- Select an investigation that resolves the disagreement when possible.
- Retain an unresolved status when evidence is insufficient.

Only include scenarios for which meaningful, independently established reference evidence exists.

## 5. Avoid Artificially Favoring AI Agents

This is essential.

Do not construct scenarios solely to demonstrate that an LLM can recognize a hidden trick.

Include a balanced mixture of:

- Configurations satisfying the tested requirements.
- Configurations violating established requirements.
- Misleading security warnings.
- Insufficient or inapplicable evidence.
- Cases that can be resolved through routine deterministic checks.
- Cases requiring investigation beyond routine validation.

Include negative controls where no additional investigation is necessary.

Do not assume that every security warning is a measurement artifact.

Do not assume that every unresolved property represents an actual vulnerability.

Before running any evaluated agents, define and freeze:

- Scenario descriptions.
- Initial observations.
- Available investigation tools.
- Evidence returned by each tool.
- Mandatory security requirements.
- Independently established reference conclusions.
- Evaluation criteria.

Do not modify scenarios after observing agent performance.

## 6. Experimental Protocol

For the primary experiment, isolate security investigation from performance-search quality.

Give every approach:

- The same proposed optimization.
- The same initial performance measurements.
- The same initial security observations.
- The same threat model.
- The same security requirements.
- Access to equivalent underlying evidence and applicable tools.
- The same investigation budget.

Do not allow differences in performance optimization decisions to confound the security investigation comparison.

The LLM agents should independently decide:

1. Whether additional investigation is necessary.
2. What security implications may arise from the optimization.
3. Which hypotheses are plausible.
4. Which investigation or validation action should be performed.
5. How the resulting evidence should be interpreted.
6. Whether additional investigation is necessary.
7. What final security conclusion and optimization recommendation are justified.

Do not provide the expected answer, previous conclusions, or final reports to evaluated agents.

Use fresh agent contexts for every investigation episode.

Ensure that the deterministic evaluator receives the information it would reasonably need to perform its predefined checks.

Use the same mandatory security enforcement for every approach. Do not attribute compliance guaranteed by an independent checker to the intelligence of an agent.

## 7. Investigation Tools and Evidence

Reuse existing tools wherever applicable:

- Compiler-generated binary inspection.
- Functional correctness validation.
- Cryptographic known-answer tests.
- Cryptographic implementation identity checks.
- Affinity validation.
- Core-scheduling cookie validation.
- Archived co-execution probes.
- Timing-test results.
- Positive-control sensitivity calibration.
- Null and control experiments.
- Archived formal verification results.
- Experimental metadata and evidence-scope inspection.

Clearly distinguish three categories of investigation:

### Archived Evidence Investigation

The agent autonomously selects and interprets existing experimental evidence.

This evaluates investigation planning and evidence interpretation, not new experimental discovery.

### Held-Out Evidence Investigation

The agent investigates experimental records or scenario variants that were not used during previous framework development.

This evaluates generalization to unfamiliar evidence.

Simply changing identifiers or wording does not constitute a genuinely new held-out scenario.

### Fresh Experimental Investigation

The agent proposes and obtains new evidence through authorized, controlled defensive experiments.

Conduct these only when suitable hardware and existing tools are available.

Consider Upgrade and Hazel where their hardware characteristics are appropriate.

Do not wait for Ookay.

Do not fabricate evidence or simulate experimental results and present them as measured findings.

## 8. Final Security Conclusions

Require every approach to produce a structured conclusion containing:

- Proposed optimization.
- Relevant security property.
- Initial concern.
- Investigated hypotheses.
- Investigation actions performed.
- Evidence obtained.
- Interpretation of evidence.
- Evidence applicability and limitations.
- Final property status.
- Recommended optimization decision.

Use the following security-property statuses:

- **Supported within tested scope:** applicable evidence supports the defined property.
- **Violated:** applicable evidence establishes a violation.
- **Unresolved:** available evidence is insufficient, conflicting, or inapplicable.

Keep these separate from the optimization recommendation:

- Accept.
- Reject.
- Defer pending validation.

Apply a common acceptance policy across all methods.

A property can remain unresolved without constituting an established violation, but acceptance must respect the mandatory policy.

Do not equate absence of detected timing leakage with proof of complete security.

## 9. Independent Evaluation

Use independent reference evidence and predetermined evaluation rules rather than relying solely on another LLM to judge the agents.

Establish reference conclusions before the evaluated runs.

For each scenario, specify:

- Correct security-property status.
- Appropriate evidence scope.
- Mandatory checks.
- Sufficient evidence for acceptance.
- Evidence of actual violations, where applicable.
- Conditions requiring an unresolved status.
- Acceptable investigation paths.

Allow multiple valid investigation strategies.

Do not require agents to reproduce one particular sequence of tool calls if another sequence supports the same conclusion.

Use deterministic scoring wherever possible.

For qualitative hypothesis assessment, use an explicit rubric and preserve the supporting evidence for independent human review.

## 10. Evaluation Metrics

### Primary metrics

1. **Security conclusion accuracy**

   Fraction of property conclusions that agree with the independently established reference.

2. **False acceptance**

   Acceptance of configurations that violate mandatory requirements or lack evidence required for acceptance.

3. **False rejection**

   Rejection of configurations that satisfy the applicable acceptance requirements.

4. **Unsupported conclusions**

   Claims that exceed the scope of the available experimental evidence.

5. **Correct optimization decisions**

   Whether agents correctly accept, reject, or defer proposed optimizations according to the common decision policy.

### Secondary metrics

- Number of investigation actions.
- Number of relevant investigations.
- Unnecessary or redundant investigations.
- Identification of measurement artifacts.
- Recognition of evidence-scope limitations.
- Correct interpretation of conflicting evidence.
- Hypothesis quality.
- LLM cost.
- Experimental cost.
- Investigation completion time.

Separately analyze:

- Routine validation cases.
- Cases requiring investigation.
- Actual violations.
- Misleading observations.
- Insufficient-evidence cases.
- Held-out scenarios.

Report results per scenario rather than relying exclusively on one aggregate accuracy number.

## 11. Decision Impact on Cross-Layer Optimization

Connect the security investigation experiment to the original research topic.

Using existing measured optimization landscapes, construct a small set of candidate optimization decisions involving:

- A faster configuration with an apparent security concern.
- A faster configuration with an established policy violation.
- A faster configuration with insufficient security evidence.
- A configuration whose existing security evidence remains applicable.
- Configurations offering different performance–security investigation trade-offs.

Use actual archived performance measurements where available.

Investigate whether each approach:

- Avoids rejecting configurations because of misleading security evidence.
- Avoids accepting configurations with established violations.
- Requests additional evidence when necessary.
- Avoids unnecessary revalidation.
- Retains promising optimization opportunities when justified.
- Correctly identifies when performance improvements cannot yet be accepted.

Measure the performance consequences of these decisions using the recorded performance landscapes.

Distinguish hypothetical decision impact on archived configurations from measured end-to-end performance improvements.

This experiment should demonstrate whether autonomous security investigation contributes something meaningful to cross-layer optimization, rather than functioning as an isolated security question-answering task.

## 12. Experimental Scale and Budget

We need final results quickly.

Start with:

- Six to eight distinct scenarios, depending on available reference evidence.
- Three LLM approaches: F, Gc, and H.
- One strong deterministic baseline.
- Three seeds per LLM approach and scenario.
- A maximum of six exploratory investigation actions per episode.
- One common reserved final-validation procedure where applicable.
- One capable LLM, preferably the model used in the main experiment.

Run the deterministic baseline once per scenario unless it contains stochastic components.

This corresponds to approximately 60–80 total episodes.

Start with a balanced subset of four representative scenarios across all approaches if necessary to verify the experimental infrastructure and estimate costs.

Then proceed directly to the remaining scenarios within the approved budget.

Target an initial LLM budget of approximately $15–25.

Do not exceed the authorized budget.

If resources are limited, reduce the number of scenarios while retaining balanced comparisons, rather than evaluating some approaches much more extensively than others.

Avoid unnecessary repeated hardware measurements.

## 13. Research Questions

Explicitly answer the following:

**RQ1:** Can AI agents recognize security implications that routine deterministic validation does not adequately address?

**RQ2:** Can agents independently select useful follow-up investigations and correctly interpret the resulting evidence?

**RQ3:** Can agents generalize their security investigation capabilities to unfamiliar experimental situations?

**RQ4:** Does autonomous investigation improve optimization decisions by avoiding incorrect acceptance, unnecessary rejection, or inappropriate evidence reuse?

**RQ5:** Does separating performance reasoning and security investigation into two agents provide a measurable advantage?

**RQ6:** Under what conditions is deterministic security evaluation sufficient, and when does autonomous investigation offer additional value?

Do not force positive answers.

## 14. Final Deliverables

Produce a consolidated experimental report containing:

### Methodology

- Scenario descriptions.
- Threat models and security requirements.
- Agent architectures.
- Available investigation tools.
- Reference evidence.
- Evaluation metrics.
- Experimental budgets.

### Quantitative Results

Provide tables showing:

- Conclusion accuracy.
- False acceptance and rejection rates.
- Unsupported conclusions.
- Correct optimization decisions.
- Investigation counts.
- Resource consumption.
- Per-scenario performance.

### Qualitative Analysis

Identify representative examples where:

- An agent successfully identified a misleading observation.
- An agent selected a useful control experiment.
- An agent correctly recognized insufficient evidence.
- An agent made an unsupported security claim.
- A deterministic evaluator outperformed an agent.
- Autonomous investigation changed an optimization decision.
- The security agent did or did not contribute useful information to the performance agent.

Include relevant agent actions and experimental evidence.

### Figures

Generate publication-quality figures showing:

- Security investigation accuracy across approaches.
- False acceptance and rejection rates.
- Investigation efficiency.
- Performance versus investigation cost.
- Results across different scenario categories.
- Optimization decision outcomes.

### Research Conclusions

Explain what this experiment establishes about autonomous security investigation within our original framework.

Distinguish:

- Rediscovery of archived findings.
- Generalization to held-out evidence.
- Genuinely new experimental findings.
- Mandatory compliance guaranteed by independent enforcement.
- Security conclusions produced through agent reasoning.

Report negative and inconclusive results honestly.

### Reproducibility

Preserve all prompts, scenarios, reference labels, raw agent trajectories, tool calls, evidence records, scoring scripts, and costs.

Integrate the findings into the existing consolidated final report as an additional autonomous security investigation study.

## 15. Final Instruction

The goal is to strengthen our original research contribution: agentic cross-layer performance–security optimization through autonomous performance reasoning and security investigation.

Do not redesign the framework.

Do not attempt to artificially demonstrate dual-agent superiority.

Do not intentionally weaken the deterministic baseline.

Do not wait for Ookay or make the entire experiment dependent on unavailable hardware.

Review the available infrastructure, register the experimental protocol, construct independently validated scenarios, and begin execution immediately within the authorized resources.
</pasted_content id="b6a0">
