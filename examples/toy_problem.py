"""A small stand-in problem for demonstrating PCH-ES.

This is NOT the geothermal plant. The real objective is a Random Forest
trained on 5,000 DWSIM runs, which are not public yet. The toy function
mimics the features the paper describes, so the optimiser can be run and
checked end to end:

* a "knee" in pentane flow: power rises steeply up to 318 kg/s, then
  extra pumping costs more than it earns;
* a split-ratio ridge whose peak (0.72) lies just beyond a pinch-like
  ceiling (SR <= 0.70), so the constrained optimum sits on the boundary,
  as SR* does in the paper;
* a brine-flow cap (<= 276 kg/s) standing in for the silica-scaling limit.

Known constrained optimum: pentane 318 kg/s, brine 276 kg/s, SR 0.70.
"""
import numpy as np

BOUNDS = np.array([[250.0, 350.0], [200.0, 280.0], [0.40, 0.80]])
TRUE_OPTIMUM = np.array([318.0, 276.0, 0.70])


def toy_power(x):
    mp, mb, sr = x
    knee = 60.0 * min(mp, 318.0) - 5.0 * max(mp - 318.0, 0.0)
    return knee + 8.0 * mb - 40000.0 * (sr - 0.72) ** 2 + 3000.0


def g_split_ceiling(x):   # SR <= 0.70  ->  g = SR - 0.70 <= 0
    return x[2] - 0.70


def g_brine_cap(x):       # brine <= 276 kg/s
    return x[1] - 276.0


CONSTRAINTS = (g_split_ceiling, g_brine_cap)
