"""Redraw the headline results from the published tables into figures/.

    python examples/04_figures.py
"""
import csv
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures"
OUT.mkdir(exist_ok=True)
BLUE, ROSE, INK, GRID, MUTED = "#1F6AA5", "#C0435E", "#1C2A35", "#E6EDF2", "#4B5B67"

plt.rcParams.update({
    "font.family": "serif", "font.size": 10.5, "axes.edgecolor": "#C6D5E0", "axes.labelcolor": INK,
    "xtick.color": MUTED, "ytick.color": MUTED, "axes.spines.top": False, "axes.spines.right": False,
    "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.8, "figure.dpi": 150,
})

t2 = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(ROOT / "data" / "table2_setpoints.csv"))]
a2 = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(open(ROOT / "data" / "tableA2_seed_repeatability.csv"))]
y = [r["y_co2_pct"] for r in t2]

# 1. The setpoint schedule: power and split ratio as two panels (no dual axis)
fig, (a, b) = plt.subplots(1, 2, figsize=(9, 3.4))
a.plot(y, [r["net_power_dwsim_kw"] / 1000 for r in t2], color=BLUE, lw=2, marker="o", ms=6)
a.set(title="Net power at the optimum (DWSIM-verified)", xlabel="CO$_2$ in flashed steam (mol %)", ylabel="MW")
a.annotate("27.6 MW", (y[0], t2[0]["net_power_dwsim_kw"] / 1000), textcoords="offset points", xytext=(8, -2), color=INK)
a.annotate("23.9 MW", (y[-1], t2[-1]["net_power_dwsim_kw"] / 1000), textcoords="offset points", xytext=(-46, 6), color=INK)
b.plot(y, [r["split_ratio"] for r in t2], color=ROSE, lw=2, marker="o", ms=6)
b.set(title="Optimal split ratio SR*", xlabel="CO$_2$ in flashed steam (mol %)", ylabel="share of pentane to steam heater E1")
fig.tight_layout()
fig.savefig(OUT / "setpoint_schedule.png")

# 2. Which limit binds: approach temperatures and reinjection temperature
fig, (a, b) = plt.subplots(1, 2, figsize=(9, 3.4))
a.plot(y, [r["approach_e1_c"] for r in t2], color=BLUE, lw=2, marker="o", ms=6, label="E1 steam heater")
a.plot(y, [r["approach_e2_c"] for r in t2], color=ROSE, lw=2, marker="s", ms=6, label="E2 brine evaporator")
a.axhline(5, color=MUTED, lw=1, ls="--")
a.text(0.52, 5.12, "5 °C pinch limit", color=MUTED, fontsize=9)
a.set(title="Approach temperatures at the optimum", xlabel="CO$_2$ (mol %)", ylabel="°C", ylim=(4.5, 9.8))
a.legend(frameon=False, fontsize=9)
b.plot(y, [r["reinjection_temp_c"] for r in t2], color=BLUE, lw=2, marker="o", ms=6)
b.axhline(90.2, color=MUTED, lw=1, ls="--")
b.text(0.52, 90.26, "90.2 °C silica-scaling floor", color=MUTED, fontsize=9)
b.set(title="Brine reinjection temperature", xlabel="CO$_2$ (mol %)", ylabel="°C")
fig.tight_layout()
fig.savefig(OUT / "constraints.png")

# 3. Seed repeatability (Appendix Table A2)
fig, ax = plt.subplots(figsize=(5.2, 3.4))
seeds = ["sr_seed42", "sr_seed123", "sr_seed7", "sr_seed256", "sr_seed999"]
for r in a2:
    ax.scatter([r["y_co2_pct"]] * len(seeds), [r[s] for s in seeds], color=BLUE, s=22, alpha=0.7, zorder=3)
ax.plot(y, [r["sr_mean"] for r in a2], color=INK, lw=1.2)
ax.set(title="SR* across five random seeds", xlabel="CO$_2$ (mol %)", ylabel="SR*")
ax.text(0.5, 0.708, "max SD = 0.0016", color=MUTED, fontsize=9)
fig.tight_layout()
fig.savefig(OUT / "seed_repeatability.png")
print("wrote", ", ".join(p.name for p in sorted(OUT.glob("*.png"))))
