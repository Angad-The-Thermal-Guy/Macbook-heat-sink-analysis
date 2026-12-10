# 02 · Geometry and how it evolved

The model was built in SolidCraft (a parametric CAD tool) and then **rebuilt independently in CadQuery** from a single parameter file, [`params/heatsink.yaml`](../params/heatsink.yaml). Every body of every stage matches the SolidCraft volume to **1.3 × 10⁻¹⁰ relative error** ([`cad/verification.json`](../cad/verification.json)).

<p align="center"><img src="../images/renders/stages_strip.png" width="100%" alt="Design stages S0 to S4"></p>

## Stage table

| Stage | What changed | Why | Bodies | Volume (mm³) |
|---|---|---|---|---|
| **S0** | Package + cold plate + two 8 × 2 mm heat pipes + two fin stacks | First pass at the architecture | 9 | 22 278.04 |
| **S1** | **One** heat pipe, centred over the die | **My correction**: the reference uses a single pipe; the first build had two | 8 | 17 479.98 |
| **S2** | Heat pipe widened 8 → **12 mm** | One pipe now carries the whole load: +53 % cross-section (15.1 → 23.1 mm²) cuts its axial resistance by a third | 8 | 20 009.26 |
| **S3** | Cut at the symmetry plane x = 0; air box around the fin stack; fins subtracted from the air | Half the cells for the same answer; air domain shares every fin surface | 7 | 33 944.63 |
| **S4** | Air split at y = 45 and y = 65 → upstream, **50 fin-gap channels**, downstream | Makes the fin region sweepable for an all-hex mesh (see [05](05_meshing_story.md)) | 58 | 33 944.63 |

S2 is the released cooler geometry; S4 is the CFD-ready version of it.

## Key dimensions (mm)

| Part | Size | Position |
|---|---|---|
| Substrate | 60 × 40 × 1.0 | z 0 – 1.0 |
| SoC die | 28 × 24 × 0.8 | z 1.0 – 1.8, centred |
| Memory packages (2) | 10 × 16 × 0.8 | x = ±22 |
| Cold plate (copper) | 64 × 44 × 1.2 | z 1.8 – 3.0 |
| Heat pipe | 12 × 2 obround, R 15 bends | z 3 – 5; crosses the die at y = 0, runs under the fins at y = 55 |
| Fin stack (each side) | 60 × 20 footprint, 0.4 base + 50 fins 0.3 × 8.6 | x 70 – 130, y 45 – 65, z 5 – 14 |
| Air domain (half model) | 60 × 50 × 9 | x 70 – 130, y 30 – 80, z 5 – 14 |

<table>
<tr>
<td><img src="../images/renders/package_exploded.png" alt="Package stack, exploded"><br><sub>Package stack, exploded: substrate, die and memory, cold plate, heat pipe.</sub></td>
<td><img src="../images/renders/fin_stack_closeup.png" alt="Fin stack"><br><sub>Fin stack: 50 fins, 0.3 mm thick at 1.2 mm pitch, on a 0.4 mm base.</sub></td>
</tr>
<tr>
<td><img src="../images/renders/cfd_half_model.png" alt="CFD half model"><br><sub>S3/S4: half model with the air domain (blue).</sub></td>
<td><img src="../images/renders/fluid_domain_split.png" alt="Air split into channels"><br><sub>S4: upstream air, 50 channels between the fins, downstream air.</sub></td>
</tr>
</table>

## Reproduce

```bash
pip install -r requirements.txt
python cad/build_heatsink.py --export   # rebuild S0-S4, verify volumes, write STEP + STL
python cad/render.py                    # all renders and GIFs in images/renders/
```

STL files of each half-model part are in [`cad/exports/stl/`](../cad/exports/stl/) (GitHub shows them as rotatable 3-D views); STEP assemblies of S2 and S4 are in [`cad/exports/`](../cad/exports/). The SolidCraft file I meshed is [`cad/prepared/`](../cad/prepared/).
