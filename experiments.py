"""Runs the full grid + ablation and writes results/."""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config
from topology import build_graph, link_table, lname
from traffic import make_traffic
from simulator import Simulator
from controller import Controller
from metrics import compute_metrics

RESULTS = "results"
TS_DIR = os.path.join(RESULTS, "timeseries")


def run_one(scenario, strategy, seed, forecaster="linear", H=config.H,
            interval=config.CONTROL_INTERVAL, delay=config.INSTALL_DELAY):
    """One run. Returns (step-log DataFrame, metrics dict)."""
    names, rates_arr = make_traffic(config.SCENARIOS[scenario], seed)
    G = build_graph()
    sim = Simulator(link_table(G))
    ctrl = Controller(G, strategy, forecaster, H)
    flows = [(f, s, d) for f, s, d, _, _ in config.FLOWS]
    paths = ctrl.initial_paths(flows)

    rows = []
    pending = {}                                   # apply_step -> new paths
    for t in range(config.T):
        if t in pending:                           # rules finally installed
            ctrl.notify_installed(paths, pending[t])
            paths = pending.pop(t)
        rates = {f: float(rates_arr[i, t]) for i, f in enumerate(names)}
        res = sim.step(rates, paths)
        new_paths = ctrl.after_step(t, res["rho"], rates, paths,
                                    decide=(t % interval == 0))
        if new_paths != paths:                     # schedule the install
            pending[t + 1 + delay] = new_paths

        offered = sum(rates.values())
        deliv = sum(res["delivered"].values())
        avg_dly = (sum(res["delivered"][f] * res["delay"][f] for f in names) / deliv
                   if deliv > 0 else np.nan)
        row = {"t": t, "offered": offered, "delivered": deliv,
               "loss_step": 100 * (1 - deliv / offered) if offered > 0 else 0.0,
               "delay": avg_dly, "reroutes": ctrl.reroutes}
        for l, v in res["rho"].items():
            row[f"rho_{lname(l)}"] = v
        row.update(ctrl.forecast_row())
        for f in names:
            row[f"rate_{f}"] = rates[f]
            row[f"path_{f}"] = ">".join(paths[f])   # path used in step t
        rows.append(row)

    df = pd.DataFrame(rows)
    return df, compute_metrics(df, ctrl.mae())


def run_grid(seeds=None, save_series=True):
    seeds = config.SEEDS if seeds is None else seeds
    os.makedirs(TS_DIR, exist_ok=True)
    jobs = []
    for sc in config.SCENARIOS:
        for st in config.STRATEGIES:
            for seed in seeds:
                jobs.append((sc, st, seed, "linear" if st == "predictive" else "-"))
    for sc in ["medium", "heavy"]:                      # ablation
        for fc in ["last", "ewma"]:
            for seed in seeds:
                jobs.append((sc, "predictive", seed, fc))

    out = []
    for i, (sc, st, seed, fc) in enumerate(jobs, 1):
        df, m = run_one(sc, st, seed, fc if fc != "-" else "linear")
        if save_series:
            df.to_csv(os.path.join(TS_DIR, f"{sc}_{st}_{fc}_{seed}.csv"), index=False)
        out.append({"scenario": sc, "strategy": st, "forecaster": fc, "seed": seed, **m})
        print(f"[{i}/{len(jobs)}] {sc} {st} {fc} seed={seed} loss={m['loss']:.2f}%")
    summary = pd.DataFrame(out)
    summary.to_csv(os.path.join(RESULTS, "summary.csv"), index=False)
    return summary


# ---------------- graphs ----------------
def _grouped(ax, main, metric, ylabel):
    g = main.groupby(["scenario", "strategy"])[metric].agg(["mean", "std"]).reset_index()
    w = 0.2
    for j, st in enumerate(config.STRATEGIES):
        d = g[g.strategy == st].set_index("scenario").reindex(list(config.SCENARIOS))
        ax.bar(np.arange(3) + j * w, d["mean"], w, yerr=d["std"], capsize=3, label=st)
    ax.set_xticks(np.arange(3) + 1.5 * w)
    ax.set_xticklabels(list(config.SCENARIOS))
    ax.set_ylabel(ylabel)


def make_graphs(summary):
    main = summary[summary.forecaster.isin(["-", "linear"])]

    fig, axs = plt.subplots(1, 3, figsize=(15, 4))
    for ax, (m, yl) in zip(axs, [("loss", "Loss (%)"), ("avg_delay", "Avg delay (ms)"),
                                 ("throughput", "Throughput (Mbps)")]):
        _grouped(ax, main, m, yl)
    axs[0].legend()
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph1_loss_delay_throughput.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4))
    for st in config.STRATEGIES:
        fc = "linear" if st == "predictive" else "-"
        d = pd.read_csv(f"{TS_DIR}/heavy_{st}_{fc}_0.csv")
        ax.plot(d["t"], d["rho_R1-R2"], label=st)
    ax.axhline(1, color="k", ls="--", lw=0.8)
    ax.set_xlabel("time (s)"); ax.set_ylabel("rho on R1-R2"); ax.legend()
    ax.set_title("Heavy, seed 0")
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph2_rho_r1r2.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4))
    d = pd.read_csv(f"{TS_DIR}/heavy_predictive_linear_0.csv")
    ax.plot(d["t"], d["rho_R1-R2"].clip(0, 2), "k", lw=2, label="actual")
    for n in config.FORECASTERS:
        ax.plot(d["t"] + config.H, d[f"fc_{n}_R1-R2"], label=f"forecast: {n}")
    ax.set_xlabel("time (s)"); ax.set_ylabel("rho on R1-R2"); ax.legend()
    ax.set_title("Forecast vs actual (each forecast plotted at the time it predicts)")
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph3_forecast_vs_actual.png", dpi=150)
    plt.close(fig)

    fig, axs = plt.subplots(1, 2, figsize=(10, 4))
    _grouped(axs[0], main, "balance", "Jain load balance")
    _grouped(axs[1], main, "reroutes", "Reroutes")
    axs[0].legend()
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph4_balance_reroutes.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(7, 4))
    pred = main[main.strategy == "predictive"]
    g = pred.groupby("scenario")[["mae_last", "mae_ewma", "mae_linear"]].mean() \
            .reindex(list(config.SCENARIOS))
    g.plot.bar(ax=ax, rot=0)
    ax.set_ylabel("Forecast MAE (rho)")
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph5_forecast_mae.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(RESULTS, exist_ok=True)
    s = run_grid()
    make_graphs(s)
    print(s[s.forecaster.isin(["-", "linear"])]
          .groupby(["scenario", "strategy"])[["loss", "avg_delay", "balance", "reroutes"]]
          .mean().round(2))