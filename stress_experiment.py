"""Extra experiment: overload + realistic control latency (sensitivity analysis).

The main grid assumes an instant, free controller. Real SDN controllers poll
every few seconds and rules take time to install. Here we vary both and compare
reactive vs predictive on identical traffic. Every setting is reported.
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config
from experiments import run_one, RESULTS

SCALES = {"load 1.0": 1.0, "load 1.1": 1.1}
LAGS = [(1, 0), (3, 1), (5, 2)]            # (decision interval, install delay) in steps
STRATS = ["static", "ecmp", "reactive", "predictive", "predictive_link"]


def main():
    os.makedirs(RESULTS, exist_ok=True)
    rows = []
    for label, scale in SCALES.items():
        config.SCENARIOS[label] = scale          # register the scenario
        for K, D in LAGS:
            for st in STRATS:
                config.FORECAST_LEVEL = "link" if st == "predictive_link" else "flow"
                run_name = "predictive" if st == "predictive_link" else st
                for seed in config.SEEDS:
                    _, m = run_one(label, run_name, seed, "linear", config.H, K, D)
                    rows.append({"load": label, "interval": K, "delay": D,
                                 "strategy": st, "seed": seed, **m})
            print("done", label, K, D)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(RESULTS, "stress_summary.csv"), index=False)

    # table: mean over seeds + how often predictive beats reactive (same seed)
    out = []
    for (load, K, D), g in df.groupby(["load", "interval", "delay"]):
        r = g[g.strategy == "reactive"].sort_values("seed")
        p = g[g.strategy == "predictive"].sort_values("seed")
        pl = g[g.strategy == "predictive_link"].sort_values("seed")
        out.append({
            "load": load, "interval": K, "delay": D,
            "loss_reactive": r["loss"].mean(), "loss_predictive": p["loss"].mean(),
            "delay_reactive": r["avg_delay"].mean(), "delay_predictive": p["avg_delay"].mean(),
            "pred_better_loss": f"{int((r['loss'].values > p['loss'].values).sum())}/10",
            "pred_better_delay": f"{int((r['avg_delay'].values > p['avg_delay'].values).sum())}/10",
            "reroutes_reactive": r["reroutes"].mean(), "reroutes_predictive": p["reroutes"].mean(),
            "loss_pred_link": pl["loss"].mean(), "reroutes_pred_link": pl["reroutes"].mean(),
        })
    table = pd.DataFrame(out).round(2)
    table.to_csv(os.path.join(RESULTS, "stress_table.csv"), index=False)
    print(table.to_string(index=False))

    # graph: loss and delay, reactive vs predictive, per setting
    fig, axs = plt.subplots(1, 2, figsize=(12, 4))
    labels = [f"{r.load}\nK={r.interval},D={r.delay}" for r in table.itertuples()]
    x = np.arange(len(table))
    for ax, a, b, yl in [(axs[0], "loss_reactive", "loss_predictive", "Loss (%)"),
                         (axs[1], "delay_reactive", "delay_predictive", "Avg delay (ms)")]:
        ax.bar(x - 0.2, table[a], 0.4, label="reactive")
        ax.bar(x + 0.2, table[b], 0.4, label="predictive")
        ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=7); ax.set_ylabel(yl)
    axs[0].legend()
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "graph7_stress_control_lag.png"), dpi=150)


if __name__ == "__main__":
    main()