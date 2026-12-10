# LinkedIn post (draft)

How hot does a 40 W laptop chip get with one heat pipe and a 9 mm fin stack?

I modelled a MacBook Pro-style cooler (chip package, copper cold plate, a 12 × 2 mm heat pipe and 50-fin stacks) and solved it as a conjugate heat transfer problem in Ansys Fluent.

What I'm proud of is the cross-checking, more than the contour plots:
• Air-side resistance: CFD 0.253 K/W vs hand calc 0.250 (1 %)
• Fin convection: 0.519 vs 0.521 K/W (0.4 %)
• Fin-base temperature: within 0.01 K
• Pressure drop: 30.1 vs 30.3 Pa (0.6 %)
• Mass balance 0.003 %, heat balance 0.5 %

The insight: fin convection and die-to-fin conduction each take 40 % of the 25.8 K temperature budget. Improve only one and you hit a wall at ~40 %.

The hardest part was the mesh. Two attempts failed. The cause was sweepability: shared topology imprints neighbouring bodies onto each other, and a cold plate with different outlines on its top and bottom can't be swept in any direction. The final mesh is hex in the 0.9 mm fin gaps (6 cells across) and tets elsewhere, joined conformally with pyramids.

My favourite moment: the pressure-drop report said 15 Pa, exactly half my developing-flow hand estimate. The first suspect was the mesh. But the pressure contour clearly showed 30 Pa. Separate inlet and outlet averages settled it: the report had averaged the two faces together. Corrected, the CFD gives 30.1 Pa against 30.3 Pa by hand. A converged monitor can still measure the wrong thing.

Full write-up, scripts and hand calcs on GitHub: [link]

#CFD #Ansys #Fluent #HeatTransfer #ThermalManagement #Simulation #MechanicalEngineering
