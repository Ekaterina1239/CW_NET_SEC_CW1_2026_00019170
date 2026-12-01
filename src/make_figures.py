import csv
import textwrap
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

# Larger, darker text so the figures stay readable at 16 cm width in the report
plt.rcParams.update({
    "font.size": 12, "axes.labelsize": 12, "xtick.labelsize": 11, "ytick.labelsize": 11,
    "legend.fontsize": 10, "text.color": "#0b0b0b", "axes.labelcolor": "#0b0b0b",
    "xtick.color": "#0b0b0b", "ytick.color": "#0b0b0b", "savefig.dpi": 300,
})

RESULTS = Path(__file__).resolve().parent.parent / "results"
FIG = RESULTS / "figures"
COLORS = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100"]      # fixed order: series 1, 2, 3, 4
INK, MUTED, GRID = "#0b0b0b", "#52514e", "#e4e3df"


def read(name):
    with open(RESULTS / name, encoding="utf-8") as f:
        return list(csv.DictReader(f))


def style(ax, title, ylabel):
    ax.set_title(title.replace(" (", "\n(", 1), loc="left", fontsize=13, fontweight="bold", color=INK)
    ax.set_ylabel(ylabel, color=INK)
    ax.spines[["top", "right"]].set_visible(False)
    ax.spines[["left", "bottom"]].set_color(MUTED)
    ax.tick_params(colors=INK)
    ax.grid(axis="y", color=GRID, linewidth=0.8)
    ax.set_axisbelow(True)


def grouped_bars(ax, groups, series, value, log=True, labels=True, err=None, fmt=None, label_size=9.5):
    """err(g, s) -> (minus, plus) distances for an error bar, or None."""
    width = 0.8 / len(series)
    for j, s in enumerate(series):
        xs = [i + (j - (len(series) - 1) / 2) * width for i in range(len(groups))]
        ys = [value(g, s) for g in groups]
        bars = ax.bar(xs, ys, width * 0.92, color=COLORS[j], label=s)
        e = [err(g, s) for g in groups] if err else [(0, 0)] * len(groups)
        if err:
            ax.errorbar(xs, ys, yerr=[[m for m, _ in e], [p for _, p in e]], fmt="none",
                        ecolor=INK, elinewidth=0.8, capsize=2)
        if labels:
            for b, y, (_, plus) in zip(bars, ys, e):     # label sits above the error bar
                if y == 0:                                 # no "0.0" clutter on empty bars
                    continue
                text = fmt(y) if fmt else (f"{y:,.0f}" if y >= 10 else f"{y:.1f}")
                ax.annotate(text, (b.get_x() + b.get_width() / 2, y + plus),
                            ha="center", va="bottom", fontsize=label_size, fontweight="bold", color=INK,
                            xytext=(0, 3), textcoords="offset points")
    ax.set_xticks(range(len(groups)), groups)
    if log:
        ax.set_yscale("log")
    ax.legend(frameon=False, fontsize=10)


def fig_throughput():
    rows = [r for r in read("benchmark_summary.csv") if r["operation"] == "encrypt"]
    sizes = list(dict.fromkeys(r["data"] for r in rows))
    modes = list(dict.fromkeys(r["mode"] for r in rows))
    get = {(r["data"], r["mode"]): float(r["throughput_MBps"]) for r in rows}
    lo = {(r["data"], r["mode"]): float(r["throughput_p95time_MBps"]) for r in rows}   # slow runs
    hi = {(r["data"], r["mode"]): float(r["throughput_p5time_MBps"]) for r in rows}    # fast runs
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=200)
    grouped_bars(ax, sizes, modes, lambda g, s: get[(g, s)],
                 err=lambda g, s: (get[(g, s)] - lo[(g, s)], hi[(g, s)] - get[(g, s)]))
    ax.set_xticks(range(len(sizes)), [f"{s}\n({int(next(r['bytes'] for r in rows if r['data'] == s)):,} B)" for s in sizes])
    style(ax, "Encryption throughput by mode and data size (median, bars = 5th-95th percentile)", "MB/s (log scale)")
    fig.tight_layout(); fig.savefig(FIG / "fig_throughput.png"); plt.close(fig)


def fig_reuse_share():
    rows = read("simulation.csv")
    scen = list(dict.fromkeys(r["scenario"] for r in rows))
    strat = list(dict.fromkeys(r["strategy"] for r in rows))
    total = 20 * 365 * 144
    get = {(r["strategy"], r["scenario"]): 100 * float(r["reuses_mean"]) / total for r in rows}
    ci = {(r["strategy"], r["scenario"]): 100 * float(r["reuses_ci95"]) / total for r in rows}
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=200)
    grouped_bars(ax, strat, scen, lambda g, s: get[(g, s)], log=False,
                 err=lambda g, s: (ci[(g, s)], ci[(g, s)]), labels=False)
    for bar in ax.patches:                                  # value written inside each bar (bars are narrow)
        if bar.get_height() > 0:
            ax.text(bar.get_x() + bar.get_width() / 2, bar.get_height() / 2, f"{bar.get_height():.1f}",
                    rotation=90, ha="center", va="center", fontsize=11, fontweight="bold", color="white")
    ax.set_xticks(range(len(strat)), [textwrap.fill(s, 12) for s in strat], fontsize=10.5)
    ax.text(2.5, 6, "all other strategies: 0 % reuse", ha="center", fontsize=11, fontweight="bold", color=INK)
    ax.set_ylim(0, 110)
    style(ax, "Share of messages sent with an already-used nonce over 20 years (mean, 95% CI)", "% of messages")
    fig.tight_layout(); fig.savefig(FIG / "fig_nonce_reuse.png"); plt.close(fig)


def fig_flash_lifetime():
    rows = [r for r in read("simulation.csv") if r["lifetime_years_mean"] != "inf"]
    scen = list(dict.fromkeys(r["scenario"] for r in rows))
    strat = list(dict.fromkeys(r["strategy"] for r in rows))
    get = {(r["strategy"], r["scenario"]): float(r["lifetime_years_mean"]) for r in rows}
    ci = {(r["strategy"], r["scenario"]): float(r["lifetime_years_ci95"]) for r in rows}
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=200)
    grouped_bars(ax, strat, scen, lambda g, s: get[(g, s)], err=lambda g, s: (ci[(g, s)], ci[(g, s)]))
    ax.axhline(20, color=INK, linewidth=1, linestyle="--")
    ax.annotate("20-year service life", (0, 20), ha="center", va="bottom", fontsize=10, fontweight="bold", color=INK,
                xytext=(0, 2), textcoords="offset points")
    ax.legend(frameon=False, fontsize=10, loc="center left", bbox_to_anchor=(0, 0.38))   # away from the 20-year label
    style(ax, "Flash lifetime by strategy (10,000 cycles, no wear-levelling; mean, 95% CI)", "years (log scale)")
    fig.tight_layout(); fig.savefig(FIG / "fig_flash_lifetime.png"); plt.close(fig)


def fig_b_choice():
    rows = read("b_sweep.csv")
    fig, ax = plt.subplots(figsize=(7.5, 4.2), dpi=200)
    notes = []                                   # formula values, shown in one box (lines are too close to label)
    for j, scen in enumerate(dict.fromkeys(r["scenario"] for r in rows)):
        pts = [r for r in rows if r["scenario"] == scen]
        ax.plot([int(r["B"]) for r in pts], [float(r["lifetime_years_mean"]) for r in pts],
                color=COLORS[j], linewidth=2, marker="o", markersize=5, label=scen)
        if not pts[0]["formula_B_min"]:          # no B is enough for this scenario
            continue
        bmin = int(pts[0]["formula_B_min"])
        ax.axvline(bmin, color=COLORS[j], linewidth=1, linestyle=":")
        notes.append(f"{scen.split(' (')[0]}: B_min = {bmin}")
    notes.append("stress: no B reaches 20 years")
    ax.text(0.98, 0.04, "Formula (dotted lines)\n" + "\n".join(notes), transform=ax.transAxes,
            ha="right", va="bottom", fontsize=9.5, color=INK,
            bbox=dict(boxstyle="round,pad=0.4", facecolor="white", edgecolor="#dddddd"))
    ax.axhline(20, color=INK, linewidth=1, linestyle="--")
    ax.annotate("20-year target", (10, 20), va="bottom", fontsize=10, fontweight="bold", color=INK)
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("Reserve-ahead block size B (log scale)", color=INK)
    ax.legend(frameon=False, fontsize=10, loc="upper left")
    style(ax, "Choosing B: simulated flash lifetime vs block size", "years (log scale)")
    fig.tight_layout(); fig.savefig(FIG / "fig_b_choice.png"); plt.close(fig)


def fig_predictability():
    path = RESULTS / "predictability.csv"
    if not path.exists():
        return
    rows = read("predictability.csv")
    for r in rows:
        r["city"] = r["city"].replace(".csv", "")                # "Fergana.csv" -> "Fergana"
    cities = [r["city"] for r in rows]
    fig, ax = plt.subplots(figsize=(7.5, 4.0), dpi=200)
    grouped_bars(ax, cities, ["0 W (fully predictable)", "below 100 W"], log=False,
                 value=lambda c, s: float(next(r for r in rows if r["city"] == c)
                                          ["share_zero_power_pct" if s.startswith("0 W") else "share_below_100W_pct"]))
    ax.set_ylim(0, 20)
    ax.set_yticks(range(0, 21, 5))
    style(ax, "Reporting hours with predictable power (06:00-18:00, PVGIS data)", "% of reporting hours")
    fig.tight_layout(); fig.savefig(FIG / "fig_predictability.png"); plt.close(fig)


def main():
    FIG.mkdir(parents=True, exist_ok=True)
    fig_throughput(); fig_reuse_share(); fig_flash_lifetime(); fig_b_choice(); fig_predictability()
    print("figures saved to", FIG)


if __name__ == "__main__":
    main()