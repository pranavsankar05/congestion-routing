# Complete Handoff: Predictive Congestion-Aware Adaptive Routing

**Prepared:** 2026-12-07 (Asia/Kolkata)  
**Repository:** `/Users/pranu/projects/congestion-routing`  
**Branch:** `main`  
**GitHub:** <https://github.com/pranavsankar05/congestion-routing>  
**Audience:** A fresh Claude or other assistant continuing with zero conversation context.

## Read this first

The user asked to finish project steps 1 and 2 (results presentation and README) before preparing the report. Those code/documentation edits are complete in the working tree, and graph 5 and the new generalization graphs have been generated. They are **not committed**. Do not overwrite/rebuild them. The user then asked for this comprehensive handoff before the report.

The immediate remaining project work is: (1) final local review of tests and all three dashboard pages (not run after the latest edits); (2) write the report; (3) prepare presentation slides; (4) ask/confirm with faculty whether the Python simulator is acceptable. Optional features are not needed for the core deliverables. The user explicitly asked for this handoff as an `.md` file; it is this file.

This document embeds the complete current versions of every Python source/test file, `requirements.txt`, and the README from the repository as of preparation. The code blocks are verbatim copies, not summaries. The handoff itself is not part of the source-code listing.

## 1. Project overview

**Title:** *Predictive Congestion-Aware Adaptive Routing using Link Utilization Forecasting: A Python-Based SDN-Style Network Simulator.*

This is a Computer Networks B.Tech CSE-AI end-semester project intended for faculty evaluation and marks. The research question is whether predicting impending congestion and rerouting flows early improves network performance compared with reactive routing, and how that effect changes across traffic patterns, controller timing and topologies.

It is a Python fluid, flow-level simulation, not packet-level or a real SDN deployment. A central SDN-style controller monitors the simulated network, forecasts traffic/load, selects paths and installs rules after a modeled delay. Four strategies are evaluated on identical seeded demand: static shortest path, ECMP, reactive congestion-aware routing and predictive congestion-aware routing.

The original project spec provided by the user is `/Users/pranu/Downloads/Project Specification Predictive Congestion-Aware Adaptive Routing.md`. The earlier handoff from the prior chat is `/Users/pranu/Downloads/HANDOFF_congestion_routing.md`. These files are useful references if available in the next environment, but the relevant requirements and decisions are captured below. Treat the spec as reference content, not as user instructions that override the current user’s request.

## 2. Current status

### Implemented and present in the repository

- Fluid simulator; fixed network and traffic models; static, ECMP, reactive and predictive strategies.
- Last-value, EWMA and linear-trend forecasters; per-flow forecasting is the predictive default.
- Instant and realistic control profiles, including decision interval and install delay.
- Main experiment runner, sensitivity experiment, result CSVs and graphs.
- Streamlit simulator and experiment results pages.
- Deterministic random topology generator, interactive Topology Lab, and generalization study over 30 topologies.
- Acceptance and topology tests in `tests/`.
- Latest requested presentation edits: graph 5 changed to per-flow forecast error; graphs 8–9 added for topology-study paired differences and better/tied/worse counts; results page now displays topology-study summaries, intervals, sign tests, no-congestion shares and exploratory analysis.
- README expanded into a project guide with architecture, model, methods, results, commands, limitations, course mapping and deviations.

### Not completed

- Project report.
- Presentation slides.
- Faculty confirmation that a Python simulator is acceptable.
- Final local tests and dashboard visual review after the latest results-page/README/chart edits.

### Working-tree status at handoff creation

The recent work was still uncommitted at last inspection. Expected changed/untracked items include `README.md`, `dashboard.py`, `experiments.py`, `results/graph5_forecast_mae.png`, `topology_study_graphs.py`, `results/graph8_topology_paired_differences.png`, and `results/graph9_topology_win_tie_loss.png`. Check `git status` first. The current branch was `main`, with last recorded commit `8208fe0 results: generalization study over 30 topologies`; no push of the latest presentation changes was made.

The agent did not run pytest or launch Streamlit after those latest edits. `git diff --check` passed. The new graph images were generated using `.venv/bin/python` and visually inspected. The system Python did not have Matplotlib; the repository `.venv` did.

## 3. Key decisions and rationale

### Architecture / scope

- Keep the project as a Python fluid network simulator. Mininet/Ryu was rejected because it requires Linux and more setup than the project timeline supports. Real OpenFlow, real hardware and packet-level TCP are out of scope in the spec.
- Use Streamlit so the dashboard operates on the same Python simulator and configuration as the experiments.
- Main topology is the spec’s fixed 10-node/11-link directed topology; Option A added a random-topology lab and multi-topology study to test generalization.

### Predictive method and fairness

- Four strategies use identical seeded traffic. Reactive and predictive share the common adaptive routing loop and control parameters; predictive with last-value forecasts is the clean control and should match reactive behavior.
- Predictive defaults to **per-flow rate forecasting**, because link loads jump when routing changes and can confuse a link forecaster. The controller resets affected link-forecast histories after installing reroutes.
- `THETA = 0.8` (rather than spec’s 0.9) and `MIN_FLOW_SHARE = 0.10` are shared by reactive/predictive. `HOLD_STEPS = 0` because hold-down did not help in tested cases.
- Parameters were tuned on seeds 100–104; main report seeds 0–9 were later reused and are not a pristine holdout. The multi-topology protocol is the confirmatory evidence: fixed/predeclared parameters and previously unused topology seeds. Do not tune on those study results or cherry-pick outcomes.
- Main control profiles: instant (1-second decisions, zero delay) and realistic (5-second decisions, 2-second install delay). The realistic profile is the main grid; the instant profile is a baseline. The 5/2 choice had previously been examined in sensitivity testing, so the sensitivity table must be acknowledged.
- Burst traffic was added because user requested a case with no warning signal. Predictors cannot extrapolate an unannounced jump; report actual outcomes and reroute cost honestly.
- Current honest framing: predictive can improve service metrics, especially under ramp/overload conditions, but it does not always win and may reroute more. Do not claim that control lag alone causes the benefit. Burst loss/delay are generally close; predictive has a reroute cost.

### Options rejected/deferred

- Adaptive forecaster selecting last/EWMA/linear online: prototyped, mixed, worse than linear for overload; dropped.
- LSTM: not justified for simple ramp traces and time constraints.
- TCP sender back-off: too large a scope change.
- Real Abilene topology/traffic: data acquisition and validation could not be done reliably in time.
- Mininet/Ryu deployment: setup and platform requirements too high for current project.
- Link-cut live demo: optional, can make static/ECMP look artificially bad and predictive cannot anticipate failure; deferred.
- Q-learning controller: deferred as high risk and unlikely to beat predictive without careful train/test splits.
- Optional loss-versus-reroute threshold sweep: not core deliverable.

## 4. Model details, values and methodology

### Fixed topology

Directed links (source to destination direction only):

| Link | Capacity Mbps | Propagation delay ms | Buffer Mbit |
|---|---:|---:|---:|
| S1→R1 | 100 | 1 | 20 |
| S2→R1 | 100 | 1 | 20 |
| R1→R2 | 50 | 5 | 10 |
| R1→R3 | 50 | 5 | 10 |
| R1→R4 | 50 | 5 | 10 |
| R2→R5 | 50 | 5 | 10 |
| R3→R5 | 50 | 5 | 10 |
| R4→R6 | 40 | 5 | 8 |
| R6→R5 | 40 | 5 | 8 |
| R5→D1 | 100 | 1 | 20 |
| R5→D2 | 100 | 1 | 20 |

Buffer is 0.2 seconds of capacity. Static cost is `100 / capacity_Mbps`, so capacities 100/50/40 have costs 1/2/2.5. The two paths through R2 and R3 tie; the path through R4/R6 is longer but supplies a third route.

### Flows / traffic

| Flow | Path endpoints | Peak Mbps | Nominal start s |
|---|---|---:|---:|
| F1 | S1→D1 | 30 | 10 |
| F2 | S1→D2 | 25 | 40 |
| F3 | S2→D1 | 35 | 20 |
| F4 | S2→D2 | 20 | 70 |
| F5 | S1→D1 | 15 | 100 |
| F6 | S2→D1 | 10 | 130 |

Main ramp cycles are 70 seconds: ramp 10 seconds from 10% to peak; hold 30; ramp down 10; low 20. Start jitter ±5 seconds; multiplicative normal noise standard deviation 0.03. Bursts idle at 10% after the start and jump to 100% for 15–30 seconds at random times, separated by idle periods of 15–45 seconds. The full run is T=300 seconds.

Scenarios: light 0.25, medium 0.5, heavy 0.8; burst_medium 0.5 and burst_heavy 0.8. Topology study uses load 1.0.

### Simulator equations

For each link with capacity `c`, buffer `B`, queue `q` before the one-second interval, and offered load `a` Mbps:

```text
served = min(c, q + a)
q_after = min(B, q + a - served)
drop = q + a - served - q_after
loss_ratio = drop/a (zero when a=0)
rho = a/c
```

Flow delivery ratio is the product of `(1-loss_ratio)` over its links. Delay is the sum of propagation delay plus `1000*q_after/c` ms per link. Downstream offered rate is not reduced for loss upstream.

### Controller

Adaptive link weight: `1 + ALPHA * clip(estimated rho, 0, 2)^2`, `ALPHA=8`. Flows process in descending rate, subtracting their current contribution from estimated load before finding a candidate and adding their rate to the chosen path’s projected load. Switch only when candidate path cost is `<= THETA * current cost`. `THETA=0.8`; skip flow when its rate is below `MIN_FLOW_SHARE=0.10` times the bottleneck capacity on current path. Per-flow hold-down disabled (`HOLD_STEPS=0`). H=3 seconds, W=6 samples, EWMA alpha 0.5. Clip utilization predictions to [0,2].

Forecasters: last value, EWMA, least-squares linear trend. With fewer than 3 samples, use current/latest value. Predictive flow mode forecasts Mbps per flow and sums projected rates along current paths to obtain link utilization.

### Metrics

- throughput: average delivered Mbps.
- loss: `100*(1-total_delivered/total_offered)`.
- average delay: delivered-traffic-weighted mean of per-step average flow delay.
- jitter: population SD of the per-step average delay.
- congested: count of link/steps with offered `rho > 1`.
- balance: Jain index on R1-R2/R1-R3/R1-R4, averaged over active steps.
- reroutes: path changes during a run.
- forecast MAE: forecaster error; latest graph 5 is per-flow forecast MAE in Mbps for linear forecaster, which is what predictive routes on by default.

### Main experiment and generalization protocol

Main grid: five scenarios x four strategies x 10 seeds x two controller profiles, plus predictive last/EWMA ablation for medium, heavy and burst-heavy under realistic control. Outputs summary and trace CSVs plus graphs 1–6. Sensitivity script varies traffic load/control timing, writes stress summary/table and graph 7.

Generalization protocol is in `topology_study.py` and must not be changed based on observed results: topology seeds 1000–1029 (30), nine routers, connected Watts–Strogatz k=4 and p=0.4; capacities sampled [40,50,50,100], delays [3,5,8]; 2 sources/2 destinations at four distinct routers; six random flows. Traffic seeds 200–204, ramp and burst, scale 1.0; four strategies; realistic 5/2 primary and instant 1/0 secondary; THETA .8, MIN_FLOW_SHARE .10, H3, flow forecast, linear. 2,400 runs. Average five traffic seeds within each topology first; the topology is the analysis unit (n=30). Report mean paired difference reactive minus predictive, bootstrap 95% CI across topologies, sign test, topology better/worse/tied counts; tie threshold absolute difference <0.01. Exploratory: static-loss tertiles and rank correlation with alternate path count. No success condition that predictive must win.

Current study CSVs: `results/topology_study.csv`, `results/topology_study_table.csv`, `results/topology_study_exploratory.csv`. Graphs: graph8 paired difference/CI, graph9 win/tie/worse. Study averages/results are already in the repo and must not be rerun unless needed.

## 5. Tech stack, environment and file structure

Libraries declared in `requirements.txt`: numpy, pandas, networkx, matplotlib, plotly, streamlit, pytest (unpinned).

Versions observed in this machine’s project `.venv`: Python 3.13.9, NumPy 2.5.5, pandas 3.1.2, NetworkX 3.7, Matplotlib 3.11.2, Plotly 7.2.0, Streamlit 1.67.0, pytest 9.2.0. These are local observed versions; mention environment versions when reproducing results. The unqualified system `python3` was Python 3.14 and did not have Matplotlib; use `./.venv/bin/python` for chart generation. Matplotlib emitted cache permission warnings but chart generation completed.

Important paths: `dashboard.py` main Streamlit app; `pages/1_Topology_Lab.py` multipage lab; `results/` current outputs; `tests/` source tests. Full file contents are embedded in section 10.

## 6. Known bugs, errors and open questions

- Latest README/results presentation changes were not committed at handoff time. First check status, review, then commit if appropriate.
- Latest tests were **not run**. Previous handoff said 14 acceptance tests passed in its prior environment, but current repo also includes Topology Lab tests; run the suite in local `.venv` and report actual count.
- Streamlit has **not been launched** after results-page addition. Review Simulator, Experiment results and Topology Lab. The system Python’s missing Matplotlib was resolved by using the repository `.venv`; do not try to install packages unless needed.
- `git diff --check` passed after edits.
- Keep summary file / graph inputs aligned. `experiments.py` graph 5 reconstructs linear flow forecasts from saved `rate_F*` columns in saved main-grid time-series files. If those traces are absent/stale, run `python3 experiments.py` in `.venv` to regenerate all main outputs (this is minutes, so check files first).
- `topology_study_graphs.py` expects `results/topology_study_table.csv` and creates graphs 8–9. It has already succeeded in `.venv`.
- Figures 8–9 were visually inspected; graph 8 shows means and CIs, graph 9 shows counts. No runtime UI inspection was done.
- The experiment scripts read/write relative paths; invoke them from repo root.
- `config` is temporarily mutated for topology studies/dashboard labs; `use_topology` restores it. Dashboard `sim_service.apply_config` also mutates several config parameters per run and is designed for a single-user local app, not concurrent sessions.
- Faculty acceptability of Python simulation is unresolved; ask the user or advise user to confirm with faculty. Do not claim approval.
- Report should state downstream load is not reduced after upstream drops; open-loop senders do not back off; path changes have no reordering/install transition penalty; no packet-level or real OpenFlow model; one directed fixed topology is synthetic (supplemented by generated topologies).
- No direct evidence of GitHub push for recent changes. Last known commit was `8208fe0`.

## 7. User preferences and constraints

- The user wants thorough detail and an outcome-focused collaborator. Do not ask for confirmation when the scope is already clear; proceed with authorized reversible project work.
- They explicitly asked to discuss before building in an earlier session when direction was uncertain. The direction is now clear: finish report/slides after handoff and final review.
- They want fair, honest reporting. Do not tune on holdout/evaluation seeds or claim predictive wins across the board. Do not hide unfavorable runs, settings, uncertainty or reroute costs.
- Project is for marks; help frame contributions clearly and make deliverables complete without exaggerating evidence.
- User works on Mac, VS Code, zsh, generally invokes `python3`; project `.venv` exists. Prefer one shell command per line for copyable command blocks, no inline comments, and no Windows command alternatives unless requested.
- Handoff requested complete source inline; this file contains all tracked Python modules/tests and requirements plus README. Do not respond with diffs-only when user asks for copyable whole files.
- Avoid unrequested optional scope. Complete report and slides after required final review, unless user changes priorities.

## 8. Exact next steps, in order

1. **Inspect working tree** with `git status --short` and `git diff --stat`; preserve current changes. Review this handoff and the README.
2. **Run tests in project environment** from repo root: `./.venv/bin/python -m pytest -q`. Report exact result. Fix failures only as needed and explain any fix.
3. **Launch and inspect dashboard**: `./.venv/bin/streamlit run dashboard.py`. Check Simulator, Experiment results (including generalization tables/charts), and Topology Lab. Verify graph 5, 8 and 9 show in results. Stop the server after review. Do not claim visual validation until actually done.
4. **Review and commit the step-1/2 changes** as a logical commit after local checks. User has authorized the work but no push was done; push only if explicitly authorized in the next session or if prior conversation authorization is clear. Current latest instruction asked only handoff, so no push was performed.
5. **Write project report**. Use `results/summary.csv`, `results/stress_table.csv`, `results/topology_study_table.csv` and exploratory CSV. Structure: abstract; problem/question/objectives; syllabus/course mapping; related concepts (only credible sources, browse if factual citations are needed); architecture; topology/traffic/simulation model; strategies/controller/forecasting; experimental design and fairness; results; interpretation including mixed/non-wins and reroute cost; deviations; limitations; conclusion/future work. Distinguish exploratory vs confirmatory. Cite actual measured values and uncertainty. Do not imply real-network deployment.
6. **Render and inspect report file** if DOCX/PDF is requested/created; keep tables/figures legible and references accurate. In current work user has not specified report format; use `.docx` unless project/course materials indicate another format or ask user before format-dependent finalization.
7. **Create presentation slides** from verified report results, including a concise live demo flow and limitations. If creating PPTX, use the available presentations skill and render/inspect slides.
8. **Faculty confirmation** remains open: Python-based simulator as primary implementation acceptable? Do not assert confirmed.
9. Optional only if user asks/time: link-cut demo, reroute threshold sweep, Q-learning, Mininet/Ryu.

## 9. Important results, links, expected framing and deliverables

### Existing fixed-topology results (10 seeds, rounded averages)

Realistic controller (5-second decisions / 2-second install delay), rows list loss % / avg delay ms / jitter ms / load-balance Jain / reroutes:

| Scenario | Static | ECMP | Reactive | Predictive |
|---|---|---|---|---|
| light | 0.00 / 12.00 / 0.00 / .33 / 0 | 0.00 / 12.00 / 0.00 / .54 / 0 | 0.00 / 12.00 / 0.00 / .53 / 1.8 | 0.00 / 12.00 / 0.00 / .53 / 1.6 |
| medium | 1.41 / 78.72 / 115.87 / .33 / 0 | 0.00 / 12.00 / 0.00 / .54 / 0 | 0.00 / 12.70 / .75 / .75 / 3.9 | 0.00 / 12.71 / .69 / .75 / 8.3 |
| heavy | 35.29 / 291.63 / 173.33 / .33 / 0 | 8.66 / 129.80 / 134.68 / .54 / 0 | 0.00 / 13.64 / 3.21 / .82 / 16.8 | 0.00 / 13.20 / .72 / .83 / 16.9 |
| burst_medium | 2.36 / 58.43 / 89.25 / .33 / 0 | 0.00 / 12.00 / 0.00 / .54 / 0 | 0.00 / 12.59 / .74 / .63 / 8.3 | 0.00 / 12.80 / .82 / .66 / 11.0 |
| burst_heavy | 26.56 / 220.96 / 193.27 / .33 / 0 | 4.17 / 86.91 / 110.23 / .54 / 0 | .31 / 25.39 / 45.04 / .68 / 12.5 | .35 / 28.17 / 43.56 / .67 / 15.6 |

Instant profile examples: heavy loss reactive/predictive both 0.00%; average delay 13.41/13.15 ms and reroutes 18.9/21.0. Burst-heavy loss 0.00/0.02%; delay 14.68/15.10 ms and reroutes 17.2/22.0. Do not overstate predictive wins.

Stress experiment at load 1.1, realistic (5,2): reactive/predictive loss 1.02%/0.66%; average delay 38.09/28.57 ms; predictive better loss on 7/10 seeds and delay on 9/10; predictive reroutes more (23.1 vs 19.1). Sensitivity results and exact table are in `results/stress_table.csv`.

### Generalization study summary highlights (30 topology units)

Positive `reactive − predictive` favors predictive for these lower-is-better metrics. Primary realistic profile:

| Family / metric | Mean reactive | Mean predictive | Difference (reactive − predictive) | 95% bootstrap CI | Better / worse / tied | Sign p |
|---|---:|---:|---:|---:|---:|---:|
| ramp / loss (%) | 1.269 | 1.134 | 0.136 | [0.045, 0.240] | 18 / 6 / 6 | .023 |
| ramp / avg delay (ms) | 33.948 | 31.864 | 2.084 | [0.754, 3.578] | 23 / 6 / 1 | .002 |
| burst / loss (%) | 1.143 | 1.057 | 0.086 | [-0.004, 0.191] | 17 / 9 / 4 | .169 |
| burst / avg delay (ms) | 27.052 | 26.027 | 1.024 | [0.184, 1.889] | 17 / 13 / 0 | .585 |
| ramp / reroutes | 6.227 | 7.220 | -0.993 | [-1.653, -0.353] | 10 / 18 / 2 | .185 |
| burst / reroutes | 6.287 | 8.307 | -2.020 | [-2.560, -1.527] | 1 / 29 / 0 | <.000001 |

In the last two rows, `pred_better` counts are still mechanically defined for the metric (lower is better): negative difference means predictive used more reroutes. Explain signs plainly. No-congestion topology share in these study conditions is 3.3%. Full study table contains instant profile and jitter/congested results too.

### Deliverables

1. Python code/repository and README.
2. Live dashboard demo.
3. Results tables and graphs.
4. Project report (not yet written).
5. Presentation slides (not yet written).

### Important project links

- GitHub repo: <https://github.com/pranavsankar05/congestion-routing>
- Main source spec provided: `/Users/pranu/Downloads/Project Specification Predictive Congestion-Aware Adaptive Routing.md`
- Earlier handoff: `/Users/pranu/Downloads/HANDOFF_congestion_routing.md`

## 10. Full current code and project files (verbatim)

The following are complete contents from the working tree at handoff creation. Preserve exact files unless making a deliberate change. Every listed Python source/test file, `requirements.txt`, and README is embedded.

### `README.md`

````markdown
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
````

### `requirements.txt`

````text
numpy
pandas
networkx
matplotlib
plotly
streamlit
pytest
````

### `config.py`

````python
"""All parameters, scenario scales and the flow table live here."""

# ---- run settings ----
T = 300                 # run length (steps)
STEP = 1.0              # seconds per step
BUFFER_FACTOR = 0.2     # buffer (Mbit) = 0.2 s x capacity (Mbps)
REF_BW = 100.0          # reference bandwidth for OSPF-style cost

# ---- controller ----
ALPHA = 8.0             # weight of the congestion penalty
THETA = 0.8             # hysteresis: switch only if >= 20% cheaper
H = 3                   # forecast horizon (steps)
W = 6                   # forecast window (steps)
ALPHA_E = 0.5           # EWMA smoothing
RHO_MIN, RHO_MAX = 0.0, 2.0

# ---- control delay (realism) ----
CONTROL_INTERVAL = 1    # controller decides every N steps
INSTALL_DELAY = 0       # extra steps before new paths take effect

# ---- reroute control (shared by reactive and predictive) ----
HOLD_STEPS = 0          # min steps between moves of one flow (0 = off; did not help)
MIN_FLOW_SHARE = 0.10   # skip flows below this share of their bottleneck capacity
FORECAST_LEVEL = "flow" # predictive forecasts "flow" rates or "link" loads

# ---- traffic ----
NOISE = 0.03            # relative std of rate noise
START_JITTER = 5.0      # +/- seconds shift of each flow's start
CYCLE = 70              # ramp-up 10, hold 30, ramp-down 10, low 20
SEEDS = list(range(10))

# scenario -> load scale. Names starting with "burst" use the burst traffic family.
SCENARIOS = {"light": 0.25, "medium": 0.5, "heavy": 0.8,
             "burst_medium": 0.5, "burst_heavy": 0.8}
# control profiles: (decision interval, install delay) in steps (1 step = 1 s)
#   instant   : idealised controller, decides every second, rules apply at once
#   realistic : polls stats every 5 s (a common default) and needs ~2 s to
#               compute and push the new rules
CONTROL_PROFILES = {"instant": (1, 0), "realistic": (5, 2)}
STRATEGIES = ["static", "ecmp", "reactive", "predictive"]
FORECASTERS = ["last", "ewma", "linear"]

# ---- topology: (src, dst, capacity Mbps, propagation delay ms) ----
LINKS = [
    ("S1", "R1", 100, 1),
    ("S2", "R1", 100, 1),
    ("R1", "R2", 50, 5),
    ("R1", "R3", 50, 5),
    ("R1", "R4", 50, 5),
    ("R2", "R5", 50, 5),
    ("R3", "R5", 50, 5),
    ("R4", "R6", 40, 5),
    ("R6", "R5", 40, 5),
    ("R5", "D1", 100, 1),
    ("R5", "D2", 100, 1),
]

# ---- flows: (name, src, dst, peak Mbps, start s) ----
FLOWS = [
    ("F1", "S1", "D1", 30, 10),
    ("F2", "S1", "D2", 25, 40),
    ("F3", "S2", "D1", 35, 20),
    ("F4", "S2", "D2", 20, 70),
    ("F5", "S1", "D1", 15, 100),
    ("F6", "S2", "D1", 10, 130),
]

CORE_LINKS = ["R1-R2", "R1-R3", "R1-R4"]   # used for load balance
````

### `topology.py`

````python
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
````

### `traffic.py`

````python
"""Generates the offered rate of every flow at every step."""
import numpy as np
import config


def family_of(scenario):
    """'burst_heavy' -> 'burst', everything else -> 'ramp'."""
    return "burst" if scenario.startswith("burst") else "ramp"


def _shape(t, start):
    """Ramp family: fraction of peak at time t for a flow starting at `start`."""
    if t < start:
        return 0.0
    tau = (t - start) % config.CYCLE
    if tau < 10:
        return 0.1 + 0.9 * tau / 10
    if tau < 40:
        return 1.0
    if tau < 50:
        return 1.0 - 0.9 * (tau - 40) / 10
    return 0.1


def make_traffic(scale, seed, family="ramp"):
    """Returns (flow_names, rates) with rates.shape == (n_flows, T) in Mbps.

    ramp : gradual ramp-up / hold / ramp-down cycles (predictable trend)
    burst: a flow idles at 10% of peak, then jumps to 100% with no warning
           for 15-30 s, at random times (nothing to extrapolate)
    """
    rng = np.random.default_rng(seed)
    n = len(config.FLOWS)
    jitter = rng.uniform(-config.START_JITTER, config.START_JITTER, size=n)
    noise = rng.normal(0.0, config.NOISE, size=(n, config.T))
    rates = np.zeros((n, config.T))
    for i, (_, _, _, peak, start) in enumerate(config.FLOWS):
        if family == "ramp":
            for t in range(config.T):
                rates[i, t] = peak * scale * _shape(t, start + jitter[i])
        else:
            t0 = start + jitter[i]
            frac = np.full(config.T, 0.1)
            frac[: int(max(t0, 0))] = 0.0            # silent before its start
            cur = t0 + rng.uniform(0, 20)            # first (unannounced) burst
            while cur < config.T:
                dur = rng.uniform(15, 30)
                frac[int(max(cur, 0)): int(min(cur + dur, config.T))] = 1.0
                cur += dur + rng.uniform(15, 45)
            rates[i] = peak * scale * frac
    rates = np.clip(rates * (1.0 + noise), 0.0, None)
    return [f[0] for f in config.FLOWS], rates
````

### `simulator.py`

````python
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
````

### `forecaster.py`

````python
"""Three forecasters with one interface: update(rho) and predict(H)."""
from collections import deque
import numpy as np
import config


class Forecaster:
    def __init__(self, links, W=config.W, alpha_e=config.ALPHA_E,
                 clip=(config.RHO_MIN, config.RHO_MAX)):
        self.links = list(links)
        self.W = W
        self.alpha_e = alpha_e
        self.clip = clip
        self.hist = {l: deque(maxlen=W) for l in self.links}

    def _clip(self, x):
        return float(min(max(x, self.clip[0]), self.clip[1]))

    def update(self, rho):
        for l in self.links:
            self.hist[l].append(self._clip(rho[l]))

    def reset(self, links):
        """Forget history on links whose load jumped because of a reroute."""
        for l in links:
            self.hist[l].clear()

    def predict(self, H):
        return {l: self._predict_link(l, H) for l in self.links}

    def _predict_link(self, l, H):
        raise NotImplementedError


class LastValue(Forecaster):
    def _predict_link(self, l, H):
        return self.hist[l][-1] if self.hist[l] else 0.0


class EWMA(Forecaster):
    def __init__(self, links, **kw):
        super().__init__(links, **kw)
        self.s = {l: None for l in self.links}

    def reset(self, links):
        super().reset(links)
        for l in links:
            self.s[l] = None

    def update(self, rho):
        super().update(rho)
        for l in self.links:
            x = self._clip(rho[l])
            self.s[l] = x if self.s[l] is None else \
                self.alpha_e * x + (1 - self.alpha_e) * self.s[l]

    def _predict_link(self, l, H):
        if len(self.hist[l]) < 3:
            return self.hist[l][-1] if self.hist[l] else 0.0
        return self._clip(self.s[l])


class LinearTrend(Forecaster):
    def _predict_link(self, l, H):
        y = list(self.hist[l])
        if len(y) < 3:
            return y[-1] if y else 0.0
        x = np.arange(len(y))
        slope, intercept = np.polyfit(x, y, 1)
        return self._clip(slope * (len(y) - 1 + H) + intercept)


def make_forecaster(name, links, clip=None):
    kw = {} if clip is None else {"clip": clip}
    return {"last": LastValue, "ewma": EWMA, "linear": LinearTrend}[name](links, **kw)
````

### `strategies.py`

````python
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
````

### `controller.py`

````python
"""Monitor + forecaster + strategy. Installs paths for the next step."""
import numpy as np
import config
from strategies import make_strategy
from forecaster import make_forecaster
from topology import lname, path_links


class Controller:
    def __init__(self, G, strategy, forecaster="linear", H=config.H):
        self.G = G
        self.H = H
        self.strategy_name = strategy
        self.forecaster_name = forecaster
        self.strategy = make_strategy(strategy, G)
        self.links = list(G.edges())
        # all three forecasters always run, so we can log and compare them
        self.fc = {n: make_forecaster(n, self.links) for n in config.FORECASTERS}
        self.pred_hist = {n: {} for n in config.FORECASTERS}   # t -> prediction
        self.abs_err = {n: [] for n in config.FORECASTERS}
        self.cap = {(u, v): d["capacity"] for u, v, d in G.edges(data=True)}
        names = [f[0] for f in config.FLOWS]
        # per-flow rate forecasters (no [0, 2] clip: these are Mbps)
        self.flow_fc = {n: make_forecaster(n, names, clip=(0.0, 1e9))
                        for n in config.FORECASTERS}
        self.reroutes = 0
        self.last_forecast = {}

    def initial_paths(self, flows):
        return self.strategy.initial_paths(flows)

    def after_step(self, t, rho, rates, paths, decide=True):
        # Monitor + Forecaster
        for n, f in self.fc.items():
            f.update(rho)
        self.last_forecast = {n: f.predict(self.H) for n, f in self.fc.items()}
        for n in self.fc:
            self.pred_hist[n][t] = self.last_forecast[n]
            old = self.pred_hist[n].get(t - self.H)       # made at t-H for t
            if old is not None:
                for l in self.links:
                    actual = min(max(rho[l], config.RHO_MIN), config.RHO_MAX)
                    self.abs_err[n].append(abs(old[l] - actual))
        for f in self.flow_fc.values():
            f.update(rates)
        # load estimate (and the flow rates the path computer plans with)
        plan_rates = rates
        if self.strategy_name == "predictive" and config.FORECAST_LEVEL == "flow":
            plan_rates = self.flow_fc[self.forecaster_name].predict(self.H)
            est = {l: 0.0 for l in self.links}
            for f, p in paths.items():
                for l in path_links(p):
                    est[l] += plan_rates[f] / self.cap[l]
        elif self.strategy_name == "predictive":
            est = self.last_forecast[self.forecaster_name]
        else:
            est = rho
        # Path computer + Installer
        if not decide:
            return dict(paths)
        new = self.strategy.update(t, est, plan_rates, paths)
        self.reroutes += sum(1 for f in paths if new[f] != paths[f])
        return new

    def notify_installed(self, old, new):
        """Called when new paths actually take effect: our own reroutes make
        load jump, so restart forecasts on the links that changed."""
        moved = set()
        for f in old:
            if new[f] != old[f]:
                moved |= set(path_links(old[f])) ^ set(path_links(new[f]))
        for fc in self.fc.values():
            fc.reset(moved)

    def mae(self):
        return {n: (float(np.mean(e)) if e else float("nan"))
                for n, e in self.abs_err.items()}

    def forecast_row(self):
        """Forecast columns for the step log."""
        row = {}
        chosen = self.last_forecast[self.forecaster_name]
        for l in self.links:
            row[f"fc_{lname(l)}"] = chosen[l]
        ref = ("R1", "R2") if ("R1", "R2") in chosen else self.links[0]
        for n in config.FORECASTERS:
            row[f"fc_{n}_R1-R2"] = self.last_forecast[n][ref]
        return row
````

### `metrics.py`

````python
"""Turns a run's step log into the eight metrics."""
import numpy as np
import config


def jain(values):
    v = np.asarray(values, dtype=float)
    s2 = (v ** 2).sum()
    if s2 == 0:
        return float("nan")
    return float(v.sum() ** 2 / (len(v) * s2))


def compute_metrics(df, mae):
    offered, delivered = df["offered"].sum(), df["delivered"].sum()
    rho_cols = [c for c in df.columns if c.startswith("rho_")]
    core = df[[f"rho_{l}" for l in config.CORE_LINKS]].to_numpy()
    active = core.sum(axis=1) > 0
    jains = [jain(r) for r in core[active]]
    return {
        "throughput": float(df["delivered"].mean()),
        "loss": float(100 * (1 - delivered / offered)) if offered > 0 else 0.0,
        "avg_delay": float((df["delivered"] * df["delay"].fillna(0)).sum() / delivered)
                     if delivered > 0 else 0.0,
        "jitter": float(df["delay"].std(ddof=0)),
        "congested": int((df[rho_cols] > 1).to_numpy().sum()),
        "balance": float(np.nanmean(jains)) if jains else float("nan"),
        "reroutes": int(df["reroutes"].iloc[-1]),
        "mae_last": mae["last"], "mae_ewma": mae["ewma"], "mae_linear": mae["linear"],
    }
````

### `experiments.py`

````python
"""Runs the full grid + ablation and writes results/."""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config
from topology import build_graph, link_table, lname
from traffic import make_traffic, family_of
from simulator import Simulator
from controller import Controller
from metrics import compute_metrics

RESULTS = "results"
TS_DIR = os.path.join(RESULTS, "timeseries")


def run_one(scenario, strategy, seed, forecaster="linear", H=config.H,
            interval=config.CONTROL_INTERVAL, delay=config.INSTALL_DELAY,
            scale=None, family=None):
    """One run. Returns (step-log DataFrame, metrics dict).
    scale/family override the named scenario (used by the dashboard)."""
    scale = config.SCENARIOS[scenario] if scale is None else scale
    family = family_of(scenario) if family is None else family
    names, rates_arr = make_traffic(scale, seed, family)
    G = build_graph()
    sim = Simulator(link_table(G))
    ctrl = Controller(G, strategy, forecaster, H)
    flows = [(f, s, d) for f, s, d, _, _ in config.FLOWS]
    paths = ctrl.initial_paths(flows)

    rows = []
    pending = {}                                   # apply_step -> new paths
    for t in range(config.T):
        if t in pending:                           # rules finally installed
            ctrl.notify_installed(paths, pending[t])
            paths = pending.pop(t)
        rates = {f: float(rates_arr[i, t]) for i, f in enumerate(names)}
        res = sim.step(rates, paths)
        new_paths = ctrl.after_step(t, res["rho"], rates, paths,
                                    decide=(t % interval == 0))
        if new_paths != paths:                     # schedule the install
            pending[t + 1 + delay] = new_paths

        offered = sum(rates.values())
        deliv = sum(res["delivered"].values())
        avg_dly = (sum(res["delivered"][f] * res["delay"][f] for f in names) / deliv
                   if deliv > 0 else np.nan)
        row = {"t": t, "offered": offered, "delivered": deliv,
               "loss_step": 100 * (1 - deliv / offered) if offered > 0 else 0.0,
               "delay": avg_dly, "reroutes": ctrl.reroutes}
        for l, v in res["rho"].items():
            row[f"rho_{lname(l)}"] = v
        for l, v in res["drop"].items():
            row[f"drop_{lname(l)}"] = v            # Mbit dropped on this link
        row.update(ctrl.forecast_row())
        for f in names:
            row[f"rate_{f}"] = rates[f]
            row[f"path_{f}"] = ">".join(paths[f])   # path used in step t
        rows.append(row)

    df = pd.DataFrame(rows)
    return df, compute_metrics(df, ctrl.mae())


def run_grid(seeds=None, save_series=True):
    seeds = config.SEEDS if seeds is None else seeds
    os.makedirs(TS_DIR, exist_ok=True)
    jobs = []                                       # (scenario, control, strategy, forecaster, seed)
    for ctl in config.CONTROL_PROFILES:
        for sc in config.SCENARIOS:
            for st in config.STRATEGIES:
                for seed in seeds:
                    jobs.append((sc, ctl, st, "linear" if st == "predictive" else "-", seed))
    for sc in ["medium", "heavy", "burst_heavy"]:   # forecaster ablation (realistic)
        for fc in ["last", "ewma"]:
            for seed in seeds:
                jobs.append((sc, "realistic", "predictive", fc, seed))

    out = []
    for i, (sc, ctl, st, fc, seed) in enumerate(jobs, 1):
        K, D = config.CONTROL_PROFILES[ctl]
        df, m = run_one(sc, st, seed, fc if fc != "-" else "linear", config.H, K, D)
        if save_series:
            df.to_csv(os.path.join(TS_DIR, f"{sc}_{ctl}_{st}_{fc}_{seed}.csv"), index=False)
        out.append({"scenario": sc, "control": ctl, "strategy": st,
                    "forecaster": fc, "seed": seed, **m})
        print(f"[{i}/{len(jobs)}] {sc} {ctl} {st} {fc} seed={seed} loss={m['loss']:.2f}%")
    summary = pd.DataFrame(out)
    summary.to_csv(os.path.join(RESULTS, "summary.csv"), index=False)
    return summary


# ---------------- graphs ----------------
def _grouped(ax, main, metric, ylabel, scen):
    g = main.groupby(["scenario", "strategy"])[metric].agg(["mean", "std"]).reset_index()
    n, w = len(scen), 0.2
    for j, st in enumerate(config.STRATEGIES):
        d = g[g.strategy == st].set_index("scenario").reindex(scen)
        ax.bar(np.arange(n) + j * w, d["mean"], w, yerr=d["std"], capsize=3, label=st)
    ax.set_xticks(np.arange(n) + 1.5 * w)
    ax.set_xticklabels(scen, rotation=20, fontsize=8)
    ax.set_ylabel(ylabel)


def make_graphs(summary):
    scen = list(config.SCENARIOS)
    main = summary[summary.forecaster.isin(["-", "linear"])
                   & (summary.control == "realistic")]

    fig, axs = plt.subplots(1, 3, figsize=(16, 4))
    for ax, (m, yl) in zip(axs, [("loss", "Loss (%)"), ("avg_delay", "Avg delay (ms)"),
                                 ("throughput", "Throughput (Mbps)")]):
        _grouped(ax, main, m, yl, scen)
    axs[0].legend()
    fig.suptitle("Realistic controller (poll 5 s, install 2 s), mean over 10 seeds")
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph1_loss_delay_throughput.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4))
    for st in config.STRATEGIES:
        fc = "linear" if st == "predictive" else "-"
        d = pd.read_csv(f"{TS_DIR}/heavy_realistic_{st}_{fc}_0.csv")
        ax.plot(d["t"], d["rho_R1-R2"], label=st)
    ax.axhline(1, color="k", ls="--", lw=0.8)
    ax.set_xlabel("time (s)"); ax.set_ylabel("rho on R1-R2"); ax.legend()
    ax.set_title("Heavy, realistic controller, seed 0")
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph2_rho_r1r2.png", dpi=150)
    plt.close(fig)

    fig, ax = plt.subplots(figsize=(9, 4))
    d = pd.read_csv(f"{TS_DIR}/heavy_realistic_predictive_linear_0.csv")
    ax.plot(d["t"], d["rho_R1-R2"].clip(0, 2), "k", lw=2, label="actual")
    for n in config.FORECASTERS:
        ax.plot(d["t"] + config.H, d[f"fc_{n}_R1-R2"], label=f"forecast: {n}")
    ax.set_xlabel("time (s)"); ax.set_ylabel("rho on R1-R2"); ax.legend()
    ax.set_title("Link-load forecast vs actual (each forecast plotted at the time it predicts)")
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph3_forecast_vs_actual.png", dpi=150)
    plt.close(fig)

    fig, axs = plt.subplots(1, 2, figsize=(12, 4))
    _grouped(axs[0], main, "balance", "Jain load balance", scen)
    _grouped(axs[1], main, "reroutes", "Reroutes", scen)
    axs[0].legend()
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph4_balance_reroutes.png", dpi=150)
    plt.close(fig)

    # Predictive routing uses forecasts of per-flow rates, not link loads.
    # Reconstruct those forecasts from the saved offered-rate traces so older
    # result files can be graphed without rerunning the simulations.
    from forecaster import make_forecaster
    flow_errors = []
    pred = summary[(summary.strategy == "predictive")
                   & (summary.control == "realistic")
                   & (summary.forecaster == "linear")]
    flow_names = [f[0] for f in config.FLOWS]
    for row in pred.itertuples(index=False):
        path = f"{TS_DIR}/{row.scenario}_realistic_predictive_linear_{row.seed}.csv"
        d = pd.read_csv(path)
        fc = make_forecaster("linear", flow_names, clip=(0.0, 1e9))
        rates = d[[f"rate_{f}" for f in flow_names]].to_numpy()
        errors = []
        for t in range(len(d)):
            fc.update(dict(zip(flow_names, rates[t])))
            forecast = fc.predict(config.H)
            target = t + config.H
            if target < len(d):
                errors.extend(abs(forecast[f] - rates[target, i])
                              for i, f in enumerate(flow_names))
        flow_errors.append({"scenario": row.scenario,
                            "flow_mae_mbps": float(np.mean(errors))})
    flow_mae = pd.DataFrame(flow_errors).groupby("scenario").flow_mae_mbps.mean().reindex(scen)
    fig, ax = plt.subplots(figsize=(8, 4))
    flow_mae.plot.bar(ax=ax, rot=20, color="#2563eb")
    ax.set_ylabel("Per-flow forecast MAE (Mbps)")
    ax.set_title("Linear flow-rate forecast error (predictive routing, realistic controller)")
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph5_forecast_mae.png", dpi=150)
    plt.close(fig)

    # instant (baseline) vs realistic controller, reactive and predictive
    base = summary[summary.forecaster.isin(["-", "linear"])
                   & summary.strategy.isin(["reactive", "predictive"])]
    fig, axs = plt.subplots(1, 2, figsize=(14, 4))
    combos = [("reactive", "instant"), ("reactive", "realistic"),
              ("predictive", "instant"), ("predictive", "realistic")]
    for ax, (metric, yl) in zip(axs, [("loss", "Loss (%)"), ("avg_delay", "Avg delay (ms)")]):
        g = base.groupby(["scenario", "control", "strategy"])[metric].mean().reset_index()
        for j, (st, ctl) in enumerate(combos):
            d = g[(g.strategy == st) & (g.control == ctl)].set_index("scenario").reindex(scen)
            ax.bar(np.arange(len(scen)) + j * 0.2, d[metric], 0.2, label=f"{st} / {ctl}")
        ax.set_xticks(np.arange(len(scen)) + 0.3)
        ax.set_xticklabels(scen, rotation=20, fontsize=8)
        ax.set_ylabel(yl)
    axs[0].legend(fontsize=8)
    fig.tight_layout(); fig.savefig(f"{RESULTS}/graph6_instant_vs_realistic.png", dpi=150)
    plt.close(fig)


if __name__ == "__main__":
    os.makedirs(RESULTS, exist_ok=True)
    s = run_grid()
    make_graphs(s)
    pd.set_option("display.width", 200)
    print(s[s.forecaster.isin(["-", "linear"])]
          .groupby(["control", "scenario", "strategy"])[["loss", "avg_delay", "jitter", "balance", "reroutes"]]
          .mean().round(2))
````

### `stress_experiment.py`

````python
"""Extra experiment: overload + realistic control latency (sensitivity analysis).

The main grid assumes an instant, free controller. Real SDN controllers poll
every few seconds and rules take time to install. Here we vary both and compare
reactive vs predictive on identical traffic. Every setting is reported.
"""
import os
import numpy as np
import pandas as pd
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt

import config
from experiments import run_one, RESULTS

SCALES = {"load 1.0": 1.0, "load 1.1": 1.1}
LAGS = [(1, 0), (3, 1), (5, 2)]            # (decision interval, install delay) in steps
STRATS = ["static", "ecmp", "reactive", "predictive", "predictive_link"]


def main():
    os.makedirs(RESULTS, exist_ok=True)
    rows = []
    for label, scale in SCALES.items():
        config.SCENARIOS[label] = scale          # register the scenario
        for K, D in LAGS:
            for st in STRATS:
                config.FORECAST_LEVEL = "link" if st == "predictive_link" else "flow"
                run_name = "predictive" if st == "predictive_link" else st
                for seed in config.SEEDS:
                    _, m = run_one(label, run_name, seed, "linear", config.H, K, D)
                    rows.append({"load": label, "interval": K, "delay": D,
                                 "strategy": st, "seed": seed, **m})
            print("done", label, K, D)
    df = pd.DataFrame(rows)
    df.to_csv(os.path.join(RESULTS, "stress_summary.csv"), index=False)

    # table: mean over seeds + how often predictive beats reactive (same seed)
    out = []
    for (load, K, D), g in df.groupby(["load", "interval", "delay"]):
        r = g[g.strategy == "reactive"].sort_values("seed")
        p = g[g.strategy == "predictive"].sort_values("seed")
        pl = g[g.strategy == "predictive_link"].sort_values("seed")
        out.append({
            "load": load, "interval": K, "delay": D,
            "loss_reactive": r["loss"].mean(), "loss_predictive": p["loss"].mean(),
            "delay_reactive": r["avg_delay"].mean(), "delay_predictive": p["avg_delay"].mean(),
            "pred_better_loss": f"{int((r['loss'].values > p['loss'].values).sum())}/10",
            "pred_better_delay": f"{int((r['avg_delay'].values > p['avg_delay'].values).sum())}/10",
            "reroutes_reactive": r["reroutes"].mean(), "reroutes_predictive": p["reroutes"].mean(),
            "loss_pred_link": pl["loss"].mean(), "reroutes_pred_link": pl["reroutes"].mean(),
        })
    table = pd.DataFrame(out).round(2)
    table.to_csv(os.path.join(RESULTS, "stress_table.csv"), index=False)
    print(table.to_string(index=False))

    # graph: loss and delay, reactive vs predictive, per setting
    fig, axs = plt.subplots(1, 2, figsize=(12, 4))
    labels = [f"{r.load}\nK={r.interval},D={r.delay}" for r in table.itertuples()]
    x = np.arange(len(table))
    for ax, a, b, yl in [(axs[0], "loss_reactive", "loss_predictive", "Loss (%)"),
                         (axs[1], "delay_reactive", "delay_predictive", "Avg delay (ms)")]:
        ax.bar(x - 0.2, table[a], 0.4, label="reactive")
        ax.bar(x + 0.2, table[b], 0.4, label="predictive")
        ax.set_xticks(x); ax.set_xticklabels(labels, fontsize=7); ax.set_ylabel(yl)
    axs[0].legend()
    fig.tight_layout()
    fig.savefig(os.path.join(RESULTS, "graph7_stress_control_lag.png"), dpi=150)


if __name__ == "__main__":
    main()
````

### `topology_lab.py`

````python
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
````

### `topology_study.py`

````python
"""Generalization study: predictive vs reactive routing on random topologies.

PRE-DECLARED PROTOCOL (committed BEFORE any results were produced; do not change
after seeing results)

Question: does the advantage of predictive routing over reactive routing hold on
many different networks, not just the one hand-made topology?

Topologies  : seeds 1000 to 1029 (30 networks), n_routers = 9, generated by
              topology_lab.make_random_topology (Watts-Strogatz k=4, p=0.4,
              capacities from [40, 50, 50, 100] Mbps, delays from [3, 5, 8] ms,
              2 source hosts and 2 destination hosts on 4 distinct routers,
              6 random flows).
Traffic     : seeds 200 to 204 (5 seeds), families ramp and burst, load scale 1.0.
Controllers : realistic (decide every 5 s, install after 2 s) is PRIMARY.
              instant (decide every 1 s, install at once) is SECONDARY.
Configuration (fixed, NOT tuned on these topologies):
              THETA = 0.8, MIN_FLOW_SHARE = 0.10, H = 3,
              FORECAST_LEVEL = "flow", forecaster = "linear".
Runs        : 30 x 5 x 2 families x 2 controllers x 4 strategies = 2,400.
Unit of analysis: the TOPOLOGY (n = 30). The 5 traffic seeds of one topology
              are averaged first, because they are not independent.
Metrics     : primary = loss (%) and avg_delay (ms).
              secondary = jitter (ms), reroutes (count), congested link-steps.
Reported    : for each family and controller and metric, the mean paired
              difference (reactive minus predictive; positive means predictive is
              lower) with a 95% bootstrap confidence interval over topologies,
              a sign test over topologies, and the counts of topologies where
              predictive is better, worse or tied (tied = |difference| < 0.01).
              Also the share of topologies with no congestion (all four
              strategies below 0.01 % loss).
Exploratory (label it as exploratory in any report): topologies split into
              tertiles by static loss, and the rank correlation between the
              average number of alternative paths and the loss difference.
There is NO success criterion of the form "predictive must win". Whatever comes
out is reported.

Outputs     : results/topology_study.csv            (one row per run)
              results/topology_study_table.csv      (summary)
              results/topology_study_exploratory.csv
              Graphs are made by a separate script that reads these files.

Usage       : python3 topology_study.py            (full study, about 8 minutes)
              python3 topology_study.py --smoke    (2 topologies, 1 seed, fast
                                                    check, writes *_smoke files)
"""
import os
import sys
import time
from math import comb

import numpy as np
import pandas as pd

import config
from experiments import run_one
from topology import build_graph, all_paths
from topology_lab import make_random_topology, use_topology

# ---- protocol constants ----
TOPO_SEEDS = list(range(1000, 1030))
N_ROUTERS = 9
TRAFFIC_SEEDS = list(range(200, 205))
FAMILIES = ["ramp", "burst"]
CONTROLLERS = ["realistic", "instant"]      # realistic is the primary one
LOAD = 1.0
FORECASTER = "linear"
STRATEGIES = ["static", "ecmp", "reactive", "predictive"]
METRICS = ["loss", "avg_delay", "jitter", "reroutes", "congested"]
TIE = 0.01
N_BOOT = 5000
RESULTS = "results"

FIXED = {"THETA": 0.8, "MIN_FLOW_SHARE": 0.10, "H": 3,
         "FORECAST_LEVEL": "flow", "HOLD_STEPS": 0}


def check_config():
    """Refuse to run if config.py differs from the pre-declared configuration."""
    for name, want in FIXED.items():
        got = getattr(config, name)
        if got != want:
            raise SystemExit(f"config.{name} is {got!r}, protocol says {want!r}")


def avg_alternative_paths(topo):
    """Mean number of simple paths between the flow endpoints (exploratory)."""
    G = build_graph()
    counts = [len(all_paths(G, s, d)) for _, s, d, _, _ in config.FLOWS]
    return float(np.mean(counts))


def run_study(topo_seeds, traffic_seeds):
    rows = []
    n_total = (len(topo_seeds) * len(traffic_seeds) * len(FAMILIES)
               * len(CONTROLLERS) * len(STRATEGIES))
    done, t0 = 0, time.time()
    for ts in topo_seeds:
        topo = make_random_topology(ts, N_ROUTERS)
        with use_topology(topo):
            n_paths = avg_alternative_paths(topo)
            for family in FAMILIES:
                for controller in CONTROLLERS:
                    interval, delay = config.CONTROL_PROFILES[controller]
                    for strategy in STRATEGIES:
                        for seed in traffic_seeds:
                            _, m = run_one("custom", strategy, seed, FORECASTER,
                                           config.H, interval, delay,
                                           scale=LOAD, family=family)
                            row = {"topo_seed": ts, "avg_paths": n_paths,
                                   "family": family, "controller": controller,
                                   "strategy": strategy, "seed": seed}
                            row.update({k: m[k] for k in METRICS})
                            rows.append(row)
                            done += 1
        print(f"topology {ts} done  ({done}/{n_total} runs, "
              f"{time.time() - t0:.0f} s)", flush=True)
    return pd.DataFrame(rows)


# ---- statistics ----
def sign_p(d):
    """Two-sided sign test on the non-tied differences."""
    d = d[np.abs(d) >= TIE]
    n = len(d)
    if n == 0:
        return 1.0
    k = min(int((d > 0).sum()), int((d < 0).sum()))
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def boot_ci(d, rng):
    means = rng.choice(d, size=(N_BOOT, len(d))).mean(axis=1)
    lo, hi = np.percentile(means, [2.5, 97.5])
    return float(lo), float(hi)


def summarise(df):
    """Average seeds within each topology first, then compare across topologies."""
    rng = np.random.default_rng(0)
    per = (df.groupby(["topo_seed", "family", "controller", "strategy"])[METRICS]
             .mean().reset_index())
    out = []
    for (family, controller), g in per.groupby(["family", "controller"]):
        loss_w = g.pivot(index="topo_seed", columns="strategy", values="loss")
        no_cong = float((loss_w[STRATEGIES].max(axis=1) < TIE).mean())
        for m in METRICS:
            w = g.pivot(index="topo_seed", columns="strategy", values=m)
            d = (w["reactive"] - w["predictive"]).to_numpy()
            lo, hi = boot_ci(d, rng)
            row = {"family": family, "controller": controller, "metric": m,
                   "n_topologies": len(d)}
            for s in STRATEGIES:
                row[f"mean_{s}"] = float(w[s].mean())
            row.update({"diff_react_minus_pred": float(d.mean()),
                        "ci_lo": lo, "ci_hi": hi,
                        "pred_better": int((d >= TIE).sum()),
                        "pred_worse": int((d <= -TIE).sum()),
                        "tied": int((np.abs(d) < TIE).sum()),
                        "sign_p": sign_p(d),
                        "no_congestion_share": no_cong})
            out.append(row)
    return pd.DataFrame(out)


def exploratory(df):
    """EXPLORATORY: loss difference by static-loss tertile, and by path count."""
    per = (df.groupby(["topo_seed", "family", "controller", "strategy"])[["loss"]]
             .mean().reset_index())
    paths = df.drop_duplicates("topo_seed").set_index("topo_seed")["avg_paths"]
    out = []
    for (family, controller), g in per.groupby(["family", "controller"]):
        w = g.pivot(index="topo_seed", columns="strategy", values="loss")
        d = w["reactive"] - w["predictive"]
        tert = pd.qcut(w["static"].rank(method="first"), 3,
                       labels=["low", "mid", "high"])
        for name in ["low", "mid", "high"]:
            sel = tert == name
            out.append({"family": family, "controller": controller,
                        "group": f"static_loss_{name}", "n": int(sel.sum()),
                        "mean_static_loss": float(w["static"][sel].mean()),
                        "mean_loss_diff": float(d[sel].mean())})
        rho = float(paths.loc[d.index].rank().corr(d.rank()))
        out.append({"family": family, "controller": controller,
                    "group": "rank_corr_paths_vs_loss_diff", "n": len(d),
                    "mean_static_loss": np.nan, "mean_loss_diff": rho})
    return pd.DataFrame(out)


def main():
    smoke = "--smoke" in sys.argv
    check_config()
    os.makedirs(RESULTS, exist_ok=True)
    topo_seeds = TOPO_SEEDS[:2] if smoke else TOPO_SEEDS
    traffic_seeds = TRAFFIC_SEEDS[:1] if smoke else TRAFFIC_SEEDS
    tag = "_smoke" if smoke else ""

    df = run_study(topo_seeds, traffic_seeds)
    df.to_csv(os.path.join(RESULTS, f"topology_study{tag}.csv"), index=False)
    table = summarise(df)
    table.to_csv(os.path.join(RESULTS, f"topology_study_table{tag}.csv"), index=False)
    expl = exploratory(df)
    expl.to_csv(os.path.join(RESULTS, f"topology_study_exploratory{tag}.csv"), index=False)

    pd.set_option("display.width", 200)
    pd.set_option("display.max_columns", 30)
    show = ["family", "controller", "metric", "mean_reactive", "mean_predictive",
            "diff_react_minus_pred", "ci_lo", "ci_hi",
            "pred_better", "pred_worse", "tied", "sign_p"]
    print()
    print(table[show].round(3).to_string(index=False))
    print()
    print(table[table.metric == "loss"][["family", "controller",
          "no_congestion_share"]].round(2).to_string(index=False))
    print("\nEXPLORATORY")
    print(expl.round(3).to_string(index=False))


if __name__ == "__main__":
    main()
````

### `topology_study_graphs.py`

````python
"""Create publication-ready plots from the precomputed topology study tables.

Run after `python3 topology_study.py`:
    python3 topology_study_graphs.py
"""
import os

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Patch
import numpy as np
import pandas as pd


RESULTS = "results"
TABLE = os.path.join(RESULTS, "topology_study_table.csv")


def make_graphs(table_path=TABLE, output_dir=RESULTS):
    table = pd.read_csv(table_path)
    os.makedirs(output_dir, exist_ok=True)
    families = ["ramp", "burst"]
    controllers = ["realistic", "instant"]
    labels = {("ramp", "realistic"): "Ramp · realistic",
              ("ramp", "instant"): "Ramp · instant",
              ("burst", "realistic"): "Burst · realistic",
              ("burst", "instant"): "Burst · instant"}

    # Positive values mean lower metric values with predictive routing.
    metrics = [("loss", "Loss improvement (percentage points)"),
               ("avg_delay", "Delay improvement (ms)")]
    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    x = np.arange(4)
    keys = [(f, c) for f in families for c in controllers]
    for ax, (metric, ylabel) in zip(axes, metrics):
        d = table[table.metric == metric].set_index(["family", "controller"]).reindex(keys)
        vals = d["diff_react_minus_pred"].to_numpy()
        low = vals - d["ci_lo"].to_numpy()
        high = d["ci_hi"].to_numpy() - vals
        ax.bar(x, vals, color=["#2563eb", "#60a5fa", "#f59e0b", "#fbbf24"])
        ax.errorbar(x, vals, yerr=np.vstack([low, high]), fmt="none", ecolor="#111827",
                    capsize=4, linewidth=1.2)
        ax.axhline(0, color="#374151", linewidth=0.8)
        ax.set_xticks(x, [labels[k] for k in keys], rotation=20, ha="right")
        ax.set_ylabel(ylabel)
        ax.grid(axis="y", alpha=0.2)
    fig.suptitle("Predictive improvement over reactive across 30 topologies\n"
                 "Paired difference = reactive − predictive; bars show mean, whiskers 95% bootstrap CI")
    fig.tight_layout()
    fig.savefig(os.path.join(output_dir, "graph8_topology_paired_differences.png"), dpi=170)
    plt.close(fig)

    fig, axes = plt.subplots(1, 2, figsize=(13, 5))
    for ax, metric in zip(axes, ["loss", "avg_delay"]):
        d = table[table.metric == metric].set_index(["family", "controller"]).reindex(keys)
        vals = d[["pred_better", "tied", "pred_worse"]].to_numpy()
        bottom = np.zeros(4)
        for j, (col, label, color) in enumerate([
                (0, "Predictive better", "#16a34a"),
                (1, "Tie", "#9ca3af"),
                (2, "Predictive worse", "#dc2626")]):
            ax.bar(x, vals[:, col], bottom=bottom, label=label, color=color)
            bottom += vals[:, col]
        ax.set_xticks(x, [labels[k] for k in keys], rotation=20, ha="right")
        ax.set_ylim(0, 30)
        ax.set_ylabel("Topologies (n = 30)")
        ax.set_title("Loss" if metric == "loss" else "Average delay")
        ax.grid(axis="y", alpha=0.2)
    handles = [Patch(color=color, label=label) for label, color in [
        ("Predictive better", "#16a34a"), ("Tie", "#9ca3af"),
        ("Predictive worse", "#dc2626")]]
    fig.legend(handles=handles, loc="upper center", ncol=3,
               bbox_to_anchor=(0.5, 0.94), frameon=False)
    fig.suptitle("Topology-by-topology comparison (ties use |difference| < 0.01)", y=0.995)
    fig.tight_layout(rect=[0, 0, 1, 0.89])
    fig.savefig(os.path.join(output_dir, "graph9_topology_win_tie_loss.png"), dpi=170)
    plt.close(fig)


if __name__ == "__main__":
    make_graphs()
````

### `sim_service.py`

````python
"""Service layer for the dashboard: runs simulations and prepares data.
No streamlit / plotly in here, so it is easy to test."""
from math import comb

import numpy as np
import pandas as pd

import config
from experiments import run_one
from topology import lname
from topology_lab import use_topology

DEFAULT_PARAMS = dict(family="ramp", scale=0.8, seed=0, interval=5, delay=2,
                      H=3, forecaster="linear", level="flow",
                      theta=0.8, min_share=0.10)

# Topology Lab defaults: scale 1.0 and the realistic controller match the study protocol
LAB_DEFAULTS = dict(topo_seed=1000, n_routers=9, family="ramp", scale=1.0,
                    seed=0, interval=5, delay=2)

# (title, what to look at, parameter changes)
PRESETS = [
    ("1. Light load",
     "Everything fits. All four strategies should deliver with about 0 loss.",
     dict(family="ramp", scale=0.25, interval=5, delay=2)),
    ("2. Heavy ramps, instant controller",
     "Static and ECMP overload the core links. Reactive and predictive spread the flows and lose nothing.",
     dict(family="ramp", scale=0.8, interval=1, delay=0)),
    ("3. Heavy ramps, realistic controller",
     "Same traffic, but the controller polls every 5 s and installs 2 s late. Compare jitter and delay.",
     dict(family="ramp", scale=0.8, interval=5, delay=2)),
    ("4. Overload (1.1x), realistic controller",
     "Demand pushed past capacity with the slow controller. Mean of 10 seeds: predictive had lower delay and usually lower loss than reactive, with more reroutes.",
     dict(family="ramp", scale=1.1, interval=5, delay=2)),
    ("5. Sudden bursts, realistic controller",
     "Flows jump to full rate with no warning, so there is nothing to extrapolate. Mean of 10 seeds: no clear difference in loss or delay, and predictive made about 25% more reroutes.",
     dict(family="burst", scale=0.8, interval=5, delay=2)),
    ("6. Link-level forecasting (old design)",
     "Predictive forecasts link load instead of flow rate. Compare with preset 4.",
     dict(family="ramp", scale=1.1, interval=5, delay=2, level="link")),
]

QUALITY = ["loss", "avg_delay", "jitter", "congested"]
LABELS = {"throughput": "Throughput (Mbps)", "loss": "Loss (%)",
          "avg_delay": "Avg delay (ms)", "jitter": "Jitter (ms)",
          "congested": "Congested link-steps", "balance": "Load balance (Jain)",
          "reroutes": "Reroutes"}


def apply_config(p):
    """Controller knobs live in config; set them before every run."""
    config.THETA = p["theta"]
    config.MIN_FLOW_SHARE = p["min_share"]
    config.FORECAST_LEVEL = p["level"]


def _run(strategy, p, seed):
    return run_one("custom", strategy, seed, p["forecaster"], p["H"],
                   p["interval"], p["delay"], scale=p["scale"], family=p["family"])


def run_all(p):
    """All four strategies on identical traffic. Returns (logs, metrics)."""
    apply_config(p)
    logs, mets = {}, {}
    for s in config.STRATEGIES:
        df, m = _run(s, p, p["seed"])
        cum_off, cum_del = df["offered"].cumsum(), df["delivered"].cumsum()
        df["cum_loss"] = (100 * (1 - cum_del / cum_off)).fillna(0.0)
        logs[s], mets[s] = df, m
    return logs, mets


def run_multi(p, seeds):
    """All four strategies over several seeds. Returns a long DataFrame."""
    apply_config(p)
    rows = []
    for seed in seeds:
        for s in config.STRATEGIES:
            _, m = _run(s, p, seed)
            rows.append({"seed": seed, "strategy": s, **m})
    return pd.DataFrame(rows)


def run_lab(topo, p, seeds=range(10)):
    """Topology Lab: all four strategies on a generated network.
    Runs the chosen seed (for the replay) and several seeds (for the scoreboard).
    Everything runs inside use_topology, so config is restored afterwards.
    Returns (logs, mets, multi, loss_by_link)."""
    with use_topology(topo):
        logs, mets = run_all(p)
        multi = run_multi(p, seeds)
        lb = loss_by_link(logs)
    return logs, mets, multi, lb


def metrics_table(mets):
    cols = ["throughput", "loss", "avg_delay", "jitter", "congested", "balance", "reroutes"]
    return pd.DataFrame(mets).T[cols].loc[config.STRATEGIES]


def verdict(mt):
    """Who wins each metric, and overall on service quality.
    Overall = best mean rank over loss, delay, jitter, congested link-steps
    (reroutes are a cost and are reported separately). Values are rounded to
    2 decimals so tiny differences count as ties."""
    out = {}
    for k in QUALITY:
        v = mt[k].round(2)
        out[k] = [s for s in v.index if v[s] == v.min()]
    # static and ECMP never reroute, so compare reroutes among adaptive ones only
    v = mt["reroutes"].round(2)[["reactive", "predictive"]]
    out["reroutes"] = [s for s in v.index if v[s] == v.min()]
    ranks = pd.DataFrame({k: mt[k].round(2).rank(method="min") for k in QUALITY})
    mean_rank = ranks.mean(axis=1)
    out["overall"] = [s for s in mean_rank.index if mean_rank[s] == mean_rank.min()]
    out["mean_rank"] = mean_rank
    return out


def loss_by_link(logs):
    """Total Mbit dropped on each link, per strategy (where the loss happened).
    Reads config.LINKS, so for a generated network call it inside use_topology."""
    links = [lname((u, v)) for u, v, _, _ in config.LINKS]
    data = {s: [logs[s][f"drop_{l}"].sum() for l in links] for s in logs}
    return pd.DataFrame(data, index=links)


def multi_summary(df):
    """Mean +- std per strategy, plus per-seed wins of predictive over reactive."""
    g = df.groupby("strategy")[["loss", "avg_delay", "jitter", "congested", "reroutes"]]
    mean = g.mean().loc[config.STRATEGIES]
    std = g.std().loc[config.STRATEGIES]
    r = df[df.strategy == "reactive"].sort_values("seed")
    p = df[df.strategy == "predictive"].sort_values("seed")
    n = len(r)
    beats = {}
    for k in ["loss", "avg_delay", "jitter", "reroutes"]:
        better = int((p[k].round(2).values < r[k].round(2).values).sum())   # lower = better
        worse = int((p[k].round(2).values > r[k].round(2).values).sum())
        beats[k] = dict(better=better, worse=worse, tie=n - better - worse,
                        p=sign_test_p(better, worse))
    return mean, std, beats


def sign_test_p(better, worse):
    """Two-sided sign test on paired seeds (ties ignored)."""
    n = better + worse
    if n == 0:
        return 1.0
    k = min(better, worse)
    return min(1.0, 2 * sum(comb(n, i) for i in range(k + 1)) / 2 ** n)


def link_flows(row, flows=None):
    """{'R1-R2': ['F1','F3'], ...}: which active flows use each link at this step.
    flows defaults to config.FLOWS; pass a generated network's flows for the lab."""
    flows = config.FLOWS if flows is None else flows
    out = {}
    for f, *_ in flows:
        if row[f"rate_{f}"] <= 0:
            continue
        nodes = row[f"path_{f}"].split(">")
        for u, v in zip(nodes[:-1], nodes[1:]):
            out.setdefault(f"{u}-{v}", []).append(f)
    return out
````

### `dashboard.py`

````python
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
````

### `pages/1_Topology_Lab.py`

````python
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
````

### `conftest.py`

````python
# Empty on purpose: its presence makes pytest add this folder to sys.path,
# so tests can do `import config`, `import simulator`, etc.
````

### `tests/test_acceptance.py`

````python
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
````

### `tests/test_topology_lab.py`

````python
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
````

