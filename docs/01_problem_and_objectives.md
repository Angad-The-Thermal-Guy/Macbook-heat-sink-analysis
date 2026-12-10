# 01 · Problem statement, objectives and constraints

## The problem

A 14-inch "Pro" laptop has to move tens of watts out of a chip that sits in the middle of a board less than 2 cm thick. There is no room for a tower cooler. The industry answer, used in Apple's MacBook Pro and most thin performance laptops, is a **heat-pipe cooler**: a copper plate on the chip, a flattened heat pipe that carries the heat sideways, and dense fin stacks at the back edge with blower fans pushing air through them and out of the hinge vents.

<p align="center">
  <img src="../images/reference/macbook_pro_internals_reference.png" width="520" alt="Reference: inside a MacBook Pro"><br>
  <sub>Reference photo of the real product's internals, used only to identify the architecture I modelled. Third-party teardown image; see <a href="assumptions_and_sources.md">sources</a>.</sub>
</p>

I wanted to answer three questions with a model I built and could defend line by line:

1. **How hot does the chip get** at a sustained load, and where does the temperature rise actually come from?
2. **Which part of the cooler limits it**: the heat pipe, the fins, or the air?
3. **Can a conjugate heat transfer (CHT) CFD model be trusted** here, i.e. does it agree with first-principles hand calculations at every link of the heat path?

This is an independent study *inspired by* the MacBook Pro architecture, not a replica: dimensions, materials and the heat load are my engineering assumptions (every one is listed in [`analysis/assumptions.yaml`](../analysis/assumptions.yaml)).

## Design objectives

| # | Objective | How it is measured |
|---|---|---|
| O1 | Keep the die below a 100 °C design limit at the sustained load | `T_die,max` from CFD |
| O2 | Quantify each thermal resistance in the path | resistance network, CFD vs hand calcs |
| O3 | Find the power ceiling of this cooler | `Q_max = (T_limit − T_in) / R_th` |
| O4 | Produce a CFD model I can defend | mass and heat balance, hand-calc cross-checks, documented open items |

## Thermal constraints and operating point

| Quantity | Value | Status | Why |
|---|---|---|---|
| Sustained SoC power | **40 W** (20 W per half) | ASSUMED | Public stress tests of 14-inch Pro-class machines settle in the ~40–70 W range after short bursts ([sources](assumptions_and_sources.md)) |
| Air temperature inside the chassis | **35 °C** | ASSUMED | Warm-room laptop interior |
| Air speed at the fin-stack face | **3 m/s** (≈ 3.6 CFM per stream) | ASSUMED | Typical laptop blower delivery |
| Die temperature limit | **100 °C** | ASSUMED | Apple publishes no limit; sensor reports under load reach ~100–105 °C |
| Stack height (fins) | 9 mm, fins touch the lid | geometry | thin-chassis constraint |
| Fin gap | 0.9 mm (0.3 mm fins at 1.2 mm pitch) | geometry | dense stack, laminar flow |

## What is in and out of scope

**In:** chip package (die, memory packages, substrate), copper cold plate with thermal paste, one flattened heat pipe (12 × 2 mm), one aluminium fin stack per side, and the air through the stack.

**Out (deliberate simplifications, see [03](03_thermal_resistance_model.md)):** motherboard and chassis conduction, the fans themselves (represented by their delivered flow), heat-pipe internals (wick and vapour, represented by an effective conductivity), radiation, and any transient behaviour.
