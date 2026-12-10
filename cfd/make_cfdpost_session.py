"""
Writes cfd/export_post_images.cse: a CFD-Post 2025 R2 session that builds every contour
for the repo and saves each as a 1920x1080 PNG (white background).

Region names are the ones Fluent created for this case (CFD-Post Outline, 2026-12-10).
Coordinates in metres (Fluent writes SI).
Run: python cfd/make_cfdpost_session.py ; then in CFD-Post: File > Session > Play Session.
"""
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[1]
OUT_DIR = r"C:\Users\angad\College\AI Office\Obsidian\PROJECTS\Project Repos\Mack book heat sink analysis\_captures\post"

SOLIDS = {
    "solid_soc_die": ["interior solid_coldplate solid_soc_die", "interior solid_soc_die solid_substrate shadow",
                      "symmetry solid_soc_die", "wall_solid_external solid_soc_die"],
    "solid_substrate": ["interior solid_dram solid_substrate", "interior solid_soc_die solid_substrate",
                        "symmetry solid_substrate", "wall_solid_external solid_substrate"],
    "solid_dram": ["interior solid_coldplate solid_dram shadow", "interior solid_dram solid_substrate shadow",
                   "wall_solid_external solid_dram"],
    "solid_coldplate": ["interior solid_coldplate solid_dram", "interior solid_coldplate solid_heatpipe",
                        "interior solid_coldplate solid_soc_die shadow", "symmetry solid_coldplate",
                        "wall_solid_external contact_region src", "wall_solid_external solid_coldplate"],
    "solid_heatpipe": ["interior solid_coldplate solid_heatpipe shadow", "interior solid_finstack solid_heatpipe shadow",
                       "symmetry solid_heatpipe", "wall_solid_external contact_region trg",
                       "wall_solid_external contact_region_2 trg", "wall_solid_external solid_heatpipe"],
    "solid_finstack": ["fluid_solid_interface", "fluid_solid_interface.1 shadow", "fluid_solid_interface.2",
                       "interior solid_finstack solid_heatpipe", "wall_solid_external contact_region_2 src",
                       "wall_solid_external solid_finstack"],
}
FLUIDS = ["fluid_upstream", "fluid_channels", "fluid_downstream"]


def quat(back, up):
    """CFD-Post 'Rotation Quaternion' (x, y, z, w) for a camera that looks FROM direction
    `back` (target -> camera) with `up` as screen-up. Rows of the world->view matrix are
    (right, up, back); checked against CFD-Post's own isometric preset."""
    b = np.array(back, float); b /= np.linalg.norm(b)
    u = np.array(up, float); u = u - u.dot(b) * b; u /= np.linalg.norm(u)
    r = np.cross(u, b)
    M = np.vstack([r, u, b])
    t = np.trace(M)
    if t > 0:
        s = np.sqrt(t + 1.0) * 2
        w, x, y, z = 0.25 * s, (M[2, 1] - M[1, 2]) / s, (M[0, 2] - M[2, 0]) / s, (M[1, 0] - M[0, 1]) / s
    elif M[0, 0] > M[1, 1] and M[0, 0] > M[2, 2]:
        s = np.sqrt(1.0 + M[0, 0] - M[1, 1] - M[2, 2]) * 2
        w, x, y, z = (M[2, 1] - M[1, 2]) / s, 0.25 * s, (M[0, 1] + M[1, 0]) / s, (M[0, 2] + M[2, 0]) / s
    elif M[1, 1] > M[2, 2]:
        s = np.sqrt(1.0 + M[1, 1] - M[0, 0] - M[2, 2]) * 2
        w, x, y, z = (M[0, 2] - M[2, 0]) / s, (M[0, 1] + M[1, 0]) / s, 0.25 * s, (M[1, 2] + M[2, 1]) / s
    else:
        s = np.sqrt(1.0 + M[2, 2] - M[0, 0] - M[1, 1]) * 2
        w, x, y, z = (M[1, 0] - M[0, 1]) / s, (M[0, 2] + M[2, 0]) / s, (M[1, 2] + M[2, 1]) / s, 0.25 * s
    return x, y, z, w


def view(pivot_mm, back, visible_mm, up=(0, 0, 1)):
    q = quat(back, up)
    p = [v / 1000 for v in pivot_mm]
    scale = 2.0 / (1.3 * visible_mm / 1000)          # 30 % margin around the part
    return f"""VIEW:View 1
  Camera Mode = User Specified
  CAMERA:
    Option = Pivot Point and Quaternion
    Pivot Point = {p[0]:.6f}, {p[1]:.6f}, {p[2]:.6f}
    Scale = {scale:.4f}
    Pan = 0, 0
    Rotation Quaternion = {q[0]:.6f}, {q[1]:.6f}, {q[2]:.6f}, {q[3]:.6f}
  END
END
"""


def hardcopy(name):
    return f"""HARDCOPY:
  Antialiasing = On
  Hardcopy Filename = {OUT_DIR}\\{name}.png
  Hardcopy Format = png
  Hardcopy Tolerance = 0.0001
  Image Height = 1080
  Image Scale = 100
  Image Width = 1920
  Use Screen Size = Off
  White Background = On
END
>print
"""


def vis(obj, on):
    return f"{obj}\n  Visibility = {'On' if on else 'Off'}\nEND\n"


def contour(name, locs, var, rng="Local", domains="/DOMAIN GROUP:All Domains", n=21):
    return f"""CONTOUR:{name}
  Apply Instancing Transform = On
  Colour Map = Default Colour Map
  Colour Scale = Linear
  Colour Variable = {var}
  Colour Variable Boundary Values = Hybrid
  Constant Contour Colour = Off
  Contour Range = {rng}
  Domain List = {domains}
  Lighting = On
  Location List = {', '.join(locs)}
  Number of Contours = {n}
  Visibility = Off
END
"""


def plane(name, option, value_mm, domains):
    key = {"XY Plane": "Z", "YZ Plane": "X", "ZX Plane": "Y"}[option]
    return f"""PLANE:{name}
  Apply Instancing Transform = On
  Domain List = {', '.join(domains)}
  Option = {option}
  {key} = {value_mm / 1000:.6f} [m]
  Visibility = Off
END
"""


ISO = (-1.0, -1.3, 1.0)

shots = []   # (contour object, image name, view block)
parts = []
parts.append("COMMAND FILE:\n  CFX Post Version = 25.2\nEND\n")
parts.append("# Generated by cfd/make_cfdpost_session.py - every image for the portfolio repo\n")
parts.append(vis("WIREFRAME:Wireframe", False))

# planes
parts.append(plane("PlaneZmid", "XY Plane", 9.7, FLUIDS))
for d in FLUIDS:
    parts.append(plane(f"PlaneZmid_{d}", "XY Plane", 9.7, [d]))
parts.append(plane("PlaneXchannel_fluid", "YZ Plane", 100.45, FLUIDS))
parts.append(plane("PlaneXchannel_all", "YZ Plane", 100.45, FLUIDS + ["solid_finstack", "solid_heatpipe"]))

all_solid_locs = [l for v in SOLIDS.values() for l in v]

# 1. global: all solids + mid-height air plane, one shared (global) range
parts.append(contour("T_global", all_solid_locs + ["PlaneZmid"], "Temperature", rng="Global"))
shots.append(("CONTOUR:T_global", "post_01_T_global_all_parts", view((65, 29, 7), ISO, 160)))

# 2. per solid, local range
solid_views = {
    "solid_soc_die": ((7, 0, 1.4), (-0.6, -1.0, 1.4), 30),
    "solid_substrate": ((15, 0, 0.5), (-0.6, -1.0, 1.2), 48),
    "solid_dram": ((22, 0, 1.4), (-0.6, -1.0, 1.4), 20),
    "solid_coldplate": ((16, 0, 2.4), (-0.5, -0.8, 1.6), 52),
    "solid_heatpipe": ((65, 27, 4), (-0.8, -1.2, 1.4), 140),
    "solid_finstack": ((100, 55, 9.5), ISO, 70),
}
for i, (dom, locs) in enumerate(SOLIDS.items(), start=2):
    parts.append(contour(f"T_{dom}", locs, "Temperature", rng="Local", domains=dom))
    pv, back, vis_mm = solid_views[dom]
    shots.append((f"CONTOUR:T_{dom}", f"post_{i:02d}_T_{dom}", view(pv, back, vis_mm)))

# 3. fluids: temperature on the mid-height plane, one per domain, local range
k = 8
for d in FLUIDS:
    parts.append(contour(f"T_{d}", [f"PlaneZmid_{d}"], "Temperature", rng="Local", domains=d))
    shots.append((f"CONTOUR:T_{d}", f"post_{k:02d}_T_{d}_midplane", view((100, 55, 9.7), (0, 0, 1), 62, up=(0, 1, 0))))
    k += 1

# 4. flow field
parts.append(contour("V_midplane", ["PlaneZmid"], "Velocity", rng="Local"))
shots.append(("CONTOUR:V_midplane", "post_11_velocity_midplane", view((100, 55, 9.7), (0, 0, 1), 62, up=(0, 1, 0))))
parts.append(contour("V_channel_side", ["PlaneXchannel_fluid"], "Velocity", rng="Local"))
shots.append(("CONTOUR:V_channel_side", "post_12_velocity_channel_side", view((100.45, 55, 9.5), (1, 0, 0), 36)))
parts.append(contour("P_midplane", ["PlaneZmid"], "Pressure", rng="Local"))
shots.append(("CONTOUR:P_midplane", "post_13_pressure_midplane", view((100, 55, 9.7), (0, 0, 1), 62, up=(0, 1, 0))))
parts.append(contour("T_channel_side", ["PlaneXchannel_all"], "Temperature", rng="Local"))
shots.append(("CONTOUR:T_channel_side", "post_14_T_side_section_x100", view((100.45, 50, 7), (1, 0, 0), 40)))

# build the shot sequence: one contour visible at a time
for obj, name, v in shots:
    parts.append(vis(obj, True))
    parts.append(v)
    parts.append(hardcopy(name))
    parts.append(vis(obj, False))

(ROOT / "cfd" / "export_post_images.cse").write_text("".join(parts), encoding="utf-8")
print("wrote cfd/export_post_images.cse with", len(shots), "images")

# 5. streamlines from the inlet (separate file: new object type)
parts = ["COMMAND FILE:\n  CFX Post Version = 25.2\nEND\n"]
parts.append(f"""STREAMLINE:Streamlines_inlet
  Colour Map = Default Colour Map
  Colour Mode = Variable
  Colour Scale = Linear
  Colour Variable = Velocity
  Colour Variable Boundary Values = Hybrid
  Domain List = {', '.join(FLUIDS)}
  Lighting = On
  Line Width = 2
  Location List = inlet
  Maximum Number of Items = 120
  Range = Local
  Reduction or Max Number = Max Number
  Seed Point Type = Equally Spaced Samples
  Streamline Direction = Forward
  Streamline Type = 3D Streamline
  Variable = Velocity
  Visibility = On
END
""")
parts.append(contour("Finstack_grey", SOLIDS["solid_finstack"], "Temperature", rng="Local", domains="solid_finstack"))
parts.append(vis("CONTOUR:Finstack_grey", True))
parts.append(view((100, 55, 9), ISO, 75))
parts.append(hardcopy("post_15_streamlines_inlet"))
parts.append(vis("STREAMLINE:Streamlines_inlet", False))
parts.append(vis("CONTOUR:Finstack_grey", False))

(ROOT / "cfd" / "export_post_images_2_streamlines.cse").write_text("".join(parts), encoding="utf-8")
print("wrote cfd/export_post_images_2_streamlines.cse")

# 6. mirrored full cooler (separate file: uses an instance transform)
parts = ["COMMAND FILE:\n  CFX Post Version = 25.2\nEND\n"]
parts.append("""INSTANCE TRANSFORM:Mirror_x0
  Apply Reflection = On
  Apply Rotation = Off
  Apply Translation = Off
  Number of Graphical Instances = 1
  Reflection Option = YZ Plane
  X = 0.0 [m]
END
""")
parts.append("""CONTOUR:T_global
  Instancing Transform = /INSTANCE TRANSFORM:Mirror_x0
  Visibility = On
END
""")
parts.append(view((0, 29, 7), ISO, 280))
parts.append(hardcopy("post_16_T_global_mirrored_full_cooler"))

(ROOT / "cfd" / "export_post_images_3_mirror.cse").write_text("".join(parts), encoding="utf-8")
print("wrote cfd/export_post_images_3_mirror.cse")
