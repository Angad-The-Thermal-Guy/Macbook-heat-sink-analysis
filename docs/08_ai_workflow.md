# 08 · How I used AI in this project

I used an AI assistant (Claude, connected to my CAD tool and my computer) as a fast pair of hands. I set the direction, ran every simulation, judged the results and made the calls. Being specific about the split matters more to me than looking like I did everything alone: directing AI well is a skill a simulation engineer now needs.

## Who did what

| Work | Me | AI |
|---|---|---|
| Problem framing, reference architecture | defined it (MacBook-style, chip package without motherboard, heat pipe, fins) | — |
| CAD | directed every change; **caught that the first build had two heat pipes when the reference has one**; asked for the wider pipe; defined the CFD prep (air domain across the fin stack, half model for symmetry) | drove SolidCraft through its API, checked every stage against hand-computed volumes |
| Geometry verification | — | independent CadQuery rebuild, 1.3 × 10⁻¹⁰ agreement |
| Meshing | **ran every mesh in Ansys, read the failures, and sent back the evidence** (failure screenshots, the exact traceback line); asked *why* sweeps fail and what MultiZone does internally | proposed the fluid split, wrote and debugged the Mechanical script (4 versions) |
| Fluent | **set up and ran the case**, entered the orthotropic substrate, ran the two-stage solve, **questioned whether "not varying much" means converged** and checked mass and heat balance | proposed the settings table, hand calculations and convergence criteria |
| Engineering calls | **accepted single precision for a preliminary study, with the caveat written down; ran the inlet/outlet pressure check that closed the Δp question** | explained the trade-offs; spotted that the pressure contour disagreed with the Δp report |
| Documentation | reviewed and approved | drafted this repo, renders, charts and diagrams |

## Where the AI was wrong, and how it was caught

| AI mistake | Caught by | Fix |
|---|---|---|
| Built **two** heat pipes; the reference has one | **me**, comparing with the reference photo | rebuilt as one centred pipe (S1) |
| Automatic MultiZone on imprinted bodies | the mesher (failure) + **my screenshot** | manual-source MultiZone, then tets |
| Swept the heat pipe despite an oblique imprint | the mesher (failure), **reported by me** | tets for the pipe |
| Used a Mechanical API property that doesn't exist in 2025 R2 (`NamedSelection.Comment`) | **me**, reporting the traceback | removed it; script recognises its objects by name |
| Said the default air properties explained the heat-balance error | the AI itself, next turn | a heat balance measures solver convergence, not property choice; it was unfinished iterations |
| Took the 15 Pa Δp report at face value and blamed the mesh (6 cells per gap) | the hand calcs said 30 Pa; the pressure contour showed 30 Pa; **my separate inlet/outlet averages** proved the report averaged both faces | Δp = 30.13 Pa, 0.6 % from the hand calc; report definition fixed |

## What I would tell someone using AI for CFD

1. **Let the AI write; check its geometry and physics yourself.** Every number in this repo has a hand calculation or a conservation check behind it.
2. **Give it evidence, not descriptions.** A failure screenshot and a traceback line fixed problems in one step.
3. **Ask "why", not just "fix it".** Understanding sweepability is what made the final mesh strategy obvious.
4. **Check the number against the picture.** The AI's first story about the pressure drop ("the mesh is too coarse") was plausible and wrong. Looking at the contour, then taking two separate averages, found the real cause in five minutes.
