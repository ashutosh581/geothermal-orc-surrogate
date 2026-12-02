"""Run the full PCH-ES pipeline on the toy stand-in problem.

LHS sampling -> feasible set -> Random Forest surrogate -> Gaussian seeding
-> DE/best/1/bin with dithered F -> Powell refinement -> check on the true
function. Swap ``toy_power`` for DWSIM runs to reproduce the paper's workflow.
"""
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from orc_setpoints import PCHESConfig, latin_hypercube, optimise, train_surrogate  # noqa: E402
from toy_problem import BOUNDS, CONSTRAINTS, TRUE_OPTIMUM, toy_power  # noqa: E402

# 1. "Simulator" runs over a Latin hypercube (the paper used 5,000 DWSIM runs)
X = latin_hypercube(BOUNDS, 3000, seed=42)
y = np.array([toy_power(x) for x in X])
feasible = X[[all(g(x) <= 0 for g in CONSTRAINTS) for x in X]]

# 2. Random Forest surrogate, 20 % held out
model, rep = train_surrogate(X, y, seed=42)
print(f"surrogate: R2={rep.r2:.3f}  RMSE={rep.rmse:.0f}  MAPE={rep.mape_pct:.2f}%  (test n={rep.n_test})")

# 3. PCH-ES on the surrogate
surrogate = lambda x: float(model.predict(x.reshape(1, -1))[0])
res = optimise(surrogate, BOUNDS, constraints=CONSTRAINTS, feasible_samples=feasible, config=PCHESConfig(seed=42))
print(f"PCH-ES: {res.de_generations} DE generations, {res.evaluations} surrogate evaluations, feasible={res.feasible}")
print(f"  found   : pentane {res.x[0]:.1f}, brine {res.x[1]:.1f}, SR {res.x[2]:.3f}")
print(f"  true opt: pentane {TRUE_OPTIMUM[0]:.1f}, brine {TRUE_OPTIMUM[1]:.1f}, SR {TRUE_OPTIMUM[2]:.3f}")

# 4. "Re-verify" the optimum on the true function, as the paper did in DWSIM
true_at_x = toy_power(res.x)
print(f"  surrogate {res.value:,.0f} vs true {true_at_x:,.0f}  (deviation {100*(true_at_x-res.value)/res.value:+.2f}%)")
print(f"  true optimum value {toy_power(TRUE_OPTIMUM):,.0f}")
