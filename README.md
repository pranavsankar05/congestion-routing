# Predictive Congestion-Aware Adaptive Routing

A Python SDN-style network simulator for a Computer Networks end-semester project. It compares static shortest-path routing, ECMP, reactive congestion-aware routing, and predictive congestion-aware routing on identical seeded traffic. The research question is:

> Does predicting congestion and rerouting early improve network performance compared with reacting to measured congestion, and how consistent is the result across different topologies?

The project includes a time-stepped fluid network model, a central controller, three forecasters, a Streamlit live simulator, an interactive random-topology lab, reproducible experiment scripts, result tables, and graphs. It models SDN control concepts; it does not send OpenFlow messages or emulate packet-level forwarding.

## Contents

- [Quick start](#quick-start)
- [Project structure](#project-structure)
- [Network model](#network-model)
- [Traffic model](#traffic-model)
- [Routing strategies](#routing-strategies)
- [Controller and forecasting](#controller-and-forecasting)
- [Metrics](#metrics)
- [Experiments and reproducibility](#experiments-and-reproducibility)
- [Topology Lab and generalization study](#topology-lab-and-generalization-study)
- [Dashboard](#dashboard)
- [Results and interpretation](#results-and-interpretation)
- [Tests](#tests)
- [Known deviations from the project specification](#known-deviations-from-the-project-specification)
- [Limitations](#limitations)
- [Course mapping and deliverables](#course-mapping-and-deliverables)

## Quick start

Use Python 3.10 or newer. From the repository root on macOS/Linux:

```bash
python3 -m venv .venv
source .venv/bin/activate
python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt
pytest -q
```

Run the dashboard:

```bash
streamlit run dashboard.py
```

Run the main experiment grid and generate its time-series files and graphs:

```bash
python3 experiments.py
```

Run the controller sensitivity experiment:

```bash
python3 stress_experiment.py
```

Run the predeclared multi-topology generalization study and create its graphs:

```bash
python3 topology_study.py
python3 topology_study_graphs.py
```

The full grid and topology study take several minutes. The study script also has a small smoke mode for checking its pipeline:

```bash
python3 topology_study.py --smoke
```

The smoke run writes files with `_smoke` suffixes and is not a substitute for the full 30-topology analysis. Run commands from the repository root so relative output paths resolve to `results/`.

## Project structure

| File or directory | Purpose |
| --- | --- |
| `config.py` | Simulation constants, controller settings, scenarios, strategies, fixed topology and flows |
| `topology.py` | Builds the directed NetworkX graph, link table, path costs and fixed node positions |
| `traffic.py` | Produces deterministic ramp and burst traffic for a seed |
| `simulator.py` | Fluid link capacity, finite queues, drops, delivery and delay |
| `forecaster.py` | Last-value, EWMA and linear-trend predictors |
| `strategies.py` | Static, ECMP, reactive and predictive path selection |
| `controller.py` | Monitoring, forecasting, path computation, delayed installation and forecast error tracking |
| `metrics.py` | Run-level metrics |
| `experiments.py` | Main experiment grid, saved time series and graphs 1–6 |
| `stress_experiment.py` | Load and control-interval sensitivity experiment and graph 7 |
| `topology_lab.py` | Deterministic random network generation and temporary topology configuration |
| `topology_study.py` | Predeclared confirmatory study across 30 generated topologies |
| `topology_study_graphs.py` | Graphs 8–9 from the topology study summary |
| `sim_service.py` | Dashboard simulation, scoreboards, paired comparisons and labels |
| `dashboard.py` | Streamlit simulator and experiment-results pages |
| `pages/1_Topology_Lab.py` | Interactive random-topology simulator page |
| `tests/` | Acceptance tests and Topology Lab tests |
| `results/` | Experiment CSVs, saved per-step traces and graph images |

The dependencies are listed in `requirements.txt`: NumPy, pandas, NetworkX, Matplotlib, Plotly, Streamlit and pytest. Versions are not pinned; record the Python and package versions used for a submitted reproduction.

## Network model

### Fixed network

The main experiment uses a directed 10-node, 11-link topology. Only forward source-to-destination links are modeled.

```text
                 +--> R2 --+
   S1 --+        |         |        +--> D1
        +--> R1 -+--> R3 --+--> R5 -+
   S2 --+        |         |        +--> D2
                 +--> R4 --> R6 --+
```

| Directed link | Capacity (Mbps) | Propagation delay (ms) | Buffer (Mbit) |
| --- | ---: | ---: | ---: |
| S1 → R1 | 100 | 1 | 20 |
| S2 → R1 | 100 | 1 | 20 |
| R1 → R2 | 50 | 5 | 10 |
| R1 → R3 | 50 | 5 | 10 |
| R1 → R4 | 50 | 5 | 10 |
| R2 → R5 | 50 | 5 | 10 |
| R3 → R5 | 50 | 5 | 10 |
| R4 → R6 | 40 | 5 | 8 |
| R6 → R5 | 40 | 5 | 8 |
| R5 → D1 | 100 | 1 | 20 |
| R5 → D2 | 100 | 1 | 20 |

Each buffer stores 0.2 seconds of link capacity: `buffer = 0.2 × capacity`. The OSPF-style static edge cost is `reference bandwidth / link capacity`, with a 100 Mbps reference. Thus 100 Mbps, 50 Mbps and 40 Mbps links cost 1, 2 and 2.5, respectively. The R1–R2 and R1–R3 routes have equal cost; the R1–R4–R6 route is longer but provides another path.

### Fluid simulation step

One simulation step represents one second. A flow is a rate in Mbps, so its offered volume during a step is numerically Mbit. For each link, with capacity `c`, buffer `B`, starting queue `q`, and offered load `a`:

```text
served = min(c, q + a)
q_after = min(B, q + a - served)
dropped = q + a - served - q_after
link_loss_ratio = dropped / a                 (zero if a = 0)
utilization rho = a / c
```

The simulator calculates a flow's delivery ratio as the product of `(1 - link_loss_ratio)` across its path. Delivered rate is offered rate times this ratio. Path delay is the sum of each link's propagation delay plus queueing delay `1000 × q_after / c` milliseconds.

Step order: generate offered rates; send flows on their installed paths; update every link's queue, served volume and drops; calculate delivery and delay; record metrics; then let the controller observe link state and select paths for a future step. It is a fluid flow-level model, not packet-level simulation.

## Traffic model

Six synthetic flows use the following endpoints, peak rates and nominal start times. Their peak rates are multiplied by the selected scenario load scale.

| Flow | Source → destination | Peak (Mbps) | Start (s) |
| --- | --- | ---: | ---: |
| F1 | S1 → D1 | 30 | 10 |
| F2 | S1 → D2 | 25 | 40 |
| F3 | S2 → D1 | 35 | 20 |
| F4 | S2 → D2 | 20 | 70 |
| F5 | S1 → D1 | 15 | 100 |
| F6 | S2 → D1 | 10 | 130 |

The ramp family repeats a 70-second cycle: ramp from 10% of peak to peak over 10 seconds, hold for 30 seconds, ramp down over 10 seconds, then remain at 10% for 20 seconds. Each flow's start time receives uniform ±5-second jitter; independent rate noise has a normal distribution with standard deviation 0.03 of the rate. A seed fixes both.

The burst family starts at 10% after its start time, then jumps without warning to 100% for a random 15–30 seconds. Bursts recur after random idle periods of 15–45 seconds. This deliberately removes the ramp signal a trend predictor could use.

| Scenario | Family | Load scale |
| --- | --- | ---: |
| light | ramp | 0.25 |
| medium | ramp | 0.50 |
| heavy | ramp | 0.80 |
| burst_medium | burst | 0.50 |
| burst_heavy | burst | 0.80 |

Runs last 300 one-second steps. The dashboard also permits custom load scales for interactive demonstrations.

## Routing strategies

- **Static shortest path:** selects the minimum OSPF-style cost path once and never changes it.
- **ECMP:** assigns flows across equal-cost shortest paths deterministically. It does not react to changing load.
- **Reactive:** recalculates paths from measured utilization at controller decision times.
- **Predictive:** estimates future flow rates with a forecaster, projects them onto current paths, and routes using that projected load.

Reactive and predictive share the same adaptive path-selection logic and settings. Flows are considered in descending rate order. For each flow, its load is removed from the estimated current path, candidate path costs are calculated, and its load is added back on the selected path. This allows subsequent flows to account for earlier decisions in that controller pass.

Adaptive link weight is `1 + ALPHA × clip(estimated utilization, 0, 2)^2`, with `ALPHA = 8`. The selected path is installed only when its cost is at most `THETA × current-path cost`. The configured `THETA = 0.8` requires the new path to be at least 20% cheaper. Flows below 10% of the bottleneck capacity of their current path are skipped (`MIN_FLOW_SHARE = 0.10`). Both controls are shared by reactive and predictive. The optional per-flow hold-down is disabled (`HOLD_STEPS = 0`).

## Controller and forecasting

The controller follows an SDN-style Monitor → Forecaster → Path computer → Installer structure. It has a global view of modeled link/flow state. It does not see future traffic. New paths become active after the install delay.

Two predefined controller profiles are used in the experiment grid:

| Profile | Decision interval | Install delay | Interpretation |
| --- | ---: | ---: | --- |
| Instant | 1 s | 0 s | Idealized baseline |
| Realistic | 5 s | 2 s | Periodic statistics polling and rule installation delay |

The dashboard also offers a 3-second decision interval and 1-second install delay. Forecast horizon `H = 3` steps; history window `W = 6` samples; EWMA smoothing `ALPHA_E = 0.5`. Forecasts are clipped to `[0, 2]` for utilization and to nonnegative values for flow rates.

Three forecasters run on the observed history:

1. **Last value:** predicts the latest sample.
2. **EWMA:** updates a smoothed value with alpha 0.5 and predicts that value.
3. **Linear trend:** fits a least-squares line to up to six samples and extrapolates three steps ahead.

With fewer than three samples, the predictors use the latest sample. Predictive routing uses per-flow rate forecasts (`FORECAST_LEVEL = "flow"`) and converts them to link utilization along the currently installed paths. A link-level mode remains available in the dashboard as a comparison. After a reroute is installed, histories for affected links are reset because the routing change itself can create a load jump that would otherwise be mistaken for a traffic trend.

## Metrics

The experiment runner reports metrics per run; summary tables generally show means and standard deviations across seeds.

| Metric | Definition | Preferred direction |
| --- | --- | --- |
| Throughput (Mbps) | Mean delivered rate across the run | Higher |
| Loss (%) | `100 × (1 - total delivered / total offered)` | Lower |
| Average delay (ms) | Delivered-traffic-weighted mean flow path delay | Lower |
| Jitter (ms) | Population standard deviation of per-step average delay | Lower |
| Congested link-steps | Count of link/step pairs with offered utilization above 1 | Lower |
| Load balance | Mean Jain index across active steps on the three core links R1→R2, R1→R3, R1→R4 | Higher; maximum 1 |
| Reroutes | Number of flow path changes | Lower operational cost |
| Forecast MAE | Mean absolute forecast error; per-flow rate error is in Mbps, link-load error is in utilization ratio | Lower |

Jain's fairness index for values `x` is `(sum(x))² / (n × sum(x²))`. Load balance is undefined for a step with no core-link load; such steps are excluded from its mean. Forecast MAE is diagnostic and does not itself measure routing quality.

## Experiments and reproducibility

### Main grid and ablation

`experiments.py` runs both controller profiles over the five scenarios, four strategies and ten seeds (0–9), plus a forecaster ablation for predictive routing with last-value and EWMA forecasters on medium, heavy and burst-heavy scenarios under the realistic profile. The principal comparison uses the linear forecaster for predictive routing. Each strategy sees identical traffic for a given scenario, profile and seed.

Outputs include `results/summary.csv`, saved step traces in `results/timeseries/`, and graphs 1–6. These are generated by `python3 experiments.py`. The graph set includes summary performance, link utilization over time, link forecast versus actual, load balance and reroutes, flow-rate forecast MAE, and instant-versus-realistic comparisons.

### Sensitivity experiment

`stress_experiment.py` compares load levels and controller intervals/delays, including higher offered load (1.1×) and predictive link-level forecasting as a comparison. It writes `stress_summary.csv`, `stress_table.csv`, and graph 7. Read its table for the exact tested combinations and per-seed paired outcomes.

### Multi-topology generalization study

`topology_study.py` is the confirmatory evaluation of whether the main result generalizes beyond the hand-designed topology. The protocol and configuration are fixed in the script:

- 30 generated topologies, seeds 1000–1029, each with nine routers.
- Connected Watts–Strogatz router graphs (`k = 4`, rewiring probability `p = 0.4`); capacities sampled from `[40, 50, 50, 100]` Mbps and delays from `[3, 5, 8]` ms.
- Two source and two destination hosts attach to four distinct routers; six flows are generated per topology.
- Five traffic seeds (200–204), ramp and burst families, load scale 1.0.
- Four strategies and instant plus realistic control profiles; predictive uses the linear forecaster with the fixed flow-forecast configuration.
- 2,400 runs total. The realistic controller is the primary profile.
- Five traffic seeds are averaged within each topology before inference. The topology (n=30), not each traffic run, is the analysis unit.

The summary reports paired differences `reactive − predictive` (positive favors predictive on lower-is-better metrics), a 95% bootstrap confidence interval over topologies, a two-sided sign test, better/worse/tied topology counts, and the share of networks without meaningful loss. Ties for better/worse counts use an absolute difference below 0.01. Static-loss tertiles and path-count correlations are exploratory and should be labeled as such. There is no requirement that predictive routing win; report the observed result, including uncertainty and reroute cost.

Outputs: `topology_study.csv`, `topology_study_table.csv`, `topology_study_exploratory.csv`, `graph8_topology_paired_differences.png` and `graph9_topology_win_tie_loss.png`. The two graph files are generated by `topology_study_graphs.py` after the study.

## Topology Lab and generalization study

The Streamlit **Topology Lab** page creates a deterministic random topology from a seed and lets the user choose 6–10 routers, traffic family, load and controller profile. It displays a network view, path and traffic details, a time slider for one seeded run, and a scoreboard averaged over ten traffic seeds. The Topology Lab is an interactive demonstration; conclusions about generalization come from the fixed study protocol above, not from selecting a favorable individual network.

`topology_lab.py` provides `make_random_topology(seed, n_routers)` and a `use_topology(topo)` context manager. The latter temporarily replaces the configured links, flows and core links and restores them even if the run raises an exception. Router counts are limited to 6–10 because path enumeration considers simple paths.

## Dashboard

Launch with `streamlit run dashboard.py`.

- **Simulator page:** choose traffic family and load, seed, forecaster, horizon, controller speed, forecast mode and adaptive-routing controls. Compare the four strategies on the same trace, inspect a topology diagram and flow paths over time, and view metric scoreboards, per-seed comparisons and loss by link.
- **Experiment results page:** reads saved experiment CSVs; displays main-grid and sensitivity tables, forecaster ablation, graphs and the generalization study with paired differences, confidence intervals, sign-test outcomes, better/tie/worse counts and exploratory results.
- **Topology Lab page:** opened as the separate Streamlit multipage entry under `pages/`; generates and simulates a random network.

The dashboard reads results from `results/`. Run the relevant experiment scripts first when those files are absent or stale. Dashboard simulations are fluid model replays, not live network traffic.

## Results and interpretation

See the CSV outputs and dashboard for the complete numbers. Across the hand-designed topology, adaptive routing substantially reduces congestion and loss relative to static shortest path and ECMP when those strategies overload a path. Predictive routing's advantage over reactive routing is smaller and depends on the traffic and operating point. The topology study measures that paired difference across diverse networks.

Sudden bursts provide little advance signal. In the existing fixed-topology evaluation, reactive and predictive results are close for burst loss and delay, while predictive routing uses more reroutes. Under gradual ramps and overload, predictive routing can improve delay, loss, jitter or congested link-steps, but it may also reroute more often. Report confidence intervals and topology-level variation rather than presenting an overall claim that predictive always wins.

The main grid uses seeds 0–9, which were also examined during development and tuning; they are not a clean untouched holdout. The separately predeclared random-topology study is the confirmatory generalization analysis. Its source protocol, outputs and unit of analysis should accompany claims based on it.

## Tests

Run the acceptance and topology tests with:

```bash
pytest -q
```

The suite covers conservation, light-load loss, same-seed traffic, static/ECMP behavior, sustained overload, linear forecasting, Jain index, heavy-load sanity, burst generation, controller timing and random-topology behavior. Tests check the simulator model; they do not validate real network equipment or prove that predictive routing wins every scenario.

## Known deviations from the project specification

- The specification gives `THETA = 0.9`; the implemented shared adaptive-routing threshold is `0.8` (requires a 20% cheaper path).
- A shared `MIN_FLOW_SHARE = 0.10` filter avoids rerouting flows that contribute little load.
- Predictive routing forecasts per-flow rates and projects them onto paths, in addition to retaining link-level forecasting as a selectable comparison.
- Forecast history on affected links resets after installed reroutes to avoid learning from a load change caused by the controller itself.
- Controller decision intervals and installation delays model control-plane timing; the specification's base loop is one decision per second with immediate installation.
- Burst traffic, multi-topology evaluation, and the interactive Topology Lab extend the original fixed-topology ramp experiment.
- The steady-overload acceptance test uses a one-link setup. On a multi-link path, the fluid model does not reduce downstream offered load after upstream drops, as described under limitations.

These are implementation choices to disclose in the report, not hidden details.

## Limitations

- This is a Python simulation, not a Mininet/Ryu deployment, real OpenFlow implementation or hardware measurement.
- The network model is fluid and flow-level, with one-second steps; packets, packet reordering, protocol overhead and a complete TCP stack are absent.
- Offered traffic is open-loop. Senders do not reduce their rates in response to loss.
- A downstream link receives the full offered flow rate even if some of that traffic was dropped upstream, so downstream load can be overestimated under congestion.
- Path changes take effect after the modeled delay without transient packet loss, reordering or rule-installation failure.
- Flows are indivisible and cannot be split across paths.
- The six main flows and hand-designed topology are synthetic. The random topology study broadens structural coverage but does not replace validation against real traffic or production networks.
- The main-grid parameters were tuned during development. The separate topology-study protocol fixes parameters before its evaluation and is the stronger generalization evidence.
- No forecaster is expected to anticipate an unannounced burst; forecasting results depend on the traffic pattern and available history.

## Course mapping and deliverables

- **Unit 1:** topology, link capacity, throughput, delay, queueing and loss.
- **Unit 2:** shortest-path routing, OSPF-style costs, ECMP and congestion-aware path selection.
- **Unit 3:** SDN control/data-plane separation represented by a central monitor, forecaster, path computer and installer.
- **CO3:** network parameters and forwarding paths are configured in Python; no vendor router CLI is used.
- **CO4:** not implemented; bursty traffic can be discussed as a possible IoT-style workload, but this is not an IoT implementation.

Project submission deliverables are: this code repository and README, the live dashboard demo, result tables and graphs, a written report, and presentation slides. Confirm with the course faculty that a Python-based simulator is acceptable for the course project.
