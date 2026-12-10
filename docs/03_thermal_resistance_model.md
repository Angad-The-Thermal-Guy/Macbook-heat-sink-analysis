# 03 · Thermal resistance path, hand calculations and modelling simplifications

Before trusting a single contour, I predicted every link of the heat path by hand. The code is [`analysis/hand_calcs.py`](../analysis/hand_calcs.py); the numbers below are what it prints. All quantities are for the **half model, Q = 20 W**.

<p align="center"><img src="../images/diagrams/heat_path.svg" width="100%" alt="Heat path from die to air"></p>

## The network

Heat leaves the die and passes through three resistances in series:

$$
T_{die} - T_{in} = Q\,\big(R_{cond} + R_{conv} + R_{air}\big)
$$

<p align="center"><img src="../images/diagrams/resistance_network.svg" width="100%" alt="Resistance network"></p>

| Link | What it is | Hand (K/W) | CFD (K/W) | Difference |
|---|---|---|---|---|
| R_air | air heats up between the inlet and the stack's mean temperature | 0.250 | 0.253 | −1 % |
| R_conv | fins to air | 0.521 | 0.519 | +0.4 % |
| R_cond | die → paste → cold plate → heat pipe → fin base | 0.361 (1-D) | 0.516 | −30 % (expected, see below) |
| **Total** | | 1.133 | **1.288** | |

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/charts/resistance_hand_vs_cfd_dark.png">
  <img src="../images/charts/resistance_hand_vs_cfd_light.png" width="100%" alt="Hand vs CFD resistances">
</picture>

## 1. Air side: R_air

<details><summary><b>Derivation</b></summary>

Inlet area (half model): A_in = 60 mm × 9 mm = 5.4 × 10⁻⁴ m²

Mass flow (Fluent default air, ρ = 1.225 kg/m³):

ṁ = ρ V A_in = 1.225 × 3 × 5.4 × 10⁻⁴ = **1.9845 × 10⁻³ kg/s**  (Fluent reported 1.9845003 × 10⁻³)

Bulk temperature rise:

ΔT_air = Q / (ṁ c_p) = 20 / (1.9845 × 10⁻³ × 1006.43) = **10.01 K**  (CFD: 318.26 − 308.15 = 10.11 K)

The fins see, on average, the mean of inlet and outlet air, so the "caloric" resistance to the mean air temperature is

R_air = 1 / (2 ṁ c_p) = 1 / (2 × 1.9845 × 10⁻³ × 1006.43) = **0.250 K/W**
</details>

## 2. Fins to air: R_conv

<details><summary><b>Derivation</b></summary>

**Flow in the gaps.** Open area = 50 gaps × 0.9 mm × 8.6 mm = 387 mm², 72 % of the inlet, so

u_ch = 3 × 540 / 387 = **4.19 m/s**

Rectangular-gap hydraulic diameter D_h = 4A/P = 4(0.9 × 8.6) / 2(0.9 + 8.6) = 1.63 mm → **Re = ρuD_h/μ = 467**: laminar, with a wide margin.

Entry lengths: hydrodynamic 0.05 Re D_h = **38 mm**, thermal 0.05 Re Pr D_h = **28 mm**. The stack is only 20 mm long, so the flow is **developing over the entire fin length**. A fully developed Nusselt number would under-predict h, so I used a developing-flow correlation.

**Heat transfer coefficient.** Gap aspect ratio 0.9/8.6 = 0.105, so the gap behaves like parallel plates (D_h = 2 × 0.9 = 1.8 mm, Re = 516, Pr = 0.744). Stephan's correlation for simultaneously developing flow between isothermal plates:

Nu_m = 7.55 + 0.024 x*⁻¹·¹⁴ / (1 + 0.0358 Pr⁰·¹⁷ x*⁻⁰·⁶⁴),  x* = L / (D_h Re Pr) = 0.0289

→ Nu_m = **8.57**, h = Nu k / D_h = 8.57 × 0.0242 / 1.8 × 10⁻³ = **115 W/m²K**

**Fin efficiency.** The fins touch the adiabatic lid, so each fin is a straight fin with an insulated tip:

m = √(2h / k t) = √(2 × 115 / (202.4 × 0.3 × 10⁻³)) = 61.6 m⁻¹,  mL = 61.6 × 8.6 × 10⁻³ = 0.530

η = tanh(mL) / mL = **0.916**

**Conductance.** Fin area 50 × 2 × 20 × 8.6 mm = 0.0172 m², exposed base 0.0009 m²:

hA = 115 × (0.916 × 0.0172 + 0.0009) = **1.92 W/K** → R_conv = **0.521 K/W**
</details>

## 3. Die to fin base: R_cond

<details><summary><b>Derivation (1-D chain)</b></summary>

| Element | Formula | Value (K/W) |
|---|---|---|
| Half the die (0.4 mm silicon) | t / (k A) = 0.4 × 10⁻³ / (148 × 336 × 10⁻⁶) | 0.008 |
| Thermal paste (0.05 mm, k = 5) | 5 × 10⁻⁵ / (5 × 336 × 10⁻⁶) | 0.030 |
| Cold plate (1.2 mm copper) | 1.2 × 10⁻³ / (387.6 × 336 × 10⁻⁶) | 0.009 |
| **Heat pipe** | L_eff / (k_eff A) = 0.1081 / (15 000 × 23.14 × 10⁻⁶) | **0.312** |
| Fin base (0.4 mm aluminium under the 12 mm pipe strip) | 0.4 × 10⁻³ / (202.4 × 60 × 12 × 10⁻⁶) | 0.003 |
| **Sum** | | **0.361** |

Heat-pipe effective length: the half-pipe centreline is 158.1 mm (two straights, a 60.5° bend pair and the slant), split into evaporator 39.9 mm (over the cold plate), adiabatic 58.2 mm and condenser 60.0 mm (under the fins):

L_eff = L_a + (L_e + L_c)/2 = 58.2 + (39.9 + 60.0)/2 = **108.1 mm**
</details>

**Why the 1-D chain reads 30 % low, and why that is the right answer.** A 1-D chain assumes heat crosses every layer uniformly over its full area. In reality heat enters the heat pipe over a 12 mm strip, has to spread through 2 mm of pipe thickness, leaves the pipe over a 12 × 60 mm strip, and then spreads sideways through a 0.4 mm fin base into fins that extend 4 mm beyond the pipe on each side. Those **spreading (constriction) resistances** are invisible to a 1-D model. The CFD captures them: 0.516 − 0.361 = **0.155 K/W, about 3.1 K at 20 W**. A 3-D model is worth having for exactly this.

## Where the temperature rise goes

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/charts/temperature_budget_dark.png">
  <img src="../images/charts/temperature_budget_light.png" width="100%" alt="Temperature budget">
</picture>

Fins-to-air convection and die-to-fins conduction each account for **40 %**. That is the main design insight: improving only one of them can never buy more than 40 %, so a bigger fin stack alone or a better heat pipe alone will both hit diminishing returns.

## Which unknown matters most?

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/charts/sensitivity_tornado_dark.png">
  <img src="../images/charts/sensitivity_tornado_light.png" width="100%" alt="Sensitivity tornado">
</picture>

The convection coefficient dominates (+9.6 K if h is halved), followed by the heat-pipe effective conductivity (+6.2 K if halved) and the airflow (+5.6 K). Paste conductivity barely matters at this die size (±0.6 K). The heat pipe's k_eff is the input I can least verify, which is why it is on the [next-steps](07_results.md#open-items-and-next-steps) list.

## Modelling simplifications and why each is acceptable

| Simplification | Justification | Effect |
|---|---|---|
| **Half model, symmetry at x = 0** | Package, pipe and fin stacks are mirror-symmetric; one fan stream per side | Half the cells. Assumes equal fan flow and pipe performance on both sides |
| **Heat pipe as a solid with k_eff = 15 000 W/m·K** | Standard engineering approach for steady state; wick and vapour flow are not resolved | R_pipe ≈ 0.31 K/W. Sensitivity ±50 % shown above |
| **Fan as a uniform 3 m/s inlet** | The fin stack, not the fan, is the object of study | No fan curve; Δp is reported, not matched to a fan |
| **Laminar flow** | Re ≈ 470 in the gaps, far below transition | Correct regime; SST would be needed above Re ≈ 2000 |
| **No radiation** | Surfaces below 61 °C in a closed duct | Under ~2 % of the heat |
| **Adiabatic lid, duct walls and external solid faces** | Chassis conduction is out of scope | Conservative (slightly over-predicts temperatures) |
| **Thermal paste as a 0.05 mm shell (k = 5)** | Captures the interface resistance without meshing a 50 µm layer | R_TIM ≈ 0.03 K/W |
| **Orthotropic substrate (20 / 20 / 0.6 W/m·K)** | Copper planes in an organic laminate | Little effect: most heat goes up, not down |
| **Constant air properties (Fluent default air)** | ΔT_air ≈ 10 K, small property change | Flow independent of temperature, which allowed the two-stage solve ([06](06_solver_setup.md)) |
