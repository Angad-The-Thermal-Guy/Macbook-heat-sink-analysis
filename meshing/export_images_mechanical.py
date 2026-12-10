# -*- coding: utf-8 -*-
"""
Export every mesh / named-selection image for the repo from Ansys Meshing (Mechanical).
Run in: Meshing > Automation > Scripting > Open Script > Run   (Ansys 2025 R2, IronPython)

Writes 1920x1080 PNGs (white background) and mesh_stats.txt to OUT.
Every step is wrapped, so one failure does not stop the others; see export_log.txt.
"""
import os

OUT = r"C:\Users\angad\College\AI Office\Obsidian\PROJECTS\Project Repos\Mack book heat sink analysis\_captures\mesh"
if not os.path.exists(OUT):
    os.makedirs(OUT)

log = []


def L(msg):
    log.append(str(msg))
    print(msg)


model = ExtAPI.DataModel.Project.Model
cam = Graphics.Camera

settings = Ansys.Mechanical.Graphics.GraphicsImageExportSettings()
settings.Width = 1920
settings.Height = 1080
settings.CurrentGraphicsDisplay = False
for prop, val in (("Resolution", "GraphicsResolutionType.EnhancedResolution"),
                  ("Background", "GraphicsBackgroundType.White")):
    try:
        setattr(settings, prop, eval(val))
    except Exception as e:
        L("note: %s not set (%s)" % (prop, e))


def shot(name, legend=True):
    try:
        settings.Capture = (GraphicsCaptureType.ImageAndLegend if legend else GraphicsCaptureType.ImageOnly)
    except Exception:
        pass
    try:
        Graphics.ExportImage(os.path.join(OUT, name + ".png"), GraphicsImageExportFormat.PNG, settings)
        L("wrote " + name)
    except Exception as e:
        L("FAILED %s: %s" % (name, e))


def view(vec, focal=None, height=None, up=(0, 0, 1)):
    """Point the camera along -vec (we look FROM vec), Z up; fit, then optionally zoom."""
    try:
        cam.SetSpecificViewOrientation(ViewOrientationType.Iso)
        cam.ViewVector = Vector3D(vec[0], vec[1], vec[2])
        cam.UpVector = Vector3D(up[0], up[1], up[2])
        cam.SetFit()
        if focal is not None:
            cam.FocalPoint = Point([focal[0], focal[1], focal[2]], "mm")
        if height is not None:
            cam.SceneHeight = Quantity("%g [mm]" % height)
    except Exception as e:
        L("camera note: %s" % e)


def clear_planes():
    try:
        Graphics.SectionPlanes.Clear()
    except Exception as e:
        L("section clear note: %s" % e)


def section(center, normal, name):
    try:
        sp = Ansys.Mechanical.Graphics.SectionPlane()
        sp.Center = Point([center[0], center[1], center[2]], "mm")
        sp.Direction = Vector3D(normal[0], normal[1], normal[2])
        sp.Name = name
        Graphics.SectionPlanes.Add(sp)
        sp.Active = True
        try:
            Graphics.SectionPlanes.ShowWholeElements = True
        except Exception:
            pass
        return sp
    except Exception as e:
        L("section %s FAILED: %s" % (name, e))
        return None


ISO_FRONT = (-1.0, -1.3, 1.0)   # sees inlet (y=30), symmetry (x=0), top
ISO_BACK = (1.0, 1.3, 1.0)      # sees outlet (y=80)

# ------------------------------------------------------------------ named selections
clear_planes()
ns_view = {"outlet": ISO_BACK, "fluid_downstream": ISO_BACK}
if model.NamedSelections is not None:
    for ns in model.NamedSelections.Children:
        try:
            ns.Activate()
            view(ns_view.get(ns.Name, ISO_FRONT))
            shot("ns_" + ns.Name)
        except Exception as e:
            L("NS %s FAILED: %s" % (ns.Name, e))

# ------------------------------------------------------------------ mesh views
mesh = model.Mesh
mesh.Activate()
view(ISO_FRONT)
shot("mesh_01_overall", legend=False)
view(ISO_FRONT, focal=(100, 55, 9.5), height=32)
shot("mesh_02_fin_region", legend=False)
view((-0.4, -1.0, 0.8), focal=(18, 6, 3), height=34)
shot("mesh_03_package_and_pipe", legend=False)

# cross-section through the fins and channels (looking along the flow)
section((100.0, 55.0, 9.5), (0, 1, 0), "HS_y55")
view((0, -1, 0), focal=(100.0, 55.0, 9.0), height=5.0)
shot("mesh_04_fin_gap_cross_section_zoom", legend=False)
view((0, -1, 0), focal=(100.0, 55.0, 9.5), height=14.0)
shot("mesh_05_fin_gap_cross_section", legend=False)
clear_planes()

# side section through one channel: hex channel meets tet upstream / downstream air
section((100.45, 55.0, 9.5), (1, 0, 0), "HS_x100")
view((1, 0, 0), focal=(100.45, 45.0, 9.5), height=12.0)
shot("mesh_06_hex_tet_interface_y45", legend=False)
view((1, 0, 0), focal=(100.45, 55.0, 9.5), height=56.0)
shot("mesh_07_channel_side_section", legend=False)
clear_planes()

# section through the package stack (die, cold plate, pipe)
section((7.0, 0.0, 2.5), (1, 0, 0), "HS_x7")
view((1, 0, 0), focal=(7.0, 0.0, 2.5), height=9.0)
shot("mesh_08_package_section", legend=False)
clear_planes()

# ------------------------------------------------------------------ statistics
lines = []
try:
    lines.append("Nodes: %d" % mesh.Nodes)
    lines.append("Elements: %d" % mesh.Elements)
except Exception as e:
    lines.append("counts unavailable: %s" % e)
for metric in ("OrthogonalQuality", "Skewness", "AspectRatio", "ElementQuality"):
    try:
        mesh.MeshMetric = eval("MeshMetricType." + metric)
        lines.append("%s: min %.4f  avg %.4f  max %.4f" % (metric, mesh.Minimum, mesh.Average, mesh.Maximum))
    except Exception as e:
        lines.append("%s unavailable: %s" % (metric, e))
try:
    for b in model.Geometry.GetChildren(DataModelObjectCategory.Body, True):
        try:
            lines.append("body %-28s elements %8d  nodes %8d" % (b.Name, b.Elements, b.Nodes))
        except Exception:
            pass
except Exception as e:
    lines.append("per-body unavailable: %s" % e)
f = open(os.path.join(OUT, "mesh_stats.txt"), "w")
f.write("\n".join(lines))
f.close()
L("wrote mesh_stats.txt")

f = open(os.path.join(OUT, "export_log.txt"), "w")
f.write("\n".join(log))
f.close()
print("DONE - %d log lines" % len(log))
