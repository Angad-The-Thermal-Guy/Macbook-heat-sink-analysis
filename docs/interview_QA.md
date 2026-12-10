# Interview questions I expect, and my answers

**1. Why model only half?**
The package, pipe and fin stacks are mirror-symmetric about x = 0 and each side has its own fan stream. A symmetry plane halves the cells for the same answer. It assumes both fans deliver the same flow and both pipe legs perform the same; with one fan degraded, I would need the full model.

**2. Why laminar?**
In the 0.9 mm gaps u ≈ 4.2 m/s and D_h = 1.63 mm, so Re ≈ 470, far below transition (~2000 for ducts). Above that I'd switch to SST k-ω; the hex mesh in the gaps would already give y⁺ ≈ 1.

**3. Your 1-D conduction estimate is 30 % below the CFD. Isn't that a failure?**
No, it's the expected direction and size. A 1-D chain assumes uniform heat flux through every layer. Heat actually enters the pipe over a 12 mm strip and leaves it into a 0.4 mm fin base wider than the pipe, so there are spreading resistances. The difference, 0.155 K/W, is the value of doing it in 3-D. If the 1-D estimate had come out *above* the CFD, I would have suspected the CFD.

**4. How do you know the solution is converged when the continuity residual stalled at 2 × 10⁻²?**
I checked conservation directly: net mass imbalance 0.003 % of the inlet flow, heat imbalance 0.5 % of the source, and ṁc_pΔT = 20.2 W against 20 W. The scaled residual is normalised by its early-iteration maximum; with a good hybrid initialisation that reference is small, so the residual looks high even when the flow is converged.

**5. Why did the first meshes fail?**
Sweepability. Shared topology imprints neighbours onto each body. The cold plate has the die and memory outlines on its underside and the curved heat-pipe outline on top, so its ends don't match in any direction. The pipe has the cold-plate edge crossing its underside at an angle. The air ducts carry a 51-strip imprint that defeated automatic MultiZone blocking.

**6. Why not hex everywhere?**
I could, by extending the fin and channel planes through the ducts (~200 bodies). The physics that matters (boundary layers in 0.9 mm gaps) is already in hex; the ducts carry simple flow. I'd do it only if a study showed the tet ducts affect T_die or Δp.

**7. Why patch-conforming tets rather than patch-independent?**
Patch-independent can absorb faces below its tolerance, and the 0.3 mm fin footprints on the duct faces are that size. That would break the conformal match with the hex fin region.

**8. Your first pressure-drop report was half the hand estimate. What was wrong?**
The report, not the physics. Developing flow can only raise the loss above the fully developed 22 Pa, so 15 Pa was impossible, and my first suspect was the mesh (6 cells per gap). But the pressure contour showed 30 Pa upstream and 0 Pa downstream. A field can't contain twice what its own summary says, so I took separate area averages in CFD-Post: 30.13 Pa at the inlet, ~0 at the outlet. The report had averaged both faces together: (30.13 + 0)/2 = 15.07, exactly what it showed. Corrected, the CFD is 0.6 % from the developing-flow correlation. The lesson I took: a report definition is code, so check each scalar against the field it summarises.

**9. How did you model the heat pipe, and what's the weakness?**
As a solid with an effective conductivity of 15 000 W/m·K, which gives R ≈ 0.31 K/W over a 108 mm effective length. The weakness is that real pipes have a nonlinear R that depends on power, orientation and dry-out limits. It is the second-largest sensitivity (+6 K if halved), so a vendor R or a test value would be my first upgrade.

**10. Which design change would you make first?**
The 40/40 split says both convection and conduction matter. Cheapest: more fin area (taller fins or a deeper stack) plus a second, thinner pipe in parallel. Sensitivity says convection first: halving h costs 9.6 K.

**11. What's the power ceiling?**
(100 − 35)/1.288 = 50.5 W per side, about 100 W total, assuming linear behaviour (constant properties, laminar, ideal pipe).

**12. Why is your chip cooler than reported real-world temperatures?**
No chassis heat soak, no other heat sources, an ideal pipe and adiabatic walls. The absolute number isn't the transferable result; the resistances and their split are.

**13. Why did you solve flow and energy separately?**
With constant air properties, momentum doesn't depend on temperature, so a converged flow field is exact for the energy solve. The energy equation in high-k solids converges slowly; decoupling stops it holding the momentum equations back.

**14. What would you change about the boundary conditions?**
A fan curve instead of a fixed velocity (the operating point depends on Δp: at 30 Pa the fan curve, not my 3 m/s assumption, sets the airflow), and a convective chassis boundary instead of adiabatic walls.

**15. How did you use AI, and how do you know it didn't fool you?**
It drove the CAD, drafted scripts and hand calcs, and built this repo. I ran every simulation and checked every number against a hand calculation or a conservation law. It made mistakes (two heat pipes, an unsupported API call, a wrong explanation for the heat imbalance, blaming the mesh for the Δp); they were caught and are documented.
