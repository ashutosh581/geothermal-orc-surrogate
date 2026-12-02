"""Disturbance-indexed setpoint schedule.

The paper's main deliverable is a pre-computed lookup (Table 2): for each CO2
level in the flashed steam, the optimal pentane flow, brine flow and split
ratio found by PCH-ES and re-verified in DWSIM. An operator measures or
estimates the CO2 mole fraction and reads off the setpoints; nothing has to
run in real time.

Between the six verified CO2 levels this module interpolates linearly. Those
in-between setpoints are a convenience, not DWSIM-verified optima, so every
result carries a ``verified`` flag.
"""
from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from pathlib import Path

import numpy as np

DATA_DIR = Path(__file__).resolve().parents[1] / "data"
TABLE2 = DATA_DIR / "table2_setpoints.csv"

_COLUMNS = (
    "split_ratio",
    "pentane_flow_kg_s",
    "brine_flow_kg_s",
    "net_power_dwsim_kw",
    "approach_e1_c",
    "approach_e2_c",
    "reinjection_temp_c",
    "orc_efficiency_pct",
)


@dataclass(frozen=True)
class Setpoints:
    """Setpoints for one CO2 level."""

    y_co2_pct: float
    split_ratio: float
    pentane_flow_kg_s: float
    brine_flow_kg_s: float
    net_power_kw: float
    approach_e1_c: float
    approach_e2_c: float
    reinjection_temp_c: float
    orc_efficiency_pct: float
    verified: bool
    """True only at the six CO2 levels re-simulated in DWSIM (Table 2)."""

    def as_dict(self) -> dict:
        return asdict(self)


class SetpointSchedule:
    """Lookup of optimal setpoints against CO2 mole fraction (in mol %)."""

    def __init__(self, rows: list[dict[str, float]]):
        if len(rows) < 2:
            raise ValueError("a schedule needs at least two CO2 levels")
        rows = sorted(rows, key=lambda r: r["y_co2_pct"])
        self.y = np.array([r["y_co2_pct"] for r in rows], dtype=float)
        self.table = {c: np.array([r[c] for r in rows], dtype=float) for c in _COLUMNS}

    @classmethod
    def published(cls, path: Path | str = TABLE2) -> "SetpointSchedule":
        """The DWSIM-verified schedule from Table 2 of the paper."""
        with open(path, newline="", encoding="utf-8") as fh:
            rows = [{k: float(v) for k, v in r.items()} for r in csv.DictReader(fh)]
        return cls(rows)

    @property
    def co2_range(self) -> tuple[float, float]:
        return float(self.y[0]), float(self.y[-1])

    def lookup(self, y_co2_pct: float, mode: str = "linear") -> Setpoints:
        """Setpoints for a CO2 mole fraction given in mol % (e.g. 1.2).

        mode="linear"  interpolates between the two nearest verified levels.
        mode="nearest" returns the closest verified row unchanged.

        Values outside the studied 0.5-3.0 % range raise ValueError: the
        paper gives no optima there, and extrapolating a constrained optimum
        is unsafe (the steam-side pinch and the silica-scaling floor bind
        at the edges).
        """
        lo, hi = self.co2_range
        y = float(y_co2_pct)
        if not lo - 1e-9 <= y <= hi + 1e-9:
            raise ValueError(f"y_co2_pct={y} is outside the studied range {lo}-{hi} mol %")
        exact = np.isclose(self.y, y, atol=1e-9)
        if mode == "nearest" or exact.any():
            i = int(np.argmin(np.abs(self.y - y)))
            vals = {c: float(self.table[c][i]) for c in _COLUMNS}
            return self._make(float(self.y[i]), vals, verified=True)
        if mode != "linear":
            raise ValueError("mode must be 'linear' or 'nearest'")
        vals = {c: float(np.interp(y, self.y, self.table[c])) for c in _COLUMNS}
        return self._make(y, vals, verified=False)

    @staticmethod
    def _make(y: float, v: dict[str, float], verified: bool) -> Setpoints:
        return Setpoints(
            y_co2_pct=y,
            split_ratio=v["split_ratio"],
            pentane_flow_kg_s=v["pentane_flow_kg_s"],
            brine_flow_kg_s=v["brine_flow_kg_s"],
            net_power_kw=v["net_power_dwsim_kw"],
            approach_e1_c=v["approach_e1_c"],
            approach_e2_c=v["approach_e2_c"],
            reinjection_temp_c=v["reinjection_temp_c"],
            orc_efficiency_pct=v["orc_efficiency_pct"],
            verified=verified,
        )
