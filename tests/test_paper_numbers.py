"""Internal consistency of the numbers reported in the paper."""
import csv
from pathlib import Path

import pytest

from orc_setpoints import BETA_CENTRAL, BETA_SENSITIVITY, condensation_ratio, heat_duty_ratio

DATA = Path(__file__).resolve().parents[1] / "data"
T1 = list(csv.DictReader(open(DATA / "table1_ncg_disturbance.csv")))
T2 = list(csv.DictReader(open(DATA / "table2_setpoints.csv")))


@pytest.mark.parametrize("row", T1, ids=lambda r: r["y_co2_pct"])
def test_eq4_condensation_suppression_matches_table1(row):
    y = float(row["y_co2_pct"])
    assert (1 - condensation_ratio(y, BETA_CENTRAL)) * 100 == pytest.approx(float(row["h_cond_suppression_pct_beta028"]), abs=0.051)
    assert (1 - condensation_ratio(y, BETA_SENSITIVITY)) * 100 == pytest.approx(float(row["h_cond_suppression_pct_beta050"]), abs=0.051)


@pytest.mark.parametrize("row", T1, ids=lambda r: r["y_co2_pct"])
def test_eq5_heat_duty_loss_matches_table1(row):
    y, lm = float(row["y_co2_pct"]), float(row["lmtd_compression_pct"])
    assert (1 - heat_duty_ratio(y, lm, BETA_CENTRAL)) * 100 == pytest.approx(float(row["q_e1_reduction_pct_beta028"]), abs=0.051)
    assert (1 - heat_duty_ratio(y, lm, BETA_SENSITIVITY)) * 100 == pytest.approx(float(row["q_e1_reduction_pct_beta050"]), abs=0.051)


@pytest.mark.parametrize("row", T2, ids=lambda r: r["y_co2_pct"])
def test_table2_deviation_column(row):
    w_sur, w_dw = float(row["net_power_surrogate_kw"]), float(row["net_power_dwsim_kw"])
    assert 100 * (w_dw - w_sur) / w_sur == pytest.approx(float(row["deviation_pct"]), abs=0.006)


def test_headline_power_decline():
    first, last = float(T2[0]["net_power_dwsim_kw"]), float(T2[-1]["net_power_dwsim_kw"])
    assert (first, last) == (27612, 23921)
    assert 100 * (first - last) / first == pytest.approx(13.4, abs=0.05)
