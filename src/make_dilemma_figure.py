"""Two-panel figure: the nonce-persistence dilemma under power outages.

(a) security: share of messages sent with an already-used nonce, per strategy and scenario
(b) hardware: flash lifetime (years, log scale) per strategy and scenario, with the 20-year target

Reads:  results/simulation.csv   (written by run_all.py / blackout_sim.py)
Writes: results/figures_article/fig_dilemma.pdf and .png (300 dpi)
Run:    python src/make_dilemma_figure.py
"""
import csv
import math
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

ROOT = Path(__file__).resolve().parent.parent
SIM = ROOT / "results" / "simulation.csv"
OUT = ROOT / "results" / "figures_article"

YEARS = 20                      # simulated horizon (same as blackout_sim.py)
MSG_PER_DAY = 144               # every 5 min, 06:00-18:00
TOTAL = MSG_PER_DAY * 365 * YEARS
TARGET = 20                     # required flash lifetime, years

STRATEGIES = [                  # (name in simulation.csv, label, colour, hatch)
    ("RAM counter", "RAM counter", "#d62728", None),
    ("Flash write per message", "Flash write / msg", "#eb6834", "///"),
    ("Reserve-ahead (B=100)", "Reserve-ahead B=100", "#2a78d6", None),
    ("Reserve-ahead (B=1000)", "Reserve-ahead B=1000", "#1baf7a", None),
    ("Random 96-bit nonce", "Random 96-bit nonce", "#7f7f7f", "..."),
]
INK, MUTED, GRID = "#191919", "#666666", "#e4e3df"

plt.rcParams.update({"font.family": "sans-serif", "font.size": 11, "axes.edgecolor": INK,
                     "axes.labelsize": 11, "xtick.labelsize": 10, "ytick.labelsize": 10,
                     "xtick.color": INK, "ytick.color": INK, "pdf.fonttype": 42})


def load():
    with open(SIM, encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    scenarios = list(dict.fromkeys(r["scenario"] for r in rows))
    data = {(r["scenario"], r["strategy"]): r for r in rows}
    return scenarios, data


def short(scenario):
    # "calm (0.7/month, 2024)" -> "Calm\n(0.7/mo)"
    name, rest = scenario.split(" (", 1)
    return f"{name.capitalize()}\n({rest.split('/')[0]}/mo)"


def main():
    scenarios, data = load()
    x = np.arange(len(scenarios))
    width = 0.8 / len(STRATEGIES)
    fig, (a, b) = plt.subplots(1, 2, figsize=(7.5, 4.0))

    # (a) nonce reuse, % of all messages over 20 years
    for i, (key, label, color, hatch) in enumerate(STRATEGIES):
        pos = x + (i - (len(STRATEGIES) - 1) / 2) * width
        vals = [float(data[(s, key)]["reuses_mean"]) / TOTAL * 100 for s in scenarios]
        errs = [float(data[(s, key)]["reuses_ci95"]) / TOTAL * 100 for s in scenarios]
        a.bar(pos, vals, width, yerr=errs, capsize=1.5, color=color, hatch=hatch,
              edgecolor="white", linewidth=0.5, label=label)
        if key == "RAM counter":
            for p, v in zip(pos, vals):
                a.text(p, v + 2, f"{v:.1f}", ha="center", fontsize=9, fontweight="bold", color=INK)
    a.set_ylim(0, 110)
    a.set_ylabel("Messages with a reused nonce (%)")
    a.set_xticks(x, [short(s) for s in scenarios])
    a.set_title("(a) Security: nonce reuse over 20 years\n(all except RAM counter: 0 %)", fontsize=11, fontweight="bold", loc="left")

    # (b) flash lifetime, years, log scale; infinite lifetime (no flash writes) drawn as an arrow
    top = 1000
    for i, (key, label, color, hatch) in enumerate(STRATEGIES):
        pos = x + (i - (len(STRATEGIES) - 1) / 2) * width
        for p, s in zip(pos, scenarios):
            life = float(data[(s, key)]["lifetime_years_mean"])
            if math.isinf(life):
                b.plot([p], [top], marker="^", color=color, markersize=5)    # no flash writes
                b.text(p, top * 1.35, "∞", ha="center", fontsize=10, color=INK)
            else:
                b.bar(p, life, width, color=color, hatch=hatch, edgecolor="white", linewidth=0.5)
    b.axhline(TARGET, color=INK, ls="--", lw=1)
    b.text(len(scenarios) - 0.55, TARGET * 1.15, f"{TARGET}-year target", ha="right", fontsize=10, fontweight="bold", color=INK)
    b.set_yscale("log")
    b.set_ylim(0.1, top * 1.6)
    b.set_ylabel("Flash lifetime (years, log scale)")
    b.set_xticks(x, [short(s) for s in scenarios])
    b.set_title("(b) Hardware: flash lifetime, 10,000 cycles\n(▲∞ = no flash writes)", fontsize=11, fontweight="bold", loc="left")

    for ax in (a, b):
        ax.spines[["top", "right"]].set_visible(False)
        ax.grid(axis="y", color=GRID, linewidth=0.6, which="major")
        ax.set_axisbelow(True)
    handles, labels = a.get_legend_handles_labels()
    fig.legend(handles, labels, loc="lower center", ncol=3, frameon=False, fontsize=10,
               bbox_to_anchor=(0.5, -0.01))
    fig.tight_layout(rect=(0, 0.13, 1, 1))

    OUT.mkdir(parents=True, exist_ok=True)
    fig.savefig(OUT / "fig_dilemma.pdf", bbox_inches="tight")
    fig.savefig(OUT / "fig_dilemma.png", dpi=300, bbox_inches="tight")
    print("written", OUT / "fig_dilemma.png")


if __name__ == "__main__":
    main()