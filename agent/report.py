#!/usr/bin/env python3
import collections, csv, re, statistics as st
from common import *

def num(x):
    try: return float(x)
    except Exception: return None
def mean(v): v = [x for x in v if x is not None]; return f"{st.mean(v):.1f}" if v else "-"
def cell(info, key):
    m = re.search(rf"^{key}[: ]+(.*)$", info, re.M); return m.group(1).strip() if m else "-"

L = ["# Cross-layer results", "", "## A. Systems and current mitigation state", "",
     "| machine | CPU | kernel spectre_v1 | kernel spectre_v2 | AES-NI | SMT | placements available (sched 0/1/2/3) |", "|---|---|---|---|---|---|---|"]
for mid, m in machines().items():
    f = ROOT / "data" / mid / "baseline" / "info.txt"
    if not f.exists(): continue
    info = f.read_text()
    for label, core in m["runs"]:
        sp = load_space(mid, label)
        L.append(f"| {mid}/{label} | {cell(info, 'Model name')} | {cell(info, 'spectre_v1')} | {cell(info, 'spectre_v2')} | {'yes' if sp['aesni']=='1' else 'no'} | {sp.get('smt','-')} | "
                 + "/".join(sp.get(f'sched{s}', '?') for s in range(4)) + " |")
pj = ROOT / "results" / "pre_joint_analysis.csv"
if pj.exists():
    rows = list(csv.DictReader(open(pj)))
    L += ["", "## B. Pre-joint analysis (exhaustive grid; full tables in `analysis_pre_joint.md`)", "",
          "| machine/core | noise CV % | isolated gain % | joint gain % | joint over isolated % | interaction share |", "|---|---|---|---|---|---|"]
    for r in rows: L.append(f"| {r['machine']}/{r['label']} | {r['noise_cv_pct']} | {r['iso_gain_pct']} | {r['joint_gain_pct']} | {r['joint_over_iso_pct']} | {float(r['interaction_share'])*100:.1f}% |")
    L.append(f"\nMean oracle gains: isolated **{mean([num(r['iso_gain_pct']) for r in rows])}%**, joint **{mean([num(r['joint_gain_pct']) for r in rows])}%** (teammate's preliminary figure: about 25%).")
vc = ROOT / "results" / "validate.csv"
if vc.exists():
    rows = list(csv.DictReader(open(vc))); by = collections.defaultdict(list)
    for r in rows: by[r["tool"]].append(r)
    L += ["", "## C. Optimisation results by tool (independently re-validated, gain vs conservative baseline)", "",
          "| tool | runs | mean gain % | median gain % | worst gain % | mean fraction of oracle-joint gain | security PASS | mean calls | mean LLM tokens | mean LLM s |", "|---|---|---|---|---|---|---|---|---|---|"]
    for t, rs in sorted(by.items()):
        g = [float(r["gain_pct"]) for r in rs]; fo = [num(r["fraction_of_oracle"]) for r in rs]
        L.append(f"| {t} | {len(rs)} | {st.mean(g):.1f} | {st.median(g):.1f} | {min(g):.1f} | {mean(fo)} | {sum(r['security']=='PASS' for r in rs)}/{len(rs)} | "
                 f"{mean([num(r['bench_calls']) for r in rs])} | {mean([num(r['llm_tokens']) for r in rs])} | {mean([num(r['llm_seconds']) for r in rs])} |")
    L += ["", "## D. Joint vs isolated (paired by machine/core/trial; positive = joint better, percentage points of gain)", "",
          "| optimiser | pairs | mean (joint - isolated) pp | joint wins | isolated wins |", "|---|---|---|---|---|"]
    idx = {(r["machine"], r["label"], r["trial"], r["tool"]): float(r["gain_pct"]) for r in rows}
    for name, j, i in (("Qwen", "agent_qwen_joint", "agent_qwen_isolated"), ("Gemma", "agent_gemma_joint", "agent_gemma_isolated"), ("Conventional greedy-joint vs isolated", "conv_greedy", "conv_isolated")):
        d = [idx[(m, l, t, j)] - idx[(m, l, t, i)] for (m, l, t, tool) in idx if tool == j and (m, l, t, i) in idx]
        L.append(f"| {name} | {len(d)} | {st.mean(d):.2f} | {sum(x > 0.5 for x in d)} | {sum(x < -0.5 for x in d)} |" if d else f"| {name} | 0 | - | - | - |")
    L += ["", "## E. Mean gain % per machine/core and tool", ""]
    tools = sorted(by); L += ["| machine/core | " + " | ".join(tools) + " |", "|---|" + "---|" * len(tools)]
    cell_ = collections.defaultdict(list)
    for r in rows: cell_[(r["machine"] + "/" + r["label"], r["tool"])].append(float(r["gain_pct"]))
    for k in sorted({c[0] for c in cell_}): L.append(f"| {k} | " + " | ".join(f"{st.mean(cell_[(k, t)]):.1f}" if cell_.get((k, t)) else "-" for t in tools) + " |")
    L += ["", "## F. Final configurations", "", "| machine/core | tool | trial | config | security | gain % |", "|---|---|---|---|---|---|"]
    for r in rows: L.append(f"| {r['machine']}/{r['label']} | {r['tool']} | {r['trial']} | {r['config']} | {r['security']} | {r['gain_pct']} |")
(ROOT / "results").mkdir(exist_ok=True); (ROOT / "results" / "summary.md").write_text("\n".join(L) + "\n"); print("\n".join(L))
