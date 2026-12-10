<div align="center">

# Laptop heat-pipe cooler · conjugate heat transfer CFD

**One heat pipe, 50 fins, a 9 mm-tall stack: how hot does a 40 W laptop chip get, what limits it, and can the CFD be trusted?**

*A MacBook Pro-style cooler, modelled, meshed and solved in Ansys Fluent, with every CFD number cross-checked against hand calculations.*

![Status](https://img.shields.io/badge/status-preliminary%20study%20complete-2ea44f)
![Ansys](https://img.shields.io/badge/Ansys-Meshing%20%7C%20Fluent%20%7C%20CFD--Post%202025%20R2-ffb71b)
![CHT](https://img.shields.io/badge/physics-conjugate%20heat%20transfer-257de0)
![Tests](https://img.shields.io/badge/pytest-13%20passing-2ea44f)
![Python](https://img.shields.io/badge/Python-CadQuery%20%7C%20pyvista%20%7C%20matplotlib-3776ab)

<img src="images/renders/turntable.gif" width="78%" alt="Cooler turntable">

</div>

## In 30 seconds

- **60.8 °C die hotspot** at 20 W per side (40 W device), 35 °C air at 3 m/s. **System resistance 1.288 K/W per half**, 0.644 K/W for the device.
- **CFD and hand calculations agree link by link:** air-side resistance within **1 %**, fin convection within **0.4 %**, fin-base temperature within **0.01 K**, pressure drop within **0.6 %** (30.1 vs 30.3 Pa).
- **The insight:** fin convection and die-to-fin conduction each take **40 %** of the temperature budget, so neither a bigger fin stack nor a better heat pipe alone can buy more than ~40 %. The cooler's ceiling is **~100 W** at a 100 °C die limit.
- **The engineering:** two failed mesh attempts → a sweepability diagnosis → hex where the physics is hard (6 cells across 0.9 mm fin gaps) and tets elsewhere, joined conformally by pyramids.
- **The debugging story:** the first pressure-drop report said 15 Pa, exactly half the hand estimate. The pressure contour showed 30 Pa, so rather than blaming the mesh I took separate inlet and outlet averages: the report had been averaging the two faces together. [The full story](docs/07_results.md#the-pressure-drop-that-was-off-by-exactly-a-factor-of-two).

| | |
|---|---|
| Geometry verified against CAD | 58 bodies, 1.3 × 10⁻¹⁰ relative volume error |
| Mass / heat balance | 0.003 % / 0.50 % |
| Gap Reynolds number | ≈ 470 (laminar, developing over the full 20 mm) |
| Mesh | 3.05 M elements: 0.91 M hex (fins + 50 channels), tets + pyramids elsewhere |

## Contents

1. [Problem and objectives](#1-problem-statement-and-objectives)
2. [Geometry and evolution](#2-geometry-and-how-it-evolved)
3. [Thermal resistance path and simplifications](#3-thermal-resistance-path-hand-calcs-first)
4. [Boundary conditions](#4-boundary-conditions)
5. [Meshing: what failed and how I fixed it](#5-meshing-what-failed-why-and-how-i-fixed-it)
6. [Solver setup and convergence](#6-solver-setup-and-proof-of-convergence)
7. [Results](#7-results)
8. [How I used AI](#8-how-i-used-ai)
9. [Reproduce](#reproduce)

---

## 1. Problem statement and objectives

A thin "Pro" laptop must move tens of watts from a chip in the middle of the board to vents at the back. The standard answer is a **heat-pipe cooler**: copper plate on the chip → flattened heat pipe → fin stacks with blower fans. I modelled one half of that system to answer: *how hot does the chip get, which part of the cooler limits it, and does the CFD agree with first principles?*

<table>
<tr>
<td width="50%"><img src="images/reference/macbook_pro_internals_reference.png" alt="Reference architecture"><br><sub>The reference architecture (third-party teardown photo).</sub></td>
<td width="50%"><img src="images/renders/hero_full_cooler.png" alt="My model"><br><sub>My model: package, cold plate, one 12 × 2 mm heat pipe, two 50-fin stacks.</sub></td>
</tr>
</table>

| Constraint | Value |
|---|---|
| Sustained chip power | 40 W (20 W per half), ASSUMED from public stress tests |
| Air at the stack | 35 °C, 3 m/s |
| Die limit | 100 °C, ASSUMED |
| Fin stack | 9 mm tall, 0.9 mm gaps, fins touching the lid |

→ [Full problem statement and constraints](docs/01_problem_and_objectives.md)

## 2. Geometry and how it evolved

<img src="images/renders/stages_slideshow.gif" width="100%" alt="Design stages">

| Stage  | Change                                                         | Why                                                             |     |
| ------ | -------------------------------------------------------------- | --------------------------------------------------------------- | --- |
| S0     | two 8 mm heat pipes                                            | first pass                                                      |     |
| **S1** | **one pipe**, centred on the die                               | **I caught that the reference uses one pipe**                   |     |
| S2     | pipe 8 → 12 mm wide                                            | one pipe carries everything: +53 % area, −35 % axial resistance |     |
| S3     | half model + air box                                           | symmetry: half the cells, same answer                           |     |
| S4     | air split into upstream / **50 fin-gap channels** / downstream | makes the fin region sweepable for hex cells                    |     |

Every stage was rebuilt independently in CadQuery from [`params/heatsink.yaml`](params/heatsink.yaml) and matches the SolidCraft CAD to 10⁻¹⁰. → [Geometry details](docs/02_geometry_and_evolution.md)

## 3. Thermal resistance path: hand calcs first

<img src="images/diagrams/heat_path.svg" width="100%" alt="Heat path">

Before looking at a single contour I predicted each link by hand ([`analysis/hand_calcs.py`](analysis/hand_calcs.py)):

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/charts/resistance_hand_vs_cfd_dark.png">
  <img src="images/charts/resistance_hand_vs_cfd_light.png" width="100%" alt="Hand vs CFD">
</picture>

<details>
<summary><b>The maths (click)</b></summary>

**Air.** ṁ = ρVA = 1.225 × 3 × 5.4 × 10⁻⁴ = 1.9845 × 10⁻³ kg/s (Fluent: 1.9845003 × 10⁻³).
R_air = 1/(2ṁc_p) = **0.250 K/W**; ΔT_air = Q/(ṁc_p) = 10.0 K (CFD 10.1 K).

**Fins.** u_gap = 3 × 540/387 = 4.19 m/s, D_h = 1.63 mm → Re = 467 (laminar). Entry length 0.05·Re·D_h = 38 mm > 20 mm stack, so the flow is **developing**: Stephan's plate correlation gives Nu = 8.57, h = 115 W/m²K. Fins touch the adiabatic lid: m = √(2h/kt) = 61.6 m⁻¹, η = tanh(mL)/mL = 0.916. hA = 115 × (0.916 × 0.0172 + 0.0009) = 1.92 W/K → **R_conv = 0.521 K/W** (CFD 0.519).

**Conduction.** Die + paste + cold plate + **heat pipe (L_eff = 108 mm, k = 15 000 → 0.312 K/W)** + fin base = 0.361 K/W in 1-D. CFD: 0.516 K/W. The 0.155 K/W gap is **3-D spreading** (heat enters a 12 mm pipe strip and spreads through a 0.4 mm fin base), exactly what a 1-D chain cannot see, and why the 3-D model is worth having.
</details>

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/charts/temperature_budget_dark.png">
  <img src="images/charts/temperature_budget_light.png" width="100%" alt="Temperature budget">
</picture>

**Engineering intuition:** convection and conduction are a 40/40 split, so the next design gain has to come from *both* (more fin area **and** a lower-resistance pipe), not one. A ±50 % sensitivity study puts the convection coefficient first (+9.6 K), the heat pipe second (+6.2 K), and the thermal paste last (±0.6 K). → [Full derivations and simplifications](docs/03_thermal_resistance_model.md)

## 4. Boundary conditions

<img src="images/diagrams/bc_plan_view.svg" width="100%" alt="Boundary conditions">

<table>
<tr>
<td><img src="images/bcs/ns_inlet.png" alt="inlet"><br><sub><code>inlet</code>: 3 m/s, 35 °C</sub></td>
<td><img src="images/bcs/ns_outlet.png" alt="outlet"><br><sub><code>outlet</code>: 0 Pa</sub></td>
<td><img src="images/bcs/ns_symmetry.png" alt="symmetry"><br><sub><code>symmetry</code>: x = 0</sub></td>
</tr>
<tr>
<td><img src="images/bcs/ns_fluid_solid_interface.png" alt="interface"><br><sub><code>fluid_solid_interface</code>: 151 faces, coupled</sub></td>
<td><img src="images/bcs/ns_wall_duct.png" alt="wall duct"><br><sub><code>wall_duct</code>: adiabatic</sub></td>
<td><img src="images/bcs/ns_solid_heatpipe.png" alt="heat pipe"><br><sub><code>solid_heatpipe</code>: k_eff = 15 000 W/m·K</sub></td>
</tr>
</table>

Every named selection is created by my meshing script from geometry, not by hand-picking faces. → [All boundary conditions](docs/04_boundary_conditions.md)

## 5. Meshing: what failed, why, and how I fixed it

<img src="images/mesh/mesh_01_overall.png" width="100%" alt="Final mesh">

The mesh took the most engineering. The key idea is **sweepability**: a sweep copies a 2-D mesh from a source face to a target face, so the two must match, and the side faces may only be split along or across the sweep. Shared topology imprints every neighbour onto a body, and those imprints decide everything.

<img src="images/diagrams/sweepability.svg" width="100%" alt="Sweepability">

| Attempt | What I tried | What happened | Why | Fix |
|---|---|---|---|---|
| 0 | air box minus fins | not sweepable | cross-section changes from full box to comb | **split the air at the fin edges → 50 identical channel boxes** |
| 1 | auto MultiZone on package + ducts | ❌ *"failed during meshing of blocks"* | package: top and bottom imprints differ; ducts: 51-strip imprinted face | package → tets; ducts → manual-source MultiZone |
| 2 | sweep on heat pipe | ❌ pipe + ducts failed | cold-plate edge imprints the pipe **at an angle** | tets for pipe and ducts, **pyramids** at the hex faces |
| ✅ | **hex where the physics is hard, tets where the geometry is** | meshed, conformal | | |

<table>
<tr>
<td width="50%"><img src="images/mesh/fail_01_multizone_package_and_ducts.png" alt="Failure"><br><sub>Attempt 1: MultiZone failure on the package and both ducts.</sub></td>
<td width="50%"><img src="images/mesh/mesh_06b_interface_zoom.png" alt="Hex-tet interface"><br><sub>Final: tets shrink to the 0.15 mm hex face at the fin leading edge and join through pyramids.</sub></td>
</tr>
<tr>
<td colspan="2"><img src="images/mesh/mesh_06a_side_section_crop.png" alt="Side section"><br><sub>Side section through one fin gap: tet upstream air → hex channel → tet downstream air, heat pipe underneath. 3.05 M elements in total, 0.91 M of them hex.</sub></td>
</tr>
</table>

→ [The full meshing story, including what MultiZone does internally and why patch-conforming tets](docs/05_meshing_story.md)

## 6. Solver setup and proof of convergence

Laminar (Re ≈ 470), coupled solver, effective-conductivity heat pipe, orthotropic substrate, paste as a thin shell. Because the air properties are constant, the flow does not depend on temperature, so I **solved flow first, then energy**: same answer, much faster.

The scaled continuity residual stalled at 2 × 10⁻². Rather than trust a flat plot, **I checked conservation directly**: net mass imbalance **5.7 × 10⁻⁸ kg/s (0.003 %)**, heat imbalance **0.10 W (0.5 %)**, and ṁc_pΔT = 20.2 W against the 20 W source. The residual stall is a normalisation artefact of a well-initialised field.

<table>
<tr>
<td><img src="images/monitors/residuals.png" alt="Residuals"></td>
<td><img src="images/monitors/heat_balance.png" alt="Heat balance"></td>
</tr>
</table>

→ [Solver settings and convergence](docs/06_solver_setup.md)

## 7. Results

<img src="images/post/post_01_T_global_all_parts.png" width="100%" alt="Global temperature">

| | CFD | Hand calc |
|---|---|---|
| Die hotspot | **60.8 °C** | 57.7 °C (1-D, no spreading) |
| Fin base | 50.4 °C | 50.4 °C |
| Outlet air | 45.1 °C | 45.0 °C |
| R_th (half / device) | **1.288 / 0.644 K/W** | |
| Power ceiling at 100 °C | **≈ 100 W** device | |
| Pressure drop | **30.1 Pa** | 30.3 Pa (developing flow), **0.6 %** |

<table>
<tr>
<td><img src="images/post/post_02_T_solid_soc_die.png" alt="die"><br><sub>Die: hotspots at the <b>edges</b>; the pipe cools the middle band</sub></td>
<td><img src="images/post/post_05_T_solid_coldplate.png" alt="cold plate"><br><sub>Cold plate: hot lobes beside the pipe footprint</sub></td>
<td><img src="images/post/post_06_T_solid_heatpipe.png" alt="pipe"><br><sub>Heat pipe: 6.8 K end to end (hand calc 6.2 K)</sub></td>
</tr>
<tr>
<td><img src="images/post/post_07_T_solid_finstack.png" alt="fins"><br><sub>Fin stack: warmest where the pipe enters</sub></td>
<td><img src="images/post/post_14_T_side_section_x100.png" alt="side cut"><br><sub>Side cut: air heating along one gap</sub></td>
<td><img src="images/post/post_12_velocity_channel_side.png" alt="velocity"><br><sub>Velocity: 6.4 m/s core, developing laminar flow</sub></td>
</tr>
</table>

**The report that was off by exactly 2×.** The `del_p` monitor converged flat at 15.07 Pa, but no hand estimate allowed less than 22 Pa, and the pressure contour plainly showed ~30 Pa upstream and 0 downstream. Separate area averages in CFD-Post gave p_in = 30.13 Pa and p_out ≈ 0: the report had taken *one* average over both faces, (30.13 + 0)/2 = 15.07 Pa. Corrected, the CFD sits **0.6 % from the developing-flow hand calculation**, and the "mesh too coarse" theory was not needed.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="images/charts/pressure_drop_dark.png">
  <img src="images/charts/pressure_drop_light.png" width="80%" alt="Pressure drop: CFD vs hand estimates">
</picture>

→ [Every component's contour, the flow field, the Δp story and the open items](docs/07_results.md)

## 8. How I used AI

I used an AI assistant as a fast pair of hands: it drove the CAD through an API, drafted the meshing script and hand calculations, and built this repo. **I set the direction, ran all of the Ansys meshing and Fluent work, read every failure, and made the engineering calls**, including catching that the first geometry had two heat pipes instead of one, and refusing to call the solution converged on a flat plot alone. The AI's mistakes and who caught them are listed openly. → [AI workflow](docs/08_ai_workflow.md) · [Decision log](docs/decision_log.md)

## Reproduce

```bash
git clone https://github.com/Angad-The-Thermal-Guy/macbook-heatpipe-cooler-cfd.git
cd macbook-heatpipe-cooler-cfd
pip install -r requirements.txt

python cad/build_heatsink.py --export   # rebuild S0-S4 from params, verify against CAD, export STEP/STL
python cad/render.py                    # renders + GIFs
python analysis/hand_calcs.py           # hand calcs vs CFD, sensitivity, power ceiling
python analysis/make_charts.py          # charts (light + dark)
python results/build_results.py         # results/RESULTS.md
pytest -q                               # 13 checks
```

Ansys side: [`meshing/heatsink_half_mesh_mechanical.py`](meshing/heatsink_half_mesh_mechanical.py) (mesh + named selections), [`cfd/case.yaml`](cfd/case.yaml) (every Fluent setting), [`cfd/export_post_images.cse`](cfd/export_post_images.cse) (CFD-Post images), [`meshing/export_images_mechanical.py`](meshing/export_images_mechanical.py) (mesh images).

```
├── cad/        CadQuery rebuild, verification, STEP/STL, SolidCraft file
├── params/     single source of truth for geometry
├── analysis/   hand calcs, assumptions, sensitivity, GCI, charts
├── meshing/    Ansys Meshing scripts
├── cfd/        Fluent settings, CFD-Post session
├── results/    CFD results and the comparison report
├── docs/       the full write-up
└── tests/      pytest checks
```

---

<sub>Independent study, not affiliated with Apple Inc.; "MacBook Pro" is used only to identify the architecture that inspired the model. All dimensions, materials and loads are my assumptions ([sources](docs/assumptions_and_sources.md)). Code MIT, docs and images CC BY 4.0 (except the third-party reference photo).</sub>
