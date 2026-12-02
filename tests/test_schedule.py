import csv
from pathlib import Path

import pytest

from orc_setpoints import SetpointSchedule

DATA = Path(__file__).resolve().parents[1] / "data"


@pytest.fixture(scope="module")
def sched():
    return SetpointSchedule.published()


def test_verified_levels_return_table2_exactly(sched):
    for row in csv.DictReader(open(DATA / "table2_setpoints.csv")):
        s = sched.lookup(float(row["y_co2_pct"]))
        assert s.verified
        assert s.split_ratio == float(row["split_ratio"])
        assert s.pentane_flow_kg_s == float(row["pentane_flow_kg_s"])
        assert s.brine_flow_kg_s == float(row["brine_flow_kg_s"])
        assert s.net_power_kw == float(row["net_power_dwsim_kw"])


def test_interpolation_is_flagged_and_between_neighbours(sched):
    s = sched.lookup(1.25)
    assert not s.verified
    assert 0.681 < s.split_ratio < 0.689
    assert 26310 < s.net_power_kw < 27098


def test_nearest_mode_returns_a_verified_row(sched):
    s = sched.lookup(1.2, mode="nearest")
    assert s.verified and s.y_co2_pct == 1.0


@pytest.mark.parametrize("y", [0.0, 0.49, 3.01, 5.0])
def test_outside_studied_range_is_refused(sched, y):
    with pytest.raises(ValueError):
        sched.lookup(y)


def test_split_ratio_rises_and_power_falls_with_co2(sched):
    import numpy as np
    assert np.all(np.diff(sched.table["split_ratio"]) > 0)
    assert np.all(np.diff(sched.table["net_power_dwsim_kw"]) < 0)


def test_all_verified_optima_meet_the_constraints(sched):
    assert (sched.table["approach_e1_c"] >= 5).all()
    assert (sched.table["approach_e2_c"] >= 5).all()
    assert (sched.table["reinjection_temp_c"] >= 90.2 - 1e-9).all()
