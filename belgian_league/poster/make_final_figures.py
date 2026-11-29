"""Figures for the final poster. Run from the project folder:
    python poster/make_final_figures.py
Reads results/ and writes poster/figures/benchmark.pdf and poster/figures/wish_cost.pdf
"""
import csv
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parent.parent
OUT = ROOT / "poster" / "figures"
OUT.mkdir(parents=True, exist_ok=True)
GREEN, RED, GREY, INK = "#3C8D2F", "#C62828", "#9AA5A0", "#1F2A33"
plt.rcParams.update({"font.family": "DejaVu Sans", "font.size": 22,
                     "axes.spines.top": False, "axes.spines.right": False})


def read(p):
    with open(ROOT / p, newline="", encoding="utf-8") as f:
        return list(csv.DictReader(f))


# ---------------------------------------------------- benchmark vs optimum
meta = json.loads((ROOT / "results/baseline_metadata.json").read_text())
valid = sum(1 for r in read("results/baseline_all_placements.csv")
            if int(float(r["violated_L1"])) == 0 and int(float(r["violated_L2"])) == 0)
benchmark = round(float(meta["careful_mean"]), 1)
optimum = 29
fig, ax = plt.subplots(figsize=(7.4, 6.6))
labels = [f"Random template\nplacements\n(mean of {valid} valid)", "Optimised\ncalendar"]
bars = ax.bar(labels, [benchmark, optimum], color=[GREY, GREEN], width=0.58)
for b, v in zip(bars, [benchmark, optimum]):
    ax.text(b.get_x() + b.get_width() / 2, v + 2, f"{v:g}", ha="center", va="bottom",
            fontsize=34, fontweight="bold", color=INK)
ax.set_ylabel("Weighted penalty (lower = better)")
ax.set_ylim(0, 95)
ax.tick_params(axis="x", length=0, labelsize=22)
fig.tight_layout()
fig.savefig(OUT / "benchmark.pdf")
fig.savefig(OUT / "benchmark.png", dpi=120)
plt.close(fig)

# -------------------------------------------------------- one extra wish
wi = {r["scenario"]: float(r["penalty_base_weights"]) for r in read("results/whatif_summary.csv")}
SLATE, SLATE_LIGHT = "#2E6B1F", "#A9C98F"   # poster green, dark and light   # neutral: neither bar is "right" or "wrong"
rows = [("Optimal calendar:\nFC Brussels away\nin round 6", wi["base"], SLATE),
        ("FC Brussels' wish\ngranted: Anderlecht\naway in round 6", wi["hard_W14"], SLATE_LIGHT)]
fig, ax = plt.subplots(figsize=(8.8, 5.4))
for i, (name, val, col) in enumerate(rows):
    ax.barh(i, val, color=col, height=0.6)
    ax.text(val + 0.6, i, f"{val:g}", va="center", fontsize=30, fontweight="bold", color=INK)
ax.set_yticks(range(len(rows)), [r[0] for r in rows])
ax.invert_yaxis()
ax.set_xlim(0, 40)
ax.set_xlabel("Weighted penalty")
ax.tick_params(axis="y", length=0)
fig.tight_layout()
fig.savefig(OUT / "wish_cost.pdf")
fig.savefig(OUT / "wish_cost.png", dpi=120)
plt.close(fig)
print("valid placements:", valid, "benchmark mean:", benchmark, "what-if:", rows[1][1])
