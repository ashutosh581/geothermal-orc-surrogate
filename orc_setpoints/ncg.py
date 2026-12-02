"""CO2 / non-condensable-gas (NCG) penalty on the steam-side heater E1.

The paper models two separate ways CO2 in the flashed steam reduces the heat
E1 can recover (Q = U * A * LMTD):

1. Thermodynamic (LMTD channel): CO2 lowers the steam partial pressure
   (Dalton's law), which lowers its saturation temperature and squeezes the
   temperature difference. DWSIM's Peng-Robinson flash handles this itself,
   so it is *not* applied as an extra multiplier.
2. Kinetic (U channel, "gas blanketing"): CO2 collects at the condensing
   interface and slows condensation. This one is applied by scaling the
   E1 heat-transfer coefficient before every DWSIM run (Eq. 4):

       h_cond(y) / h_cond,pure = 1 - beta * y          (y in mol %)

   with beta = 0.028 per mol % (literature range 0.026-0.032) and an upper
   sensitivity case beta = 0.050.

Combined heat-duty ratio (Eq. 5), for diagnostics:

       Q_E1,eff / Q_E1,pure = (1 - beta * y) * (1 - LMTD compression)
"""
from __future__ import annotations

BETA_CENTRAL = 0.028  # per mol % CO2
BETA_RANGE = (0.026, 0.032)
BETA_SENSITIVITY = 0.050
U_E1_NOMINAL = 873.26  # W/(m2 K), design point (Appendix Table A1)
SEPARATOR_PRESSURE_BAR = 5.00


def steam_partial_pressure(y_co2_pct: float, p_sep_bar: float = SEPARATOR_PRESSURE_BAR) -> float:
    """Eq. 1, Dalton's law: P_steam = P_sep * (1 - y_CO2), y given in mol %."""
    _check(y_co2_pct)
    return p_sep_bar * (1.0 - y_co2_pct / 100.0)


def condensation_ratio(y_co2_pct: float, beta: float = BETA_CENTRAL) -> float:
    """Eq. 4: h_cond(y) / h_cond,pure = 1 - beta * y (y in mol %)."""
    _check(y_co2_pct)
    ratio = 1.0 - beta * y_co2_pct
    if ratio <= 0:
        raise ValueError("beta * y_CO2 >= 1: outside the linear model's validity")
    return ratio


def effective_u_e1(y_co2_pct: float, beta: float = BETA_CENTRAL, u_nominal: float = U_E1_NOMINAL) -> float:
    """The E1 coefficient fed to DWSIM: U_E1,eff = U_E1,nom * (1 - beta * y)."""
    return u_nominal * condensation_ratio(y_co2_pct, beta)


def heat_duty_ratio(y_co2_pct: float, lmtd_compression_pct: float, beta: float = BETA_CENTRAL) -> float:
    """Eq. 5: combined Q_E1,eff / Q_E1,pure.

    ``lmtd_compression_pct`` is the fractional LMTD loss at E1 in percent,
    e.g. read from the DWSIM temperature-duty profile (Table 1, column 4).
    """
    if not 0 <= lmtd_compression_pct < 100:
        raise ValueError("lmtd_compression_pct must be in [0, 100)")
    return condensation_ratio(y_co2_pct, beta) * (1.0 - lmtd_compression_pct / 100.0)


def _check(y_co2_pct: float) -> None:
    if not 0 <= y_co2_pct < 100:
        raise ValueError("y_co2_pct is a mole percentage, e.g. 1.5 for 1.5 mol %")
