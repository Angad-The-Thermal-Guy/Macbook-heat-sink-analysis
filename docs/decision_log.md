# Decision log

Chronological. **Bold** = my own call or catch. "AI proposed, Angad approved" where that is what happened.

| # | Decision | Who | Why |
|---|---|---|---|
| 1 | **MacBook Pro-style cooler: chip package without motherboard, heat pipe(s), fins** | **Angad** | well-known architecture, rich physics in a small model |
| 2 | First geometry: two 8 mm pipes, two fin stacks (S0) | AI proposed | first pass |
| 3 | **"It's a single heat pipe, not 2"**: rebuild with one pipe centred on the die (S1) | **Angad** | matches the reference architecture |
| 4 | **Widen the pipe to 12 mm** (S2) | AI flagged 8 mm as small for one pipe; **Angad decided** | +53 % cross-section; axial resistance −35 % |
| 5 | **CFD prep: air domain across the fin stack, split in half at the symmetry plane**, in a new file | **Angad** | half the cells, same answer |
| 6 | Split the air at y = 45 / 65 into 50 channels + ducts (S4) | AI proposed, Angad approved | makes the fin region sweepable |
| 7 | Meshing script v1: Sweep fin region, MultiZone package + ducts | AI proposed | |
| 8 | **Ran v1, reported `NamedSelection.Comment` traceback** | **Angad** | v2: removed the unsupported property |
| 9 | **Ran v2, reported MultiZone failure with screenshot** (package + ducts) | **Angad** | v3: package → tets; ducts → manual-source MultiZone |
| 10 | **Ran v3, reported heat pipe + ducts failing** | **Angad** | v4: pipe and ducts → tets with pyramid transition |
| 11 | **Asked why the cold plate cannot sweep but the channels can; whether MultiZone splits the ducts internally; whether a bias would help** | **Angad** | led to the sweepability explanation in [05](05_meshing_story.md) |
| 12 | Fluent: laminar, coupled, 15 000 W/m·K pipe, paste shell, orthotropic substrate | AI proposed, Angad approved | see [06](06_solver_setup.md) |
| 13 | **Entered the orthotropic substrate and checked the direction convention** | **Angad** | direction 2 = 0 × 1 = Z |
| 14 | Two-stage solve: flow, then energy | AI proposed, Angad ran it | flow independent of T with constant properties |
| 15 | **"Is it okay to say it's converged if it's not varying much?"** → checked mass and heat balance instead of trusting the plot | **Angad** | mass 0.003 %, heat 0.50 % |
| 16 | **Kept single precision for this study** | **Angad** | results match hand calcs; limitation documented |
| 17 | **Deferred the Δp mesh study as a preliminary-study open item, with caveat** | **Angad** | temperatures are the deliverable; Δp flagged |
| 18 | Independent CadQuery rebuild, hand-calc code, tests, repo | AI built, Angad reviewed | reproducibility |
| 19 | Δp: the pressure contour showed ~30 Pa upstream, the report 15.07 Pa; hypothesis that the report averaged inlet and outlet together | AI spotted it while captioning the contours | a field cannot hold twice what its own report says |
| 20 | **Ran the separate inlet and outlet averages in CFD-Post: 30.1335 Pa and ~0 Pa** | **Angad** | confirmed: Δp = 30.13 Pa, 0.6 % from the developing-flow hand calc; the mesh was not the cause |
