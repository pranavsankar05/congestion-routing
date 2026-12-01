"""Fluid, flow-level data plane. One call to step() = one second."""
from topology import path_links


class Simulator:
    def __init__(self, links):
        self.links = links                       # {(u,v): {capacity, delay, buffer}}
        self.q = {l: 0.0 for l in links}         # queue (Mbit) per link

    def step(self, rates, paths):
        """rates: {flow: Mbps}, paths: {flow: [nodes]} -> dict of results."""
        # offered load per link
        a = {l: 0.0 for l in self.links}
        for f, p in paths.items():
            for l in path_links(p):
                a[l] += rates[f]

        served, drop, q_before, q_after, rho, loss = {}, {}, {}, {}, {}, {}
        for l, info in self.links.items():
            c, B, q = info["capacity"], info["buffer"], self.q[l]
            s = min(c, q + a[l])
            qn = min(B, q + a[l] - s)
            d = q + a[l] - s - qn
            served[l], drop[l] = s, d
            q_before[l], q_after[l] = q, qn
            rho[l] = a[l] / c
            loss[l] = d / a[l] if a[l] > 0 else 0.0
            self.q[l] = qn

        # per-flow delivery and delay
        delivered, delay = {}, {}
        for f, p in paths.items():
            ratio, dly = 1.0, 0.0
            for l in path_links(p):
                ratio *= 1.0 - loss[l]
                dly += self.links[l]["delay"] + 1000.0 * q_after[l] / self.links[l]["capacity"]
            delivered[f] = rates[f] * ratio
            delay[f] = dly

        return {"a": a, "rho": rho, "served": served, "drop": drop,
                "q_before": q_before, "q_after": q_after, "loss": loss,
                "delivered": delivered, "delay": delay}