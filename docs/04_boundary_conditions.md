# 04 · Boundary conditions and named selections

Every boundary in the CFD model comes from a **named selection** that my meshing script creates automatically by geometry (bounding boxes, not body names), so the setup survives a re-import.

<p align="center"><img src="../images/diagrams/bc_plan_view.svg" width="100%" alt="Boundary conditions, plan view"></p>

## Face boundaries

| Named selection | Fluent type | Settings | Physical meaning |
|---|---|---|---|
| `inlet` (y = 30) | velocity inlet | 3 m/s normal, 308.15 K | air delivered by the blower at 35 °C |
| `outlet` (y = 80) | pressure outlet | 0 Pa gauge, backflow 308.15 K, reverse flow prevented | hinge vent to ambient |
| `symmetry` (x = 0) | symmetry | zero normal velocity and heat flux | mirror image of the left half |
| `wall_duct` | wall, no-slip | heat flux 0 | fan shroud, chassis floor and lid around the stack |
| `wall_solid_external` | wall | heat flux 0 (conservative) | exposed solid faces not touching air in the domain |
| `fluid_solid_interface` | coupled wall pair | conjugate heat transfer | every fin and base face wetted by air |
| die ↔ cold plate | coupled wall pair | 0.05 mm shell, k = 5 W/m·K | thermal paste |
| other solid ↔ solid | coupled | zero thickness | soldered / bonded contacts |

<table>
<tr>
<td><img src="../images/bcs/ns_inlet.png" alt="inlet"><br><sub><code>inlet</code>: y = 30 face of the upstream air</sub></td>
<td><img src="../images/bcs/ns_outlet.png" alt="outlet"><br><sub><code>outlet</code>: y = 80 face of the downstream air</sub></td>
</tr>
<tr>
<td><img src="../images/bcs/ns_symmetry.png" alt="symmetry"><br><sub><code>symmetry</code>: x = 0 faces of substrate, die, cold plate and heat pipe</sub></td>
<td><img src="../images/bcs/ns_wall_duct.png" alt="wall_duct"><br><sub><code>wall_duct</code>: sides, floor and lid of the air duct</sub></td>
</tr>
<tr>
<td><img src="../images/bcs/ns_fluid_solid_interface.png" alt="fluid_solid_interface"><br><sub><code>fluid_solid_interface</code>: 151 faces, 18 234 mm² of wetted fin surface</sub></td>
<td><img src="../images/bcs/ns_wall_solid_external.png" alt="wall_solid_external"><br><sub><code>wall_solid_external</code>: remaining solid faces (adiabatic)</sub></td>
</tr>
</table>

## Cell zones

| Named selection | Type | Material | Source |
|---|---|---|---|
| `fluid_upstream`, `fluid_channels`, `fluid_downstream` | fluid | air | — |
| `solid_soc_die` | solid | silicon (k = 148) | **7.44 × 10⁷ W/m³** = 20 W / 2.688 × 10⁻⁷ m³ |
| `solid_coldplate` | solid | copper (387.6) | — |
| `solid_heatpipe` | solid | effective (15 000) | — |
| `solid_finstack` | solid | aluminium (202.4) | — |
| `solid_substrate` | solid | orthotropic (20 / 20 / 0.6) | — |
| `solid_dram` | solid | package (3.0) | — |

<table>
<tr>
<td><img src="../images/bcs/ns_solid_heatpipe.png" alt="heat pipe"><br><sub><code>solid_heatpipe</code></sub></td>
<td><img src="../images/bcs/ns_solid_finstack.png" alt="fin stack"><br><sub><code>solid_finstack</code> (inside the air box)</sub></td>
<td><img src="../images/bcs/ns_solid_coldplate.png" alt="cold plate"><br><sub><code>solid_coldplate</code></sub></td>
</tr>
<tr>
<td><img src="../images/bcs/ns_fluid_upstream.png" alt="upstream"><br><sub><code>fluid_upstream</code></sub></td>
<td><img src="../images/bcs/ns_fluid_channels.png" alt="channels"><br><sub><code>fluid_channels</code>: 50 gap bodies</sub></td>
<td><img src="../images/bcs/ns_fluid_downstream.png" alt="downstream"><br><sub><code>fluid_downstream</code></sub></td>
</tr>
</table>

The die (`solid_soc_die`) and memory package (`solid_dram`) sit under the cold plate, so their highlights are not visible from outside; the [package exploded view](../images/renders/package_exploded.png) shows where they are.

## The heat source, in numbers

Die volume in the half model: 14 × 24 × 0.8 mm = 268.8 mm³ = 2.688 × 10⁻⁷ m³

q‴ = Q / V = 20 / 2.688 × 10⁻⁷ = **7.44 × 10⁷ W/m³**

I checked the die volume in Fluent (Mesh › Info › Volume statistics) before trusting the source, because a mesh-volume error would scale the total heat directly.

## What mirroring the half model does and does not change

| Quantity | Half model | Full device | Why |
|---|---|---|---|
| T_die,max, T_out, Δp | as reported | same | intensive: identical at mirrored points |
| Q, ṁ | 20 W, 1.98 g/s | × 2 | extensive: each half carries its share |
| R_th | 1.288 K/W | **0.644 K/W** | two equal parallel paths: R_full = R_half / 2 |
