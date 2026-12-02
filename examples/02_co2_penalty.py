"""The CO2 gas-blanketing penalty applied to the steam heater E1 (Eqs. 4-5).

Prints the E1 coefficient DWSIM receives at each CO2 level, and rebuilds the
heat-duty columns of Table 1 from Eq. 5 using the table's LMTD column.
"""
import csv
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from orc_setpoints import BETA_CENTRAL, BETA_SENSITIVITY, effective_u_e1, heat_duty_ratio  # noqa: E402

rows = list(csv.DictReader(open(ROOT / "data" / "table1_ncg_disturbance.csv")))
print(f"{'CO2 mol%':>8} {'U_E1,eff W/m2K':>15} {'Q_E1 loss b=0.028':>18} {'(paper)':>8} {'Q_E1 loss b=0.050':>18} {'(paper)':>8}")
for r in rows:
    y, lm = float(r["y_co2_pct"]), float(r["lmtd_compression_pct"])
    q1 = (1 - heat_duty_ratio(y, lm, BETA_CENTRAL)) * 100
    q2 = (1 - heat_duty_ratio(y, lm, BETA_SENSITIVITY)) * 100
    print(f"{y:8.1f} {effective_u_e1(y):15.1f} {q1:17.1f}% {r['q_e1_reduction_pct_beta028']:>7}% {q2:17.1f}% {r['q_e1_reduction_pct_beta050']:>7}%")
