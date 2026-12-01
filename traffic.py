"""Generates the offered rate of every flow at every step."""
import numpy as np
import config


def family_of(scenario):
    """'burst_heavy' -> 'burst', everything else -> 'ramp'."""
    return "burst" if scenario.startswith("burst") else "ramp"


def _shape(t, start):
    """Ramp family: fraction of peak at time t for a flow starting at `start`."""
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


def make_traffic(scale, seed, family="ramp"):
    """Returns (flow_names, rates) with rates.shape == (n_flows, T) in Mbps.

    ramp : gradual ramp-up / hold / ramp-down cycles (predictable trend)
    burst: a flow idles at 10% of peak, then jumps to 100% with no warning
           for 15-30 s, at random times (nothing to extrapolate)
    """
    rng = np.random.default_rng(seed)
    n = len(config.FLOWS)
    jitter = rng.uniform(-config.START_JITTER, config.START_JITTER, size=n)
    noise = rng.normal(0.0, config.NOISE, size=(n, config.T))
    rates = np.zeros((n, config.T))
    for i, (_, _, _, peak, start) in enumerate(config.FLOWS):
        if family == "ramp":
            for t in range(config.T):
                rates[i, t] = peak * scale * _shape(t, start + jitter[i])
        else:
            t0 = start + jitter[i]
            frac = np.full(config.T, 0.1)
            frac[: int(max(t0, 0))] = 0.0            # silent before its start
            cur = t0 + rng.uniform(0, 20)            # first (unannounced) burst
            while cur < config.T:
                dur = rng.uniform(15, 30)
                frac[int(max(cur, 0)): int(min(cur + dur, config.T))] = 1.0
                cur += dur + rng.uniform(15, 45)
            rates[i] = peak * scale * frac
    rates = np.clip(rates * (1.0 + noise), 0.0, None)
    return [f[0] for f in config.FLOWS], rates