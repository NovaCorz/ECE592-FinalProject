# Draft: Study 2, final-campaign Experiment C (replay agents). Merged into FINAL_REPORT.md.

## Setup (as registered in PROTOCOL.md)
- **Landscapes.** Replayed from archived measurements: CMP, DOM, A-MEM, and D-MEM restricted to request-size-equivalent
  crypto (36 cells). XA* and XB* are pending hardware.
- **Budget.** 16 evaluations per run. Evaluation #0 is the shared reference configuration and is free.
- **Matched seeds and starts.** Every arm and every baseline starts from the same reference configuration.
- **Scoring.** Selection uses the observed median; scores use the landscape mean.
- **Agents.** Opus 5.5, effort low.
  - **Gc:** a performance agent plus the corrected deterministic security evaluator.
  - **Gcb:** the same, but with every layer, level and job name anonymized. Standalone measurements stay, under
    anonymized labels.
- **What agents never see.** The exhaustive tables, the oracle, reports, answer-derived directions and unevaluated
  cells.
- **Residual information in the blind arm.**
  - Job trust domains.
  - Per-level standalone times of the critical-path jobs.
  - The number of levels per variable.
  - Per-job completion times for each evaluated row.
  - The evaluator's S3 status per row. Coresched rows show "unresolved, deferred probe" in genericized wording, so the
    blind arm can tell that a level is special, but not why.

## Results (Tables C1 and C2; Figures C1 and C2)
1. **Final quality: no advantage over application-first sequential tuning at 16 evaluations.**
   - Both agent arms end within 0–2.5 % of the oracle in every environment.
   - Application-first sequential tuning ends within 0.0–1.6 % at the matched budget of 16 evaluations, and within
     0.0–1.5 % at its natural budget of 8–18 evaluations.
   - The differences are at most 1.6 percentage points. That is comparable to the measurement noise in these
     environments, so it is not a meaningful difference in final quality.
2. **Efficiency: the informed agent reaches near-optimal configurations sooner (exploratory but consistent).**
   - Median evaluations until the best-so-far is within 2 % of the oracle: 3 / 5 / 4 / 4 (A-MEM / CMP / D-MEM / DOM),
     against 7 / 13 / 7 / 6.5 for application-first sequential tuning.
   - Holm-adjusted one-sided Mann-Whitney: p = 0.023 (A-MEM), 0.037 (CMP), 0.037 (DOM) and 0.093 (D-MEM).
   - **Caveat.** The 3 seeds share the same model and landscape, so this is a screening result, not a population
     claim.
   - **Information asymmetry.** The agents see standalone per-level times; the conventional baselines do not. The
     result therefore does not isolate reasoning from information.
3. **Architecture knowledge mattered where a mechanism-level interaction exists (CMP).**
   - Informed Gc found the joint optimum (cfg15 + coresched) in 2 of 3 seeds. It reasoned that under core scheduling
     domain A's jobs float over three cores and fill idle siblings, and that removing P's last LFENCE site frees P's
     core sooner.
   - Blind Gcb behaved like an application-first sequential search in all 3 seeds. It picked the level with the fastest
     standalone time (x3 = cfg07, 2.21 s, against 2.32 s for cfg15), then swept 14 of the 15 OS levels with it. It ended at cfg07 + pl07 (0.9 %). It tried coresched only
     with cfg07 (4.59 s) and never paired it with cfg15.
   - In DOM and A-MEM, both arms reach the same optimum. Blind is no worse there: in A-MEM it is within 2 % at
     evaluation 2 in every seed, because the standalone table points at the answer.
   - **"Informed" is not uniformly better.** The blind arm cost about half as much per run ($0.41 vs $0.67–0.89).
   - **Replay vs fresh hardware.** The blind arm's CMP choice (cfg07 + pl07) is the configuration that measured fastest
     in the expansion campaign's fresh confirmation (4.19 s, 7.7 % better than the replay joint choice). On replay,
     informed looks better. On fresh hardware, the comparison may reverse; final-campaign confirmation will check this.
4. **Security changed a decision once (D-MEM, Gc s1).**
   - The agent kept icx_mask / ossl@16384 / part2 as its final choice (2.5 % gap) rather than the best-seen coresched
     row (5.885 s). Its stated reason: coresched's S3 status was "unresolved" (probe deferred), part2 is statically
     established, and the roughly 1 % gain is within noise.
   - The other two D-MEM seeds and two CMP seeds kept coresched finals, so their S3 status awaits the reserved final
     validation.
   - Note that this sacrifice was induced by Amendment 1 (deferred probe), not by a security weakness found in
     coresched.
5. **Baseline ordering matches the expansion campaign.**
   - OS-first sequential and independent tuning stay far from the oracle in CMP and DOM (5–24 %).
   - The critical-path heuristic is the worst baseline at 16 evaluations (5–15 %).
   - Model-based Bayesian optimization ends at 0.4–3.5 %.
