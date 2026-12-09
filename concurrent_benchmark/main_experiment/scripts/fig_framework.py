#!/usr/bin/env python3
"""Framework diagram (figures/fig_framework.{pdf,png})."""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib.patches import FancyBboxPatch, FancyArrowPatch  # noqa: E402
from interaction import FIG, INK, INK2  # noqa: E402

BLUE, ORANGE, GRAYF, AQUA = "#257de0", "#f47230", "#f3f3f3", "#00b894"
fig, ax = plt.subplots(figsize=(7.2, 4.4))
ax.set_xlim(0, 100); ax.set_ylim(0, 66); ax.axis("off")


def box(x, y, w, h, title, lines, ec, fc="white", tsize=7.8):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.3,rounding_size=1.0", ec=ec, fc=fc, lw=1.3))
    ax.text(x + w / 2, y + h - 1.8, title, ha="center", va="top", fontsize=tsize, weight="bold", color=INK)
    ax.text(x + w / 2, y + h - 5.4, "\n".join(lines), ha="center", va="top", fontsize=5.9, color=INK2, linespacing=1.4)


def arrow(a, b, text="", off=(0, 0), color=INK2):
    ax.add_patch(FancyArrowPatch(a, b, arrowstyle="-|>", mutation_scale=8, lw=1.0, color=color))
    if text:
        ax.text((a[0] + b[0]) / 2 + off[0], (a[1] + b[1]) / 2 + off[1], text, ha="center", va="center", fontsize=5.9,
                color=color if color != INK2 else INK)


def route(pts, color, text, tpos):
    xs, ys = zip(*pts[:-1])
    ax.plot(xs + (pts[-1][0],), ys + (pts[-1][1],), color=color, lw=1.1, solid_capstyle="round")
    arrow(pts[-2], pts[-1], color=color)
    ax.text(*tpos, text, ha="center", va="center", fontsize=6.1, color=color)


box(1, 30, 28, 24, "Performance agent", ["bottlenecks, per-job times", "cross-layer hypothesis", "(expected obs., competing expl.)",
                                          "proposes (p_cfg, placement)", "judges hypotheses", "may dispute unsupported advice"], BLUE)
box(71, 30, 28, 24, "Security agent", ["what hardware behaviour changed", "affected properties / evidence", "security hypotheses",
                                       "targeted validation (<= 4 requests)", "artifacts, tool limits, scope", "evidence-backed feedback"], ORANGE)
box(34, 30, 32, 24, "Shared experimental knowledge", ["history rows: config, makespan, reps,", "per-job times, S1/S3 summary",
                                                       "records K.. / R.. + conditions + evidence", "hypothesis ledger H / SH + verdicts",
                                                       "evidence digests E1.. (raw numbers)", "statuses, disputes, blocked list",
                                                       "unresolved properties"], INK2, fc=GRAYF, tsize=7.2)
box(1, 2, 30, 17, "Evaluation interface", ["mandatory S1-S3 check before execution", "replay of one recorded measurement",
                                           "(fresh hardware: confirmation only)", "8 distinct evaluations, no duplicates"], AQUA)
box(69, 2, 30, 17, "Security validation tools", ["S1 build / binary / BINSEC-Haunted", "S2 ptrace identity, S3 records",
                                                 "dudect + controls + harness variants", "statistical assessment"], AQUA)
box(36, 2, 28, 17, "Controller (not an agent)", ["validates proposals and references", "blocks only confirmed violations",
                                                  "logs every call; resumable"], INK2, tsize=7.4)
arrow((12, 29.4), (12, 19.6), "2 proposal", off=(-5.5, -2.5))
arrow((20, 19.6), (20, 29.4), "3 measurement", off=(6.5, -2.5))
arrow((80, 29.4), (80, 19.6), "5 request", off=(-5, -2.5))
arrow((88, 19.6), (88, 29.4), "digest", off=(4.5, -2.5))
for x0, x1 in ((29.4, 33.6), (66.4, 70.6)):
    arrow((x0, 44), (x1, 44)); arrow((x1, 40), (x0, 40))
ax.text(50, 56.4, "1, 6: both agents read and update shared knowledge every iteration", ha="center", fontsize=6.1, color=INK)
route([(15, 54.6), (15, 62), (85, 62), (85, 54.6)], BLUE, "4 candidate + performance evidence", (50, 63.6))
route([(85, 29.4), (85, 27), (15, 27), (15, 29.4)], ORANGE, "7 security feedback (advisory unless a confirmed violation)", (50, 25.2))
for ext in ("pdf", "png"):
    fig.savefig(FIG / f"fig_framework.{ext}", dpi=300 if ext == "png" else None, bbox_inches="tight")
