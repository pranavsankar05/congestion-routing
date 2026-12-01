# Predictive Congestion-Aware Adaptive Routing

Python SDN-style network simulator for the Computer Networks end-semester project.
A central controller monitors link utilization, forecasts it a few seconds ahead
and reroutes flows before links congest. Four strategies are compared on the same
traffic: static shortest path, ECMP, reactive congestion-aware and predictive.

## Setup
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate    Mac/Linux: source .venv/bin/activate
pip install -r requirements.txt
```

## Run
```bash
pytest -q                    # acceptance tests
python experiments.py        # full grid, writes results/
streamlit run dashboard.py   # live demo
```

## Structure
- `config.py` parameters and flow table
- `topology.py` graph and OSPF-style costs
- `traffic.py` seeded bursty traffic
- `simulator.py` fluid link/queue model (data plane)
- `forecaster.py` last value, EWMA, linear trend
- `strategies.py` static, ECMP, reactive, predictive
- `controller.py` monitor + forecast + install paths (control plane)
- `metrics.py`, `experiments.py`, `dashboard.py`, `tests/`

## Results
See `results/summary.csv` and the graphs in `results/`.

## Limitations
Simulated network (no OpenFlow), open-loop traffic (no TCP), one topology,
flows are not split across paths. After a reroute the forecaster history of the
affected links is reset, so the controller does not forecast its own load jumps.