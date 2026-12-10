"""Export the main methanol experiment figures from the repository CSV files."""
import csv
from pathlib import Path
from statistics import mean

import matplotlib as mpl
mpl.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.lines import Line2D
from matplotlib.ticker import ScalarFormatter
import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
BATCHES = ("F1", "F2", "F3", "F4", "F5")
SELECTED = ("F3", "F5")
TARGETS = (("dcw", "Dry cell weight"), ("methanol", "Residual methanol"))
MODELS = (
    ("platform_calibrated", "Refitted platform", "o", "#101010"),
    ("balance_monod", "Simplified mass balance", "s", "#343434"),
    ("balance_inhibition", "Mass balance + inhibition", "^", "#555555"),
    ("balance_inhibition_loss", "Mass balance + inhibition + loss", "D", "#6b6b6b"),
)
mpl.rcParams.update({
    "font.family": "DejaVu Sans", "font.size": 9, "axes.labelsize": 9,
    "axes.titlesize": 10, "axes.spines.right": False, "axes.spines.top": False,
    "axes.edgecolor": "#222222", "axes.linewidth": .7, "legend.frameon": False,
    "pdf.fonttype": 42, "svg.fonttype": "none", "svg.hashsalt": "uab-methanol-main",
})


def read(path):
    with path.open(encoding="utf-8-sig", newline="") as file:
        return list(csv.DictReader(file))


def export(fig, stem):
    fig.savefig(HERE / f"{stem}.pdf", bbox_inches="tight", pad_inches=.12)
    svg = HERE / f"{stem}.svg"
    fig.savefig(svg, bbox_inches="tight", pad_inches=.12)
    svg.write_text("\n".join(line.rstrip() for line in svg.read_text().splitlines()) + "\n")
    plt.close(fig)


def write(path, rows):
    with path.open("w", encoding="utf-8", newline="") as file:
        writer = csv.DictWriter(file, fieldnames=rows[0].keys(), lineterminator="\n")
        writer.writeheader()
        writer.writerows(rows)


batch_rows = read(ROOT / "ridge-validation/batch_mae.csv")
point_rows = read(ROOT / "ridge-validation/predictions.csv")
assert set(row["batch"] for row in point_rows) == set(BATCHES)
assert len(point_rows) == 40
for row in batch_rows:
    target, segment = row["target"], row["segment"]
    points = [x for x in point_rows if x["batch"] == row["batch"]
              and (segment == "all" or x["methanol_rising"] == "True")]
    assert len(points) == int(row["n"])
    for model in ("base", "ridge"):
        errors = [abs(float(x[target]) - float(x[f"{target}_{model}"])) for x in points]
        assert abs(mean(errors) - float(row[model])) < 1e-10

all_methanol = sorted(
    (float(x["base"]), x["batch"]) for x in batch_rows
    if x["target"] == "methanol" and x["segment"] == "all"
)
assert (all_methanol[2][1], all_methanol[-1][1]) == SELECTED
write(HERE / "figure-1-batch-mae.csv", batch_rows)
selected_rows = [r for b in SELECTED for r in point_rows if r["batch"] == b]
write(HERE / "figure-2-trajectories.csv", selected_rows)

panels = (("dcw", "all", "Dry cell weight"),
          ("methanol", "all", "Residual methanol"),
          ("methanol", "rising", "Methanol accumulation intervals"))
fig, axes = plt.subplots(1, 3, figsize=(9.3, 3.1), layout="constrained")
xx = np.arange(len(BATCHES))
for i, (ax, (target, segment, title)) in enumerate(zip(axes, panels)):
    vals = [next(r for r in batch_rows if r["batch"] == batch
                 and r["target"] == target and r["segment"] == segment)
            for batch in BATCHES]
    ax.bar(xx - .18, [float(r["base"]) for r in vals], .36, color="#202020", label="Mass balance")
    ax.bar(xx + .18, [float(r["ridge"]) for r in vals], .36, color="white", edgecolor="#222222",
           linewidth=.8, hatch="///", label="Mass balance + ridge")
    ax.set_xticks(xx, [f'{r["batch"]}\n(n={r["n"]})' for r in vals])
    ax.set(title=f"{'ABC'[i]}  {title}", ylabel="MAE (g/L)")
    ax.grid(axis="y", color="#e0e0e0", linewidth=.55)
    ax.set_axisbelow(True)
axes[0].legend(loc="upper left", fontsize=7.5)
export(fig, "figure-1-batch-mae")

fig, axes = plt.subplots(2, 2, figsize=(8.4, 5.6), sharey="row", sharex="col", layout="constrained")
for j, batch in enumerate(SELECTED):
    vals = sorted([row for row in selected_rows if row["batch"] == batch],
                  key=lambda row: float(row["time_h"]))
    times = [float(row["time_h"]) for row in vals]
    for i, (target, title) in enumerate(TARGETS):
        ax = axes[i][j]
        ax.plot(times, [float(row[f"{target}_base"]) for row in vals],
                color="#151515", linewidth=1.6, label="Mass balance")
        ax.plot(times, [float(row[f"{target}_ridge"]) for row in vals],
                color="#555555", linewidth=1.5, linestyle=(0, (5, 3)), label="Mass balance + ridge")
        ax.scatter(times, [float(row[target]) for row in vals], s=18,
                   facecolor="#131313", edgecolor="white", linewidth=.45, label="Observed", zorder=4)
        ax.set_title(f"{'ABCD'[i * 2 + j]}  {batch} · {title}", loc="left")
        ax.grid(axis="y", color="#dedede", linewidth=.6)
        ax.set_ylim(bottom=0)
        if j == 0:
            ax.set_ylabel("Concentration (g/L)")
        if i == 1:
            ax.set_xlabel("Feed-phase elapsed time (h)")
axes[0][0].legend(loc="upper left", fontsize=7)
export(fig, "figure-2-trajectories")

# Intervals are empirical percentiles of finite predictions, including finite
# non-converged fits. The original cohort flag distinguishes legacy ordering.
trial_rows = read(ROOT / "sensitivity/sensitivity_results_with_cohort.csv")
assert len(trial_rows) == 24000 and len({r["seed"] for r in trial_rows}) == 6000
primary = [r for r in trial_rows if r["cohort"] == "continuation"]
assert len(primary) == 23072 and len({r["seed"] for r in primary}) == 5768
quantiles = []
for model, *_ in MODELS:
    for batch in BATCHES:
        for target, _ in TARGETS:
            values = np.array([float(r[f"{target}_mae"]) for r in primary
                               if r["model"] == model and r["held_out"] == batch])
            values = values[np.isfinite(values)]
            lo, med, hi = np.quantile(values, (.1, .5, .9))
            quantiles.append(dict(cohort="fixed_order", model=model, batch=batch, target=target,
                                  n_records=len(values), q10=lo, median=med, q90=hi))
write(HERE / "figure-3-perturbation-quantiles.csv", quantiles)

fig, axes = plt.subplots(1, 2, figsize=(8.8, 3.65), layout="constrained")
for i, (ax, (target, title)) in enumerate(zip(axes, TARGETS)):
    for j, (model, _, marker, color) in enumerate(MODELS):
        rows = [r for r in quantiles if r["model"] == model and r["target"] == target]
        center = np.array([r["median"] for r in rows])
        low = center - np.array([r["q10"] for r in rows])
        high = np.array([r["q90"] for r in rows]) - center
        ax.errorbar(xx + .15 * (j - 1.5), center, yerr=[low, high], fmt=marker,
                    ms=4.8, mfc="white", mec=color, mew=1, ecolor=color,
                    color=color, capsize=2, elinewidth=.8)
    ax.set_xticks(xx, BATCHES)
    ax.set_yscale("log")
    ax.set(title=f"{'AB'[i]}  {title}", ylabel="MAE (g/L, log scale)", xlabel="Held-out batch")
    ax.yaxis.set_major_formatter(ScalarFormatter())
    ax.grid(axis="y", which="major", color="#d8d8d8", linewidth=.6)
handles = [Line2D([], [], color=color, marker=marker, mfc="white", linestyle="none", label=label)
           for _, label, marker, color in MODELS]
fig.legend(handles=handles, loc="outside upper center", ncols=2, fontsize=7.5)
export(fig, "figure-3-perturbation")
