"""Four routing strategies, one interface:
   initial_paths(flows) and update(t, est, rates, paths)."""
import networkx as nx
import config
from topology import all_paths, path_links, path_cost


class Static:
    name = "static"

    def __init__(self, G):
        self.G = G

    def initial_paths(self, flows):
        return {f: all_paths(self.G, s, d)[0] for f, s, d in flows}

    def update(self, t, est, rates, paths):
        return dict(paths)


class ECMP(Static):
    name = "ecmp"

    def initial_paths(self, flows):
        out = {}
        for i, (f, s, d) in enumerate(flows):
            ps = all_paths(self.G, s, d)
            best = path_cost(self.G, ps[0])
            equal = [p for p in ps if abs(path_cost(self.G, p) - best) < 1e-9]
            out[f] = equal[i % len(equal)]
        return out


class Adaptive(Static):
    """Reactive and predictive share this loop; only `est` differs."""
    name = "adaptive"

    def initial_paths(self, flows):
        self.flows = {f: (s, d) for f, s, d in flows}
        self.last_move = {}
        return super().initial_paths(flows)

    def update(self, t, est, rates, paths):
        est = dict(est)
        cap = {(u, v): d["capacity"] for u, v, d in self.G.edges(data=True)}
        new = dict(paths)
        for f in sorted(paths, key=lambda x: -rates[x]):      # largest first
            r = rates[f]
            if r <= 0:
                continue
            # near-idle flows are not worth moving
            if r < config.MIN_FLOW_SHARE * min(cap[l] for l in path_links(new[f])):
                continue
            # hold-down: do not move a flow that moved recently
            if t - self.last_move.get(f, -10**9) < config.HOLD_STEPS:
                continue
            for l in path_links(new[f]):
                est[l] -= r / cap[l]
            w = {l: 1 + config.ALPHA * min(max(est[l], 0), 2) ** 2 for l in est}
            s, d = self.flows[f]
            best = nx.dijkstra_path(self.G, s, d, weight=lambda u, v, a: w[(u, v)])
            cost = lambda p: sum(w[l] for l in path_links(p))
            if cost(best) <= config.THETA * cost(new[f]):
                new[f] = best
                self.last_move[f] = t
            for l in path_links(new[f]):
                est[l] += r / cap[l]
        return new


class Reactive(Adaptive):
    name = "reactive"


class Predictive(Adaptive):
    name = "predictive"


def make_strategy(name, G):
    return {"static": Static, "ecmp": ECMP,
            "reactive": Reactive, "predictive": Predictive}[name](G)