# graph_driven_pilot: graph-driven vs hypothesis-driven dual agents (W1, AES-NI, replay only)

The report is `GRAPH_DRIVEN_EXPERIMENT_REPORT.md`.
- **Pre-registration:** `docs/PREREGISTRATION.md`, hashed before the first LLM call.
- **Data:** no new hardware measurement. Everything is replayed through `../dual_agent_pilot/scripts`, which is
  reused unchanged.
- **Scope:** nothing outside this directory was changed.

```bash
cd scripts
python3 kgraph.py                                  # self-check, writes ../graph/initial_graph_seed*.json
python3 run.py FA --seed 1; python3 run.py FB --seed 1; python3 run.py FA --seed 2; python3 run.py FB --seed 2
python3 evaluate.py                                # ../results/comparison.md etc.
```
