"""PCH-ES: Powell-Conjugate Hybrid Evolution Strategy (Section 3.3 of the paper).

Three stages, all derivative-free, because a Random Forest surrogate is flat
inside each leaf and has no useful gradient:

1. Gaussian seeding (Eqs. 7-9). Keep the feasible points of the
   Latin-Hypercube dataset, take their mean and covariance, and draw the
   initial population from N(mu, alpha * Sigma), alpha ~ 1.2. The search
   starts inside the region where the cycle actually works.
2. Differential Evolution, DE/best/1/bin (Eqs. 14-16), scored on the
   surrogate. The scaling factor is dithered (0.5-0.9) every mutation so
   the population can jump across the surrogate's flat steps.
3. Powell's conjugate-direction method (Eq. 17-18) from the DE best, once
   DE stalls (improvement < epsilon for k generations).

Constraints enter as a static quadratic penalty (Eq. 19):

    J(x) = -W_net(x) + sum_m R * max(0, g_m(x))^2,   R = 1e7

with g(x) <= 0 meaning "satisfied" (e.g. g1 = 5 - dT_E1).

Defaults follow Appendix Table A1. The stagnation threshold (epsilon, k) is
not reported in the paper; the values here are this implementation's choice.
"""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable, Sequence

import numpy as np
from scipy.optimize import minimize

Objective = Callable[[np.ndarray], float]
Constraint = Callable[[np.ndarray], float]


@dataclass
class PCHESConfig:
    pop_size: int = 60
    f_range: tuple[float, float] = (0.5, 0.9)
    crossover_rate: float = 0.7
    max_generations: int = 100
    seed: int = 42
    gaussian_alpha: float = 1.2
    penalty_r: float = 1.0e7
    stall_tol: float = 1e-6
    """Relative improvement below which a generation counts as stalled."""
    stall_generations: int = 15
    powell: bool = True
    feasibility_tol: float = 1e-3
    """A quadratic penalty lets the optimum sit a hair past a limit; violations up to
    this size (in each constraint's own units, e.g. 0.001 C) still count as feasible."""


@dataclass
class PCHESResult:
    x: np.ndarray
    value: float
    """Objective (e.g. net power) at x, without penalties."""
    penalised_cost: float
    feasible: bool
    de_generations: int
    evaluations: int
    history: list[float] = field(default_factory=list)
    """Best penalised cost after each DE generation (Powell's result appended last)."""


def gaussian_seed(feasible: np.ndarray, n: int, bounds: np.ndarray, alpha: float = 1.2,
                  rng: np.random.Generator | None = None) -> np.ndarray:
    """Initial population drawn from N(mu, alpha * Sigma) of the feasible set, clipped to bounds."""
    rng = rng or np.random.default_rng()
    feasible = np.asarray(feasible, dtype=float)
    bounds = np.asarray(bounds, dtype=float)
    if len(feasible) < feasible.shape[1] + 1:
        raise ValueError("need more feasible points than dimensions to estimate a covariance")
    mu = feasible.mean(axis=0)                       # Eq. 8
    sigma = np.cov(feasible, rowvar=False, ddof=1)   # Eq. 9
    pop = rng.multivariate_normal(mu, alpha * sigma, size=n, method="eigh")
    return np.clip(pop, bounds[:, 0], bounds[:, 1])


def penalised(objective: Objective, constraints: Sequence[Constraint], r: float) -> Callable[[np.ndarray], float]:
    """J(x) = -objective(x) + sum R * max(0, g(x))^2 (Eqs. 18-19)."""
    def cost(x: np.ndarray) -> float:
        j = -float(objective(x))
        for g in constraints:
            v = float(g(x))
            if v > 0:
                j += r * v * v
        return j
    return cost


def optimise(objective: Objective, bounds: Sequence[Sequence[float]], *,
             constraints: Sequence[Constraint] = (), feasible_samples: np.ndarray | None = None,
             config: PCHESConfig | None = None) -> PCHESResult:
    """Maximise ``objective`` inside ``bounds`` subject to g(x) <= 0 constraints.

    ``objective`` would be the trained surrogate's prediction, e.g.
    ``lambda x: model.predict([[*x, y_co2]])[0]`` for a fixed CO2 level.
    ``feasible_samples`` (the feasible LHS points) enables Gaussian seeding;
    without it the first population is uniform.
    """
    cfg = config or PCHESConfig()
    rng = np.random.default_rng(cfg.seed)
    b = np.asarray(bounds, dtype=float)
    lo, hi = b[:, 0], b[:, 1]
    d = len(b)
    if cfg.pop_size < 4:
        raise ValueError("DE/best/1 needs a population of at least 4")
    cost = penalised(objective, constraints, cfg.penalty_r)
    evals = 0

    def score(pop: np.ndarray) -> np.ndarray:
        nonlocal evals
        evals += len(pop)
        return np.array([cost(x) for x in pop])

    if feasible_samples is not None and len(feasible_samples) > d:
        pop = gaussian_seed(feasible_samples, cfg.pop_size, b, cfg.gaussian_alpha, rng)
    else:
        pop = lo + rng.random((cfg.pop_size, d)) * (hi - lo)
    fit = score(pop)
    best = int(np.argmin(fit))
    history = [float(fit[best])]
    stalled = 0
    gen = 0
    for gen in range(1, cfg.max_generations + 1):
        prev_best = fit[best]
        for i in range(cfg.pop_size):
            r1, r2 = rng.choice([k for k in range(cfg.pop_size) if k != i], size=2, replace=False)
            f = rng.uniform(*cfg.f_range)                                   # dithered F (Eq. 16)
            mutant = np.clip(pop[best] + f * (pop[r1] - pop[r2]), lo, hi)   # DE/best/1
            cross = rng.random(d) < cfg.crossover_rate                      # binomial crossover
            cross[rng.integers(d)] = True
            trial = np.where(cross, mutant, pop[i])
            t_fit = cost(trial)
            evals += 1
            if t_fit <= fit[i]:                                             # greedy selection (Eq. 15)
                pop[i], fit[i] = trial, t_fit
                if t_fit < fit[best]:
                    best = i
        history.append(float(fit[best]))
        gain = prev_best - fit[best]
        stalled = stalled + 1 if gain <= cfg.stall_tol * max(1.0, abs(prev_best)) else 0
        if stalled >= cfg.stall_generations:
            break

    x_best, c_best = pop[best].copy(), float(fit[best])
    if cfg.powell:
        res = minimize(cost, x_best, method="Powell", bounds=list(zip(lo, hi)),
                       options={"xtol": 1e-6, "ftol": 1e-9, "maxfev": 5000})
        evals += int(res.nfev)
        if res.fun <= c_best:
            x_best, c_best = np.clip(res.x, lo, hi), float(res.fun)
        history.append(c_best)

    feasible = all(float(g(x_best)) <= cfg.feasibility_tol for g in constraints)
    return PCHESResult(x=x_best, value=float(objective(x_best)), penalised_cost=c_best,
                       feasible=feasible, de_generations=gen, evaluations=evals, history=history)
