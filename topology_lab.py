"""Random topology generator for the generalization study and the Topology Lab.

make_random_topology(seed, n_routers) builds a connected network of routers
(Watts-Strogatz graph, k=4, p=0.4), attaches two source hosts and two
destination hosts to four distinct routers, and draws six random flows.

use_topology(topo) temporarily points config.LINKS / FLOWS / CORE_LINKS at
that network, so the unchanged simulator, controller and metrics code runs on
it. The original values are restored when the `with` block ends.
"""
import random
from contextlib import contextmanager

import networkx as nx

import config

MIN_ROUTERS = 6
MAX_ROUTERS = 10        # all_paths enumerates every simple path: keep this small

CAPACITIES = [40, 50, 50, 100]      # Mbps (50 is twice as likely)
DELAYS = [3, 5, 8]                  # ms
PEAKS = [15, 20, 25, 30, 35]        # Mbps
STARTS = [10, 20, 40, 70, 100, 130]  # s
HOST_CAP, HOST_DELAY = 100, 1
N_FLOWS = 6


def _pick_core_links(links, flows):
    """Up to 3 router-router links used most by the static (cheapest) paths.
    These are the links the load-balance metric looks at."""
    G = nx.DiGraph()
    for u, v, cap, _ in links:
        G.add_edge(u, v, cost=config.REF_BW / cap)
    use = {}
    for _, s, d, _, _ in flows:
        path = nx.shortest_path(G, s, d, weight="cost")
        for a, b in zip(path[:-1], path[1:]):
            if a.startswith("R") and b.startswith("R"):
                use[(a, b)] = use.get((a, b), 0) + 1
    router_links = sorted((a, b) for a, b, *_ in links
                          if a.startswith("R") and b.startswith("R"))
    ranked = sorted(use, key=lambda l: (-use[l], l))
    rest = [l for l in router_links if l not in use]
    return [f"{a}-{b}" for a, b in (ranked + rest)[:3]]


def make_random_topology(seed, n_routers=9):
    """Deterministic: the same (seed, n_routers) always gives the same network.

    Returns a dict with: seed, n_routers, routers, links, flows, positions,
    core_links. links/flows have the same format as config.LINKS / config.FLOWS.
    """
    if not MIN_ROUTERS <= n_routers <= MAX_ROUTERS:
        raise ValueError(f"n_routers must be {MIN_ROUTERS}..{MAX_ROUTERS}")
    rng = random.Random(seed)

    G = None
    while G is None:
        try:
            G = nx.connected_watts_strogatz_graph(n_routers, 4, 0.4,
                                                  seed=rng.randint(0, 10**6))
        except nx.NetworkXError:
            G = None
    routers = [f"R{i + 1}" for i in range(n_routers)]

    links = []
    for u, v in sorted(G.edges()):
        cap, dly = rng.choice(CAPACITIES), rng.choice(DELAYS)
        a, b = routers[u], routers[v]
        links += [(a, b, cap, dly), (b, a, cap, dly)]      # same both ways

    attach = rng.sample(routers, 4)                        # four distinct routers
    host_router = {"S1": attach[0], "S2": attach[1], "D1": attach[2], "D2": attach[3]}
    for h in ("S1", "S2"):
        links.append((h, host_router[h], HOST_CAP, HOST_DELAY))
    for h in ("D1", "D2"):
        links.append((host_router[h], h, HOST_CAP, HOST_DELAY))

    flows = []
    for i in range(N_FLOWS):
        s, d = rng.choice(["S1", "S2"]), rng.choice(["D1", "D2"])
        flows.append((f"F{i + 1}", s, d, rng.choice(PEAKS), rng.choice(STARTS)))

    # drawing positions: routers by a seeded spring layout, hosts beside their router
    pos = nx.spring_layout(nx.relabel_nodes(G, dict(enumerate(routers))), seed=seed)
    positions = {r: (float(x), float(y)) for r, (x, y) in pos.items()}
    offset = {"S1": (-0.35, 0.2), "S2": (-0.35, -0.2), "D1": (0.35, 0.2), "D2": (0.35, -0.2)}
    for h, r in host_router.items():
        positions[h] = (positions[r][0] + offset[h][0], positions[r][1] + offset[h][1])

    return {"seed": seed, "n_routers": n_routers, "routers": routers,
            "links": links, "flows": flows, "positions": positions,
            "core_links": _pick_core_links(links, flows)}


@contextmanager
def use_topology(topo):
    """Run code on `topo`, then put config back exactly as it was."""
    saved = (config.LINKS, config.FLOWS, config.CORE_LINKS)
    config.LINKS = topo["links"]
    config.FLOWS = topo["flows"]
    config.CORE_LINKS = topo["core_links"]
    try:
        yield topo
    finally:
        config.LINKS, config.FLOWS, config.CORE_LINKS = saved