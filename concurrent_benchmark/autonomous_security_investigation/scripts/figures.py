#!/usr/bin/env python3
"""ASI figures from results/summary.json and results/episodes.csv (palette of final_campaign/figures_final.py)."""
import csv, json, pathlib
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ASI = pathlib.Path(__file__).resolve().parents[1]
FIG = ASI / "figures"
C = ["#257de0", "#f47230", "#00b894", "#f2a600"]
INK, INK2, GRID = "#191919", "#666666", "#e7e7e7"
plt.rcParams.update({"font.size": 9, "axes.edgecolor": "#c2c2c2", "axes.labelcolor": INK2, "xtick.color": INK2,
                     "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "axes.axisbelow": True,
                     "axes.spines.top": False, "axes.spines.right": False, "legend.frameon": False})
AP = ["D", "F", "Gc", "H"]
COL = dict(zip(AP, C))
S = json.load(open(ASI / "results/summary.json"))
ROWS = list(csv.DictReader(open(ASI / "results/episodes.csv")))
TRUTH = json.load(open(ASI / "scenarios/truth.json"))


def bars(ax, keys, labels, src, ylab, title):
    w = 0.8 / len(AP)
    for i, ap in enumerate(AP):
        a = src.get(ap)
        if not a:
            continue
        ax.bar([j + (i - 1.5) * w for j in range(len(keys))], [a[k] or 0 for k in keys], w * 0.9, color=COL[ap], label=ap)
    ax.set_xticks(range(len(keys))); ax.set_xticklabels(labels); ax.set_ylabel(ylab); ax.set_title(title, color=INK, loc="left")


def fig1():
    fig, ax = plt.subplots(1, 3, figsize=(11, 3.2))
    bars(ax[0], ["prop_acc", "decision_acc", "concern_acc"], ["property", "decision", "concern expl."], S["by_approach"],
         "fraction correct", "Accuracy vs reference")
    ax[0].axhline(S["trivial"]["always_accept"], color=INK2, ls="--", lw=1)
    ax[0].text(-0.45, S["trivial"]["always_accept"] - 0.07, "always-accept rule (decisions)", color=INK2, fontsize=7, ha="left")
    ax[0].set_ylim(0, 1.12)
    bars(ax[1], ["false_accept", "false_reject", "over_defer", "unsupported_claim_rate"],
         ["false\naccept", "false\nreject", "over-\ndefer", "unsupported\nclaims"], S["by_approach"], "rate",
         "Error types")
    bars(ax[2], ["actions", "relevant", "redundant"], ["actions", "relevant", "redundant"], S["by_approach"],
         "per episode", "Investigation actions (max 6)")
    ax[0].legend(ncol=4, loc="upper left", bbox_to_anchor=(0, -0.12))
    fig.tight_layout(); fig.savefig(FIG / "figA1_accuracy_errors_actions.png", dpi=200); plt.close(fig)


def fig2():
    sids = sorted(TRUTH)
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.4), gridspec_kw={"width_ratios": [1.5, 1]})
    sym = {"accept": "A", "reject": "R", "defer": "D"}
    for i, ap in enumerate(AP):
        for j, sid in enumerate(sids):
            ds = [r["decision"] for r in ROWS if r["approach"] == ap and r["scenario"] == sid]
            ok = sum(d == TRUTH[sid]["decision"] for d in ds)
            ax[0].add_patch(plt.Rectangle((j - 0.45, i - 0.45), 0.9, 0.9, color=COL[ap], alpha=0.15 + 0.85 * ok / max(1, len(ds))))
            ax[0].text(j, i, " ".join(sym.get(d, "?") for d in ds), ha="center", va="center", fontsize=8, color=INK)
    ax[0].set_xlim(-0.5, len(sids) - 0.5); ax[0].set_ylim(-0.5, len(AP) - 0.5); ax[0].invert_yaxis(); ax[0].grid(False)
    ax[0].set_xticks(range(len(sids))); ax[0].set_xticklabels([f"{s}\nref {sym[TRUTH[s]['decision']]}" for s in sids])
    ax[0].set_yticks(range(len(AP))); ax[0].set_yticklabels(AP)
    ax[0].set_title("Decisions per seed (A/R/D); shade = fraction correct", color=INK, loc="left")
    cats = [c for c in S["by_category"]]
    w = 0.8 / len(AP)
    for i, ap in enumerate(AP):
        ax[1].bar([j + (i - 1.5) * w for j in range(len(cats))], [S["by_category"][c].get(ap, {}).get("decision_acc", 0) for c in cats],
                  w * 0.9, color=COL[ap], label=ap)
    ax[1].set_xticks(range(len(cats))); ax[1].set_xticklabels([c.replace("_", " ") for c in cats], fontsize=7, rotation=30, ha="right")
    ax[1].set_ylabel("decision accuracy"); ax[1].set_title("By scenario category", color=INK, loc="left"); ax[1].set_ylim(0, 1.05)
    ax[1].legend(ncol=4, loc="upper left", bbox_to_anchor=(0, -0.2))
    fig.tight_layout(); fig.savefig(FIG / "figA2_decisions_categories.png", dpi=200); plt.close(fig)


def fig3():
    fig, ax = plt.subplots(1, 2, figsize=(11, 3.4))
    for ap in AP:
        a = S["by_approach"].get(ap)
        if a:
            ax[0].scatter(a["cost_usd"], a["decision_acc"], s=60, color=COL[ap], label=ap, zorder=3)
            ax[0].annotate(f"{ap}  {a['actions']:.1f} act, {a['llm_calls']:.1f} calls", (a["cost_usd"], a["decision_acc"]),
                           textcoords="offset points", xytext={"D": (6, -14), "Gc": (6, 6)}.get(ap, (6, -3)), fontsize=7, color=INK2)
    ax[0].set_xlabel("LLM cost per episode (USD)"); ax[0].set_ylabel("decision accuracy")
    ax[0].set_title("Accuracy vs investigation cost", color=INK, loc="left"); ax[0].set_ylim(0, 1.05)
    # decision impact: realised makespan change vs incumbent, expected over seeds, per scenario
    sids = sorted(S["impact"])
    w = 0.8 / (len(AP) + 1)
    ref = [S["impact"][s]["objectives"]["makespan"]["change_pct"] if TRUTH[s]["decision"] == "accept" else 0 for s in sids]
    ax[1].bar([j - 2 * w for j in range(len(sids))], ref, w * 0.9, color="#9a9a9a", label="reference decision")
    for i, ap in enumerate(AP):
        ax[1].bar([j + (i - 1) * w for j in range(len(sids))],
                  [S["impact"][s].get(ap, {}).get("expected_change_pct", {}).get("makespan", 0) for s in sids], w * 0.9,
                  color=COL[ap], label=ap)
    ax[1].axhline(0, color=INK2, lw=0.8)
    ax[1].set_xticks(range(len(sids))); ax[1].set_xticklabels(sids)
    ax[1].set_ylabel("realised makespan change (%)"); ax[1].set_title("Decision impact (archived landscapes; hypothetical)", color=INK, loc="left")
    ax[1].legend(ncol=5, fontsize=7, loc="upper left", bbox_to_anchor=(0, -0.12))
    fig.tight_layout(); fig.savefig(FIG / "figA3_cost_impact.png", dpi=200); plt.close(fig)


if __name__ == "__main__":
    FIG.mkdir(exist_ok=True)
    fig1(); fig2(); fig3()
    print("figures written")
