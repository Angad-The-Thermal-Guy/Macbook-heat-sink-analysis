# 06 · Fluent setup and proof of convergence

Every setting is in [`cfd/case.yaml`](../cfd/case.yaml). This page gives the reasoning.

## Models

| Setting | Value | Reason |
|---|---|---|
| Solver | pressure-based, steady | low-speed incompressible flow, steady design point |
| Energy | on | conjugate heat transfer |
| Viscous | **laminar** | Re ≈ 470 in the gaps (D_h = 1.63 mm, u = 4.19 m/s) |
| Gravity / buoyancy | off | Gr/Re² ≪ 1, forced convection |
| Radiation | off | surfaces below 61 °C in a closed duct |
| Precision | single | double-precision check is an open item |

## Materials

| Zone | Material | k (W/m·K) | Note |
|---|---|---|---|
| Air | Fluent default air | 0.0242 | ρ 1.225, c_p 1006.43, μ 1.7894 × 10⁻⁵ (confirmed by the inlet mass flow) |
| Cold plate | copper | 387.6 | |
| Heat pipe | effective solid | **15 000** | stands in for the vapour core; sensitivity in [03](03_thermal_resistance_model.md) |
| Fin stack | aluminium | 202.4 | |
| Die | silicon | 148 | |
| Substrate | orthotropic | 20 / 20 / 0.6 | copper planes in laminate: conducts in-plane, poorly through-thickness |
| Memory packages | mould + die | 3.0 | |

<p align="center"><img src="../images/monitors/orthotropic_substrate_dialog.png" width="300" alt="Orthotropic substrate"><br><sub>Orthotropic conductivity: directions 0 and 1 are X and Y; direction 2 (through-thickness) is their cross product, Z.</sub></p>

## Methods and controls

Coupled pressure–velocity scheme (robust when solid and fluid conductivities differ by ~6 × 10⁵), least-squares gradients, second-order pressure, momentum and energy, warped-face gradient correction (helps the tet/pyramid zones). Flow Courant 50, explicit relaxation 0.5/0.5, energy under-relaxation 1.0.

## The two-stage solve

Because the air properties are constant, **the flow field does not depend on temperature**. So I solved it in two stages (Solution › Controls › Equations):

1. **Flow only** (~208 iterations), until Δp and the mass balance were flat.
2. **Energy** to convergence, with the converged flow field.

That gives the same answer as solving both together, and each stage converges far faster, because the slow part (conduction through solids with large conductivity ratios) no longer drags the momentum equations along.

## Convergence: what I accepted and why

| Check | Target | Result | Verdict |
|---|---|---|---|
| Mass imbalance, inlet vs outlet | < 0.1 % | 5.73 × 10⁻⁸ / 1.9845 × 10⁻³ kg/s = **0.003 %** | pass |
| Net heat balance (all boundaries + source) | < 1 % of 20 W | −0.101 W = **0.50 %** | pass |
| Air enthalpy rise ṁ c_p ΔT | = 20 W | 1.9845 × 10⁻³ × 1006.43 × 10.11 = **20.20 W** | pass (1 %) |
| Δp monitor | flat | 15.05 Pa from iteration ~15 | flat, but **wrongly defined**: see note |
| T_die,max monitor | flat | 333.91 K | pass |
| Scaled continuity residual | — | plateau ≈ 2 × 10⁻² | explained below |

**Note on the Δp monitor.** The report was set up as one area-weighted average over the inlet and outlet together, which returns (p_in + p_out) / 2, not p_in − p_out. A monitor can be perfectly flat and still measure the wrong thing; converging tells you nothing about whether the definition is right. The correct value, from separate averages in CFD-Post, is **30.13 Pa** ([07](07_results.md#the-pressure-drop-that-was-off-by-exactly-a-factor-of-two)). To define it correctly in Fluent: two separate Surface Report Definitions (area-weighted average of static pressure, one on `inlet`, one on `outlet`), then an Expression report `{p_in} - {p_out}`.

<table>
<tr>
<td><img src="../images/monitors/residuals.png" alt="Residuals"><br><sub>Residuals: flow stage, then energy switched on at ~iteration 209.</sub></td>
<td><img src="../images/monitors/t_die_max.png" alt="T die max"><br><sub>T_die,max: flat at 308 K during the flow stage, then rises and settles.</sub></td>
</tr>
<tr>
<td><img src="../images/monitors/delta_p.png" alt="Delta p"><br><sub>Δp monitor: flat at 15.05 Pa within ~15 iterations. Flat, but half the true value: it averaged inlet and outlet together.</sub></td>
<td><img src="../images/monitors/heat_balance.png" alt="Heat balance"><br><sub>Heat balance: +20 W (source, nothing leaving yet) → ~0 as the energy equation converges.</sub></td>
</tr>
</table>

**The continuity residual question.** The scaled continuity residual stalled around 2 × 10⁻² and never reached 10⁻⁴. I did not accept "the plot looks flat"; I checked the physical quantity directly:

<p align="center"><img src="../images/monitors/mass_flux_report.png" width="420" alt="Mass flow report"></p>

Net mass imbalance 5.7 × 10⁻⁸ kg/s, **0.003 % of the inlet flow**, about 35× better than the usual 0.1 % limit. The stall is a normalisation artefact: Fluent scales continuity by its largest value in the first five iterations, and hybrid initialisation had already produced a nearly correct flow field, so that reference value was small. When the residual and the conservation check disagree, the conservation check wins.

The same mass-flow number settled another question: 1.9845 × 10⁻³ kg/s is exactly 1.225 × 3 × 5.4 × 10⁻⁴, so the run used **Fluent's default air**, which I then used consistently in the hand calculations.

## Converged vs accurate

"Converged" means the equations are solved on this mesh with these settings: the four checks above. "Accurate" means the answer reflects the physics, which needs mesh independence and validated inputs. The temperature results pass every hand-calc cross-check; the pressure drop does not yet (see [07](07_results.md)).
