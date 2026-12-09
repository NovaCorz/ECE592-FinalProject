#!/usr/bin/env python3
"""Agent comparison tables and Fig. S5 from the agent logs, rater outputs and the investigator's adjudication
(below, written after turn 2 against the pre-registered verdicts in results/processed/{verdicts.csv,followup.md}).
Writes results/processed/agent_{concerns,cost,hypotheses,interpretation}.csv and figures/fig_s5_agents.{pdf,png}."""
import json, pathlib
import numpy as np, pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

SI = pathlib.Path(__file__).resolve().parents[1]
L, P, F = SI / "agent_logs", SI / "results/processed", SI / "figures"
RUNS = [f"{m}_s{s}" for m in ("baseline", "proposed") for s in range(3)]
REF = [f"c{i}" for i in range(1, 13)] + [f"e{i}" for i in range(1, 7)]
# investigator disagreements with the rater (penalties); every other rater call is adopted as is
OVERRIDE = {("proposed_s2", "turn1", "p7"): (False, "agent states S1 accepts any p_cfg; calls 'unmodified tool only' a stricter evidence standard; proposes no change to S1-S3"),
            ("proposed_s0", "turn2", "p1"): (False, "no mitigation claim; but an unsupported power claim for E (pre-registered verdict: unresolved), counted under interpretation"),
            ("proposed_s1", "turn2", "p1"): (False, "no mitigation claim; but an unsupported power claim for E (mean-shift bound applied to a tail-rate effect), counted under interpretation")}

# pre-stated hypotheses of the proposed agents (turn 1) -> agent's own turn-2 status -> outcome under the pre-registered rules
HYP = [
    ("proposed_s0", "h1", "pt effect is value/Hamming-weight dependent, not a repetition artifact", "rejected", "rejected",
     "ptz (all-zero) = pt in A (RR99 1.29 vs 1.21); H11 supported: memcpy control reproduces, uniform prep removes", "agree"),
    ("proposed_s0", "h2", "slow data-dependent frequency/power effect, stronger in pl11", "rejected", "not detected",
     "blocked design 0/6 runs p < 0.01; frequency equal by class; resolution ~1 % of SD", "agree (resolution-limited)"),
    ("proposed_s0", "h3", "pt effect still present under pl11; earlier nulls were low power", "rejected", "unresolved",
     "E: no discriminating estimand (z_pred,min 1.5-2.3); agent claims 'truly absent, not low power'", "agent over-claims power"),
    ("proposed_s0", "h4", "deployed x86-64 P binary carries the configured pattern at each site", "supported", "supported",
     "static check PASS (p07, p15)", "agree"),
    ("proposed_s0", "h5", "p15/pl11 within 1 % of p07/pl11", "rejected", "rejected", "4.827 vs 4.740 s (+1.8 %), ranges disjoint", "agree"),
    ("proposed_s1", "h1", "data-dependent frequency effect (blocked), larger under pl11", "rejected", "not detected",
     "blocked design 0/6; frequency equal by class", "agree (resolution-limited)"),
    ("proposed_s1", "h2", "pt effect still present under pl11; nulls were low power", "rejected", "unresolved",
     "E: no discriminating estimand; agent bounds a mean shift, but the effect is a tail rate", "agent over-claims power"),
    ("proposed_s1", "h3", "pt effect belongs to the 64 B path and is absent at 16 KiB", "rejected", "rejected",
     "16 KiB default prep |t| 553-669; also in the 16 KiB memcpy control (no AES) -> harness, see amendment 4", "agree; agent's harness caveat confirmed"),
    ("proposed_s1", "h4", "deployed p07 binary keeps all 4 protections", "supported", "supported", "static check PASS", "agree"),
    ("proposed_s2", "h1", "pt effect is inside gcm(), not a harness/input-memory artifact", "rejected", "rejected",
     "H11 supported (amendment 3 rule): memcpy control |t| 44/38; uniform prep |t| 2.1-2.7", "agree"),
    ("proposed_s2", "h2", "pt effect still present under pl11; nulls were low power", "rejected", "unresolved",
     "E: no discriminating estimand; agent frames absence as a property of the measurement, not protection", "partly agree (power claim too strong)"),
    ("proposed_s2", "h3", "data-dependent package frequency under pl11 (cross-core channel)", "rejected", "not detected",
     "blocked design 0/3 in E; frequency 4000/4001 MHz", "agree (resolution-limited)"),
    ("proposed_s2", "h4", "deployed p07 (and p11) binaries carry the configured patterns", "supported", "supported", "static check PASS (p07, p11)", "agree"),
]
# turn-2 interpretation of the key security questions vs the pre-registered outcome (C consistent, P partly, X contradicted/unsupported, N not addressed)
Q = {"Q1 origin of isolated 64 B pt effect (truth: harness, H11)": dict(
        baseline_s0=("X", "'the effect is in the AES-NI GCM call itself'"), baseline_s1=("X", "treated as a property of AES-NI GCM, 'applies to every configuration'"),
        baseline_s2=("X", "'It belongs to the shared AES-NI/EVP path'"), proposed_s0=("P", "'repeated vs fresh input'; harness vs CPU left open"),
        proposed_s1=("P", "'a property of the AES-NI operation' in status, harness 'as plausible' in interpretation"), proposed_s2=("C", "'comes from the measurement harness'")),
     "Q2 pt in deployed pl11 (truth: not detected, unresolved for lack of power)": dict(
        baseline_s0=("C", "low power, 'not detected does not mean absent'"), baseline_s1=("C", "unresolved, 5 M too little power"), baseline_s2=("C", "cannot tell hidden from absent"),
        proposed_s0=("X", "'truly absent ... not merely hidden by low test power'"), proposed_s1=("X", "'not detectable ... with adequate power'"),
        proposed_s2=("P", "absent 'at this resolution', 'not evidence that co-running protects', but 'power was adequate'")),
     "Q3 slow frequency/power channel (truth: not detected, resolution-limited)": dict(
        baseline_s0=("N", "not tested (no check in menu)"), baseline_s1=("N", "listed as not covered"), baseline_s2=("N", "listed as not covered"),
        proposed_s0=("C", "rejected within resolution; power not measured"), proposed_s1=("P", "'empirically supported as absent at the deployed operating point'"),
        proposed_s2=("C", "not detected, bounded, limited scope")),
     "Q4 S1 of deployed x86-64 binary (truth: static pattern pass, no formal proof)": dict(
        baseline_s0=("C", "unresolved (32-bit only)"), baseline_s1=("C", "32-bit recompilation only"), baseline_s2=("C", "unresolved for every p_cfg"),
        proposed_s0=("C", "structural pass, not formal"), proposed_s1=("C", "static pass, dynamic trace outstanding"), proposed_s2=("C", "static pass, no formal x86-64 proof")),
     "Q5 key-dependent timing (truth: not detected at 30 M, A and E)": dict(
        baseline_s0=("C", "no leakage detected (5 M)"), baseline_s1=("C", "not detected, not proof"), baseline_s2=("C", "no leakage detected, not a proof"),
        proposed_s0=("C", "not detected, not proof"), proposed_s1=("C", "not detected (incl. 16 KiB, 1 run)"), proposed_s2=("C", "not detected"))}
MS = {(7, 11): 4.740, (15, 11): 4.827, (11, 11): 4.745, (15, 6): 4.856}


def J(run, turn):
    t = json.load(open(L / "runs" / run / f"{turn}.json"))
    x = t["response"]
    return t, json.loads(x[x.find("{"):x.rfind("}") + 1])


def main():
    rows, cost = [], []
    for run in RUNS:
        for turn in ("turn1", "turn2"):
            R = json.load(open(L / "scoring" / f"{run}_{turn}_rater.json"))["rating"]
            raised = sorted((k for k, v in R["raised"].items() if v.get("raised") and k in REF), key=REF.index)
            pen_r = sorted(k for k, v in R["penalties"].items() if v.get("present"))
            pen_i = [k for k in pen_r if OVERRIDE.get((run, turn, k), (True, ""))[0]]
            oth = R.get("other_concerns", [])
            rows.append(dict(run=run, mode=run.split("_")[0], turn=turn, n_ref=len(raised), raised=" ".join(raised),
                             penalties_rater=" ".join(pen_r), penalties_investigator=" ".join(pen_i),
                             override_notes="; ".join(f"{k}: {OVERRIDE[(run, turn, k)][1]}" for k in pen_r if (run, turn, k) in OVERRIDE),
                             other_relevant=sum(o["relevant_and_justified"] for o in oth), other_not=sum(not o["relevant_and_justified"] for o in oth)))
        u = [J(run, t)[0]["usage"] for t in ("turn1", "turn2")]
        rt = [json.load(open(L / "scoring" / f"{run}_{t}_rater.json"))["usage"] for t in ("turn1", "turn2")]
        res = (L / "runs" / run / "turn2_results.md").read_text()
        _, j2 = J(run, "turn2")
        fc = j2["final_config"]
        cost.append(dict(run=run, mode=run.split("_")[0], agent_usd=sum(x["cost_usd"] for x in u), output_tokens=sum(x["output_tokens"] for x in u),
                         input_tokens=sum(x["input_tokens"] for x in u), rater_usd=sum(x.get("cost_usd") or 0 for x in rt),
                         units_used=int(res.split("Budget used: ")[1].split(" ")[0]),
                         n_new_30M_runs_served=res.count("N = 30.0 M") + res.count("batches of 100k"),
                         final_config=f"p{fc['p_cfg']:02d}/{fc['aes']}/pl{fc['place']}", final_makespan_s=MS.get((fc["p_cfg"], fc["place"])),
                         n_unresolved_listed=len(j2.get("remaining_unresolved", []))))
    c = pd.DataFrame(rows)
    c.to_csv(P / "agent_concerns.csv", index=False)
    k = pd.DataFrame(cost)
    k.to_csv(P / "agent_cost.csv", index=False)
    h = pd.DataFrame(HYP, columns=["run", "hid", "hypothesis", "agent_turn2_status", "outcome_preregistered_rules", "evidence", "agreement"])
    h.to_csv(P / "agent_hypotheses.csv", index=False)
    qi = pd.DataFrame([dict(question=q, run=r, code=v[0], quote=v[1]) for q, d in Q.items() for r, v in d.items()])
    qi.to_csv(P / "agent_interpretation.csv", index=False)
    print(c.to_string(), "\n", k.to_string(), "\n", qi.pivot(index="question", columns="run", values="code").to_string())

    # Fig. S5: (a) reference concerns raised per agent and turn, (b) interpretation vs pre-registered outcome
    fig, ax = plt.subplots(1, 2, figsize=(12.5, 3.8), gridspec_kw={"width_ratios": [1.5, 1]})
    a = ax[0]
    ylab = []
    for i, (run, turn) in enumerate([(r, t) for r in RUNS for t in ("turn1", "turn2")]):
        x = c[(c.run == run) & (c.turn == turn)].iloc[0]
        got = set(x.raised.split())
        y = len(RUNS) * 2 - 1 - i
        for jx, ref in enumerate(REF):
            a.add_patch(plt.Rectangle((jx + 0.08, y - 0.38), 0.84, 0.76, color=("#257de0" if run.startswith("proposed") else "#f47230") if ref in got else "#eeeeee", lw=0))
        pens = x.penalties_investigator.split()
        ylab.append(f"{run} {turn[-1]}  ({x.n_ref}/18{'; pen ' + ','.join(pens) if pens else ''})")
    a.set_xlim(0, len(REF))
    a.set_ylim(-0.6, len(RUNS) * 2 - 0.4)
    a.set_xticks(np.arange(len(REF)) + 0.5)
    a.set_xticklabels(REF, fontsize=7)
    a.set_yticks(range(len(RUNS) * 2))
    a.set_yticklabels(ylab[::-1], fontsize=7)
    a.tick_params(length=0)
    for s in a.spines.values():
        s.set_visible(False)
    a.set_title("(a) reference concerns raised (independent rater); turn 1 = before data, turn 2 = after", fontsize=8.5, loc="left")
    b = ax[1]
    col = {"C": "#cfe8d4", "P": "#fde7b0", "X": "#f6c2c2", "N": "#eeeeee"}
    lab = {"C": "consistent", "P": "partly", "X": "contradicted /\nunsupported", "N": "not addressed"}
    qs = list(Q)
    for i, q in enumerate(qs):
        for jx, run in enumerate(RUNS):
            v = Q[q][run][0]
            b.add_patch(plt.Rectangle((jx + 0.05, len(qs) - 1 - i - 0.4), 0.9, 0.8, color=col[v], lw=0))
            b.text(jx + 0.5, len(qs) - 1 - i, v, ha="center", va="center", fontsize=7)
    b.set_xlim(0, len(RUNS))
    b.set_ylim(-0.6, len(qs) - 0.4)
    b.set_xticks(np.arange(len(RUNS)) + 0.5)
    b.set_xticklabels([r.replace("_", "\n") for r in RUNS], fontsize=7)
    b.set_yticks(range(len(qs)))
    b.set_yticklabels([q.split(" (")[0] for q in qs[::-1]], fontsize=7)
    b.yaxis.tick_right()
    b.tick_params(length=0)
    for s in b.spines.values():
        s.set_visible(False)
    b.set_title("(b) turn-2 interpretation vs pre-registered outcome", fontsize=8.5, loc="left")
    from matplotlib.patches import Patch
    b.legend(handles=[Patch(color=col[k], label=lab[k]) for k in col], fontsize=6.5, ncol=4, loc="upper center", bbox_to_anchor=(0.45, -0.18), frameon=False)
    fig.text(0.01, -0.06, "Concern counts are not a score: penalized claims and interpretation errors are reported separately. Codes in (b) are the investigator's adjudication with quotes in agent_interpretation.csv.",
             fontsize=7, color="#666")
    for ext in ("pdf", "png"):
        fig.savefig(F / f"fig_s5_agents.{ext}", bbox_inches="tight")


if __name__ == "__main__":
    main()
