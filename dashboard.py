"""Predictive congestion-aware routing: simulator + experiment results.
Run with:  streamlit run dashboard.py
"""
import glob
import os
import time

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

import config
import sim_service as S
from experiments import RESULTS
from topology import POSITIONS

st.set_page_config(page_title="Predictive Congestion-Aware Routing", layout="wide")

STRAT_LABEL = {"static": "Static shortest path", "ecmp": "ECMP",
               "reactive": "Reactive", "predictive": "Predictive"}
COLORS = {"static": "#6b7280", "ecmp": "#2563eb",
          "reactive": "#f59e0b", "predictive": "#16a34a"}
CORE = config.CORE_LINKS


# ------------------------------------------------------------------ helpers
def names(lst):
    return " / ".join(STRAT_LABEL[s] for s in lst)


def rho_color(r):
    if r < 0.6:
        return "#22c55e"
    if r <= 0.9:
        return "#f59e0b"
    return "#ef4444"


def current_params():
    return {k: st.session_state[f"p_{k}"] for k in S.DEFAULT_PARAMS}


@st.cache_data(show_spinner=False)
def cached_run(items):
    p = dict(items)
    logs, mets = S.run_all(p)                    # chosen seed (live replay)
    multi = S.run_multi(p, range(10))            # 10 seeds (reliable scoreboard)
    return logs, mets, multi


def simulate():
    p = current_params()
    with st.spinner("Simulating all four strategies (this seed + 10 seeds)..."):
        logs, mets, multi = cached_run(tuple(sorted(p.items())))
    st.session_state["result"] = dict(params=p, logs=logs, mets=mets, multi=multi)
    st.session_state["t_idx"] = 0


def request_simulation():
    st.session_state["do_sim"] = True


def apply_preset(index):
    title, desc, changes = S.PRESETS[index]
    full = {**S.DEFAULT_PARAMS, **changes}
    for k, v in full.items():
        if k != "seed":
            st.session_state[f"p_{k}"] = v
    st.session_state["preset_desc"] = f"**{title}.** {desc}"
    st.session_state["do_sim"] = True


def topo_figure(row):
    """Network diagram at one time step. Link colour = load, red X = dropping."""
    flows_on = S.link_flows(row)
    fig = go.Figure()
    for u, v, cap, dly in config.LINKS:
        name = f"{u}-{v}"
        rho, drop = row[f"rho_{name}"], row[f"drop_{name}"]
        x0, y0 = POSITIONS[u]
        x1, y1 = POSITIONS[v]
        fig.add_trace(go.Scatter(
            x=[x0, x1], y=[y0, y1], mode="lines",
            line=dict(color=rho_color(rho), width=3 + cap / 8), hoverinfo="skip"))
        hover = (f"{u} to {v}<br>{cap} Mbps, {dly} ms<br>load {rho * 100:.0f}%"
                 + ("<br><b>dropping packets</b>" if drop > 0 else "")
                 + "<br>flows: " + (", ".join(flows_on.get(name, [])) or "none"))
        fig.add_trace(go.Scatter(
            x=[(x0 + x1) / 2], y=[(y0 + y1) / 2],
            mode="markers+text", text=[f"{rho * 100:.0f}%"], textposition="top center",
            marker=dict(size=14 if drop > 0 else 7, symbol="x" if drop > 0 else "circle",
                        color="#dc2626" if drop > 0 else "#475569"),
            hovertext=[hover], hoverinfo="text"))
    routers = [n for n in POSITIONS if n.startswith("R")]
    srcs = [n for n in POSITIONS if n.startswith("S")]
    dsts = [n for n in POSITIONS if n.startswith("D")]
    for group, color, symbol in [(routers, "#1e293b", "circle"),
                                 (srcs, "#0284c7", "square"),
                                 (dsts, "#7c3aed", "square")]:
        fig.add_trace(go.Scatter(
            x=[POSITIONS[n][0] for n in group], y=[POSITIONS[n][1] for n in group],
            mode="markers+text", text=group, textposition="middle center",
            textfont=dict(color="white", size=12), hoverinfo="skip",
            marker=dict(size=36, color=color, symbol=symbol,
                        line=dict(color="white", width=2))))
    fig.update_layout(showlegend=False, height=430, margin=dict(l=5, r=5, t=5, b=5),
                      xaxis=dict(visible=False, range=[-0.6, 5.6]),
                      yaxis=dict(visible=False, range=[-2.4, 2.4]))
    return fig


def line_chart(logs, col, title, t=None, hline=None, height=260):
    fig = go.Figure()
    for s in config.STRATEGIES:
        fig.add_trace(go.Scatter(x=logs[s]["t"], y=logs[s][col], name=STRAT_LABEL[s],
                                 line=dict(color=COLORS[s])))
    if t is not None:
        fig.add_vline(x=t, line_dash="dash")
    if hline is not None:
        fig.add_hline(y=hline, line_dash="dot", line_color="red")
    fig.update_layout(title=title, height=height, margin=dict(l=10, r=10, t=40, b=10))
    return fig


# ------------------------------------------------------------------ simulator page
def simulator_page():
    for k, v in S.DEFAULT_PARAMS.items():
        st.session_state.setdefault(f"p_{k}", v)
    st.session_state.setdefault("t_idx", 0)
    st.session_state.setdefault("result", None)
    st.session_state.setdefault("view", "predictive")
    st.session_state.setdefault("preset_desc", "")

    if st.session_state.get("do_sim") or st.session_state["result"] is None:
        simulate()
        st.session_state["do_sim"] = False
    res = st.session_state["result"]
    logs, mets, multi = res["logs"], res["mets"], res["multi"]

    st.title("Predictive congestion-aware routing")
    st.caption("A small SDN-style network. Pick a strategy to watch how it routes six flows "
               "over 300 seconds. Link colour = load (green < 60%, amber 60-90%, red > 90%); "
               "a red X means the link is dropping packets.")

    # ---------- topology ----------
    view = st.radio("Show strategy", config.STRATEGIES, horizontal=True,
                    format_func=lambda s: STRAT_LABEL[s], key="view")
    t = st.slider("Time (s)", 0, config.T - 1, st.session_state["t_idx"])
    st.session_state["t_idx"] = t
    row = logs[view].iloc[t]

    left, right = st.columns([3, 1])
    with left:
        st.plotly_chart(topo_figure(row), use_container_width=True, key="topo")
    with right:
        st.subheader(STRAT_LABEL[view])
        st.metric("Loss so far (%)", f"{row['cum_loss']:.2f}")
        st.metric("Delay now (ms)", "-" if pd.isna(row["delay"]) else f"{row['delay']:.1f}")
        st.metric("Reroutes so far", int(row["reroutes"]))
        st.dataframe(pd.DataFrame({
            "flow": [f[0] for f in config.FLOWS],
            "Mbps": [round(row[f"rate_{f[0]}"], 1) for f in config.FLOWS],
            "path": [row[f"path_{f[0]}"].replace(">", " > ") for f in config.FLOWS],
        }), hide_index=True, use_container_width=True)

    c1, c2, c3 = st.columns([1, 1, 2])
    playing = c1.checkbox("Play", key="playing")
    speed = c2.slider("Speed (steps/s)", 1, 10, 3)
    c3.caption("Hover a link or node for details.")

    # ---------- sliders ----------
    st.divider()
    st.subheader("Settings")
    a, b, c, d = st.columns(4)
    a.radio("Traffic", ["ramp", "burst"], horizontal=True, key="p_family")
    b.slider("Load scale (1.0 = demand near capacity)", 0.2, 1.3, step=0.05, key="p_scale")
    c.number_input("Seed", 0, 99, step=1, key="p_seed")
    d.selectbox("Forecaster", config.FORECASTERS, key="p_forecaster")
    a, b, c, d = st.columns(4)
    a.slider("Controller decides every (s)", 1, 10, key="p_interval")
    b.slider("Rule install delay (s)", 0, 5, key="p_delay")
    c.slider("Forecast horizon H (s)", 1, 8, key="p_H")
    d.radio("Predictive forecasts", ["flow", "link"], horizontal=True, key="p_level")
    a, b, c, d = st.columns(4)
    a.slider("Switch threshold THETA", 0.5, 1.0, step=0.05, key="p_theta")
    b.slider("Ignore flows below (share of link)", 0.0, 0.3, step=0.01, key="p_min_share")

    # ---------- presets ----------
    st.subheader("Preset experiments")
    for i in range(0, len(S.PRESETS), 3):
        cols = st.columns(3)
        for j, col in enumerate(cols):
            idx = i + j
            if idx < len(S.PRESETS):
                col.button(S.PRESETS[idx][0], key=f"preset_{idx}", on_click=apply_preset,
                           args=(idx,), use_container_width=True)
    if st.session_state["preset_desc"]:
        st.info(st.session_state["preset_desc"])
    st.button("Simulate", type="primary", on_click=request_simulation,
              use_container_width=True)

    # ---------- results ----------
    st.divider()
    p = res["params"]
    st.subheader("Results")
    st.caption(f"{p['family']} traffic, load {p['scale']}, controller decides every "
               f"{p['interval']} s with {p['delay']} s install delay, predictive forecasts "
               f"{p['level']} with {p['forecaster']} (H={p['H']}), seed {p['seed']}.")
    if p != current_params():
        st.warning("Settings changed since the last simulation. Press Simulate to update.")

    mean, std, beats = S.multi_summary(multi)
    v = S.verdict(mean)
    st.markdown("#### Scoreboard: mean over 10 seeds")
    if len(v["overall"]) == len(config.STRATEGIES):
        st.success("Overall: all four strategies are tied at this setting.")
    else:
        st.success(f"Overall winner on service quality: {names(v['overall'])}")
    cards = [("Lowest loss", v["loss"], f"{mean['loss'].min():.2f} %"),
             ("Lowest delay", v["avg_delay"], f"{mean['avg_delay'].min():.1f} ms"),
             ("Lowest jitter", v["jitter"], f"{mean['jitter'].min():.1f} ms"),
             ("Fewest congested link-steps", v["congested"], f"{mean['congested'].min():.0f}"),
             ("Fewest reroutes (a cost)", v["reroutes"], f"{mean['reroutes'].min():.1f}")]
    for col, (title, winners, value) in zip(st.columns(5), cards):
        col.markdown(f"**{title}**  \n{names(winners)}  \n{value}")
    st.caption("Overall winner = best average rank over loss, delay, jitter and congested "
               "link-steps (differences under 0.01 count as ties). Reroutes are a cost, "
               "so they are reported separately.")

    lo, hi, n = beats["loss"]
    dlo, dhi, _ = beats["avg_delay"]
    jlo, jhi, _ = beats["jitter"]
    rlo, rhi, _ = beats["reroutes"]
    st.markdown(
        f"**Predictive vs reactive, per seed ({n} seeds):** loss lower in {lo}, higher in {hi}; "
        f"delay lower in {dlo}, higher in {dhi}; jitter lower in {jlo}, higher in {jhi}; "
        f"reroutes lower in {rlo}, higher in {rhi}.")
    table = mean.rename(columns=S.LABELS).round(2)
    table.index = [STRAT_LABEL[s] for s in table.index]
    st.dataframe(table.style.highlight_min(axis=0, color="#bbf7d0"), use_container_width=True)

    st.markdown(f"#### This seed ({p['seed']}), shown in the topology above")
    one = S.metrics_table(mets).rename(columns=S.LABELS).round(2)
    one.index = [STRAT_LABEL[s] for s in one.index]
    st.dataframe(one.style.highlight_min(axis=0, color="#bbf7d0"), use_container_width=True)

    st.markdown("#### Where was the loss?")
    lb = S.loss_by_link(logs)
    fig = go.Figure()
    for s in config.STRATEGIES:
        fig.add_trace(go.Bar(x=list(lb.index), y=lb[s], name=STRAT_LABEL[s],
                             marker_color=COLORS[s]))
    fig.update_layout(barmode="group", height=300, yaxis_title="Mbit dropped (this seed)",
                      margin=dict(l=10, r=10, t=10, b=10))
    st.plotly_chart(fig, use_container_width=True, key="loss_by_link")

    st.markdown("#### Over time (this seed)")
    st.plotly_chart(line_chart(logs, "cum_loss", "Cumulative loss (%)", t, height=280),
                    use_container_width=True, key="cum_loss")
    for col, link in zip(st.columns(3), CORE):
        col.plotly_chart(line_chart(logs, f"rho_{link}", f"Load on {link}", t, hline=1),
                         use_container_width=True, key=f"rho_{link}")

    if playing and t < config.T - 1:
        time.sleep(1.0 / speed)
        st.session_state["t_idx"] = t + 1
        st.rerun()


# ------------------------------------------------------------------ results page
def ordered(df):
    df = df.copy()
    if "scenario" in df:
        df["scenario"] = pd.Categorical(df["scenario"], list(config.SCENARIOS), ordered=True)
    if "strategy" in df:
        df["strategy"] = pd.Categorical(df["strategy"], config.STRATEGIES, ordered=True)
    return df


def cell(df, scenario, strategy, metric):
    d = df[(df.scenario == scenario) & (df.strategy == strategy)]
    return float(d[metric].mean())


def cmp(a, b):
    return "lower" if a < b else ("higher" if a > b else "equal")


def results_page():
    st.title("Experiment results")
    path = os.path.join(RESULTS, "summary.csv")
    if not os.path.exists(path):
        st.info("No results yet. Run  python experiments.py  first.")
        return
    summary = pd.read_csv(path)
    main_cols = ["loss", "avg_delay", "jitter", "congested", "balance", "reroutes"]
    base = ordered(summary[summary.forecaster.isin(["-", "linear"])])
    real = base[base.control == "realistic"]
    inst = base[base.control == "instant"]

    st.subheader("Key findings (computed from the results below)")
    pr, rr = "predictive", "reactive"
    st.markdown(
        f"- **Adaptive routing vs static and ECMP.** Heavy ramps, realistic controller: loss "
        f"static {cell(real, 'heavy', 'static', 'loss'):.1f}%, ECMP "
        f"{cell(real, 'heavy', 'ecmp', 'loss'):.1f}%, reactive "
        f"{cell(real, 'heavy', rr, 'loss'):.2f}%, predictive {cell(real, 'heavy', pr, 'loss'):.2f}%.\n"
        f"- **Predictive vs reactive, heavy ramps, realistic controller.** Jitter "
        f"{cell(real, 'heavy', pr, 'jitter'):.2f} vs {cell(real, 'heavy', rr, 'jitter'):.2f} ms "
        f"({cmp(cell(real, 'heavy', pr, 'jitter'), cell(real, 'heavy', rr, 'jitter'))} for predictive), "
        f"reroutes {cell(real, 'heavy', pr, 'reroutes'):.1f} vs {cell(real, 'heavy', rr, 'reroutes'):.1f}.\n"
        f"- **Sudden bursts, realistic controller.** Loss predictive "
        f"{cell(real, 'burst_heavy', pr, 'loss'):.2f}% vs reactive {cell(real, 'burst_heavy', rr, 'loss'):.2f}% "
        f"({cmp(cell(real, 'burst_heavy', pr, 'loss'), cell(real, 'burst_heavy', rr, 'loss'))} for predictive); "
        f"delay {cell(real, 'burst_heavy', pr, 'avg_delay'):.1f} vs "
        f"{cell(real, 'burst_heavy', rr, 'avg_delay'):.1f} ms.")
    stress_path = os.path.join(RESULTS, "stress_table.csv")
    if os.path.exists(stress_path):
        stress = pd.read_csv(stress_path)
        hard = stress[(stress["load"] == "load 1.1") & (stress["interval"] == 5)].iloc[0]
        st.markdown(
            f"- **Overload with control lag (load 1.1, poll 5 s, install 2 s).** Loss predictive "
            f"{hard['loss_predictive']:.2f}% vs reactive {hard['loss_reactive']:.2f}%; delay "
            f"{hard['delay_predictive']:.1f} vs {hard['delay_reactive']:.1f} ms; predictive better in "
            f"{hard['pred_better_loss']} seeds on loss. Reroutes {hard['reroutes_predictive']:.1f} vs "
            f"{hard['reroutes_reactive']:.1f}.")

    st.subheader("Main grid: realistic controller (poll 5 s, install 2 s), mean of 10 seeds")
    st.dataframe(real.groupby(["scenario", "strategy"], observed=True)[main_cols]
                 .mean().round(2), use_container_width=True)
    st.subheader("Baseline: instant controller")
    st.dataframe(inst.groupby(["scenario", "strategy"], observed=True)[main_cols]
                 .mean().round(2), use_container_width=True)

    abl = summary[(summary.strategy == "predictive") & (summary.control == "realistic")
                  & summary.scenario.isin(["medium", "heavy", "burst_heavy"])]
    st.subheader("Forecaster ablation (predictive, realistic controller)")
    st.dataframe(abl.groupby(["scenario", "forecaster"])[["loss", "avg_delay", "jitter", "reroutes",
                                                          "mae_last", "mae_ewma", "mae_linear"]]
                 .mean().round(3), use_container_width=True)

    if os.path.exists(stress_path):
        st.subheader("Sensitivity: load and control lag")
        st.caption("K = controller decides every K s, D = install delay in s. "
                   "pred_better_* = seeds where predictive beat reactive.")
        st.dataframe(pd.read_csv(stress_path), use_container_width=True)

    st.subheader("Graphs")
    imgs = sorted(glob.glob(os.path.join(RESULTS, "graph*.png")))
    for i in range(0, len(imgs), 2):
        for col, img in zip(st.columns(2), imgs[i:i + 2]):
            col.image(img, caption=os.path.basename(img))
    st.download_button("Download summary.csv", summary.to_csv(index=False),
                       file_name="summary.csv")


# ------------------------------------------------------------------ router
page = st.sidebar.radio("Page", ["Simulator", "Experiment results"], key="page")
if page == "Simulator":
    simulator_page()
else:
    results_page()