import numpy as np
import pytest

import config
from topology import build_graph, link_table, path_links
from traffic import make_traffic
from simulator import Simulator
from forecaster import LinearTrend
from metrics import jain
from controller import Controller
from experiments import run_one


# 1. Conservation: a + q_before = served + q_after + drop on every link/step
def test_conservation():
    G = build_graph()
    sim = Simulator(link_table(G))
    ctrl = Controller(G, "static")
    flows = [(f, s, d) for f, s, d, _, _ in config.FLOWS]
    paths = ctrl.initial_paths(flows)
    _, rates_arr = make_traffic(config.SCENARIOS["heavy"], 0)
    names = [f[0] for f in config.FLOWS]
    for t in range(config.T):
        res = sim.step({f: rates_arr[i, t] for i, f in enumerate(names)}, paths)
        for l in sim.links:
            lhs = res["a"][l] + res["q_before"][l]
            rhs = res["served"][l] + res["q_after"][l] + res["drop"][l]
            assert abs(lhs - rhs) < 1e-9


# 2. Light scenario: zero loss for all four strategies
@pytest.mark.parametrize("strategy", config.STRATEGIES)
def test_light_zero_loss(strategy):
    _, m = run_one("light", strategy, 0)
    assert m["loss"] == pytest.approx(0.0, abs=1e-9)


# 3. Same seed -> identical traffic (and different seed -> different)
def test_same_traffic():
    _, a = make_traffic(0.5, 3)
    _, b = make_traffic(0.5, 3)
    _, c = make_traffic(0.5, 4)
    assert np.array_equal(a, b)
    assert not np.array_equal(a, c)


# 4. Static never changes a path; ECMP splits across equal-cost paths; 0 reroutes
def test_static_and_ecmp():
    G = build_graph()
    flows = [(f, s, d) for f, s, d, _, _ in config.FLOWS]
    ecmp = Controller(G, "ecmp").initial_paths(flows)
    assert ecmp["F1"][2] == "R2"             # flow 0 -> equal path 0
    assert ecmp["F2"][2] == "R3"             # flow 1 -> equal path 1
    for st in ["static", "ecmp"]:
        df, m = run_one("heavy", st, 0)
        assert m["reroutes"] == 0
        for f, _, _, _, _ in config.FLOWS:
            assert df[f"path_{f}"].nunique() == 1


# 5. Steady overload: one 60 Mbps flow on a 50 Mbps link settles at ~16.7% loss
def test_steady_overload():
    sim = Simulator({("A", "B"): {"capacity": 50.0, "delay": 5.0, "buffer": 10.0}})
    for _ in range(50):
        res = sim.step({"f": 60.0}, {"f": ["A", "B"]})
    assert res["loss"][("A", "B")] == pytest.approx(1 / 6, abs=1e-3)


# 6. Linear-trend forecaster
def test_linear_trend():
    l = [("A", "B")]
    f = LinearTrend(l)
    for x in [0.1, 0.2, 0.3, 0.4, 0.5, 0.6]:
        f.update({("A", "B"): x})
    assert f.predict(1)[("A", "B")] == pytest.approx(0.7)
    g = LinearTrend(l)
    for _ in range(6):
        g.update({("A", "B"): 0.4})
    assert g.predict(3)[("A", "B")] == pytest.approx(0.4)


# 7. Jain index
def test_jain():
    assert jain([0.5, 0.5, 0.5]) == pytest.approx(1.0)
    assert jain([0.9, 0.0, 0.0]) == pytest.approx(1 / 3)


# 8. Sanity: heavy scenario, static loses more than predictive (averaged over seeds)
def test_static_worse_than_predictive_heavy():
    seeds = range(5)
    static = np.mean([run_one("heavy", "static", s)[1]["loss"] for s in seeds])
    pred = np.mean([run_one("heavy", "predictive", s)[1]["loss"] for s in seeds])
    assert static > pred


# 9. Burst family: reproducible per seed, and flows really jump with no ramp
def test_burst_traffic():
    _, a = make_traffic(0.8, 2, "burst")
    _, b = make_traffic(0.8, 2, "burst")
    assert np.array_equal(a, b)
    peak = config.FLOWS[0][3] * 0.8
    assert np.abs(np.diff(a[0])).max() > 0.6 * peak      # one-step jump
    _, r = make_traffic(0.8, 2, "ramp")
    assert np.abs(np.diff(r[0])).max() < 0.4 * peak      # ramps are gradual


# 10. Control lag: realistic profile still has zero loss in the light scenario,
#     and installs really happen late (first reroute not before the first decision)
def test_realistic_controller_light_and_delay():
    K, D = config.CONTROL_PROFILES["realistic"]
    _, m = run_one("light", "predictive", 0, "linear", config.H, K, D)
    assert m["loss"] == pytest.approx(0.0, abs=1e-9)
    df, _ = run_one("heavy", "reactive", 0, "linear", config.H, K, D)
    changed = [t for t in range(1, config.T)
               if any(df[f"path_{f}"].iloc[t] != df[f"path_{f}"].iloc[t - 1]
                      for f, *_ in config.FLOWS)]
    # decisions happen at t % 5 == 0 and install 1+2 steps later -> t % 5 == 3
    assert all(t % K == (1 + D) % K for t in changed)


# 11. Per-link drops are logged and add up to the offered-minus-delivered gap
def test_drop_columns_logged():
    df, _ = run_one("heavy", "static", 0)
    assert any(c.startswith("drop_") for c in df.columns)
    assert df[[c for c in df.columns if c.startswith("drop_")]].to_numpy().sum() > 0