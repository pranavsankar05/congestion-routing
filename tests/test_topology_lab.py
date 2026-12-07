import networkx as nx
import pytest

import config
from topology import build_graph, link_table, all_paths
from traffic import make_traffic
from simulator import Simulator
from controller import Controller
from experiments import run_one
from topology_lab import make_random_topology, use_topology


# 1. Same seed -> identical network; different seed -> different network
def test_generator_is_deterministic():
    a = make_random_topology(1000)
    b = make_random_topology(1000)
    c = make_random_topology(1001)
    assert a == b
    assert a["links"] != c["links"]


# 2. Every generated network is connected and every flow has a path
@pytest.mark.parametrize("seed", [1000, 1001, 1002, 1003, 1004])
def test_generated_network_is_usable(seed):
    topo = make_random_topology(seed)
    G = nx.Graph()
    G.add_edges_from((u, v) for u, v, _, _ in topo["links"]
                     if u.startswith("R") and v.startswith("R"))
    assert nx.is_connected(G)
    assert len(topo["flows"]) == 6
    with use_topology(topo):
        D = build_graph()
        for _, s, d, _, _ in config.FLOWS:
            assert len(all_paths(D, s, d)) >= 1
    assert 1 <= len(topo["core_links"]) <= 3


# 3. Router count outside 6..10 is refused (all_paths would explode)
def test_router_count_guard():
    with pytest.raises(ValueError):
        make_random_topology(1, n_routers=11)
    with pytest.raises(ValueError):
        make_random_topology(1, n_routers=5)


# 4. use_topology puts config back exactly, even after an error
def test_use_topology_restores_config():
    before = (config.LINKS, config.FLOWS, config.CORE_LINKS)
    topo = make_random_topology(1000)
    with use_topology(topo):
        assert config.LINKS is topo["links"]
        assert config.FLOWS is topo["flows"]
    assert (config.LINKS, config.FLOWS, config.CORE_LINKS) == before
    assert config.LINKS is before[0] and config.FLOWS is before[1]
    with pytest.raises(RuntimeError):
        with use_topology(topo):
            raise RuntimeError("boom")
    assert config.LINKS is before[0] and config.FLOWS is before[1]
    assert config.CORE_LINKS is before[2]


# 5. Conservation holds on a random network
def test_conservation_on_random_topology():
    topo = make_random_topology(1000)
    with use_topology(topo):
        G = build_graph()
        sim = Simulator(link_table(G))
        ctrl = Controller(G, "static")
        flows = [(f, s, d) for f, s, d, _, _ in config.FLOWS]
        paths = ctrl.initial_paths(flows)
        names, rates_arr = make_traffic(1.0, 200)
        for t in range(config.T):
            res = sim.step({f: rates_arr[i, t] for i, f in enumerate(names)}, paths)
            for l in sim.links:
                lhs = res["a"][l] + res["q_before"][l]
                rhs = res["served"][l] + res["q_after"][l] + res["drop"][l]
                assert abs(lhs - rhs) < 1e-9


# 6. forecast_row works on a network that has no R1-R2 link
def test_forecast_row_without_r1_r2():
    topo = next(t for t in (make_random_topology(s) for s in range(1000, 1100))
                if ("R1", "R2") not in [(u, v) for u, v, _, _ in t["links"]])
    with use_topology(topo):
        df, m = run_one("custom", "predictive", 200, "linear", config.H, 5, 2,
                        scale=1.0, family="ramp")
    assert "fc_linear_R1-R2" in df.columns
    assert df["fc_linear_R1-R2"].notna().all()
    assert 0.0 <= m["loss"] <= 100.0


# 7. The main topology still gives the same column and a clean run
def test_main_topology_unchanged():
    df, _ = run_one("light", "predictive", 0)
    assert "fc_linear_R1-R2" in df.columns