"""
First-principles hand calculations for the half-model MacBook Pro-style cooler.
Predicts every link of the die -> air thermal path and the fin-stack pressure drop,
then compares with the converged Fluent results in results/results.yaml.

Run: python analysis/hand_calcs.py           (prints a report, writes analysis/hand_calcs.json)
"""
import json
import math
from pathlib import Path

import yaml

ROOT = Path(__file__).resolve().parents[1]
G = yaml.safe_load((ROOT / "params" / "heatsink.yaml").read_text())
A = yaml.safe_load((ROOT / "analysis" / "assumptions.yaml").read_text())
mm = 1e-3


# ------------------------------------------------------------------ correlations
def shah_london_fRe_rect(alpha):
    """Fully developed laminar Fanning f.Re for a rectangular duct, aspect ratio alpha <= 1
    (Shah & London 1978). Limits: alpha -> 0 gives 24 (parallel plates), alpha = 1 gives 14.23."""
    a = alpha
    return 24.0 * (1 - 1.3553 * a + 1.9467 * a**2 - 1.7012 * a**3 + 0.9564 * a**4 - 0.2537 * a**5)


def shah_apparent_fRe_plates(x_plus):
    """Apparent Fanning f.Re for developing laminar flow between parallel plates (Shah 1978),
    x+ = L / (Dh Re). Tends to 24 as x+ -> infinity."""
    return (3.44 / math.sqrt(x_plus)
            + (24.0 + 0.674 / (4 * x_plus) - 3.44 / math.sqrt(x_plus)) / (1 + 0.000029 * x_plus**-2))


def stephan_Nu_plates(x_star, Pr):
    """Mean Nusselt number, simultaneously developing laminar flow between isothermal
    parallel plates (Stephan 1959, in VDI Heat Atlas). x* = L / (Dh Re Pr). Tends to 7.55."""
    return 7.55 + 0.024 * x_star**-1.14 / (1 + 0.0358 * Pr**0.17 * x_star**-0.64)


def fin_efficiency(h, k, t, L):
    """Straight rectangular fin with adiabatic tip (fins touch the adiabatic lid)."""
    m = math.sqrt(2 * h / (k * t))
    mL = m * L
    return math.tanh(mL) / mL, m


# ------------------------------------------------------------------ heat-pipe path length
def pipe_centreline_lengths():
    """Half-pipe centreline from x = 0 to x = 130, split into evaporator (over the cold
    plate, x <= 32), adiabatic and condenser (under the fins, x >= 70) lengths."""
    pts = [p for p in G["heat_pipe"]["S2_single_wide"]["path"] if p[0] >= -22][1:]  # (-22,0)..(130,55)
    pts = [[0.0, 0.0]] + pts[1:]                    # start at the symmetry plane
    pts = [[0.0, 0.0], [22, 0], [55, 55], [130, 55]]
    r = G["heat_pipe"]["bend_radius"]
    # corner angles
    def unit(a, b):
        d = [b[0] - a[0], b[1] - a[1]]
        n = math.hypot(*d)
        return [d[0] / n, d[1] / n], n
    (u1, l1), (u2, l2), (u3, l3) = unit(pts[0], pts[1]), unit(pts[1], pts[2]), unit(pts[2], pts[3])
    th1 = math.acos(u1[0] * u2[0] + u1[1] * u2[1])   # turn angle
    th2 = math.acos(u2[0] * u3[0] + u2[1] * u3[1])
    t1, t2 = r * math.tan(th1 / 2), r * math.tan(th2 / 2)
    total = (l1 + l2 + l3) - 2 * t1 - 2 * t2 + r * th1 + r * th2
    L_cond = 130.0 - 70.0                              # straight run under the fins
    # evaporator: centreline inside the cold-plate footprint (x <= 32); the first straight
    # (13.5 mm) + the first bend (15.5 mm) + part of the slant up to x = 32
    s1 = l1 - t1                                       # straight to bend start (x = 13.5)
    arc1 = r * th1
    x_after_arc = pts[1][0] + t1 * u2[0]               # x where the slant starts
    slant_in_plate = (32.0 - x_after_arc) / u2[0]
    L_evap = s1 + arc1 + slant_in_plate
    L_adiab = total - L_evap - L_cond
    return {"total_mm": total, "evap_mm": L_evap, "adiabatic_mm": L_adiab, "cond_mm": L_cond,
            "L_eff_mm": L_adiab + 0.5 * (L_evap + L_cond)}


# ------------------------------------------------------------------ main calculation
def calc(air=None, Q=None, V_in=None, k_pipe=None, h_scale=1.0, tim_k=None):
    air = air or A["air_properties_used_in_cfd"]
    Q = Q if Q is not None else A["heat_load"]["Q_half_W"]
    V_in = V_in if V_in is not None else A["air_inlet"]["V_in_m_s"]
    k_pipe = k_pipe if k_pipe is not None else A["materials"]["heat_pipe_k_eff"]
    tim_k = tim_k if tim_k is not None else A["interface"]["tim_k"]
    rho, cp, k_air, mu = air["rho"], air["cp"], air["k"], air["mu"]
    Pr = mu * cp / k_air

    fs = G["fin_stack"]
    box = G["cfd_domain"]["air_box"]
    W = (box["x"][1] - box["x"][0]) * mm               # 60 mm
    H = (box["z"][1] - box["z"][0]) * mm               # 9 mm
    t = fs["fin_t"] * mm
    gap = (fs["fin_pitch"] - fs["fin_t"]) * mm         # 0.9 mm
    hf = (fs["fin_height_z"][1] - fs["fin_height_z"][0]) * mm   # 8.6 mm
    Lf = (fs["base"]["y"][1] - fs["base"]["y"][0]) * mm         # 20 mm flow length
    n_ch = fs["fin_n"]                                  # 50 channels (49 between fins + 1 at x = 70)

    # --- air side
    A_in = W * H
    mdot = rho * V_in * A_in
    dT_air = Q / (mdot * cp)
    A_open = n_ch * gap * hf
    u_ch = V_in * A_in / A_open
    Dh_rect = 4 * gap * hf / (2 * (gap + hf))
    alpha = gap / hf
    Re_rect = rho * u_ch * Dh_rect / mu
    Dh_pp = 2 * gap                                     # parallel-plate hydraulic diameter
    Re_pp = rho * u_ch * Dh_pp / mu
    L_hyd = 0.05 * Re_rect * Dh_rect
    L_th = 0.05 * Re_rect * Pr * Dh_rect

    # --- pressure drop through the fins
    fRe_fd = shah_london_fRe_rect(alpha)                # Fanning
    dyn = 0.5 * rho * u_ch**2
    dp_fd = 4 * fRe_fd / Re_rect * (Lf / Dh_rect) * dyn
    dp_pp = 12 * mu * u_ch * Lf / gap**2                # parallel plates, fully developed
    x_plus = Lf / (Dh_pp * Re_pp)
    fRe_app = shah_apparent_fRe_plates(x_plus)
    dp_dev = 4 * fRe_app / Re_pp * (Lf / Dh_pp) * dyn
    sigma = A_open / A_in
    Kc, Ke = 0.42 * (1 - sigma**2), (1 - sigma)**2      # Kays & London style contraction / expansion
    dp_minor = (Kc - Ke) * dyn                          # exit recovers part of the entry loss
    dp_total = dp_dev + dp_minor

    # --- convection from the fins
    x_star = Lf / (Dh_pp * Re_pp * Pr)
    Nu = stephan_Nu_plates(x_star, Pr)
    h = h_scale * Nu * k_air / Dh_pp
    eta, m = fin_efficiency(h, A["materials"]["aluminium_k"], t, hf)
    A_fins = n_ch * 2 * hf * Lf                         # both faces of 50 fins
    A_base = W * Lf - n_ch * t * Lf                     # exposed base between fins
    hA = h * (eta * A_fins + A_base)

    # --- resistances
    R_air = 1 / (2 * mdot * cp)                         # inlet -> mean air temperature in the stack
    R_conv = 1 / hA
    pl = pipe_centreline_lengths()
    A_pipe = (10 * 2 + math.pi * 1.0**2) * mm**2        # 12 x 2 obround
    R_pipe = pl["L_eff_mm"] * mm / (k_pipe * A_pipe)
    A_die = 14 * 24 * mm**2                             # half die
    R_tim = A["interface"]["tim_thickness_m"] / (tim_k * A_die)
    R_si = 0.8 * mm / 2 / (A["materials"]["silicon_k"] * A_die)        # die mid-plane -> top
    R_cp = 1.2 * mm / (A["materials"]["copper_k"] * A_die)              # through cold plate
    # fin base: heat enters a 12 mm strip under a 20 mm deep stack, 0.4 mm thick aluminium
    R_base = 0.4 * mm / (A["materials"]["aluminium_k"] * 60 * mm * 12 * mm)
    R_cond_1d = R_si + R_tim + R_cp + R_pipe + R_base
    R_total_1d = R_air + R_conv + R_cond_1d
    T_in = A["air_inlet"]["T_in_K"]

    return {
        "inputs": {"Q_W": Q, "V_in_m_s": V_in, "k_pipe": k_pipe, "air": air, "T_in_K": T_in},
        "air": {"A_in_m2": A_in, "mdot_kg_s": mdot, "dT_air_K": dT_air, "T_out_K": T_in + dT_air,
                "u_channel_m_s": u_ch, "Dh_rect_mm": Dh_rect / mm, "Dh_pp_mm": Dh_pp / mm,
                "Re_rect": Re_rect, "Re_pp": Re_pp, "Pr": Pr,
                "L_hydro_entry_mm": L_hyd / mm, "L_thermal_entry_mm": L_th / mm},
        "pressure": {"fRe_fanning_fd": fRe_fd, "dp_fully_dev_rect_Pa": dp_fd, "dp_parallel_plate_Pa": dp_pp,
                     "x_plus": x_plus, "fRe_apparent": fRe_app, "dp_developing_Pa": dp_dev,
                     "sigma": sigma, "dp_minor_Pa": dp_minor, "dp_total_Pa": dp_total},
        "convection": {"x_star": x_star, "Nu": Nu, "h_W_m2K": h, "m_1_m": m, "fin_eta": eta,
                       "A_fins_m2": A_fins, "A_base_m2": A_base, "hA_W_K": hA},
        "pipe": pl | {"A_mm2": A_pipe / mm**2},
        "resistances_K_W": {"R_air_caloric": R_air, "R_conv": R_conv, "R_pipe": R_pipe, "R_tim": R_tim,
                            "R_die_half": R_si, "R_coldplate_1d": R_cp, "R_finbase_1d": R_base,
                            "R_cond_path_1d": R_cond_1d, "R_total_1d": R_total_1d},
        "temperatures_K": {"T_air_mean": T_in + Q * R_air, "T_finbase": T_in + Q * (R_air + R_conv),
                           "T_die_max_1d": T_in + Q * R_total_1d},
    }


def cfd_breakdown(cfd):
    """Resistance split from the converged CFD temperatures."""
    Q = cfd["Q_W"]
    T_in, T_out, T_fb, T_die = cfd["T_in_K"], cfd["T_out_K"], cfd["T_finbase_K"], cfd["T_die_max_K"]
    T_mean = 0.5 * (T_in + T_out)
    R = {"R_air_caloric": (T_mean - T_in) / Q, "R_conv": (T_fb - T_mean) / Q,
         "R_cond_path": (T_die - T_fb) / Q, "R_total": (T_die - T_in) / Q}
    R["shares"] = {k: R[k] / R["R_total"] for k in ["R_air_caloric", "R_conv", "R_cond_path"]}
    R["T_air_mean_K"] = T_mean
    R["Q_air_W"] = cfd["mdot_kg_s"] * A["air_properties_used_in_cfd"]["cp"] * (T_out - T_in)
    return R


def sensitivity(base):
    """+/-50 % on the four main unknowns -> change in T_die (1-D network)."""
    out = {}
    T0 = base["temperatures_K"]["T_die_max_1d"]
    cases = {
        "Heat-pipe k_eff": lambda f: calc(k_pipe=A["materials"]["heat_pipe_k_eff"] * f),
        "Convection h": lambda f: calc(h_scale=f),
        "Air flow (V_in)": lambda f: calc(V_in=A["air_inlet"]["V_in_m_s"] * f),
        "Paste k": lambda f: calc(tim_k=A["interface"]["tim_k"] * f),
    }
    for name, fn in cases.items():
        lo = fn(0.5)["temperatures_K"]["T_die_max_1d"] - T0
        hi = fn(1.5)["temperatures_K"]["T_die_max_1d"] - T0
        out[name] = {"minus50_K": lo, "plus50_K": hi}
    return out


def main():
    base = calc()
    cfd = yaml.safe_load((ROOT / "results" / "results.yaml").read_text())["cfd"]
    br = cfd_breakdown(cfd)
    sens = sensitivity(base)
    T_lim = A["limits"]["T_die_limit_C"] + 273.15
    Q_lim_half = (T_lim - cfd["T_in_K"]) / br["R_total"]
    report = {"hand": base, "cfd_breakdown": br, "sensitivity_T_die_K": sens,
              "power_limit": {"T_limit_K": T_lim, "Q_half_W": Q_lim_half, "Q_full_W": 2 * Q_lim_half,
                              "R_full_device_K_W": br["R_total"] / 2}}
    (ROOT / "analysis" / "hand_calcs.json").write_text(json.dumps(report, indent=2))

    a, p, c, r = base["air"], base["pressure"], base["convection"], base["resistances_K_W"]
    print(f"mdot = {a['mdot_kg_s']:.4e} kg/s   dT_air = {a['dT_air_K']:.2f} K   u_ch = {a['u_channel_m_s']:.2f} m/s")
    print(f"Re(rect Dh {a['Dh_rect_mm']:.2f} mm) = {a['Re_rect']:.0f}   Re(plates) = {a['Re_pp']:.0f}   "
          f"entry lengths: hydro {a['L_hydro_entry_mm']:.1f} mm, thermal {a['L_thermal_entry_mm']:.1f} mm")
    print(f"dp: fully dev rect {p['dp_fully_dev_rect_Pa']:.1f} Pa, plates {p['dp_parallel_plate_Pa']:.1f} Pa, "
          f"developing {p['dp_developing_Pa']:.1f} Pa, +minor {p['dp_minor_Pa']:.1f} -> {p['dp_total_Pa']:.1f} Pa")
    print(f"Nu = {c['Nu']:.2f}  h = {c['h_W_m2K']:.1f} W/m2K  eta = {c['fin_eta']:.3f}  hA = {c['hA_W_K']:.3f} W/K")
    print(f"pipe: total {base['pipe']['total_mm']:.1f} mm, evap {base['pipe']['evap_mm']:.1f}, "
          f"adiab {base['pipe']['adiabatic_mm']:.1f}, cond {base['pipe']['cond_mm']:.1f}, L_eff {base['pipe']['L_eff_mm']:.1f} mm")
    print("R hand [K/W]:", {k: round(v, 4) for k, v in r.items()})
    print("R CFD  [K/W]:", {k: round(v, 4) for k, v in br.items() if k.startswith("R_")})
    print("T_die hand 1-D: %.2f K | CFD %.2f K" % (base["temperatures_K"]["T_die_max_1d"], cfd["T_die_max_K"]))
    print("Q_air from CFD outlet T: %.2f W" % br["Q_air_W"])
    print("power limit at %.0f C: %.1f W per half, %.1f W device" % (T_lim - 273.15, Q_lim_half, 2 * Q_lim_half))
    print("sensitivity:", {k: (round(v["minus50_K"], 2), round(v["plus50_K"], 2)) for k, v in sens.items()})
    return report


if __name__ == "__main__":
    main()
