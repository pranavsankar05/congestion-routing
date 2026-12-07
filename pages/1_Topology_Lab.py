"""Topology Lab: build a random network and compare the four strategies on it."""
import random

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import config
import sim_service as S
from topology_lab import make_random_topology, use_topology

st.set_page_config(page_title="Topology Lab", layout="wide")

STRAT_LABEL = {"static": "Static shortest path", "ecmp": "ECMP",
               "reactive": "Reactive", "predictive": "Predictive"}
FAMILY_LABEL = {"ramp": "Gradual ramps", "burst": "Sudden bursts"}
PROFILES = {"Instant · 1 s / 0 s": (1, 0),
            "Fast SDN · 3 s / 1 s": (3, 1),
            "Realistic · 5 s / 2 s": (5, 2)}
BETTER = {"throughput": "max", "loss": "min", "avg_delay": "min", "jitter": "min",
          "congested": "min", "balance": "max", "reroutes": "min"}
FMT = {"throughput": "{:.1f}", "loss": "{:.2f}", "avg_delay": "{:.1f}",
       "jitter": "{:.2f}", "congested": "{:.0f}", "balance": "{:.2f}",
       "reroutes": "{:.1f}"}
BEST_STYLE = "background-color: #15803d; color: white; font-weight: 600"


def rho_color(r):
    if r < 0.6:
        return "#22c55e"
    if r <= 0.9:
        return "#f59e0b"
    return "#ef4444"


def random_topology_seed():
    st.session_state["lab_seed"] = random.randint(0, 999)


@st.cache_data(show_spinner=False)
def cached_lab(topo_seed, n_routers, scale, family, interval, delay, traffic_seed):
    topo = make_random_topology(topo_seed, n_routers)
    p = {**S.DEFAULT_PARAMS, "scale": scale, "family": family,
         "interval": interval, "delay": delay, "seed": traffic_seed}
    with use_topology(topo):
        logs, mets = S.run_all(p)
        multi = S.run_multi(p, range(10))
    return topo, logs, mets, multi


def topo_figure(topo, row):
    pos = topo["positions"]
    pairs = {}
    for u, v, cap, dly in topo["links"]:
        pairs.setdefault(frozenset((u, v)), []).append((u, v, cap, dly))
    fig = go.Figure()
    for directions in pairs.values():
        u, v, cap, _ = directions[0]
        rho = max(row[f"rho_{a}-{b}"] for a, b, _, _ in directions)
        drop = sum(row[f"drop_{a}-{b}"] for a, b, _, _ in directions)
        x0, y0 = pos[u]
        x1, y1 = pos[v]
        fig.add_trace(go.Scatter(
            x=[x0, x1], y=[y0, y1], mode="lines",
            line=dict(color=rho_color(rho), width=2 + cap / 12), hoverinfo="skip"))
        hover = "<br>".join(
            f"{a} to {b}: {c} Mbps, {d} ms, load {row[f'rho_{a}-{b}'] * 100:.0f}%"
            for a, b, c, d in directions)
        fig.add_trace(go.Scatter(
            x=[(x0 + x1) / 2], y=[(y0 + y1) / 2],
            mode="markers+text", text=[f"{rho * 100:.0f}%"], textposition="top center",
            marker=dict(size=13 if drop > 0 else 6,
                        symbol="x" if drop > 0 else "circle",
                        color="#dc2626" if drop > 0 else "#475569"),
            hovertext=[hover], hoverinfo="text"))
    for prefix, color, symbol in [("R", "#1e293b", "circle"),
                                  ("S", "#0284c7", "square"),
                                  ("D", "#7c3aed", "square")]:
        group = [n for n in pos if n.startswith(prefix)]
        fig.add_trace(go.Scatter(
            x=[pos[n][0] for n in group], y=[pos[n][1] for n in group],
            mode="markers+text", text=group, textposition="middle center",
            textfont=dict(color="white", size=11), hoverinfo="skip",
            marker=dict(size=30, color=color, symbol=symbol,
                        line=dict(color="white", width=2))))
    fig.update_layout(showlegend=False, height=500, margin=dict(l=5, r=5, t=5, b=5),
                      xaxis=dict(visible=False), yaxis=dict(visible=False))
    return fig


def styled_table(df):
    shown = df.rename(columns=S.LABELS)
    shown.index = [STRAT_LABEL[s] for s in df.index]
    sty = shown.style.format({S.LABELS[k]: FMT[k] for k in df.columns})
    for key in df.columns:
        vals = df[key].round(2)
        pool = [s for s in vals.index
                if key != "reroutes" or s in ("reactive", "predictive")]
        best = vals[pool].max() if BETTER[key] == "max" else vals[pool].min()
        winners = [STRAT_LABEL[s] for s in pool if vals[s] == best]
        sty = sty.apply(
            lambda col, w=winners: [BEST_STYLE if i in w else "" for i in col.index],
            subset=[S.LABELS[key]])
    return sty


st.title("Topology Lab")
st.caption("Generate a random network and run all four strategies on identical traffic. "
           "One network is an illustration; the generalization study over 30 networks "
           "is the evidence.")

st.session_state.setdefault("lab_seed", 1)
c1, c2, c3 = st.columns(3)
with c1:
    st.number_input("Network seed", 0, 999, step=1, key="lab_seed")
    st.button("🎲 Random network", on_click=random_topology_seed)
    n_routers = st.slider("Number of routers", 6, 10, 9)
with c2:
    family = st.radio("Traffic pattern", ["ramp", "burst"],
                      format_func=lambda k: FAMILY_LABEL[k])
    scale = st.slider("Load level", 0.2, 1.3, 1.0, step=0.05)
with c3:
    profile = st.radio("Controller speed", list(PROFILES), index=2)
    traffic_seed = st.number_input("Traffic seed (for the diagram)", 0, 99, 0, step=1)

interval, delay = PROFILES[profile]
settings = (int(st.session_state["lab_seed"]), n_routers, scale, family,
            interval, delay, int(traffic_seed))

if st.button("Generate network and simulate", type="primary", use_container_width=True):
    st.session_state["lab_settings"] = settings

if "lab_settings" not in st.session_state:
    st.info("Choose settings, then click the button.")
    st.stop()

active = st.session_state["lab_settings"]
if active != settings:
    st.warning("Settings changed. The results below are for the previous settings.")

with st.spinner("Simulating four strategies over 10 traffic seeds..."):
    topo, logs, mets, multi = cached_lab(*active)

st.divider()
st.subheader(f"Network {active[0]}: {active[1]} routers, "
             f"{FAMILY_LABEL[active[3]].lower()}, load {active[2]}, "
             f"controller {active[4]} s / {active[5]} s")
view = st.radio("Show strategy", config.STRATEGIES, index=3, horizontal=True,
                format_func=lambda s: STRAT_LABEL[s])
t = st.slider("Time (s)", 0, config.T - 1, 150)
row = logs[view].iloc[t]

left, right = st.columns([3, 1])
with left:
    st.plotly_chart(topo_figure(topo, row), use_container_width=True, key="lab_topo")
    st.caption("Link colour = load of the busier direction (green < 60%, amber 60-90%, "
               "red > 90%). A red X means packets are being dropped.")
with right:
    st.metric("Loss so far (%)", f"{row['cum_loss']:.2f}")
    st.metric("Delay now (ms)", "-" if pd.isna(row["delay"]) else f"{row['delay']:.1f}")
    st.metric("Reroutes so far", int(row["reroutes"]))
    st.dataframe(pd.DataFrame({
        "flow": [f[0] for f in topo["flows"]],
        "Mbps": [round(row[f"rate_{f[0]}"], 1) for f in topo["flows"]],
        "path": [row[f"path_{f[0]}"].replace(">", " > ") for f in topo["flows"]],
    }), hide_index=True, use_container_width=True)

mean, std, beats = S.multi_summary(multi)
v = S.verdict(mean)
st.subheader("Scoreboard: average of 10 traffic seeds")
if len(v["overall"]) == len(config.STRATEGIES):
    st.success("Overall: all four strategies are tied on this network.")
else:
    st.success("Overall winner on service quality: "
               + " / ".join(STRAT_LABEL[s] for s in v["overall"]))

cards = [("Lowest loss", "loss", "{:.2f} %"),
         ("Lowest delay", "avg_delay", "{:.1f} ms"),
         ("Lowest jitter", "jitter", "{:.2f} ms"),
         ("Fewest congested link-steps", "congested", "{:.0f}"),
         ("Fewest reroutes (adaptive only)", "reroutes", "{:.1f}")]
for col, (title, key, fmt) in zip(st.columns(5), cards):
    winners = v[key]
    value = mean.loc[winners[0], key]
    who = ("All four tied" if len(winners) == len(config.STRATEGIES)
           else " / ".join(STRAT_LABEL[s] for s in winners))
    col.metric(title, fmt.format(value))
    col.caption(who)

st.dataframe(styled_table(mean), use_container_width=True)
with st.expander(f"Numbers for traffic seed {active[6]} only"):
    st.dataframe(styled_table(S.metrics_table(mets)), use_container_width=True)