"""Runs the benchmark and writes results/results.csv plus two charts.

Usage (from the repo root):
    pip install matplotlib
    python src/make_results.py
"""
import csv
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt

sys.path.insert(0, str(Path(__file__).parent))
from route_planner import benchmark  # noqa: E402

OUT = Path(__file__).resolve().parent.parent / "results"
BLUE, ORANGE = "#257de0", "#f47230"   # validated pair (CVD dE 26.6, normal dE 35.2)
INK, MUTED = "#191919", "#666666"


def frame(ax, title, ylabel):
    ax.set_title(title, loc="left", fontsize=12, fontweight="bold", color=INK)
    ax.set_ylabel(ylabel, color=MUTED)
    ax.spines[["top", "right", "left"]].set_visible(False)
    ax.tick_params(colors=MUTED, length=0)
    ax.grid(axis="y", color="#e6e6e6", lw=0.8)
    ax.set_axisbelow(True)


def label(ax, bars, fmt):
    for b in bars:
        ax.annotate(fmt(b.get_height()), (b.get_x() + b.get_width() / 2, b.get_height()),
                    ha="center", va="bottom", fontsize=8, color=INK,
                    xytext=(0, 2), textcoords="offset points")


def main():
    OUT.mkdir(exist_ok=True)
    rows = benchmark(trials=200, seed=42)
    with open(OUT / "results.csv", "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["stops", "original_km", "nearest_neighbor_km", "astar_km",
                    "saved_vs_original_pct", "saved_vs_nearest_pct",
                    "astar_states", "ucs_states"])
        for n, o, nn, a, ea, eu in rows:
            w.writerow([n, f"{o:.2f}", f"{nn:.2f}", f"{a:.2f}",
                        f"{100 * (o - a) / o:.1f}", f"{100 * (nn - a) / nn:.1f}",
                        f"{ea:.0f}", f"{eu:.0f}"])

    ns = [r[0] for r in rows]
    vs_orig = [100 * (r[1] - r[3]) / r[1] for r in rows]
    vs_nn = [100 * (r[2] - r[3]) / r[2] for r in rows]
    x = range(len(ns))
    wd = 0.38

    fig, ax = plt.subplots(figsize=(8, 4.5))
    b1 = ax.bar([i - wd / 2 - 0.01 for i in x], vs_orig, wd, color=BLUE, label="vs. the order stops were added")
    b2 = ax.bar([i + wd / 2 + 0.01 for i in x], vs_nn, wd, color=ORANGE, label="vs. nearest-neighbor")
    label(ax, b1, lambda v: f"{v:.0f}%")
    label(ax, b2, lambda v: f"{v:.0f}%")
    ax.set_xticks(list(x), [str(n) for n in ns])
    ax.set_xlabel("Number of stops in one day", color=MUTED)
    frame(ax, "Distance saved by A* route optimization (200 random outings per size)",
          "Shorter route (%)")
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "distance_saved.png", dpi=160)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(8, 4.5))
    b1 = ax.bar([i - wd / 2 - 0.01 for i in x], [r[4] for r in rows], wd, color=BLUE, label="A* (MST heuristic)")
    b2 = ax.bar([i + wd / 2 + 0.01 for i in x], [r[5] for r in rows], wd, color=ORANGE, label="Uniform cost search (no heuristic)")
    label(ax, b1, lambda v: f"{v:,.0f}")
    label(ax, b2, lambda v: f"{v:,.0f}")
    ax.set_yscale("log")
    ax.set_xticks(list(x), [str(n) for n in ns])
    ax.set_xlabel("Number of stops in one day", color=MUTED)
    frame(ax, "States searched before finding the best route (log scale)", "States expanded")
    ax.legend(frameon=False, loc="upper left", fontsize=9)
    fig.tight_layout()
    fig.savefig(OUT / "states_expanded.png", dpi=160)
    plt.close(fig)
    print("wrote", OUT)


if __name__ == "__main__":
    main()
