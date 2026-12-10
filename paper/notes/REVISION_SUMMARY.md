# Readability revision (v5, 2026-12-09)

The previous version is preserved in `versions/v4_2026-12-09/`.

**Page layout**

| Part | Pages | Limit |
|---|---|---|
| Main text | 1–13 | 13 |
| References | 14 | not counted |
| Appendix | 15–18 (4 pages) | 5 |

The build has 0 overfull boxes and 0 unresolved references or citations, and every page was inspected visually.

## Readability improvements
- **Abstract.** Rewritten as a progression of separate sentences: problem → integrated-benchmark observation → its implication → concurrent-benchmark contrast → ordering result → agents → security investigation. Secondary numbers (0.9 pp, 0.2–17.8 %) now appear only in the body.
- **Introduction.**
  - Long sentences split.
  - The critical-application example now unfolds step by step, naming "the protected lookup application" instead of "P".
  - The paragraphs on architectural knowledge and security evidence state their claims before the evidence.
  - The structure, trend, motivating example and four contributions are kept; the contributions are tightened.
- **§II-D (definitions).** Opens with the four plain-language questions raised by Fig. 1b, then gives each definition. The paragraph "None of these properties implies the next" explains what the equations teach. Exactness, ties and the tolerance treatment are preserved.
- **§III-C (framework).** Opens by following one configuration through the framework: proposal, admission, measurement or replay, evidence, record, recommendation, deterministic acceptance. The approaches are then introduced by role ("single agent", "performance agent with deterministic validation", "dual agent") before their F/Gc/H labels.
- **Methodology.** Each benchmark's purpose now comes before its details. Workloads are described by name in the text (reference mix, compute-intensive, memory-intensive, crypto-heavy, reassigned domains, three-layer, Upgrade batch).
- **Results.**
  - A roadmap explains why each research question follows from the previous one.
  - RQ1: observation → dilution → absolute effect → inference, in that order.
  - RQ4 is reorganized by objective (makespan, request-size confound, averaged objectives, maximum relative slowdown). The slowdown metric's normalization is restated before its results.
  - RQ5: main observation first (earlier convergence, no better final result), then the evidence from agent transcripts, the anonymized-agent comparison, and the two limitations (information, cost).
  - RQ6: begins by explaining what dudect, the positive control and the co-execution monitor measure. Each case follows the sequence observation → why it looks concerning → alternative explanation → control → interpretation → what it cannot show.
  - RQ7: overall result first, then failures grouped by step (recognition, evidence collection, handoff), using descriptive scenario names.
- **Notation.**
  - Investigation scenarios are renamed **ASI-1…ASI-8** in the text and in the appendix table, so they no longer collide with **Requirements S1–S3**. The requirements are now written "Requirement S1/S2/S3".
  - Identifiers are kept in figures, tables and placement strings.
- **Discussion and Conclusion.** Rewritten as three lessons plus limitations, without repeating the results. The Conclusion answers the central question directly.

## Material moved to the appendix (still referenced from the text)
- Informed-vs-anonymized figure (now Fig. 9 in the appendix). The main text describes all of its results.
- Workload-environment table, platform table and software versions.
- Integrated-benchmark measurement-count derivation.

## Scientific content
- No numerical claim, finding or qualification was changed. All earlier corrections are retained: denominators, effect vs decision, the Fig. 4/5 explanations, MRS qualification, information asymmetry, anonymized-agent counterexamples, admission vs acceptance, archived vs autonomous evidence, the negative results, and the incomplete experiments.
- Spot check: all of the following still appear in the source with their original values: 0.2–17.8 %, mean 7.8 %, 16–22 %, 17.9–24.1 %, 0–3.4 %, 18.3–18.6 %, 21/24, 16/24, the ~29 % near-optimality bound, 13–41 s break-even, 0.86 concern score, 0.03 % near-tie, 9 % slower crypto, equal-16 KiB analysis.
- Two wording-level changes:
  - The appendix scenario row "S4 insufficient evidence" is now "ASI-4 non-transferable evidence", matching the scenario's design.
  - The Shapley breakdown is shortened to the Spectre share (~57 %); the full split is in the partner's tables.

# Final minor corrections (v6, 2026-12-09)

v5 is preserved in `versions/v5_2026-12-09/`. The paper is now 17 pages: main text pp. 1–13, references p. 14, appendix pp. 15–17 (3 pages). The build has 0 overfull boxes and 0 undefined references or citations.

1. **RQ4 (maximum relative slowdown).** The sentence now distinguishes the methods that leave the crypto implementation at its baseline (application+OS pairwise search) from those that choose it in a context set by the baseline or by earlier decisions (independent and app-first tuning). Both end 18.3–18.6 % above the MRS optimum. Optimizing the crypto implementation first reaches the optimum. The terms match §III's method definitions and `FINAL_REPORT.md`. The 1.0 % makespan cost and the 9 % absolute crypto slowdown are unchanged.
2. **Statistics.** Restored: repeated trials on one machine/core setup are not independent, so the integrated benchmark's paired tests over 30 machine×trial pairs are indicative only. The agent-seed screening qualification is kept.
3. **Nearly empty final page removed.**
   - The reproducibility paragraph was condensed; it keeps the same paths and statements.
   - The appendix uses ragged-bottom pages and normal float spacing, so there are no stretched gaps around the tables.
   - Two headings that had no text under them ("Informed versus anonymized agent", "Gc loop") were removed. Fig. 10 and Listing 2 are identified by their captions and referenced from the appendix text and the main text.
4. **Main-text compensation.** To keep the conclusion on p. 13, a few sentences in RQ7, Related Work, Discussion and the Conclusion were shortened. No number, finding or qualification was removed.
5. **Proofreading.**
   - No duplicate words (other than table cells), no "??" markers, and no old scenario labels.
   - All cross-references and citations resolve.

# Appendix contribution section (v7, 2026-12-10)

v6 is preserved in `versions/v6_2026-12-09/`.

The appendix's "Division of work and AI assistance" section was replaced, following the professor's instruction, by:

- **Individual contributions:** Table XIII (one row per member), then one paragraph per member. Each paragraph names the experiments, RQs, figures and tables taken from the manuscript.
- **AI assistance:** the disclosure, unchanged.
- **Teamwork summary:** placed last, so the appendix ends with it.

The paper is now 18 pages: main text pp. 1–13, references p. 14, appendix pp. 15–18 (4 pages). The build has 0 overfull boxes and 0 undefined references. No other section changed.
