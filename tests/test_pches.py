import sys
from pathlib import Path

import numpy as np
import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "examples"))
from toy_problem import BOUNDS, CONSTRAINTS, TRUE_OPTIMUM, toy_power  # noqa: E402

from orc_setpoints import PCHESConfig, gaussian_seed, latin_hypercube, optimise  # noqa: E402
from orc_setpoints.pches import penalised  # noqa: E402


def test_penalty_is_zero_when_feasible_and_quadratic_when_not():
    cost = penalised(lambda x: 0.0, [lambda x: x[0]], r=1e7)
    assert cost(np.array([-1.0])) == 0.0
    assert cost(np.array([0.1])) == pytest.approx(1e7 * 0.01)


def test_gaussian_seed_stays_in_bounds():
    rng = np.random.default_rng(0)
    feas = latin_hypercube(BOUNDS, 200, seed=1)
    pop = gaussian_seed(feas, 60, BOUNDS, alpha=1.2, rng=rng)
    assert pop.shape == (60, 3)
    assert (pop >= BOUNDS[:, 0]).all() and (pop <= BOUNDS[:, 1]).all()


def test_pches_finds_the_constrained_optimum_of_the_toy_problem():
    X = latin_hypercube(BOUNDS, 400, seed=3)
    feas = X[[all(g(x) <= 0 for g in CONSTRAINTS) for x in X]]
    res = optimise(toy_power, BOUNDS, constraints=CONSTRAINTS, feasible_samples=feas,
                   config=PCHESConfig(seed=42, max_generations=60))
    assert res.feasible
    assert res.x[2] == pytest.approx(TRUE_OPTIMUM[2], abs=0.003)   # split ratio pinned at its ceiling
    assert res.x[1] == pytest.approx(TRUE_OPTIMUM[1], abs=0.5)     # brine at its cap
    assert res.x[0] == pytest.approx(TRUE_OPTIMUM[0], abs=1.0)     # pentane at the knee
    assert res.value == pytest.approx(toy_power(TRUE_OPTIMUM), rel=1e-3)
