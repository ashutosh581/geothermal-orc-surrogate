"""How the Python optimiser talks to DWSIM (template).

In the study, DWSIM (open-source process simulator) is driven from Python
through its Automation API using pythonnet: set the decision variables and
the CO2-penalised E1 coefficient, solve the flowsheet, read net power and
the constraint temperatures. That loop generated the 5,000-run training
dataset and re-verified the six optima.

The flowsheet itself is not in this repository yet, so this module is a
template: the object tags in ``TAGS`` must be changed to match your
flowsheet, and it has not been executed here. It needs Windows (or Mono),
a DWSIM installation and ``pip install pythonnet``.

Usage sketch::

    sim = DwsimPlant(r"C:\\path\\to\\orc_flowsheet.dwxmz", dwsim_dir=r"C:\\Program Files\\DWSIM")
    out = sim.evaluate(pentane_flow_kg_s=317, brine_flow_kg_s=268, split_ratio=0.671, y_co2_pct=0.5)
"""
from __future__ import annotations

import os
from dataclasses import dataclass

from .ncg import BETA_CENTRAL, effective_u_e1

# Flowsheet object tags: edit these to match your DWSIM file.
TAGS = {
    "pentane_feed": "PENTANE",      # material stream: total working-fluid flow
    "brine_feed": "BRINE",          # material stream: geothermal brine to E2
    "splitter": "SPLIT",            # splitter sending pentane to E1 / E2
    "e1": "HX_STEAM_VAP",           # steam-side heater (CO2 penalty applies here)
    "e2": "HX_EVAPORATOR",          # brine-side evaporator
    "turbine": "TURB_MAIN",
    "pump": "PUMP",
    "reinjection": "REINJ",         # brine stream leaving E2
}


@dataclass
class PlantResult:
    net_power_kw: float
    approach_e1_c: float
    approach_e2_c: float
    reinjection_temp_c: float
    converged: bool


class DwsimPlant:
    def __init__(self, flowsheet_path: str, dwsim_dir: str):
        import clr  # pythonnet

        for dll in ("CapeOpen.dll", "DWSIM.Automation.dll", "DWSIM.Interfaces.dll",
                    "DWSIM.GlobalSettings.dll", "DWSIM.SharedClasses.dll",
                    "DWSIM.Thermodynamics.dll", "DWSIM.UnitOperations.dll"):
            clr.AddReference(os.path.join(dwsim_dir, dll))
        from DWSIM.Automation import Automation3  # type: ignore

        self._auto = Automation3()
        self._sim = self._auto.LoadFlowsheet(flowsheet_path)

    def _obj(self, key: str):
        return self._sim.GetFlowsheetSimulationObject(TAGS[key])

    def evaluate(self, pentane_flow_kg_s: float, brine_flow_kg_s: float, split_ratio: float,
                 y_co2_pct: float, beta: float = BETA_CENTRAL) -> PlantResult:
        """One steady-state solve. CO2 in the steam stream itself should be set in
        the flowsheet's feed composition; the gas-blanketing penalty is applied
        here by scaling U_E1 (the paper's implementation route)."""
        self._obj("pentane_feed").SetMassFlow(pentane_flow_kg_s)
        self._obj("brine_feed").SetMassFlow(brine_flow_kg_s)
        self._obj("splitter").Ratios[0] = split_ratio
        self._obj("splitter").Ratios[1] = 1.0 - split_ratio
        self._obj("e1").OverallCoefficient = effective_u_e1(y_co2_pct, beta)
        errors = self._auto.CalculateFlowsheet4(self._sim)
        converged = errors is None or len(list(errors)) == 0
        # Reading results: adapt to your flowsheet (e.g. energy streams for
        # turbine and pump power, approach temperatures from the HX objects).
        raise NotImplementedError(
            "Map turbine/pump power, approach temperatures and the reinjection "
            "temperature from your flowsheet objects here; converged=%s" % converged
        )
