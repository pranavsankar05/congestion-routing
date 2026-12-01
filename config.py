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