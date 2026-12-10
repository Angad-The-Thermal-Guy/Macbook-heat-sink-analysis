# Assumptions and sources

## Disclaimer

This is an **independent engineering study**, not affiliated with or endorsed by Apple Inc. "MacBook Pro" and "Apple" are trademarks of Apple Inc., used only to identify the product whose cooler architecture inspired the model. Every dimension, material and load in my model is my own assumption unless stated; the model is not a replica of any real product.

## Real product vs my model

| Aspect | Public information | My model |
|---|---|---|
| Fans | X-rays in teardowns show the 14-inch M3 Pro with two fans, while the base M3 uses one fan and a shorter heatsink (AppleInsider, 2023) | One fan stream per side, as a uniform 3 m/s inlet |
| Heat path | A teardown of the 16-inch model reports thermal paste between processor and heat pipe, with heat pipes carrying heat to the heat sink (TechInsights) | One Ω-shaped 12 × 2 mm pipe; paste as a 0.05 mm, 5 W/m·K layer |
| Chip power | 14-inch M5 Max: brief peak near 96 W, settling at about 42 W; 16-inch M5 Max holds about 70 W (Notebookcheck) | **40 W ASSUMED** (20 W per half) |
| Chip temperature | Sensor readings of about 105 °C reported for the M5 Max; Apple does not publish operating limits | 60.8 °C at 40 W with 35 °C air (no chassis heat, idealised pipe); **100 °C limit ASSUMED** |

Why my die runs cooler than the real chips: the model has no other heat sources (memory power, VRMs, SSD, battery), no chassis heat soak, an idealised heat pipe, and adiabatic walls. The transferable outputs are the **resistances, their split, and the power ceiling**, not the absolute 61 °C.

## Every assumed number

See [`analysis/assumptions.yaml`](../analysis/assumptions.yaml). The main ones: Q = 40 W, T_in = 35 °C, V = 3 m/s, k_pipe,eff = 15 000 W/m·K, paste 0.05 mm at 5 W/m·K, substrate 20/20/0.6 W/m·K, die limit 100 °C.

## Correlations and methods

- Shah, R. K. and London, A. L. (1978). *Laminar Flow Forced Convection in Ducts.* Academic Press: fully developed f·Re for rectangular ducts; apparent friction for developing flow between plates.
- Stephan, K. (1959); in *VDI Heat Atlas*: mean Nusselt number for simultaneously developing laminar flow between parallel plates.
- Incropera, F. P. et al. *Fundamentals of Heat and Mass Transfer*: fin efficiency, caloric resistance, resistance networks.
- Kays, W. M. and London, A. L. *Compact Heat Exchangers*: entry/exit loss coefficients.
- Celik, I. B. et al. (2008). "Procedure for estimation and reporting of uncertainty due to discretization in CFD applications." *J. Fluids Eng.* 130(7), 078001: GCI method (implemented and tested in [`analysis/gci.py`](../analysis/gci.py)).

## Images

- `images/reference/macbook_pro_internals_reference.png`: third-party teardown photo of the real product, included only to identify the architecture. **Source credit: ADD THE ORIGINAL SOURCE AND LICENCE BEFORE PUBLISHING** (see [PUBLISHING.md](../PUBLISHING.md)).
- All other images are my own: renders of my geometry, Ansys Meshing / CFD-Post exports of my model, and charts and diagrams generated from my data.

## Web sources

- AppleInsider, "M3 14-inch MacBook Pro teardown shows few internal changes in new models", Nov 2023: https://appleinsider.com/articles/23/11/11/m3-14-inch-macbook-pro-teardown-shows-few-internal-changes-in-new-models
- TechInsights, "Deep Dive Teardown of the Apple MacBook Pro 16 Inch A2991 Laptop": https://www.techinsights.com/ja/node/55426
- Notebookcheck, "Apple's MacBook Pro 14 cannot handle the M5 Max": https://notebookcheck.net/apple-s-macbook-pro-14-cannot-handle-the-m5-max.1249861.0.html
- Notebookcheck, "The 140W power adapter of the Apple MacBook Pro 16 is insufficient…": https://www.notebookcheck.net/1381512.html
- Wccftech, "M5 Max runs cooler than M4 Max but still gets scorching hot": https://wccftech.com/m5-max-runs-cooler-than-m4-max-but-still-gets-scorching-hot/
- Apple Community: Apple does not document operating temperature limits: https://discussions-jp-prz.apple.com/thread/256161449
