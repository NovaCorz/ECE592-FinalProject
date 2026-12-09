# Agentic Cross-Layer Microarchitectural Performance–Security Optimization

ECE 592 final project by Justin Kuethe and Hong Chan Lee.
The final paper is [`paper/ECE592_FinalPaper.pdf`](paper/ECE592_FinalPaper.pdf).

## Repository layout

| Path | Contents |
|---|---|
| `agent/`, `target/`, `scripts/`, `lib/`, `data/`, `results/` | **Integrated request benchmark** (J. Kuethe). Request-handler grid over Spectre mitigation × AES implementation × placement on eight machines, plus local-LLM optimizers. |
| `concurrent_benchmark/` | **Concurrent-workload benchmark, agentic optimization and security investigation** (H. C. Lee). See [`concurrent_benchmark/README.md`](concurrent_benchmark/README.md). |
| `paper/` | LaTeX source, figures, figure-generation script and revision notes for the final paper. |

### `concurrent_benchmark/` (the parts used in the paper)

| Path | Used for |
|---|---|
| `src/`, `scripts/`, `agent/`, `slurm/`, `docs/` | Benchmark programs, measurement harness, agent framework, pre-registrations |
| `expansion_campaign/` | Concurrent landscapes W1, CMP, MEM, CRY, DOM and D-* (raw JSONL in `raw/`) |
| `final_campaign/` | Upgrade batch U, multi-objective reanalysis and agent runs (`runs/`) |
| `results/raw/opt_ookay/` | Ookay optimizer and oracle data |
| `autonomous_security_investigation/` | Scenarios ASI-1 to ASI-8, agent episodes and fresh measurements |
| `main_experiment/`, `extended_experiment/`, `*_pilot/`, `security_interactions/` | Earlier pilots and studies the paper cites as preliminary work |
| `*.md` at the top level | Experiment, feasibility, security-validation and related-work reports |

Raw data are append-only JSONL. Build directories, vendored third-party sources and caches are not included. They can be
rebuilt with the scripts.

## Reproducing the paper figures

```
python paper/scripts/make_figures.py      # reads concurrent_benchmark/ and paper/partner_tables/, writes paper/figs/
cd paper && tectonic main.tex            # used for the submitted PDF; pdfLaTeX + BibTeX should also work (untested)
```

`make_figures.py` needs numpy, scipy, pandas and matplotlib. It also writes every plotted value to `paper/figs/figure_data.json`.

## Notes

- Several measurement scripts contain absolute paths and host names of the NCSU lab machines used for the experiments.
- The paper's appendix states the division of work and the use of AI assistance.
