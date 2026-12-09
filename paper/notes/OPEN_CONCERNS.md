# Items requiring confirmation from Justin (v4)

1. **7,620 measurement count.**
   - Reconstructed from `target/grid.sh` and his tables: 6 setups × (288 + 5) + elevation P-core × (192 + 5) + 3 setups × (192 + 3) = 2,540 configurations × 3 passes. This matches 7,620 exactly.
   - Please confirm the per-setup availability assumed in that formula: which setups lack one worker placement (crux, elevation P/E, descent E) and which lack a co-tenant SMT sibling (crux, elevation E, descent E). It was inferred from his tables, not from the grid result files.
   - Please also confirm that no measurements were excluded.
2. **"Joint over iso" column** (mean 7.8 %). The denominator was inferred from rounded gains as 1 − T_joint/T_iso (a runtime reduction relative to the per-layer optimum). Please confirm.
3. **Raw grid and agent logs** are gitignored in his repository. All integrated-benchmark numbers in the paper are verified against his LaTeX tables only. Two statements from his draft remain omitted because they could not be recomputed: "site D 7/10 vs 8/10" and ">99 % additive log model".

# Other remaining verification limits
- **References:**
  - ProcReverser: first author "G. Lyu" is from an aggregator listing.
  - Behrens et al.: verified via the thesis abstract (EuroSys PDF inaccessible).
  - Tullsen ISCA'95: the end page comes from the standard citation.
- **Linux documentation:** the development-documentation point (7.4.0-rc6) reflects the page as accessed on 2026-12-09.
- **ASI failure taxonomy** is our own unblinded coding.
- **Not run:** Ookay Experiments A and B, live F/H runs, the reserved final validation, and fresh confirmation of U and of the agent campaign.
- **Course format:** add the Overleaf URL on page 1 if the course requires it.
