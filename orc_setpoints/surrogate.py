"""Random Forest surrogate of the DWSIM net-power response.

The paper trains one Random Forest on 5,000 Latin-Hypercube DWSIM runs
(inputs: pentane flow, brine flow, split ratio, CO2 fraction; output: net
power), holds out 20 % (seed 42) for testing, and reports R2 = 0.959,
RMSE = 283.4 kW, MAPE = 0.39 %.

A forest predicts a piecewise-constant surface (Eq. 10): flat inside each
leaf, jumping at split boundaries. Its gradient is zero almost everywhere,
which is why the optimiser in ``pches`` is derivative-free.

The forest's hyperparameters are not reported in the paper; the defaults
below are scikit-learn's with a fixed seed and can be overridden.
"""
from __future__ import annotations

from dataclasses import dataclass

import numpy as np
from scipy.stats import qmc
from sklearn.ensemble import RandomForestRegressor
from sklearn.model_selection import train_test_split


@dataclass
class SurrogateReport:
    r2: float
    rmse: float
    mape_pct: float
    n_train: int
    n_test: int


def latin_hypercube(bounds: np.ndarray, n: int, seed: int = 42) -> np.ndarray:
    """n Latin-Hypercube points inside ``bounds`` (shape (d, 2))."""
    bounds = np.asarray(bounds, dtype=float)
    sample = qmc.LatinHypercube(d=len(bounds), seed=seed).random(n)
    return qmc.scale(sample, bounds[:, 0], bounds[:, 1])


def train_surrogate(X: np.ndarray, y: np.ndarray, seed: int = 42, test_size: float = 0.2,
                    **rf_kwargs) -> tuple[RandomForestRegressor, SurrogateReport]:
    """Fit a Random Forest on a random train/test split; report held-out accuracy."""
    X_tr, X_te, y_tr, y_te = train_test_split(X, y, test_size=test_size, random_state=seed)
    params = {"n_estimators": 100, "random_state": seed, "n_jobs": -1, **rf_kwargs}
    model = RandomForestRegressor(**params).fit(X_tr, y_tr)
    model.set_params(n_jobs=1)  # optimisers query one point at a time; threads only add overhead
    pred = model.predict(X_te)
    resid = y_te - pred
    ss_res = float(np.sum(resid**2))
    ss_tot = float(np.sum((y_te - y_te.mean()) ** 2))
    nz = np.abs(y_te) > 1e-12
    report = SurrogateReport(
        r2=1.0 - ss_res / ss_tot if ss_tot > 0 else float("nan"),
        rmse=float(np.sqrt(np.mean(resid**2))),
        mape_pct=float(np.mean(np.abs(resid[nz] / y_te[nz])) * 100),
        n_train=len(y_tr),
        n_test=len(y_te),
    )
    return model, report
