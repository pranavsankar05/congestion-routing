"""Generates the offered rate of every flow at every step."""
import numpy as np
import config


def _shape(t, start):
    """Fraction of peak at time t for a flow starting at `start`."""
    if t < start:
        return 0.0
    tau = (t - start) % config.CYCLE
    if tau < 10:
        return 0.1 + 0.9 * tau / 10
    if tau < 40:
        return 1.0
    if tau < 50:
        return 1.0 - 0.9 * (tau - 40) / 10
    return 0.1


def make_traffic(scale, seed):
    """Returns (flow_names, rates) with rates.shape == (n_flows, T) in Mbps."""
    rng = np.random.default_rng(seed)
    n = len(config.FLOWS)
    jitter = rng.uniform(-config.START_JITTER, config.START_JITTER, size=n)
    noise = rng.normal(0.0, config.NOISE, size=(n, config.T))
    rates = np.zeros((n, config.T))
    for i, (_, _, _, peak, start) in enumerate(config.FLOWS):
        for t in range(config.T):
            rates[i, t] = peak * scale * _shape(t, start + jitter[i])
    rates = np.clip(rates * (1.0 + noise), 0.0, None)
    return [f[0] for f in config.FLOWS], rates