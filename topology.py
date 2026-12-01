"""Builds the graph, link table, OSPF-style costs and node positions."""
import networkx as nx
import config


def lname(link):
    """('R1','R2') -> 'R1-R2' (used as column names)."""
    return f"{link[0]}-{link[1]}"


def build_graph():
    G = nx.DiGraph()
    for u, v, cap, delay in config.LINKS:
        G.add_edge(u, v, capacity=float(cap), delay=float(delay),
                   buffer=config.BUFFER_FACTOR * cap,
                   cost=config.REF_BW / cap)
    return G


def link_table(G):
    """Plain dict used by the simulator: {(u,v): {capacity, delay, buffer}}."""
    return {(u, v): {"capacity": d["capacity"], "delay": d["delay"],
                     "buffer": d["buffer"]} for u, v, d in G.edges(data=True)}


def path_links(path):
    return list(zip(path[:-1], path[1:]))


def path_cost(G, path):
    return sum(G[u][v]["cost"] for u, v in path_links(path))


def all_paths(G, src, dst):
    """All simple paths sorted by (cost, node names) so ties go to lowest name."""
    paths = list(nx.all_simple_paths(G, src, dst))
    return sorted(paths, key=lambda p: (round(path_cost(G, p), 9), p))


POSITIONS = {
    "S1": (0, 1), "S2": (0, -1), "R1": (1, 0),
    "R2": (2, 1.5), "R3": (2, 0), "R4": (2, -1.5),
    "R6": (3, -1.5), "R5": (4, 0), "D1": (5, 1), "D2": (5, -1),
}