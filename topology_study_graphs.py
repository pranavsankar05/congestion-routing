"""Create publication-ready plots from the precomputed topology study tables.

Run after `python3 topology_study.py`:
    python3 topology_study_graphs.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd


RESULTS = "results"
TABLE = os.path.join(RESULTS, "topology_study_table.csv")


def make_graphs(table_path=TABLE, output_dir=RESULTS):
    table = pd.read_csv(table_path)
    os.makedirs(output_dir, exist_ok=True)
    families = ["ramp", "burst"]
    controllers = ["realistic", "instant"]
    labels = {("ramp", "realistic"): "Ramp · realistic",
              ("ramp", "instant"): "Ramp · instant",
              ("burst", "realistic"): "Burst · realistic",
              ("burst", "instant"): "Burst · instant"}

    # Positive values mean lower metric values with predictive routing.
    metrics = [("loss", "Loss improvement (percentage points)"),
               ("avg_delay", "Delay improvement (ms)")]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    x = np.arange(4)
    keys = [(f, c) for f in families for c in controllers]
    for ax, (metric, ylabel) in zip(axes, metrics):
        d = table[table.metric == metric].set_index(["family", "controller"]).reindex(keys)
        vals = d["diff_react_minus_pred"].to_numpy()
        low = vals - d["ci_lo"].to_numpy()
        high = d["ci_hi"].to_numpy() - vals
        ax.bar(x, vals, color=["#2563eb", "#60a5fa", "#f59e0b", "#fbbf24"])
        ax.errorbar(x, vals, yerr=np.vstack([low, high]), fmt="none", ecolor="#111827",
                    capsize=4, linewidth=1.2)
        ax.axhline(0, color="#374151", linewidth=0.8)
        ax.set_xticks(x, [labels[k] for k in keys], rotation=20, ha="right")
        ax.set_ylabel(ylabel)
        ax.grid(axis="y", alpha=0.2)
    fig.suptitle("Predictive improvement over reactive across 30 topologies\n"
                 "Paired difference = reactive − predictive; bars show mean, whiskers 95% bootstrap CI")
    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, "graph8_topology_paired_differences.png"), dpi=170)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, metric in zip(axes, ["loss", "avg_delay"]):
        d = table[table.metric == metric].set_index(["family", "controller"]).reindex(keys)
        vals = d[["pred_better", "tied", "pred_worse"]].to_numpy()
        bottom = np.zeros(4)
        for j, (col, label, color) in enumerate([
                (0, "Predictive better", "#16a34a"),
                (1, "Tie", "#9ca3af"),
                (2, "Predictive worse", "#dc2626")]):
            ax.bar(x, vals[:, col], bottom=bottom, label=label, color=color)
            bottom += vals[:, col]
        ax.set_xticks(x, [labels[k] for k in keys], rotation=20, ha="right")
        ax.set_ylim(0, 30)
        ax.set_ylabel("Topologies (n = 30)")
        ax.set_title("Loss" if metric == "loss" else "Average delay")
        ax.grid(axis="y", alpha=0.2)
    handles = [Patch(color=color, label=label) for label, color in [
        ("Predictive better", "#16a34a"), ("Tie", "#9ca3af"),
        ("Predictive worse", "#dc2626")]]
    fig.legend(handles=handles, loc="upper center", ncol=3,
               bbox_to_anchor=(0.5, 0.94), frameon=False)
    fig.suptitle("Topology-by-topology comparison (ties use |difference| < 0.01)", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(os.path.join(output_dir, "graph9_topology_win_tie_loss.png"), dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    make_graphs()
