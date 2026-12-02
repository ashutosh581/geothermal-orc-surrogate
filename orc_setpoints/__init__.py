"""Disturbance-aware setpoints for a dual-source geothermal ORC.

Companion code to Dev, Choudhary, Burnell & Rayudu (2026), Energy Conversion
and Management 367, 121872. https://doi.org/10.1016/j.enconman.2026.121872
"""
from .ncg import BETA_CENTRAL, BETA_SENSITIVITY, condensation_ratio, effective_u_e1, heat_duty_ratio
from .pches import PCHESConfig, PCHESResult, gaussian_seed, optimise
from .schedule import SetpointSchedule, Setpoints
from .surrogate import latin_hypercube, train_surrogate

__all__ = [
    "BETA_CENTRAL", "BETA_SENSITIVITY", "condensation_ratio", "effective_u_e1", "heat_duty_ratio",
    "PCHESConfig", "PCHESResult", "gaussian_seed", "optimise",
    "SetpointSchedule", "Setpoints", "latin_hypercube", "train_surrogate",
]
__version__ = "1.0.0"
