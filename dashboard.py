"""Predictive congestion-aware routing: simulator + experiment results.
Run with:  streamlit run dashboard.py
"""
import glob
import os
import random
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


FAMILY_LABEL = {"ramp": "Gradual ramps", "burst": "Sudden bursts"}
LEVEL_LABEL = {"flow": "Each flow's rate", "link": "Each link's load"}
FORECASTER_LABEL = {"last": "Last value (no prediction)", "ewma": "Smoothed average",
                    "linear": "Linear trend"}
PROFILES = {"Instant · 1 s / 0 s": (1, 0),
            "Fast SDN · 3 s / 1 s": (3, 1),
            "Realistic · 5 s / 2 s": (5, 2)}

BETTER = {"throughput": "max", "loss": "min", "avg_delay": "min", "jitter": "min",
          "congested": "min", "balance": "max", "reroutes": "min"}
FMT = {"throughput": "{:.1f}", "loss": "{:.2f}", "avg_delay": "{:.1f}", "jitter": "{:.2f}",
       "congested": "{:.0f}", "balance": "{:.2f}", "reroutes": "{:.1f}"}
BEST_STYLE = "background-color: #15803d; color: white; font-weight: 600"


def profile_of(interval, delay):
    for name, pair in PROFILES.items():
        if pair == (interval, delay):
            return name
    return "Custom"


def set_params(p, keep_seed=False):
    """Write a parameter dict into the widget state (friendly units for two of them)."""
    for k, v in p.items():
        if k == "seed" and keep_seed:
            continue
        if k == "theta":
            st.session_state["p_improve"] = int(round((1 - v) * 100))
        elif k == "min_share":
            st.session_state["p_min_pct"] = int(round(v * 100))
        else:
            st.session_state[f"p_{k}"] = v
    st.session_state["ctl_profile"] = profile_of(p["interval"], p["delay"])


def current_params():
    p = {k: st.session_state[f"p_{k}"] for k in S.DEFAULT_PARAMS
         if k not in ("theta", "min_share")}
    p["theta"] = round(1 - st.session_state["p_improve"] / 100, 2)
    p["min_share"] = round(st.session_state["p_min_pct"] / 100, 2)
    return p


def apply_profile():
    sel = st.session_state["ctl_profile"]
    if sel in PROFILES:
        st.session_state["p_interval"], st.session_state["p_delay"] = PROFILES[sel]


def random_seed():
    st.session_state["p_seed"] = random.randint(0, 99)


def reset_defaults():
    set_params(S.DEFAULT_PARAMS)


def load_caption(x):
    if x < 0.4:
        return "Light: plenty of spare capacity."
    if x < 0.7:
        return "Moderate: some links get busy."
    if x < 0.95:
        return "Heavy: flows must be spread across paths."
    return "Overloaded: demand is at or above what the core can carry."


def styled_table(df):
    """df: index = strategy keys, columns = metric keys. Best value per column in
    green with white text (max for throughput/balance, min otherwise). Reroutes are
    compared among adaptive strategies only (static and ECMP never reroute)."""
    shown = df.rename(columns=S.LABELS)
    shown.index = [STRAT_LABEL[s] for s in df.index]
    sty = shown.style.format({S.LABELS[k]: FMT[k] for k in df.columns})
    for key in df.columns:
        vals = df[key].round(2)
        pool = [s for s in vals.index if key != "reroutes" or s in ("reactive", "predictive")]
        best = vals[pool].max() if BETTER[key] == "max" else vals[pool].min()
        winners = [STRAT_LABEL[s] for s in pool if vals[s] == best]
        sty = sty.apply(
            lambda col, w=winners: [BEST_STYLE if i in w else "" for i in col.index],
            subset=[S.LABELS[key]])
    return sty


def card(col, title, winners, value):
    if len(winners) == len(config.STRATEGIES):
        who = "All four tied"
    else:
        who = " &nbsp; ".join(f"<span style='color:{COLORS[s]}'>●</span> {STRAT_LABEL[s]}"
                              for s in winners)
    col.markdown(
        "<div style='border:1px solid rgba(128,128,128,.35);border-radius:10px;"
        "padding:10px 12px;height:100%'>"
        f"<div style='font-size:12px;opacity:.7'>{title}</div>"
        f"<div style='font-size:26px;font-weight:700;line-height:1.25'>{value}</div>"
        f"<div style='font-size:13px;margin-top:2px'>{who}</div></div>",
        unsafe_allow_html=True)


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
    set_params({**S.DEFAULT_PARAMS, **changes}, keep_seed=True)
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
    if "p_scale" not in st.session_state:
        set_params(S.DEFAULT_PARAMS)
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

    # ---------- settings ----------
    st.divider()
    st.subheader("Settings")
    col_t, col_c, col_p = st.columns(3)
    with col_t:
        st.markdown("##### 1 · Traffic")
        st.radio("Traffic pattern", ["ramp", "burst"], horizontal=True, key="p_family",
                 format_func=lambda k: FAMILY_LABEL[k],
                 help="Gradual ramps: flows speed up and slow down smoothly, so a trend exists. "
                      "Sudden bursts: flows jump to full rate with no warning.")
        st.slider("Load level", 0.2, 1.3, step=0.05, key="p_scale",
                  help="1.0 means all six flows at peak would nearly fill the core "
                       "(135 of 140 Mbps). Above 1.0 the network is overloaded.")
        st.caption(load_caption(st.session_state["p_scale"]))
        st.number_input("Random seed", 0, 99, step=1, key="p_seed",
                        help="A different seed gives different random flow start times and noise.")
        st.button("🎲 Pick a random seed", on_click=random_seed)
    with col_c:
        st.markdown("##### 2 · Controller speed")
        interval, delay = st.session_state["p_interval"], st.session_state["p_delay"]
        sel = st.session_state.get("ctl_profile")
        if sel in PROFILES and PROFILES[sel] != (interval, delay):
            st.session_state["ctl_profile"] = "Custom"
        st.radio("Speed profile", list(PROFILES) + ["Custom"], key="ctl_profile",
                 on_change=apply_profile,
                 help="Format: how often the controller decides / how long new routes take "
                      "to take effect. Real SDN controllers typically poll every few seconds.")
        st.slider("Controller decides every", 1, 10, key="p_interval", format="%d s",
                  help="How often the controller looks at the network and may reroute flows.")
        st.slider("New routes take effect after", 0, 5, key="p_delay", format="%d s",
                  help="Time to compute and install the new rules in the switches.")
    with col_p:
        st.markdown("##### 3 · Predictive routing")
        st.selectbox("Forecast method", config.FORECASTERS, key="p_forecaster",
                     format_func=lambda k: FORECASTER_LABEL[k],
                     help="'Last value' uses no prediction, so predictive then behaves "
                          "exactly like reactive routing.")
        st.slider("Look ahead", 1, 8, key="p_H", format="%d s",
                  help="How far into the future the forecast looks.")
        with st.expander("Advanced"):
            st.radio("Forecast", ["flow", "link"], horizontal=True, key="p_level",
                     format_func=lambda k: LEVEL_LABEL[k],
                     help="Predict each flow's sending rate (recommended) or each link's load.")
            st.slider("Reroute only if the new path is cheaper by (%)", 0, 40, step=5,
                      key="p_improve",
                      help="Higher = fewer reroutes but slower reaction. Applies to reactive "
                           "and predictive routing.")
            st.slider("Ignore flows smaller than (% of a link)", 0, 30, key="p_min_pct",
                      help="Tiny flows are not worth rerouting. Applies to reactive and "
                           "predictive routing.")
    st.button("Reset all settings", on_click=reset_defaults)

    # ---------- presets ----------
    st.subheader("Preset experiments")
    st.caption("Each preset fills in the settings above and runs the simulation.")
    for i in range(0, len(S.PRESETS), 3):
        cols = st.columns(3)
        for j, col in enumerate(cols):
            idx = i + j
            if idx < len(S.PRESETS):
                col.button(S.PRESETS[idx][0], key=f"preset_{idx}", on_click=apply_preset,
                           args=(idx,), use_container_width=True)
    if st.session_state["preset_desc"]:
        st.info(st.session_state["preset_desc"])
    dirty = res["params"] != current_params()
    st.button("Simulate with the new settings" if dirty else "Simulate", type="primary",
              on_click=request_simulation, use_container_width=True)
    if dirty:
        st.caption("⚠ Settings changed since the last simulation. The results below are still the old ones.")

    # ---------- results ----------
    st.divider()
    p = res["params"]
    st.subheader("Results")
    st.caption(f"{FAMILY_LABEL[p['family']]}, load {p['scale']}, controller decides every "
               f"{p['interval']} s with {p['delay']} s install delay. Predictive forecasts "
               f"{LEVEL_LABEL[p['level']].lower()} using {FORECASTER_LABEL[p['forecaster']].lower()} "
               f"(look ahead {p['H']} s). Seed {p['seed']} is shown in the topology.")

    mean, std, beats = S.multi_summary(multi)
    v = S.verdict(mean)
    st.markdown("#### Scoreboard: average of 10 seeds")
    if len(v["overall"]) == len(config.STRATEGIES):
        st.success("Overall: all four strategies are tied at this setting.")
    else:
        st.success(f"Overall winner on service quality: {names(v['overall'])}")
    cards = [("Lowest loss", v["loss"], f"{mean['loss'].min():.2f} %"),
             ("Lowest delay", v["avg_delay"], f"{mean['avg_delay'].min():.1f} ms"),
             ("Lowest jitter", v["jitter"], f"{mean['jitter'].min():.2f} ms"),
             ("Fewest congested link-steps", v["congested"], f"{mean['congested'].min():.0f}"),
             ("Fewest reroutes (adaptive only)", v["reroutes"],
              f"{mean.loc[['reactive', 'predictive'], 'reroutes'].min():.1f}")]
    for col, (title, winners, value) in zip(st.columns(5), cards):
        card(col, title, winners, value)
    st.caption("Overall winner = best average rank over loss, delay, jitter and congested "
               "link-steps; differences under 0.01 count as ties. Reroutes are a cost, so they "
               "are shown separately. Green cells in the tables mark the best value in each column.")

    st.markdown("#### All strategies, average of 10 seeds")
    st.dataframe(styled_table(mean), use_container_width=True)

    st.markdown("#### Predictive vs reactive, seed by seed")
    labels = {"loss": "Loss", "avg_delay": "Delay", "jitter": "Jitter", "reroutes": "Reroutes (cost)"}
    st.dataframe(pd.DataFrame([
        {"Metric": labels[k], "Predictive better": b["better"], "Predictive worse": b["worse"],
         "Tie": b["tie"], "Sign-test p": round(b["p"], 3)} for k, b in beats.items()]),
        hide_index=True, use_container_width=True)
    st.caption("Counts are seeds out of 10 (lower is better for every metric here). A p-value "
               "below 0.05 suggests a consistent difference, but with only 10 seeds treat it "
               "as a guide, not proof.")

    with st.expander(f"Numbers for seed {p['seed']} (the run shown in the topology)"):
        st.dataframe(styled_table(S.metrics_table(mets)), use_container_width=True)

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

    study_path = os.path.join(RESULTS, "topology_study_table.csv")
    if os.path.exists(study_path):
        study = pd.read_csv(study_path)
        st.subheader("Generalization study: 30 generated topologies")
        st.caption("For each topology, five traffic seeds were averaged before comparing reactive "
                   "with predictive routing. Positive paired differences favor predictive routing. "
                   "Confidence intervals are bootstrap intervals over the 30 topologies.")
        primary = study[study.metric.isin(["loss", "avg_delay", "jitter", "reroutes"])]
        show_cols = ["family", "controller", "metric", "n_topologies",
                     "mean_reactive", "mean_predictive", "diff_react_minus_pred",
                     "ci_lo", "ci_hi", "pred_better", "pred_worse", "tied", "sign_p"]
        st.dataframe(primary[show_cols].round(3), hide_index=True, use_container_width=True)
        loss_rows = study[study.metric == "loss"]
        nc = loss_rows[["family", "controller", "no_congestion_share"]].copy()
        nc["no_congestion_share"] = (100 * nc["no_congestion_share"]).round(1)
        nc = nc.rename(columns={"no_congestion_share": "No-congestion topologies (%)"})
        st.caption("Topologies where all four strategies had under 0.01% loss:")
        st.dataframe(nc, hide_index=True, use_container_width=True)
        c1, c2 = st.columns(2)
        for col, filename, caption in [
                (c1, "graph8_topology_paired_differences.png", "Mean paired differences and 95% CIs"),
                (c2, "graph9_topology_win_tie_loss.png", "Predictive better / tied / worse")]:
            image_path = os.path.join(RESULTS, filename)
            if os.path.exists(image_path):
                col.image(image_path, caption=caption, use_container_width=True)
        expl_path = os.path.join(RESULTS, "topology_study_exploratory.csv")
        if os.path.exists(expl_path):
            with st.expander("Exploratory analysis (not confirmatory)"):
                st.dataframe(pd.read_csv(expl_path).round(3), hide_index=True,
                             use_container_width=True)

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
