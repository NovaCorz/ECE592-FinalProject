# Cross-layer interaction graph: schema

The graph is plain JSON, implemented in `scripts/kgraph.py`. There is no graph database.

```json
{"seed": 1,
 "nodes": [{"id": "mech:lfence", "type": "security_mechanism", "label": "...", "origin": "<who>@<step> (added nodes only)"}],
 "edges": [{"id": "e12", "src": "mech:lfence", "rel": "potentially_affects", "dst": "res:smt_core",
            "status": "hypothesized", "conditions": "...", "evidence": ["general architectural knowledge" | "#3" | "E2" | "O0" | "S2"],
            "origin": "initial | <who>@<step>", "updated": "<who>@<step> (re-statused edges only)"}]}
```

## Node types and id prefixes
| type | id prefix |
|---|---|
| security_mechanism | `mech:` |
| optimization_parameter | `param:` |
| workload | `wl:` |
| resource (microarchitectural) | `res:` |
| performance_property | `perf:` |
| security_property | `sec:` |
| validation_method | `val:` |
| observation | `obs:` |
| hypothesis | `hyp:` |

## Edges
**Relations:**
- affects
- shares_resource_with
- depends_on
- constrains
- validates
- affects_validation_reliability
- potentially_affects
- contradicts
- observes (observation → validation method)

**Statuses:** hypothesized, supported, contradicted, unresolved. An agent update to supported or contradicted needs
at least one valid evidence reference (`#n`, `E<n>`, `O0`, `S2`), otherwise it is stored as unresolved.

## Traversal (`kgraph.py`)
- `changed_nodes(prev, cur)`: the modified parameter, mechanism, resource and workload nodes between two
  configurations.
- `paths(g, seeds, targets, max_len=3)`: directed simple paths. shares_resource_with is followed both ways.
  Contradicted edges are skipped, and paths that are the tail of a longer path are dropped.
- `neighborhood(g, seeds, hops)`: edges near the seeds, nearest first.
- `apply_op(g, op, refs_ok, who, step)`: agent updates (add_node, add_edge, set_status), validated by the
  controller.

## Files
- Initial graphs: `initial_graph_seed{1,2}.json`. The content is the same for every seed; only the order and ids
  of the edges change.
- Per run: `runs/FB_s<seed>/snapshots/eval<n>.json` (the graph after each evaluation), `final.json`, and
  `final_graph.json`.
- Framework A gets the same initial content as flat records, from `knowledge_records()`. Its snapshots hold the
  records instead.
