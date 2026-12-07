"""Service layer for the dashboard: runs simulations and prepares data.
No streamlit / plotly in here, so it is easy to test."""
from math import comb

import numpy as np
import pandas as pd

import config
from experiments import run_one
from topology import lname
from topology_lab import use_topology

DEFAULT_PARAMS = dict(family="ramp", scale=0.8, seed=0, interval=5, delay=2,
                      H=3, forecaster="linear", level="flow",
                      theta=0.8, min_share=0.10)

# Topology Lab defaults: scale 1.0 and the realistic controller match the study protocol
LAB_DEFAULTS = dict(topo_seed=1000, n_routers=9, family="ramp", scale=1.0,
                    seed=0, interval=5, delay=2)

# (title, what to look at, parameter changes)
PRESETS = [
    ("1. Light load",
     "Everything fits. All four strategies should deliver with about 0 loss.",
     dict(family="ramp", scale=0.25, interval=5, delay=2)),
    ("2. Heavy ramps, instant controller",
     "Static and ECMP overload the core links. Reactive and predictive spread the flows and lose nothing.",
     dict(family="ramp", scale=0.8, interval=1, delay=0)),
    ("3. Heavy ramps, realistic controller",
     "Same traffic, but the controller polls every 5 s and installs 2 s late. Compare jitter and delay.",
     dict(family="ramp", scale=0.8, interval=5, delay=2)),
    ("4. Overload (1.1x), realistic controller",
     "Demand pushed past capacity with the slow controller. Mean of 10 seeds: predictive had lower delay and usually lower loss than reactive, with more reroutes.",
     dict(family="ramp", scale=1.1, interval=5, delay=2)),
    ("5. Sudden bursts, realistic controller",
     "Flows jump to full rate with no warning, so there is nothing to extrapolate. Mean of 10 seeds: no clear difference in loss or delay, and predictive made about 25% more reroutes.",
     dict(family="burst", scale=0.8, interval=5, delay=2)),
    ("6. Link-level forecasting (old design)",
     "Predictive forecasts link load instead of flow rate. Compare with preset 4.",
     dict(family="ramp", scale=1.1, interval=5, delay=2, level="link")),
]

QUALITY = ["loss", "avg_delay", "jitter", "congested"]
LABELS = {"throughput": "Throughput (Mbps)", "loss": "Loss (%)",
          "avg_delay": "Avg delay (ms)", "jitter": "Jitter (ms)",
          "congested": "Congested link-steps", "balance": "Load balance (Jain)",
          "reroutes": "Reroutes"}


def apply_config(p):
    """Controller knobs live in config; set them before every run."""
    config.THETA = p["theta"]
    config.MIN_FLOW_SHARE = p["min_share"]
    config.FORECAST_LEVEL = p["level"]


def _run(strategy, p, seed):
    return run_one("custom", strategy, seed, p["forecaster"], p["H"],
                   p["interval"], p["delay"], scale=p["scale"], family=p["family"])


def run_all(p):
    """All four strategies on identical traffic. Returns (logs, metrics)."""
    apply_config(p)
    logs, mets = {}, {}
    for s in config.STRATEGIES:
        df, m = _run(s, p, p["seed"])
        cum_off, cum_del = df["offered"].cumsum(), df["delivered"].cumsum()
        df["cum_loss"] = (100 * (1 - cum_del / cum_off)).fillna(0.0)
        logs[s], mets[s] = df, m
    return logs, mets


def run_multi(p, seeds):
    """All four strategies over several seeds. Returns a long DataFrame."""
    apply_config(p)
    rows = []
    for seed in seeds:
        for s in config.STRATEGIES:
            _, m = _run(s, p, seed)
            rows.append({"seed": seed, "strategy": s, **m})
    return pd.DataFrame(rows)


def run_lab(topo, p, seeds=range(10)):
    """Topology Lab: all four strategies on a generated network.
    Runs the chosen seed (for the replay) and several seeds (for the scoreboard).
    Everything runs inside use_topology, so config is restored afterwards.
    Returns (logs, mets, multi, loss_by_link)."""
    with use_topology(topo):
        logs, mets = run_all(p)
        multi = run_multi(p, seeds)
        lb = loss_by_link(logs)
    return logs, mets, multi, lb


def metrics_table(mets):
    cols = ["throughput", "loss", "avg_delay", "jitter", "congested", "balance", "reroutes"]
    return pd.DataFrame(mets).T[cols].loc[config.STRATEGIES]


def verdict(mt):
    """Who wins each metric, and overall on service quality.
    Overall = best mean rank over loss, delay, jitter, congested link-steps
    (reroutes are a cost and are reported separately). Values are rounded to
    2 decimals so tiny differences count as ties."""
    out = {}
    for k in QUALITY:
        v = mt[k].round(2)
        out[k] = [s for s in v.index if v[s] == v.min()]
    # static and ECMP never reroute, so compare reroutes among adaptive ones only
    v = mt["reroutes"].round(2)[["reactive", "predictive"]]
    out["reroutes"] = [s for s in v.index if v[s] == v.min()]
    ranks = pd.DataFrame({k: mt[k].round(2).rank(method="min") for k in QUALITY})
    mean_rank = ranks.mean(axis=1)
    out["overall"] = [s for s in mean_rank.index if mean_rank[s] == mean_rank.min()]
    out["mean_rank"] = mean_rank
    return out


def loss_by_link(logs):
    """Total Mbit dropped on each link, per strategy (where the loss happened).
    Reads config.LINKS, so for a generated network call it inside use_topology."""
    links = [lname((u, v)) for u, v, _, _ in config.LINKS]
    data = {s: [logs[s][f"drop_{l}"].sum() for l in links] for s in logs}
    return pd.DataFrame(data, index=links)


def multi_summary(df):
    """Mean +- std per strategy, plus per-seed wins of predictive over reactive."""
    g = df.groupby("strategy")[["loss", "avg_delay", "jitter", "congested", "reroutes"]]
    mean = g.mean().loc[config.STRATEGIES]
    std = g.std().loc[config.STRATEGIES]
    r = df[df.strategy == "reactive"].sort_values("seed")
    p = df[df.strategy == "predictive"].sort_values("seed")
    n = len(r)
    beats = {}
    for k in ["loss", "avg_delay", "jitter", "reroutes"]:
        better = int((p[k].round(2).values < r[k].round(2).values).sum())   # lower = better
        worse = int((p[k].round(2).values > r[k].round(2).values).sum())
        beats[k] = dict(better=better, worse=worse, tie=n - better - worse,
                        p=sign_test_p(better, worse))
    return mean, std, beats


def sign_test_p(better, worse):
    """Two-sided sign test on paired seeds (ties ignored)."""
    n = better + worse
    if n == 0:
        return 1.0
    k = min(better, worse)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def link_flows(row, flows=None):
    """{'R1-R2': ['F1','F3'], ...}: which active flows use each link at this step.
    flows defaults to config.FLOWS; pass a generated network's flows for the lab."""
    flows = config.FLOWS if flows is None else flows
    out = {}
    for f, *_ in flows:
        if row[f"rate_{f}"] <= 0:
            continue
        nodes = row[f"path_{f}"].split(">")
        for u, v in zip(nodes[:-1], nodes[1:]):
            out.setdefault(f"{u}-{v}", []).append(f)
    return out