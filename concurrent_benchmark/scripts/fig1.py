#!/usr/bin/env python3
"""Fig. 1: methodology overview (schematic, no data)."""
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch

fig, ax = plt.subplots(figsize=(9.5, 4.3)); ax.axis("off"); ax.set_xlim(0, 100); ax.set_ylim(0, 46)
def box(x, y, w, h, title, body, fc):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.2", fc=fc, ec="#555", lw=1))
    ax.text(x + w / 2, y + h - 2.2, title, ha="center", va="top", fontsize=8.8, weight="bold", color="#191919")
    ax.text(x + w / 2, y + h - 6.3, body, ha="center", va="top", fontsize=7.2, color="#333", linespacing=1.35)
def arrow(a, b, txt="", c="#444"):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=11, lw=1.2, color=c))
    if txt: ax.text((a[0] + b[0]) / 2, (a[1] + b[1]) / 2 + 1.2, txt, ha="center", fontsize=6.8, color="#333")
box(1, 25, 26, 19, "Optimizer (swappable)", "LLM agent: Claude or Codex\n(generic / cross-layer mode)\nor baseline: independent,\nsequential, coordinate, random,\ngreedy, Bayesian interaction model", "#e8f1fc")
box(35, 25, 27, 19, "Independent controller", "fixed security requirements S1-S3\nvalidates approved sets and\ntrust-domain placement\nbudget: 24 hardware requests\nlogs decision + prediction first", "#fdeee6")
box(70, 25, 29, 19, "Hardware worker", "sysfs topology (SMT, L3 domains)\nre-checks policy, pins every job\nreads back /proc affinity\nfixed-work batch, 3 rotated reps\nper-job output verification", "#e5f7f2")
box(1, 1, 30, 18, "Layer A: application", "Spectre-V1 site protection (16 cfgs):\nLFENCE vs CMP/SBB index mask\nAES-GCM: AES-NI vs vpaes\n(constant-time set only)", "#f6f6f6")
box(34, 1, 30, 18, "Layer B: OS placement", "user-level affinity under trust domains\nSMT siblings (lab) / CCX L3 (Hazel)\ncross-domain sharing forbidden", "#f6f6f6")
box(69, 1, 29, 18, "Shared µarch resources", "issue ports, ROB, L1/L2 (SMT)\nL3 capacity, MLP, DRAM\nfence serialization", "#f6f6f6")
arrow((28.5, 36), (34, 36), "proposal")
arrow((34, 30), (28.5, 30), "results")
arrow((63.5, 36), (69, 36), "valid trials")
arrow((69, 30), (63.5, 30), "raw JSON")
ax.text(67, 10, "both act on", ha="center", fontsize=6.5, color="#555", rotation=90)
ax.text(50, 21.3, "configuration C = (C_app, C_crypto, C_sched); objective = batch makespan s.t. correctness & S1-S3",
        ha="center", fontsize=7.6, style="italic", color="#333")
ax.set_title("Fig. 1  Cross-layer agentic optimization: the LLM proposes, an independent controller validates and measures",
             fontsize=9.8, loc="left")
for e in ("pdf", "png"): fig.savefig(f"figures/fig1_methodology.{e}", bbox_inches="tight", dpi=150)
