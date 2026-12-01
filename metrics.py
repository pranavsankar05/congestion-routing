"""Turns a run's step log into the eight metrics."""
import numpy as np
import config


def jain(values):
    v = np.asarray(values, dtype=float)
    s2 = (v ** 2).sum()
    if s2 == 0:
        return float("nan")
    return float(v.sum() ** 2 / (len(v) * s2))


def compute_metrics(df, mae):
    offered, delivered = df["offered"].sum(), df["delivered"].sum()
    rho_cols = [c for c in df.columns if c.startswith("rho_")]
    core = df[[f"rho_{l}" for l in config.CORE_LINKS]].to_numpy()
    active = core.sum(axis=1) > 0
    jains = [jain(r) for r in core[active]]
    return {
        "throughput": float(df["delivered"].mean()),
        "loss": float(100 * (1 - delivered / offered)) if offered > 0 else 0.0,
        "avg_delay": float((df["delivered"] * df["delay"].fillna(0)).sum() / delivered)
                     if delivered > 0 else 0.0,
        "jitter": float(df["delay"].std(ddof=0)),
        "congested": int((df[rho_cols] > 1).to_numpy().sum()),
        "balance": float(np.nanmean(jains)) if jains else float("nan"),
        "reroutes": int(df["reroutes"].iloc[-1]),
        "mae_last": mae["last"], "mae_ewma": mae["ewma"], "mae_linear": mae["linear"],
    }