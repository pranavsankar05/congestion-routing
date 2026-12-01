"""Monitor + forecaster + strategy. Installs paths for the next step."""
import numpy as np
import config
from strategies import make_strategy
from forecaster import make_forecaster
from topology import lname, path_links


class Controller:
    def __init__(self, G, strategy, forecaster="linear", H=config.H):
        self.G = G
        self.H = H
        self.strategy_name = strategy
        self.forecaster_name = forecaster
        self.strategy = make_strategy(strategy, G)
        self.links = list(G.edges())
        # all three forecasters always run, so we can log and compare them
        self.fc = {n: make_forecaster(n, self.links) for n in config.FORECASTERS}
        self.pred_hist = {n: {} for n in config.FORECASTERS}   # t -> prediction
        self.abs_err = {n: [] for n in config.FORECASTERS}
        self.reroutes = 0
        self.last_forecast = {}

    def initial_paths(self, flows):
        return self.strategy.initial_paths(flows)

    def after_step(self, t, rho, rates, paths, decide=True):
        # Monitor + Forecaster
        for n, f in self.fc.items():
            f.update(rho)
        self.last_forecast = {n: f.predict(self.H) for n, f in self.fc.items()}
        for n in self.fc:
            self.pred_hist[n][t] = self.last_forecast[n]
            old = self.pred_hist[n].get(t - self.H)       # made at t-H for t
            if old is not None:
                for l in self.links:
                    actual = min(max(rho[l], config.RHO_MIN), config.RHO_MAX)
                    self.abs_err[n].append(abs(old[l] - actual))
        # load estimate
        if self.strategy_name == "predictive":
            est = self.last_forecast[self.forecaster_name]
        else:
            est = rho
        # Path computer + Installer
        if not decide:
            return dict(paths)
        new = self.strategy.update(t, est, rates, paths)
        self.reroutes += sum(1 for f in paths if new[f] != paths[f])
        return new

    def notify_installed(self, old, new):
        """Called when new paths actually take effect: our own reroutes make
        load jump, so restart forecasts on the links that changed."""
        moved = set()
        for f in old:
            if new[f] != old[f]:
                moved |= set(path_links(old[f])) ^ set(path_links(new[f]))
        for fc in self.fc.values():
            fc.reset(moved)

    def mae(self):
        return {n: (float(np.mean(e)) if e else float("nan"))
                for n, e in self.abs_err.items()}

    def forecast_row(self):
        """Forecast columns for the step log."""
        row = {}
        chosen = self.last_forecast[self.forecaster_name]
        for l in self.links:
            row[f"fc_{lname(l)}"] = chosen[l]
        for n in config.FORECASTERS:
            row[f"fc_{n}_R1-R2"] = self.last_forecast[n][("R1", "R2")]
        return row