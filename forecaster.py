"""Three forecasters with one interface: update(rho) and predict(H)."""
from collections import deque
import numpy as np
import config


class Forecaster:
    def __init__(self, links, W=config.W, alpha_e=config.ALPHA_E,
                 clip=(config.RHO_MIN, config.RHO_MAX)):
        self.links = list(links)
        self.W = W
        self.alpha_e = alpha_e
        self.clip = clip
        self.hist = {l: deque(maxlen=W) for l in self.links}

    def _clip(self, x):
        return float(min(max(x, self.clip[0]), self.clip[1]))

    def update(self, rho):
        for l in self.links:
            self.hist[l].append(self._clip(rho[l]))

    def reset(self, links):
        """Forget history on links whose load jumped because of a reroute."""
        for l in links:
            self.hist[l].clear()

    def predict(self, H):
        return {l: self._predict_link(l, H) for l in self.links}

    def _predict_link(self, l, H):
        raise NotImplementedError


class LastValue(Forecaster):
    def _predict_link(self, l, H):
        return self.hist[l][-1] if self.hist[l] else 0.0


class EWMA(Forecaster):
    def __init__(self, links, **kw):
        super().__init__(links, **kw)
        self.s = {l: None for l in self.links}

    def reset(self, links):
        super().reset(links)
        for l in links:
            self.s[l] = None

    def update(self, rho):
        super().update(rho)
        for l in self.links:
            x = self._clip(rho[l])
            self.s[l] = x if self.s[l] is None else \
                self.alpha_e * x + (1 - self.alpha_e) * self.s[l]

    def _predict_link(self, l, H):
        if len(self.hist[l]) < 3:
            return self.hist[l][-1] if self.hist[l] else 0.0
        return self._clip(self.s[l])


class LinearTrend(Forecaster):
    def _predict_link(self, l, H):
        y = list(self.hist[l])
        if len(y) < 3:
            return y[-1] if y else 0.0
        x = np.arange(len(y))
        slope, intercept = np.polyfit(x, y, 1)
        return self._clip(slope * (len(y) - 1 + H) + intercept)


def make_forecaster(name, links, clip=None):
    kw = {} if clip is None else {"clip": clip}
    return {"last": LastValue, "ewma": EWMA, "linear": LinearTrend}[name](links, **kw)