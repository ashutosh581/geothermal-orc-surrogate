"""Read optimal setpoints for a measured CO2 level.

    python examples/01_lookup.py 1.2
"""
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from orc_setpoints import SetpointSchedule  # noqa: E402

y = float(sys.argv[1]) if len(sys.argv) > 1 else 1.2
s = SetpointSchedule.published().lookup(y)
tag = "DWSIM-verified" if s.verified else "interpolated between verified levels"
print(f"CO2 in flashed steam: {s.y_co2_pct:.2f} mol %  ({tag})")
print(f"  split ratio to steam heater E1 : {s.split_ratio:.3f}")
print(f"  pentane flow                   : {s.pentane_flow_kg_s:.0f} kg/s")
print(f"  brine flow                     : {s.brine_flow_kg_s:.0f} kg/s")
print(f"  expected net power             : {s.net_power_kw:,.0f} kW")
print(f"  approach E1 / E2               : {s.approach_e1_c:.1f} / {s.approach_e2_c:.1f} C (limit 5 C)")
print(f"  reinjection temperature        : {s.reinjection_temp_c:.1f} C (floor 90.2 C)")
