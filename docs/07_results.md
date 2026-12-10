# 07 · Results

Converged Fluent results for the half model at 20 W, 3 m/s and 35 °C inlet air (raw values in [`results/results.yaml`](../results/results.yaml), comparison table in [`results/RESULTS.md`](../results/RESULTS.md)).

## Headline numbers

| Quantity | CFD | Hand calculation | Agreement |
|---|---|---|---|
| Die hotspot T_die,max | **333.91 K (60.8 °C)** | 330.8 K, 1-D chain (no spreading) | 3.1 K: the spreading resistance the 1-D model cannot see |
| Die average | 332.49 K (59.3 °C) | — | hotspot only 1.4 K above average |
| Heat-pipe end-to-end drop | 6.8 K (58.4 → 51.6 °C) | 6.2 K (0.312 K/W × 20 W) | 0.6 K |
| Outlet air (mass-weighted) | 318.26 K (45.1 °C) | 318.16 K | 0.1 K |
| Fin base at the pipe | 323.58 K (50.4 °C) | 323.58 K | 0.01 K |
| System resistance R_th | **1.288 K/W** (half), 0.644 K/W (device) | 1.13 K/W (1-D) | |
| Air-side resistance | 0.253 K/W | 0.250 K/W | 1 % |
| Fin convection resistance | 0.519 K/W | 0.521 K/W | 0.4 % |
| Pressure drop (inlet − outlet) | **30.1 Pa** | 30.3 Pa (developing flow + entry/exit) | 0.6 % |
| Mass / heat balance | 0.003 % / 0.50 % | — | converged |

**Power ceiling.** All the physics in this model is linear in Q (constant properties, laminar flow), so with a 100 °C die limit and 35 °C air:

Q_max = (100 − 35) / 1.288 = **50.5 W per half → about 100 W for the whole cooler** at this airflow.

## Global temperature field

<p align="center"><img src="../images/post/post_01_T_global_all_parts.png" width="100%" alt="Global temperature"></p>

One colour scale (34.9 – 60.8 °C) for every part and the mid-height air plane, displayed mirrored about x = 0 so the full cooler is visible (the model itself is the half). The heat path reads straight off the image: the package is the hottest region, the heat pipe carries that heat out at 52 – 58 °C, the fins sit around 49 – 53 °C, and the air enters at 35 °C (dark blue, upstream) and leaves at about 45 °C (green, downstream).

## Each component on its own scale

A shared scale hides what happens inside each part, so every component also gets a contour with its own **local** range.

<table>
<tr>
<td width="50%"><img src="../images/post/post_02_T_solid_soc_die.png" alt="die"><br><sub><b>SoC die, 58.2 – 60.8 °C.</b> The hotspots are along the two long <i>edges</i>, not the centre: the 12 mm heat pipe crosses the middle of the 24 mm die and pulls that band down to ~58.5 °C. Only a 2.5 K spread across the die, because silicon and the copper above spread heat well.</sub></td>
<td width="50%"><img src="../images/post/post_05_T_solid_coldplate.png" alt="cold plate"><br><sub><b>Cold plate, 56.5 – 60.6 °C.</b> Two hot lobes either side of the pipe, directly above the die edges; the pipe footprint is the cool band between them. The imprint pattern that made this body unsweepable is visible in the temperature field.</sub></td>
</tr>
<tr>
<td><img src="../images/post/post_06_T_solid_heatpipe.png" alt="heat pipe"><br><sub><b>Heat pipe, 51.6 – 58.4 °C.</b> Hottest at the evaporator over the die, falling to 51.6 °C at the far end of the condenser. The 6.8 K drop along it matches the hand-calculated axial resistance (0.312 K/W × 20 W = 6.2 K) within 0.6 K.</sub></td>
<td><img src="../images/post/post_07_T_solid_finstack.png" alt="fin stack"><br><sub><b>Fin stack, 48.7 – 53.4 °C.</b> Warmest where the heat pipe enters the stack (x = 70) and coolest at the pipe's dead end (x = 130): with a finite pipe conductivity, the fins nearest the pipe entry do more of the work. A 4.6 K spread across one stack.</sub></td>
</tr>
<tr>
<td><img src="../images/post/post_03_T_solid_substrate.png" alt="substrate"><br><sub><b>Substrate, 56.6 – 60.8 °C.</b> Hot lobes under the die edges; with through-thickness k = 0.6 W/m·K, little heat leaks downward, which is what the orthotropic model is for.</sub></td>
<td><img src="../images/post/post_04_T_solid_dram.png" alt="memory"><br><sub><b>Memory package, 57.2 – 58.5 °C.</b> Unpowered in this model; it is warmed by the cold plate and substrate, hottest at the corner nearest the die.</sub></td>
</tr>
</table>

## Air

<table>
<tr>
<td width="33%"><img src="../images/post/post_08_T_fluid_upstream_midplane.png" alt="upstream"><br><sub><b>Upstream air</b> (mid-height plane, flow bottom to top): uniform 35 °C until it reaches the fins.</sub></td>
<td width="33%"><img src="../images/post/post_09_T_fluid_channels_midplane.png" alt="channels"><br><sub><b>Fin gaps:</b> each 0.9 mm gap heats from 35 °C at entry toward the ~52 °C fin walls along its 20 mm length.</sub></td>
<td width="33%"><img src="../images/post/post_10_T_fluid_downstream_midplane.png" alt="downstream"><br><sub><b>Downstream air:</b> the gap streams mix to ~45 °C before the outlet (mass-weighted 45.1 °C).</sub></td>
</tr>
</table>

<table>
<tr>
<td width="50%"><img src="../images/post/post_11_velocity_midplane.png" alt="velocity"><br><sub><b>Velocity, mid-height plane.</b> About 3 – 4 m/s in the ducts; inside the gaps the flow peaks at 6.5 m/s mid-gap and is zero at the fins.</sub></td>
<td width="50%"><img src="../images/post/post_12_velocity_channel_side.png" alt="velocity side"><br><sub><b>Velocity, side cut through one gap</b> (flow left to right). The air accelerates into the gap to a 6.4 m/s core: the laminar profile is still developing at the trailing edge, as the 38 mm entry length predicts.</sub></td>
</tr>
<tr>
<td><img src="../images/post/post_13_pressure_midplane.png" alt="pressure"><br><sub><b>Static pressure.</b> About 30 Pa upstream, falling to ~0 Pa at the outlet: almost the whole loss happens inside the 20 mm fin gaps. This image is what exposed the wrong Δp report (see below).</sub></td>
<td><img src="../images/post/post_15_streamlines_inlet.png" alt="streamlines"><br><sub><b>Streamlines from the inlet</b>, coloured by speed: straight, attached, laminar flow through every gap.</sub></td>
</tr>
</table>

<p align="center"><img src="../images/post/post_14_T_side_section_x100.png" width="100%" alt="side section temperature"><br><sub>Temperature on the same side cut: 35 °C inlet air, thermal boundary layers growing from the fins, ~45 °C exit air, and the heat pipe (52 °C) underneath, the whole heat path in one image.</sub></p>

## The pressure drop that was off by exactly a factor of two

The first Fluent `del_p` report read **15.07 Pa**. Three hand estimates disagreed with it:

| Estimate | Δp (Pa) |
|---|---|
| Parallel plates, fully developed: Δp = 12 μ u L / g² | 22.2 |
| Rectangular duct, fully developed (Shah & London fRe) | 23.8 |
| Developing flow (Shah apparent friction, x⁺ = 0.022) + entry/exit (K_c − K_e) | **30.3** |

Developing flow can only *add* loss to the fully developed value, so no physical argument puts the answer below 22 Pa. My first suspect was the mesh: 6 cells across a 0.9 mm gap might under-resolve the wall shear. But the pressure contour above did not look like 15 Pa: it showed **about 30 Pa upstream and 0 Pa downstream**. A solver cannot report half of what its own field shows, so the fault had to be in the report, not the physics.

**The check.** CFD-Post, Function Calculator, `areaAve(Pressure)` on each boundary separately:

| Surface | areaAve(p) |
|---|---|
| inlet | 30.1335 Pa |
| outlet | −3.5 × 10⁻⁵ Pa (pressure outlet at 0 Pa gauge) |
| **Δp = p_in − p_out** | **30.13 Pa** |

The original report was one area average taken over the inlet and outlet *together*. The two faces have the same area (same duct cross-section), so

  p̄ = (A·p_in + A·p_out) / (2A) = (30.13 + 0) / 2 = **15.07 Pa**,

exactly the reported number. The corrected CFD value, **30.13 Pa, is 0.6 % below the developing-flow hand estimate.** It also includes the short smooth ducts up- and downstream; their laminar friction is small next to the 0.9 mm gaps, which is consistent with the near-exact match.

**What it says about the mesh.** The "6 cells per gap is too coarse" hypothesis is not needed: with 6 cells across the gap the wall shear already reproduces the apparent-friction correlation within 1 %. The GCI study is still the formal proof (item 1 below), but it is no longer explaining a 50 % error.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="../images/charts/pressure_drop_dark.png">
  <img src="../images/charts/pressure_drop_light.png" width="100%" alt="Pressure drop comparison">
</picture>

**Lesson:** a report definition is code, and it needs checking like code. Cross-check every scalar against the field it summarises.

## Open items and next steps

1. **Mesh independence.** Run 6 → 9 → 12 cells per gap and evaluate with GCI ([`analysis/gci.py`](../analysis/gci.py), tested against Celik et al. 2008). Acceptance: T_die,max moves less than 0.5 K and Δp less than 3 %.
2. **Double precision.** The case ran in single precision. With a solid/fluid conductivity ratio of ~6 × 10⁵, a double-precision re-run is recommended before using the numbers for design values.
3. **Air properties.** The run used Fluent's default air (ρ = 1.225); 35 °C air (ρ = 1.145) would raise ΔT_air by ~7 %, about 0.7 K at the outlet.
4. **Heat pipe.** Replace the 15 000 W/m·K effective solid with a measured or vendor R_pipe, the second-largest sensitivity.
5. **Fan.** Add a fan curve so Δp sets the operating point instead of a fixed 3 m/s.
