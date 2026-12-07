"""Runs the full grid + ablation and writes results/."""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config
from topology import build_graph, link_table, lname
from traffic import make_traffic, family_of
from simulator import Simulator
from controller import Controller
from metrics import compute_metrics

RESULTS = "results"
TS_DIR = os.path.join(RESULTS, "timeseries")


def run_one(scenario, strategy, seed, forecaster="linear", H=config.H,
            interval=config.CONTROL_INTERVAL, delay=config.INSTALL_DELAY,
            scale=None, family=None):
    """One run. Returns (step-log DataFrame, metrics dict).
    scale/family override the named scenario (used by the dashboard)."""
    scale = config.SCENARIOS[scenario] if scale is None else scale
    family = family_of(scenario) if family is None else family
    names, rates_arr = make_traffic(scale, seed, family)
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
        for l, v in res["drop"].items():
            row[f"drop_{lname(l)}"] = v            # Mbit dropped on this link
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
    jobs = []                                       # (scenario, control, strategy, forecaster, seed)
    for ctl in config.CONTROL_PROFILES:
        for sc in config.SCENARIOS:
            for st in config.STRATEGIES:
                for seed in seeds:
                    jobs.append((sc, ctl, st, "linear" if st == "predictive" else "-", seed))
    for sc in ["medium", "heavy", "burst_heavy"]:   # forecaster ablation (realistic)
        for fc in ["last", "ewma"]:
            for seed in seeds:
                jobs.append((sc, "realistic", "predictive", fc, seed))

    out = []
    for i, (sc, ctl, st, fc, seed) in enumerate(jobs, 1):
        K, D = config.CONTROL_PROFILES[ctl]
        df, m = run_one(sc, st, seed, fc if fc != "-" else "linear", config.H, K, D)
        if save_series:
            df.to_csv(os.path.join(TS_DIR, f"{sc}_{ctl}_{st}_{fc}_{seed}.csv"), index=False)
        out.append({"scenario": sc, "control": ctl, "strategy": st,
                    "forecaster": fc, "seed": seed, **m})
        print(f"[{i}/{len(jobs)}] {sc} {ctl} {st} {fc} seed={seed} loss={m['loss']:.2f}%")
    summary = pd.DataFrame(out)
    summary.to_csv(os.path.join(RESULTS, "summary.csv"), index=False)
    return summary


# ---------------- graphs ----------------
def _grouped(ax, main, metric, ylabel, scen):
    g = main.groupby(["scenario", "strategy"])[metric].agg(["mean", "std"]).reset_index()
    n, w = len(scen), 0.2
    for j, st in enumerate(config.STRATEGIES):
        d = g[g.strategy == st].set_index("scenario").reindex(scen)
        ax.bar(np.arange(n) + j * w, d["mean"], w, yerr=d["std"], capsize=3, label=st)
    ax.set_xticks(np.arange(n) + 1.5 * w)
    ax.set_xticklabels(scen, rotation=20, fontsize=8)
    ax.set_ylabel(ylabel)


def make_graphs(summary):
    scen = list(config.SCENARIOS)
    main = summary[summary.forecaster.isin(["-", "linear"])
                   & (summary.control == "realistic")]

    fig, axs = plt.subplots(1, 3, figsize=(16, 4))
    for ax, (m, yl) in zip(axs, [("loss", "Loss (%)"), ("avg_delay", "Avg delay (ms)"),
                                 ("throughput", "Throughput (Mbps)")]):
        _grouped(ax, main, m, yl, scen)
    axs[0].legend()
    fig.suptitle("Realistic controller (poll 5 s, install 2 s), mean over 10 seeds")
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph1_loss_delay_throughput.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4))
    for st in config.STRATEGIES:
        fc = "linear" if st == "predictive" else "-"
        d = pd.read_csv(f"{TS_DIR}/heavy_realistic_{st}_{fc}_0.csv")
        ax.plot(d["t"], d["rho_R1-R2"], label=st)
    ax.axhline(1, color="k", ls="--", lw=0.8)
    ax.set_xlabel("time (s)"); ax.set_ylabel("rho on R1-R2"); ax.legend()
    ax.set_title("Heavy, realistic controller, seed 0")
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph2_rho_r1r2.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4))
    d = pd.read_csv(f"{TS_DIR}/heavy_realistic_predictive_linear_0.csv")
    ax.plot(d["t"], d["rho_R1-R2"].clip(0, 2), "k", lw=2, label="actual")
    for n in config.FORECASTERS:
        ax.plot(d["t"] + config.H, d[f"fc_{n}_R1-R2"], label=f"forecast: {n}")
    ax.set_xlabel("time (s)"); ax.set_ylabel("rho on R1-R2"); ax.legend()
    ax.set_title("Link-load forecast vs actual (each forecast plotted at the time it predicts)")
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph3_forecast_vs_actual.png", dpi=150)
    plt.close(fig)

    fig, axs = plt.subplots(1, 2, figsize=(12, 4))
    _grouped(axs[0], main, "balance", "Jain load balance", scen)
    _grouped(axs[1], main, "reroutes", "Reroutes", scen)
    axs[0].legend()
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph4_balance_reroutes.png", dpi=150)
    plt.close(fig)

    # Predictive routing uses forecasts of per-flow rates, not link loads.
    # Reconstruct those forecasts from the saved offered-rate traces so older
    # result files can be graphed without rerunning the simulations.
    from forecaster import make_forecaster
    flow_errors = []
    pred = summary[(summary.strategy == "predictive")
                   & (summary.control == "realistic")
                   & (summary.forecaster == "linear")]
    flow_names = [f[0] for f in config.FLOWS]
    for row in pred.itertuples(index=False):
        path = f"{TS_DIR}/{row.scenario}_realistic_predictive_linear_{row.seed}.csv"
        d = pd.read_csv(path)
        fc = make_forecaster("linear", flow_names, clip=(0.0, 1e9))
        rates = d[[f"rate_{f}" for f in flow_names]].to_numpy()
        errors = []
        for t in range(len(d)):
            fc.update(dict(zip(flow_names, rates[t])))
            forecast = fc.predict(config.H)
            target = t + config.H
            if target < len(d):
                errors.extend(abs(forecast[f] - rates[target, i])
                              for i, f in enumerate(flow_names))
        flow_errors.append({"scenario": row.scenario,
                            "flow_mae_mbps": float(np.mean(errors))})
    flow_mae = pd.DataFrame(flow_errors).groupby("scenario").flow_mae_mbps.mean().reindex(scen)
    fig, ax = plt.subplots(figsize=(8, 4))
    flow_mae.plot.bar(ax=ax, rot=20, color="#2563eb")
    ax.set_ylabel("Per-flow forecast MAE (Mbps)")
    ax.set_title("Linear flow-rate forecast error (predictive routing, realistic controller)")
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph5_forecast_mae.png", dpi=150)
    plt.close(fig)

    # instant (baseline) vs realistic controller, reactive and predictive
    base = summary[summary.forecaster.isin(["-", "linear"])
                   & summary.strategy.isin(["reactive", "predictive"])]
    fig, axs = plt.subplots(1, 2, figsize=(14, 4))
    combos = [("reactive", "instant"), ("reactive", "realistic"),
              ("predictive", "instant"), ("predictive", "realistic")]
    for ax, (metric, yl) in zip(axs, [("loss", "Loss (%)"), ("avg_delay", "Avg delay (ms)")]):
        g = base.groupby(["scenario", "control", "strategy"])[metric].mean().reset_index()
        for j, (st, ctl) in enumerate(combos):
            d = g[(g.strategy == st) & (g.control == ctl)].set_index("scenario").reindex(scen)
            ax.bar(np.arange(len(scen)) + j * 0.2, d[metric], 0.2, label=f"{st} / {ctl}")
        ax.set_xticks(np.arange(len(scen)) + 0.3)
        ax.set_xticklabels(scen, rotation=20, fontsize=8)
        ax.set_ylabel(yl)
    axs[0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph6_instant_vs_realistic.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(RESULTS, exist_ok=True)
    s = run_grid()
    make_graphs(s)
    pd.set_option("display.width", 200)
    print(s[s.forecaster.isin(["-", "linear"])]
          .groupby(["control", "scenario", "strategy"])[["loss", "avg_delay", "jitter", "balance", "reroutes"]]
          .mean().round(2))
