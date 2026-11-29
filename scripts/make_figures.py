"""Redraw the result figures from the saved data and results (no model training).

Run from the repository root with  python scripts/make_figures.py
Writes 300 dpi PNG files to figures/results/.
"""
from pathlib import Path
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "figures" / "results"
OUT.mkdir(parents=True, exist_ok=True)

BLUE, ORANGE, GREEN, CRIMSON = "#3A73B0", "#D08F3A", "#3C8D6E", "#BE1C33"
plt.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 13, "axes.spines.top": False,
    "axes.spines.right": False, "axes.linewidth": 1.1, "savefig.dpi": 300,
    "savefig.bbox": "tight", "savefig.facecolor": "white",
})

y = pd.read_csv(ROOT / "data/model_ready/combined_features.csv", usecols=["exfoliation_energy"])["exfoliation_energy"]
pred = pd.read_csv(ROOT / "results/grouped_validation/grouped_test_predictions.csv")
sel = pred[(pred.Dataset == "Combined") & (pred.Model == "XGBoost")].copy()
err = pd.read_csv(ROOT / "results/interpretation/test_errors_with_metadata.csv")
imp = pd.read_csv(ROOT / "results/interpretation/permutation_importance.csv")

# 1 target distribution
fig, ax = plt.subplots(figsize=(5.4, 3.5))
ax.hist(y, bins=np.arange(0, 980, 31.5), color=BLUE, edgecolor="white", linewidth=0.8)
ax.axvline(y.median(), color="black", ls="--", lw=2, label=f"Median {y.median():.2f}")
ax.axvline(y.mean(), color=ORANGE, lw=2.4, label=f"Mean {y.mean():.2f}")
ax.set_xlabel("Exfoliation energy (meV/atom)"); ax.set_ylabel("Materials"); ax.legend(frameon=False)
fig.savefig(OUT / "target_distribution.png"); plt.close(fig)

# 2 parity and residuals, combined XGBoost, grouped test set
worst = sel.loc[sel.absolute_error.idxmax()]
fig, axs = plt.subplots(1, 2, figsize=(7.4, 3.9))
ax = axs[0]
ax.scatter(sel.actual, sel.predicted, s=26, color=GREEN, alpha=0.8, edgecolor="none")
lim = max(sel.actual.max(), sel.predicted.max()) * 1.04
ax.plot([0, lim], [0, lim], "k--", lw=1.4)
ax.annotate(worst.jid, (worst.actual, worst.predicted), xytext=(worst.actual - 420, worst.predicted - 150),
            arrowprops=dict(arrowstyle="-", color="gray"), fontsize=11)
ax.set_xlabel("Reference energy (meV/atom)"); ax.set_ylabel("Predicted (meV/atom)"); ax.set_title("(a) Parity", fontweight="bold")
ax = axs[1]
ax.scatter(sel.predicted, sel.residual, s=26, color=GREEN, alpha=0.8, edgecolor="none")
ax.axhline(0, color="black", ls="--", lw=1.4)
ax.set_xlabel("Predicted (meV/atom)"); ax.set_ylabel("Residual (meV/atom)"); ax.set_title("(b) Residuals", fontweight="bold")
fig.tight_layout(); fig.savefig(OUT / "parity_and_residuals.png"); plt.close(fig)

# 3 permutation importance with shuffle standard deviation
labels = {"lattice_c": "Lattice c", "coordination_mean": "Mean coordination",
          "magpie_MagpieData mean CovalentRadius": "Mean covalent radius (elem.)",
          "coordination_min": "Minimum coordination", "spacegroup_number": "Space group number",
          "crystal_system": "Crystal system", "c_over_a": "c/a ratio"}
top = imp.sort_values("MAE_increase_mean", ascending=False).head(10).copy()
labels.update({"magpie_MagpieData maximum MendeleevNumber": "Max Mendeleev number (elem.)",
               "magpie_MagpieData minimum MendeleevNumber": "Min Mendeleev number (elem.)",
               "magpie_MagpieData mean GSvolume_pa": "Mean GS volume per atom (elem.)",
               "magpie_MagpieData mean NUnfilled": "Mean unfilled states (elem.)"})
def nice(f):
    if f in labels: return labels[f]
    f = f.replace("magpie_MagpieData ", "").replace("_", " ")
    return f[:1].upper() + f[1:]
top["label"] = top.Feature.map(nice)
fig, ax = plt.subplots(figsize=(5.6, 4.2))
ax.barh(top.label[::-1], top.MAE_increase_mean[::-1], xerr=top.Shuffle_STD[::-1], color=GREEN,
        error_kw=dict(ecolor="black", capsize=3, lw=1.2))
ax.barh(top.label.iloc[0], top.MAE_increase_mean.iloc[0], color=CRIMSON)
ax.set_xlabel("MAE increase when shuffled (meV/atom)")
fig.savefig(OUT / "permutation_importance.png"); plt.close(fig)

# 4 error concentration
share = np.sort(err.squared_error_share_pct.values)[::-1]
cum = np.cumsum(share)
fig, ax = plt.subplots(figsize=(6.4, 4.0))
ax.plot(np.arange(1, len(cum) + 1), cum, color=GREEN, lw=2.6)
for k in (1, 5, 10):
    ax.plot(k, cum[k - 1], "o", color="black", ms=7)
    ax.annotate(f"{k}: {cum[k-1]:.1f}%", (k, cum[k - 1]), xytext=(k + 6, cum[k - 1] - 9), fontsize=12)
ax.set_xlabel("Number of largest errors"); ax.set_ylabel("Share of squared error (%)"); ax.set_ylim(0, 102)
fig.savefig(OUT / "error_concentration.png"); plt.close(fig)
print("wrote", sorted(p.name for p in OUT.glob("*.png")))
