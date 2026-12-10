# 05 · Meshing: what failed, why, and how I fixed it

The mesh took more engineering than anything else in this project. The final mesh is **hex where the physics is hard and tets where the geometry is awkward**, and it got there through two failed attempts. This page is the story, with the reasoning at each step.

<p align="center"><img src="../images/mesh/mesh_01_overall.png" width="100%" alt="Final mesh"></p>

## The one rule behind every problem: sweepability

A **sweep** (and each block of a **MultiZone** mesh) builds hexahedra by meshing one face, the *source*, and copying that 2-D mesh layer by layer through the body to the *target*. That only works when:

1. **source and target have the same outline**, so each layer is a copy of the last, and
2. **every side face is split only along or straight across the sweep direction.**

Once bodies share topology (needed for conformal fluid–solid coupling), each body's neighbours are **imprinted** onto its faces. Imprints decide whether a body is sweepable.

<p align="center"><img src="../images/diagrams/sweepability.svg" width="100%" alt="Sweepable vs not sweepable"></p>

## The iteration history

```mermaid
flowchart TD
    A["Air box around fins,<br/>fins subtracted"] -->|"cross-section changes:<br/>full box → comb"| B["Not sweepable as one body"]
    B --> C["S4: split air at y = 45 and y = 65<br/>50 channel boxes + 2 ducts"]
    C --> D["Attempt 1<br/>fins + channels: Sweep<br/>ducts + package: MultiZone (auto)<br/>pipe: Sweep"]
    D -->|"MultiZone failed:<br/>package + both ducts"| E["Diagnosis<br/>package: top/bottom imprints differ<br/>ducts: 51-face imprinted source"]
    E --> F["Attempt 2<br/>package: patch-conforming tets<br/>ducts: MultiZone, manual source + tet fallback"]
    F -->|"failed: heat pipe + ducts"| G["Diagnosis<br/>pipe: cold-plate edge imprints<br/>its underside at an angle<br/>ducts: blocking still fails"]
    G --> H["Final<br/>hex sweep: fins + 50 channels<br/>tets: ducts, package, pipe<br/>pyramids at the hex/tet faces"]
    H --> I["Meshed, conformal,<br/>exported to Fluent"]
```

### Step 0 — Make the fin region sweepable *before* meshing

An air box with the fins subtracted is not sweepable: its cross-section changes from a full 60 × 9 mm rectangle upstream to a comb between the fins. Splitting the air at the fin leading and trailing edges (y = 45, 65) turns the fin region into **50 identical 0.9 × 20 × 8.6 mm boxes** and a fin stack whose two ends are the same comb. Each of those sweeps perfectly. I made this decision in CAD because it is cheaper than fighting the mesher afterwards.

### Attempt 1 — "MultiZone meshing failed during meshing of blocks"

<p align="center"><img src="../images/mesh/fail_01_multizone_package_and_ducts.png" width="80%" alt="First failure"></p>

My first mesh ran Sweep on the fin region (it worked) and automatic MultiZone on the package and both air ducts (it did not). Reading the highlighted geometry:

- **Package:** every box carries *different* imprints top and bottom. The cold plate's underside shows the die and memory rectangles; its top shows the **curved outline of the heat pipe**. Swept in Z, the ends don't match; swept in X or Y, those curves cut the side faces at an angle. No direction satisfies both rules.
- **Air ducts:** plain boxes, but the face against the fins is imprinted into **51 strips** (50 channel faces and the comb of the fin stack). Left on "automatic", MultiZone most likely tried to sweep across those strips instead of along Y.

**Fix:** package → patch-conforming tetrahedra (it only conducts heat, so tets are entirely adequate); ducts → MultiZone with **Manual Source** = the imprinted face, so it is forced to sweep along Y, with a tet/pyramid fallback.

### Attempt 2 — the heat pipe and the ducts fail

- **Heat pipe:** the cold plate's edge at x = 32 crosses the underside of the pipe **at an angle**, on the sloped section, and shared topology imprints that line onto the pipe. A sweep side face split obliquely breaks rule 2. Switching the cold plate to tets in attempt 1 made it worse: the shared face became triangles where the pipe's sweep wanted quads.
- **Ducts:** MultiZone still could not block 51 strips (0.3 mm fin footprints, a 0.4 × 60 mm base strip) carried 15 mm back onto one plain inlet face.

**Fix:** tets for the heat pipe (its k_eff = 15 000 W/m·K makes the result insensitive to cell shape) and tets for the ducts, growing from the 0.15 mm quads of the fin region. Where a tet body meets a hex face, the mesher inserts **pyramids**, so the mesh stays conformal with no hanging nodes.

### The final strategy

| Region | Method | Size | Why |
|---|---|---|---|
| Fin stack + 50 channels | **Hex sweep along Y**, manual source/target | 0.15 mm across (6 cells per 0.9 mm gap, 2 per 0.3 mm fin), 0.5 mm along the flow | This is where the boundary layers and the heat transfer are; the geometry is clean boxes |
| Upstream / downstream air | Patch-conforming tets, pyramids at the fin face | 0.6 mm, grown from 0.15 mm | Imprinted face defeats blocking; the flow there is simple |
| Package (substrate, die, memory, cold plate) | Patch-conforming tets | 0.5 mm | Mismatched top/bottom imprints; conduction only |
| Heat pipe | Patch-conforming tets | 0.5 mm | Oblique imprint; very high k makes it mesh-insensitive |

<p align="center"><img src="../images/mesh/mesh_06a_side_section_crop.png" width="100%" alt="Side section through one channel"><br>
<sub>Side section through one fin gap (x = 100.45 mm), flow left to right: tet upstream air → <b>hex channel</b> (swept along Y) → tet downstream air, with the tet heat pipe underneath.</sub></p>

<table>
<tr>
<td width="50%"><img src="../images/mesh/mesh_06b_interface_zoom.png" alt="hex/tet interface"><br><sub>Zoom on the fin leading edge (y = 45): the tets shrink to the 0.15 mm face size of the hex channel and join it through pyramids. No hanging nodes.</sub></td>
<td width="50%"><img src="../images/mesh/mesh_02_fin_region.png" alt="Fin region"><br><sub>Fin region surface mesh: swept fins and channels between the two tet ducts.</sub></td>
</tr>
<tr>
<td colspan="2"><img src="../images/mesh/mesh_08a_package_crop.png" alt="Package section"><br><sub>Section through the package (x = 7 mm): cold plate, die, memory package and substrate in patch-conforming tets, each following its imprints; the heat pipe sits on top.</sub></td>
</tr>
</table>

### Mesh statistics (exported by [`meshing/export_images_mechanical.py`](../meshing/export_images_mechanical.py))

| Region | Method | Elements |
|---|---|---|
| Fin stack | hex sweep | 272 640 |
| 50 fin-gap channels | hex sweep | 639 600 |
| **Hex subtotal** | | **912 240** |
| Upstream + downstream air | tets + pyramids | 1 717 058 |
| Heat pipe | tets | 311 768 |
| Package (substrate, die, memory, cold plate) | tets | 109 097 |
| **Total** | | **3 050 163 elements, 1 316 500 nodes** |

Raw per-body counts: [`results/mesh_stats.txt`](../results/mesh_stats.txt).

### Why patch-conforming tets, not patch-independent

Patch-independent tets may absorb faces smaller than their tolerance. The 0.3 mm fin footprints on the duct faces are exactly that size. If they were absorbed, the tet side of a shared face would no longer match the hex side, breaking the conformal interface that lets Fluent couple heat without interfaces, and blurring the named-selection boundaries. Patch-conforming guarantees every shared face is meshed exactly as its swept neighbour expects.

## What works and what doesn't: summary

| Approach | Result | Lesson |
|---|---|---|
| Split the air into sweepable boxes in CAD | ✅ clean hex in the fin region | decide the mesh method while building the geometry |
| Automatic MultiZone on imprinted boxes | ❌ failed twice | automatic source selection cannot see the "obvious" direction through 51 imprints |
| Sweep on a body with an oblique imprint | ❌ failed | rule 2 is about *side* faces, not just ends |
| Tets with pyramid transition next to hex | ✅ robust, conformal | spend hex where the physics needs it, tets elsewhere |
| Hex everywhere (extend fin/channel planes through the ducts, ~200 bodies) | not done | possible; only worth it if the tet ducts were shown to affect the results |

## The meshing script

[`meshing/heatsink_half_mesh_mechanical.py`](../meshing/heatsink_half_mesh_mechanical.py) (IronPython, Ansys Meshing 2025 R2) does all of the above in one run:

- recognises all 58 bodies by **bounding box**, calibrating units from the model extents, so renamed or re-imported bodies still work;
- refuses to run if shared topology is missing (no shared faces found);
- creates every named selection used in Fluent;
- applies the sweep/tet strategy with direction-aware hard edge sizing (X across the gaps, Y along the flow);
- reports elements per body group and flags any body that did not mesh.

It went through four versions during this project; the debugging history is in the [decision log](decision_log.md).

## Mesh budget and the open question

I budgeted the fin region at 400 × 60 cells per Y-layer × 40 layers ≈ 0.96 M hex; the mesher produced **0.91 M**, within 5 %. The total came out at **3.05 M** instead of the ~2 M I estimated, because the duct tets (1.72 M) grow away from the 0.15 mm fin face more slowly than my 0.6 mm average assumed. For an Ansys Student licence (≈ 1 M cells), GAP_SIZE = 0.2 mm, Y_SIZE_FIN = 0.75 mm and coarser duct tets (1.0 mm) bring it down to roughly 1 M; converting the tet zones to polyhedra in Fluent cuts the cell count by a further 3–5×.

**Is 6 cells per gap enough?** The pressure drop is the most mesh-sensitive output here, because it depends directly on the wall shear in the 0.9 mm gaps. The CFD gives **30.1 Pa against 30.3 Pa** from the developing-flow correlation (0.6 %), so the gap resolution already captures the wall shear. (An early report said 15.1 Pa and pointed at the mesh; it turned out to be a report that averaged inlet and outlet together. The story is in [07](07_results.md#the-pressure-drop-that-was-off-by-exactly-a-factor-of-two).) The formal check is still a 6 → 9 → 12 cells-per-gap study evaluated with the GCI method ([`analysis/gci.py`](../analysis/gci.py), tested against Celik et al. 2008).
