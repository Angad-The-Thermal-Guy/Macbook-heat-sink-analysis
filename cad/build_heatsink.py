"""
Independent CadQuery rebuild of every design step (S0-S4) of the MacBook Pro-style
cooler, from params/heatsink.yaml. Each body is checked against the volume SolidCraft
measured for it, and the result is written to cad/verification.json.

Run:  python cad/build_heatsink.py            (verify only)
      python cad/build_heatsink.py --export   (also write STEP + per-part STL)
"""
import json
import math
import sys
from pathlib import Path

import cadquery as cq
import yaml
from OCP.BRepGProp import BRepGProp
from OCP.GProp import GProp_GProps

ROOT = Path(__file__).resolve().parents[1]
P = yaml.safe_load((ROOT / "params" / "heatsink.yaml").read_text())

# Volumes measured in SolidCraft during the session (mm^3)
SOLIDCRAFT = {
    "S0": {"_total": 22278.04386661972, "_bodies": 9},
    "S1": {"_total": 17479.97662032199, "_bodies": 8},
    "S2": {"_total": 20009.26226673614, "_bodies": 8,
           "Substrate": 2400.0, "SoC_Die": 537.6, "DRAM_L": 128.0, "DRAM_R": 128.0,
           "ColdPlate": 3379.2, "FinStack_L": 3060.0, "FinStack_R": 3060.0,
           "HeatPipe": 7316.46226673614},
    "S3": {"_total": 33944.631133368, "_bodies": 7},
    "S4": {"_total": 33944.63113336796, "_bodies": 58,
           "Substrate": 1200.0, "SoC_Die": 268.8, "DRAM_R": 128.0, "ColdPlate": 1689.6,
           "HeatPipe": 3658.2311333679813, "FinStack_R": 3060.0,
           "Fluid_Upstream": 8100.0, "Fluid_Downstream": 8100.0,
           "Fluid_Channel_each": 154.8},
}


def volume(shape):
    """Volume with a tight tolerance (OCC's default is too loose on curved patches)."""
    props = GProp_GProps()
    BRepGProp.VolumeProperties_s(shape.wrapped, props, 1e-7)
    return props.Mass()


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def cbox(size, center):
    return cq.Workplane("XY").box(*size).translate(tuple(center))


# ---------------------------------------------------------------- heat pipe
def fillet_path(points, r):
    """Polyline with every inner corner replaced by a tangent arc of radius r."""
    pts = [cq.Vector(x, y, 0) for x, y in points]
    edges, cur = [], pts[0]
    for i in range(1, len(pts) - 1):
        a, b, c = pts[i - 1], pts[i], pts[i + 1]
        u1 = (a - b).normalized()
        u2 = (c - b).normalized()
        theta = math.acos(max(-1.0, min(1.0, u1.dot(u2))))   # interior angle
        t = r / math.tan(theta / 2.0)                          # tangent length
        p1, p2 = b + u1 * t, b + u2 * t
        bis = (u1 + u2).normalized()
        centre = b + bis * (r / math.sin(theta / 2.0))
        mid = centre + (b - centre).normalized() * r
        edges.append(cq.Edge.makeLine(cur, p1))
        edges.append(cq.Edge.makeThreePointArc(p1, mid, p2))
        cur = p2
    edges.append(cq.Edge.makeLine(cur, pts[-1]))
    return cq.Wire.assembleEdges(edges)


def heat_pipe(points, width):
    hp = P["heat_pipe"]
    z = hp["z_center"]
    path = fillet_path(points, hp["bend_radius"]).translate(cq.Vector(0, 0, z))
    x0, y0 = points[0]
    prof = cq.Workplane("YZ", origin=(x0, y0, z)).slot2D(width, hp["thickness"], angle=0)
    return prof.sweep(cq.Workplane().add(path), isFrenet=True)


# ---------------------------------------------------------------- fins
def fin_stack_right():
    f = P["fin_stack"]
    b = f["base"]
    stack = box(*b["x"], *b["y"], *b["z"])
    z0, z1 = f["fin_height_z"]
    for k in range(f["fin_n"]):
        xc = 129.85 - f["fin_pitch"] * k
        stack = stack.union(box(xc - f["fin_t"] / 2, xc + f["fin_t"] / 2, *b["y"], z0, z1))
    return stack


def fin_xranges():
    f = P["fin_stack"]
    return sorted((129.85 - f["fin_pitch"] * k - f["fin_t"] / 2,
                   129.85 - f["fin_pitch"] * k + f["fin_t"] / 2) for k in range(f["fin_n"]))


# ---------------------------------------------------------------- stages
def package_full():
    pk = P["package"]
    return {
        "Substrate": cbox(pk["substrate"]["size"], pk["substrate"]["center"]),
        "SoC_Die": cbox(pk["soc_die"]["size"], pk["soc_die"]["center"]),
        "DRAM_L": cbox(pk["dram"]["size"], pk["dram"]["centers"][0]),
        "DRAM_R": cbox(pk["dram"]["size"], pk["dram"]["centers"][1]),
        "ColdPlate": cbox(pk["cold_plate"]["size"], pk["cold_plate"]["center"]),
    }


def stage_full(stage):
    bodies = package_full()
    right = fin_stack_right()
    bodies["FinStack_R"] = right
    bodies["FinStack_L"] = right.mirror("YZ")
    hp = P["heat_pipe"]
    if stage == "S0":
        for k, pts in hp["S0_two_pipes"]["paths"].items():
            bodies[f"HeatPipe_{k}"] = heat_pipe(pts, hp["S0_two_pipes"]["width"])
    elif stage == "S1":
        bodies["HeatPipe"] = heat_pipe(hp["S1_single"]["path"], hp["S1_single"]["width"])
    else:
        bodies["HeatPipe"] = heat_pipe(hp["S2_single_wide"]["path"], hp["S2_single_wide"]["width"])
    return bodies


def stage_half(split):
    full = stage_full("S2")
    keep = box(0, 200, -100, 100, -10, 30)
    bodies = {}
    for name in ["Substrate", "SoC_Die", "ColdPlate", "HeatPipe"]:
        bodies[name] = full[name].intersect(keep)
    bodies["DRAM_R"] = full["DRAM_R"]
    bodies["FinStack_R"] = full["FinStack_R"]
    a = P["cfd_domain"]["air_box"]
    if not split:
        bodies["Fluid"] = box(*a["x"], *a["y"], *a["z"]).cut(full["FinStack_R"])
        return bodies
    y1, y2 = P["cfd_domain"]["split_planes_y"]
    bodies["Fluid_Upstream"] = box(*a["x"], a["y"][0], y1, *a["z"])
    bodies["Fluid_Downstream"] = box(*a["x"], y2, a["y"][1], *a["z"])
    # channels: the gaps between fins (and between the base edge x=70 and the first fin)
    edges = [a["x"][0]] + [v for r in fin_xranges() for v in r] + [a["x"][1]]
    zb = P["fin_stack"]["base"]["z"][1]
    n = 0
    for i in range(0, len(edges) - 1, 2):
        x0, x1 = edges[i], edges[i + 1]
        if x1 - x0 > 1e-6:
            n += 1
            bodies[f"Fluid_Channel_{n:02d}"] = box(x0, x1, y1, y2, zb, a["z"][1])
    return bodies


STAGES = {
    "S0": lambda: stage_full("S0"),
    "S1": lambda: stage_full("S1"),
    "S2": lambda: stage_full("S2"),
    "S3": lambda: stage_half(split=False),
    "S4": lambda: stage_half(split=True),
}


def main(export=False):
    report = {"tolerance_relative": 1e-6, "stages": {}}
    worst = 0.0
    all_bodies = {}
    for st, fn in STAGES.items():
        bodies = fn()
        all_bodies[st] = bodies
        vols = {k: volume(v.val()) for k, v in bodies.items()}
        total = sum(vols.values())
        ref = SOLIDCRAFT[st]
        rel = abs(total - ref["_total"]) / ref["_total"]
        worst = max(worst, rel)
        entry = {"bodies": len(bodies), "bodies_solidcraft": ref["_bodies"],
                 "volume_mm3": total, "volume_solidcraft_mm3": ref["_total"], "rel_error": rel,
                 "per_body": {}}
        for k, v in vols.items():
            key = "Fluid_Channel_each" if k.startswith("Fluid_Channel") else k
            if key in ref:
                e = abs(v - ref[key]) / ref[key]
                worst = max(worst, e)
                entry["per_body"][k] = {"cadquery": v, "solidcraft": ref[key], "rel_error": e}
        report["stages"][st] = entry
        ok = rel < 1e-6 and len(bodies) == ref["_bodies"]
        print(f"{st}: {len(bodies):3d} bodies (SolidCraft {ref['_bodies']}), "
              f"V = {total:.6f} vs {ref['_total']:.6f} mm3, rel err {rel:.2e}  {'OK' if ok else 'MISMATCH'}")
    report["worst_rel_error"] = worst
    (ROOT / "cad" / "verification.json").write_text(json.dumps(report, indent=2))
    print(f"worst relative error: {worst:.2e}")

    if export:
        out = ROOT / "cad" / "exports"
        (out / "stl").mkdir(parents=True, exist_ok=True)
        for st in ["S2", "S4"]:
            asm = cq.Assembly()
            for k, v in all_bodies[st].items():
                asm.add(v, name=k)
            asm.save(str(out / f"heatsink_{st}.step"))
        groups = {
            "substrate": ["Substrate"], "soc_die": ["SoC_Die"], "dram": ["DRAM_R"],
            "cold_plate": ["ColdPlate"], "heat_pipe": ["HeatPipe"], "fin_stack": ["FinStack_R"],
        }
        s4 = all_bodies["S4"]
        for name, keys in groups.items():
            cq.exporters.export(s4[keys[0]], str(out / "stl" / f"half_{name}.stl"), tolerance=0.01, angularTolerance=0.1)
        full = all_bodies["S2"]
        u = None
        for v in full.values():
            u = v if u is None else u.union(v)
        cq.exporters.export(u, str(out / "stl" / "full_cooler_S2.stl"), tolerance=0.01, angularTolerance=0.1)
    return report


if __name__ == "__main__":
    main(export="--export" in sys.argv)
