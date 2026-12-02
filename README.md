# Disturbance-aware setpoints for a dual-source geothermal ORC

[![Paper](https://img.shields.io/badge/Energy%20Conversion%20and%20Management-367%2C%20121872-1D5C84)](https://doi.org/10.1016/j.enconman.2026.121872)
[![Open access](https://img.shields.io/badge/open%20access-CC%20BY%204.0-1A7A6E)](https://doi.org/10.1016/j.enconman.2026.121872)
[![Tests](https://github.com/ashutosh581/geothermal-orc-surrogate/actions/workflows/tests.yml/badge.svg)](https://github.com/ashutosh581/geothermal-orc-surrogate/actions/workflows/tests.yml)
[![Live explorer](https://img.shields.io/badge/live-setpoint%20explorer-C0435E)](https://ashutosh581.github.io/geothermal-orc-surrogate/)

Companion code for **Dev, Choudhary, Burnell & Rayudu (2026)**, *Surrogate-assisted optimisation of a dual-source geothermal organic Rankine cycle under CO₂/NCG variability: optimal split-ratio and setpoints*, Energy Conversion and Management 367, 121872.

Geothermal steam carries non-condensable gases, mostly CO₂. When the CO₂ content rises, the steam-side heater recovers less heat and the best way to run the plant shifts. This study builds a pre-computed **lookup table**: for each CO₂ level, the pentane flow, brine flow and split ratio that maximise net power without breaking the plant's limits. An operator reads the table and enters the setpoints. Nothing needs to run in real time.

![Net power and optimal split ratio against CO₂](figures/setpoint_schedule.png)

**Headline results**
- The optimal **split ratio rises from 0.671 to 0.710** as CO₂ goes from 0.5 % to 3.0 %. The pentane split must move toward the steam side as gas builds up.
- **Net power falls 13 %**, from 27,612 kW to 23,921 kW. This is a loss of thermal capacity that no setpoint can recover.
- Pumping more pentane stops paying off past a **knee at about 315–320 kg/s**.
- The surrogate reproduces the simulator with **R² = 0.959, RMSE = 283 kW and MAPE = 0.39 %**. All six optima were re-checked in DWSIM and deviate by 1.65 % at most.

---

## The plant

A flash-binary (dual-source) plant. Geothermal fluid is flashed in a separator at 5 bar:

- **E1, the steam heater**, takes the flashed steam (and its CO₂) and gives up latent heat.
- **E2, the brine evaporator**, takes the remaining hot brine and gives up sensible heat.

The working fluid, **n-pentane**, is split between E1 and E2 (the **split ratio**, SR = share sent to E1). It recombines, expands through the turbine and is condensed and pumped back.

Three operational setpoints are optimised: pentane flow (250–350 kg/s), brine flow (200–280 kg/s) and split ratio (0.40–0.80). CO₂ in the steam (0.5–3.0 mol %) is the disturbance. Three limits must hold:

| Limit | Value | Why |
|---|---|---|
| Approach temperature at E1 and at E2 | ≥ 5 °C | heat-exchanger pinch |
| Brine reinjection temperature | ≥ 90.2 °C | silica scaling in the reinjection wells |

## How the method works

```mermaid
flowchart LR
  A["DWSIM process model<br/>Peng–Robinson, n-pentane"] --> B["CO₂ penalty on E1<br/>U × (1 − β·y)"]
  B --> C["5,000 Latin-Hypercube runs"]
  C --> D["Random Forest surrogate<br/>R² 0.959"]
  C --> E["Feasible set →<br/>Gaussian seeding"]
  D --> F["PCH-ES<br/>DE/best/1/bin → Powell"]
  E --> F
  F --> G["Re-check optima in DWSIM"]
  G --> H["Setpoint lookup table"]
```

1. **How CO₂ hurts the steam heater** ([`ncg.py`](orc_setpoints/ncg.py)). CO₂ lowers the steam's partial pressure, which squeezes the temperature difference across E1. DWSIM's flash calculation captures this directly. CO₂ also blankets the condensing surface and slows condensation. That second effect is applied by scaling E1's heat-transfer coefficient, *U*·(1 − β·y), with β = 0.028 per mol % (literature range 0.026–0.032; sensitivity case 0.050).
2. **Sampling.** 5,000 Latin-Hypercube DWSIM runs cover the decision space at each CO₂ level.
3. **Surrogate** ([`surrogate.py`](orc_setpoints/surrogate.py)). A Random Forest predicts net power from the three setpoints and CO₂. Forests handle the plant's sharp jumps (pinch crossings, saturation limits) without smoothing them away. The cost is that their surface is flat inside each leaf, so it has no useful gradient.
4. **Optimiser, PCH-ES** ([`pches.py`](orc_setpoints/pches.py)). It is derivative-free:
   - **Gaussian seeding** starts the search inside the region where the cycle works.
   - **Differential evolution** (DE/best/1/bin, population 60, crossover rate 0.7) uses a dithered scaling factor (0.5–0.9) so the population can jump across the flat steps.
   - **Powell's conjugate-direction method** refines the result once DE stalls.
   - Limits enter as a quadratic penalty, R·max(0, g)² with R = 10⁷.
5. **Verification.** Each optimum is re-simulated in DWSIM, then written into the lookup table.

## The lookup table (Table 2 of the paper)

| CO₂ (mol %) | SR* | Pentane (kg/s) | Brine (kg/s) | Net power, DWSIM (kW) | Approach E1 / E2 (°C) | Reinjection (°C) |
|---:|---:|---:|---:|---:|---:|---:|
| 0.5 | 0.671 | 317 | 268 | 27,612 | 8.3 / 9.1 | 92.4 |
| 1.0 | 0.681 | 315 | 270 | 27,098 | 7.6 / 8.8 | 91.8 |
| 1.5 | 0.689 | 313 | 272 | 26,310 | 7.1 / 8.5 | 91.3 |
| 2.0 | 0.698 | 311 | 274 | 25,540 | 6.5 / 8.1 | 90.9 |
| 2.5 | 0.704 | 309 | 276 | 24,745 | 6.2 / 7.8 | 90.5 |
| 3.0 | 0.710 | 307 | 278 | 23,921 | 5.8 / 7.4 | 90.2 |

At high CO₂ the brine reinjection floor (90.2 °C) becomes binding, which is why the compensation saturates.

![Constraint margins at the optimum](figures/constraints.png)

## Use it

```bash
git clone https://github.com/ashutosh581/geothermal-orc-surrogate
cd geothermal-orc-surrogate
pip install -r requirements.txt
```

**Read setpoints for a measured CO₂ level**

```bash
python examples/01_lookup.py 1.2
```
```
CO2 in flashed steam: 1.20 mol %  (interpolated between verified levels)
  split ratio to steam heater E1 : 0.684
  pentane flow                   : 314 kg/s
  brine flow                     : 271 kg/s
  expected net power             : 26,783 kW
```

```python
from orc_setpoints import SetpointSchedule
s = SetpointSchedule.published().lookup(2.0)
s.split_ratio, s.pentane_flow_kg_s, s.brine_flow_kg_s, s.verified   # (0.698, 311.0, 274.0, True)
```

Values between the six verified CO₂ levels are linear interpolations, which are convenient but not verified optima. Each result therefore carries a `verified` flag. CO₂ outside 0.5–3.0 % is refused rather than extrapolated.

**Other examples**

| Script | What it does |
|---|---|
| `examples/02_co2_penalty.py` | The E1 coefficient DWSIM receives at each CO₂ level; rebuilds Table 1's heat-duty columns from Eq. 5 |
| `examples/03_pches_demo.py` | The full pipeline (sampling → forest → seeding → DE → Powell → re-check) on a small stand-in problem |
| `examples/04_figures.py` | Redraws the figures in `figures/` from the published tables |

**Tests**: `pytest` checks the lookup against Table 2, the penalty equations against Table 1, the internal consistency of the reported numbers, and that PCH-ES finds a known constrained optimum.

## What is here, and what is not yet

```
data/            Tables 1, 2, 3–4 and A2 of the paper as CSV; all fixed parameters (Appendix A1) as JSON
orc_setpoints/   schedule.py (lookup) · ncg.py (CO₂ penalty) · surrogate.py · pches.py (optimiser)
                 dwsim_bridge.py (template for driving DWSIM from Python)
examples/        runnable scripts, incl. the stand-in optimisation problem
figures/         figures generated from the tables
docs/            the live setpoint explorer (GitHub Pages)
tests/           pytest suite
```

**Not public yet:**
- the DWSIM flowsheet;
- the 5,000-run dataset (the paper states it is available on request).

`examples/03_pches_demo.py` therefore runs the optimiser on a stand-in problem with a known answer. That problem has the same features as the plant: a knee, a split-ratio optimum pinned against a limit, and a capped flow. It is **not** the plant. [`dwsim_bridge.py`](orc_setpoints/dwsim_bridge.py) shows how the optimiser drives DWSIM through its Automation API. It is a template to adapt to a flowsheet and has not been run here.

The paper does not report three settings:
- the forest's hyperparameters (this code defaults to 100 trees);
- the stagnation threshold that hands DE over to Powell;
- the number of stalled generations before that handover.

The code's choices for these are documented in each module.

## Cite

```bibtex
@article{dev2026geothermal,
  title   = {Surrogate-assisted optimisation of a dual-source geothermal organic Rankine cycle under {CO2/NCG} variability: optimal split-ratio and setpoints},
  author  = {Dev, Ashutosh and Choudhary, Anu and Burnell, John G. and Rayudu, Ramesh Kumar},
  journal = {Energy Conversion and Management},
  volume  = {367},
  pages   = {121872},
  year    = {2026},
  doi     = {10.1016/j.enconman.2026.121872}
}
```

## Licence

- **Code:** MIT, see [LICENSE](LICENSE).
- **Data tables:** reproduced from the open-access article, published under CC BY 4.0.

Te Herenga Waka — Victoria University of Wellington · Earth Sciences New Zealand.
Author: [Ashutosh Dev](https://ashutoshdev.com.np)
