# -*- coding: utf-8 -*-
"""
MacBook-style heat sink, HALF model (symmetry plane x = 0)
Ansys Mechanical / Workbench Meshing script -> Fluent conjugate heat transfer mesh
Version 4

Run in: Mechanical > Automation > Scripting (Ansys 2022 R2 or later, IronPython).

-------------------------------------------------------------------------------
GEOMETRY: SolidCraft "MacBook heat sink - CFD half model", 58 bodies, mm, CAD origin kept
    Substrate         x 0..30    y -20..20  z 0..1
    SoC_Die           x 0..14    y -12..12  z 1..1.8      (heat source)
    DRAM_R            x 17..27   y -8..8    z 1..1.8
    ColdPlate         x 0..32    y -22..22  z 1.8..3.0
    HeatPipe          x 0..130   12 x 2 flattened, z 3..5, under the fins at y 49..61
    FinStack_R        x 70..130  y 45..65   z 5..14  (0.4 base + 50 fins, 0.3 thk, 1.2 pitch)
    Fluid_Upstream    x 70..130  y 30..45   z 5..14
    Fluid_Channel x50 0.9 x 20 x 8.6 air gaps between the fins (y 45..65)
    Fluid_Downstream  x 70..130  y 65..80   z 5..14

Bodies are recognised by bounding box, not name. Coordinates are calibrated from the
overall extents (130 x 102 x 14 mm), so the CAD length unit does not matter.

BEFORE RUNNING
  1. SpaceClaim: import the STEP, put all 58 bodies in ONE component,
     Workbench tab > Share. Conformal shared faces: no contacts or interfaces needed.
     The script stops with a message if it finds no shared faces.
  2. Optional: mark the 52 fluid bodies as Fluid in SpaceClaim, or set the fluid_*
     cell zones to "fluid" in Fluent (Cell Zone Conditions).

MESH METHODS (defaults)
  Fin stack + 50 channels : Sweep along Y (hex). Hard 0.15 mm face sizing on the
                            y = 45 / 65 faces -> 6 cells per 0.9 mm gap, 2 per 0.3 mm fin;
                            hard 0.5 mm edge sizing along Y.
  Upstream / downstream   : patch-conforming tets, 0.6 mm, grown from the 0.15 mm
                            quads of the fin region (pyramids at that face).
                            DUCT_METHOD = "multizone" tries hex instead (can fail: the
                            face against the fins is split into 51 imprinted faces).
  Package                 : patch-conforming tets, 0.5 mm (top/bottom imprints differ,
                            so it cannot be swept).
  Heat pipe               : patch-conforming tets, 0.5 mm. PIPE_METHOD = "sweep" tries
                            hex (can fail: the cold-plate edge at x = 32 imprints the
                            pipe's underside at an angle).

CELL ESTIMATE (defaults; tet count ~ volume / (0.118 h^3))
    fin region   24,000 per Y layer x 40 layers                 ~ 0.96 M hex
    duct air     16,200 mm3 at 0.6 mm + refinement near fins     ~ 0.8 M
    package      3,290 mm3 at 0.5 mm                             ~ 0.22 M
    heat pipe    3,660 mm3 at 0.5 mm                             ~ 0.25 M
    total                                                        ~ 2.2 M
  Ansys Student (1 M limit): GAP_SIZE 0.2, Y_SIZE_FIN 0.75, DUCT_TET_SIZE 1.0,
  PKG_SIZE 0.8, PIPE_TET_SIZE 0.8 -> roughly 0.9 M. Fluent "Make Polyhedra" on the
  tet zones cuts the count by about 3-5x.

NAMED SELECTIONS (become Fluent zone names)
  cell zones: fluid_upstream, fluid_channels, fluid_downstream, solid_finstack,
              solid_heatpipe, solid_coldplate, solid_soc_die, solid_dram, solid_substrate
  faces     : inlet (y = 30), outlet (y = 80), symmetry (x = 0), wall_duct,
              wall_solid_external, fluid_solid_interface
-------------------------------------------------------------------------------
"""

# ============================== USER SETTINGS (mm) ==============================
GAP_SIZE      = 0.15   # cross-section size on the y = 45 / 65 faces (fin gaps and fins)
Y_SIZE_FIN    = 0.5    # flow-direction size through the 20 mm fin stack
DUCT_METHOD   = "tet"  # "tet" (robust) or "multizone"
DUCT_TET_SIZE = 0.6
Y_SIZE_DUCT   = 0.75   # flow-direction size in the ducts, used only with "multizone"
PKG_SIZE      = 0.5    # substrate, die, DRAM, cold plate (tets)
PIPE_METHOD   = "tet"  # "tet" (robust) or "sweep"
PIPE_TET_SIZE = 0.5
PIPE_SWEEP_SIZE = 0.4
GLOBAL_SIZE   = 2.0
GROWTH_RATE   = 1.2
GENERATE      = True
TOL           = 0.02   # mm
PREFIX        = "HS_"  # script-made mesh controls; replaced on re-run

REF_X0, REF_X1 = 0.0, 130.0
REF_Y0, REF_Y1 = -22.0, 80.0
REF_Z0, REF_Z1 = 0.0, 14.0

# ============================== helpers ==============================
model = ExtAPI.DataModel.Project.Model
mesh = model.Mesh


def log(msg):
    print(msg)


def Q(mm):
    return Quantity("%g [mm]" % mm)


def try_set(obj, prop, value):
    """Set a property, tolerating name differences between Ansys releases."""
    try:
        setattr(obj, prop, value)
        return True
    except Exception as e:
        log("  (note) could not set %s: %s" % (prop, e))
        return False


def safe_enum(expr):
    try:
        return eval(expr)
    except Exception:
        log("  (note) enum %s not available in this release" % expr)
        return None


def make_sel(ids):
    s = ExtAPI.SelectionManager.CreateSelectionInfo(SelectionTypeEnum.GeometryEntities)
    s.Ids = list(ids)
    return s


def near(a, b, tol=TOL):
    return abs(a - b) <= tol


NS_NAMES = set([
    "fluid_upstream", "fluid_channels", "fluid_downstream", "solid_finstack",
    "solid_heatpipe", "solid_coldplate", "solid_soc_die", "solid_dram", "solid_substrate",
    "inlet", "outlet", "symmetry", "wall_duct", "wall_solid_external", "fluid_solid_interface"])

# ---------------- clean up an earlier run ----------------
for c in list(mesh.Children):
    try:
        if c.Name.startswith(PREFIX):
            c.Delete()
    except Exception:
        pass
if model.NamedSelections is not None:
    for ns in list(model.NamedSelections.Children):
        try:
            if ns.Name.startswith(PREFIX) or ns.Name in NS_NAMES:
                ns.Delete()
        except Exception:
            pass

# ---------------- bodies and calibration ----------------
geo_of, tree_of = {}, {}
for tb in model.Geometry.GetChildren(DataModelObjectCategory.Body, True):
    if tb.Suppressed:
        continue
    gb = tb.GetGeoBody()
    geo_of[gb.Id] = gb
    tree_of[gb.Id] = tb

all_verts = []
for gb in geo_of.values():
    all_verts.extend(gb.Vertices)
gx0 = min(v.X for v in all_verts); gx1 = max(v.X for v in all_verts)
gy0 = min(v.Y for v in all_verts); gy1 = max(v.Y for v in all_verts)
gz0 = min(v.Z for v in all_verts); gz1 = max(v.Z for v in all_verts)
scale = (REF_X1 - REF_X0) / (gx1 - gx0)
if (abs((gy1 - gy0) * scale - (REF_Y1 - REF_Y0)) > 0.5
        or abs((gz1 - gz0) * scale - (REF_Z1 - REF_Z0)) > 0.5):
    raise Exception("Model extents are not 130 x 102 x 14 mm after calibration (got Y %.2f, Z %.2f). "
                    "Was the geometry moved or rotated on import?"
                    % ((gy1 - gy0) * scale, (gz1 - gz0) * scale))


def to_mm(v):
    return ((v.X - gx0) * scale + REF_X0,
            (v.Y - gy0) * scale + REF_Y0,
            (v.Z - gz0) * scale + REF_Z0)


def bbox(verts):
    pts = [to_mm(v) for v in verts]
    if not pts:
        return None
    return (min(p[0] for p in pts), max(p[0] for p in pts),
            min(p[1] for p in pts), max(p[1] for p in pts),
            min(p[2] for p in pts), max(p[2] for p in pts))


# ---------------- classify bodies ----------------
groups = dict((k, []) for k in [
    "fluid_upstream", "fluid_channels", "fluid_downstream", "solid_finstack",
    "solid_heatpipe", "solid_coldplate", "solid_soc_die", "solid_dram", "solid_substrate"])

for gid, gb in geo_of.items():
    x0, x1, y0, y1, z0, z1 = bbox(gb.Vertices)
    if near(y0, 30) and near(y1, 45):
        groups["fluid_upstream"].append(gid)
    elif near(y0, 65) and near(y1, 80):
        groups["fluid_downstream"].append(gid)
    elif near(y0, 45) and near(y1, 65) and (x1 - x0) < 1.5:
        groups["fluid_channels"].append(gid)
    elif near(y0, 45) and near(y1, 65):
        groups["solid_finstack"].append(gid)
    elif near(z0, 3.0) and near(z1, 5.0):
        groups["solid_heatpipe"].append(gid)
    elif near(z0, 1.8) and near(z1, 3.0):
        groups["solid_coldplate"].append(gid)
    elif near(z0, 1.0) and near(z1, 1.8) and near(x0, 0.0):
        groups["solid_soc_die"].append(gid)
    elif near(z0, 1.0) and near(z1, 1.8):
        groups["solid_dram"].append(gid)
    elif near(z0, 0.0) and near(z1, 1.0):
        groups["solid_substrate"].append(gid)
    else:
        log("WARNING: body '%s' not recognised, bbox %s"
            % (tree_of[gid].Name, str([round(c, 3) for c in (x0, x1, y0, y1, z0, z1)])))

expected = {"fluid_upstream": 1, "fluid_channels": 50, "fluid_downstream": 1,
            "solid_finstack": 1, "solid_heatpipe": 1, "solid_coldplate": 1,
            "solid_soc_die": 1, "solid_dram": 1, "solid_substrate": 1}
log("Bodies found:")
for k in sorted(groups):
    log("  %-18s %3d (expected %d)" % (k, len(groups[k]), expected[k]))
for k, n in expected.items():
    if len(groups[k]) != n:
        raise Exception("Expected %d body(ies) in %s, found %d. Check the import." % (n, k, len(groups[k])))

FLUID_IDS = set(groups["fluid_upstream"] + groups["fluid_channels"] + groups["fluid_downstream"])
SOLID_IDS = set(geo_of.keys()) - FLUID_IDS
UP_ID = groups["fluid_upstream"][0]
DN_ID = groups["fluid_downstream"][0]
FIN_BODIES = groups["fluid_channels"] + groups["solid_finstack"]
PACKAGE = (groups["solid_substrate"] + groups["solid_soc_die"]
           + groups["solid_dram"] + groups["solid_coldplate"])

# ---------------- classify faces ----------------
faces = {}
for gb in geo_of.values():
    for f in gb.Faces:
        faces[f.Id] = f

face_groups = dict((k, []) for k in [
    "inlet", "outlet", "symmetry", "wall_duct", "wall_solid_external", "fluid_solid_interface"])
plane_y45, plane_y65 = [], []   # every face in y = 45 / y = 65 inside the fin footprint
shared = 0

for fid, f in faces.items():
    bb = bbox(f.Vertices)
    if bb is None:
        continue
    x0, x1, y0, y1, z0, z1 = bb
    owners = [b.Id for b in f.Bodies]
    in_fluid = any(o in FLUID_IDS for o in owners)
    in_solid = any(o in SOLID_IDS for o in owners)

    if x0 >= 70 - TOL and near(y0, 45) and near(y1, 45):
        plane_y45.append(fid)
    if x0 >= 70 - TOL and near(y0, 65) and near(y1, 65):
        plane_y65.append(fid)

    if len(owners) >= 2:
        shared += 1
        if in_fluid and in_solid:
            face_groups["fluid_solid_interface"].append(fid)
        continue
    if near(x0, 0) and near(x1, 0):
        face_groups["symmetry"].append(fid)
    elif in_fluid and near(y0, 30) and near(y1, 30):
        face_groups["inlet"].append(fid)
    elif in_fluid and near(y0, 80) and near(y1, 80):
        face_groups["outlet"].append(fid)
    elif in_fluid:
        face_groups["wall_duct"].append(fid)
    else:
        face_groups["wall_solid_external"].append(fid)

if shared == 0 or not face_groups["fluid_solid_interface"]:
    raise Exception("No shared faces found. In SpaceClaim put all bodies in one component and "
                    "use Workbench > Share, refresh the geometry, then run this script again.")
log("Faces: %d shared | inlet %d, outlet %d, symmetry %d, duct walls %d, solid ext %d, fluid-solid %d"
    % (shared, len(face_groups["inlet"]), len(face_groups["outlet"]), len(face_groups["symmetry"]),
       len(face_groups["wall_duct"]), len(face_groups["wall_solid_external"]),
       len(face_groups["fluid_solid_interface"])))


def owned_by(fids, body_ids):
    body_ids = set(body_ids)
    return [fid for fid in fids if any(b.Id in body_ids for b in faces[fid].Bodies)]


fin_src = owned_by(plane_y45, FIN_BODIES)
fin_trg = owned_by(plane_y65, FIN_BODIES)
up_src = owned_by(plane_y45, [UP_ID])
dn_src = owned_by(plane_y65, [DN_ID])
log("Sweep faces: fin src %d, fin trg %d (expect 51 each) | duct faces up %d, dn %d (expect 51 each)"
    % (len(fin_src), len(fin_trg), len(up_src), len(dn_src)))

# ---------------- Y-aligned edges ----------------
edges = {}
for gb in geo_of.values():
    for e in gb.Edges:
        edges[e.Id] = e
ey_fin, ey_duct = [], []
for eid, e in edges.items():
    vs = list(e.Vertices)
    if len(vs) != 2:
        continue
    a, b = to_mm(vs[0]), to_mm(vs[1])
    if not (near(a[0], b[0]) and near(a[2], b[2])) or near(a[1], b[1]):
        continue
    if min(a[0], b[0]) < 70 - TOL or min(a[2], b[2]) < 5 - TOL:
        continue
    ylo, yhi = min(a[1], b[1]), max(a[1], b[1])
    if ylo >= 45 - TOL and yhi <= 65 + TOL:
        ey_fin.append(eid)
    elif yhi <= 45 + TOL or ylo >= 65 - TOL:
        ey_duct.append(eid)

# ============================== named selections ==============================
for name, ids in list(groups.items()) + list(face_groups.items()):
    if ids:
        ns = model.AddNamedSelection()
        ns.Location = make_sel(ids)
        ns.Name = name

# ============================== mesh controls ==============================
mesh.PhysicsPreference = MeshPhysicsPreferenceType.CFD
try_set(mesh, "SolverPreference", MeshSolverPreferenceType.Fluent)
try_set(mesh, "ElementOrder", ElementOrder.Linear)
mesh.ElementSize = Q(GLOBAL_SIZE)
if not try_set(mesh, "GrowthRate", GROWTH_RATE):
    try_set(mesh, "DefaultGrowthRate", GROWTH_RATE)
try_set(mesh, "CaptureCurvature", True)
try_set(mesh, "CaptureProximity", False)


def method(name, ids, mtype):
    m = mesh.AddAutomaticMethod()
    m.Location = make_sel(ids)
    m.Method = mtype
    m.Name = PREFIX + name
    return m


def tets(name, ids):
    m = method(name, ids, MethodType.AllTriAllTet)
    alg = safe_enum("MeshMethodAlgorithm.PatchConforming")
    if alg is not None:
        try_set(m, "Algorithm", alg)
    return m


def sizing(name, ids, size, hard):
    if not ids:
        return
    s = mesh.AddSizing()
    s.Location = make_sel(ids)
    s.ElementSize = Q(size)
    s.Name = PREFIX + name
    if hard:
        try_set(s, "Behavior", SizingBehavior.Hard)


# Fin stack + channels: Y sweep, manual source and target
m = method("Sweep_FinRegion", FIN_BODIES, MethodType.Sweep)
if try_set(m, "SourceTargetSelection", 2):        # 2 = Manual Source and Target
    try_set(m, "SourceLocation", make_sel(fin_src))
    try_set(m, "TargetLocation", make_sel(fin_trg))

# Ducts
if DUCT_METHOD == "multizone":
    for nm, bid, src in (("MultiZone_Upstream", UP_ID, up_src), ("MultiZone_Downstream", DN_ID, dn_src)):
        mz = method(nm, [bid], MethodType.MultiZone)
        if try_set(mz, "SourceTargetSelection", 1):  # 1 = Manual Source
            try_set(mz, "SourceLocation", make_sel(src))
        fm = safe_enum("FreeMeshType.TetraPyramid")
        if fm is not None:
            try_set(mz, "FreeMeshType", fm)
    sizing("Edge_Y_Duct", ey_duct, Y_SIZE_DUCT, True)
else:
    tets("Tet_Ducts", [UP_ID, DN_ID])
    sizing("Body_Ducts", [UP_ID, DN_ID], DUCT_TET_SIZE, False)

# Package
tets("Tet_Package", PACKAGE)
sizing("Body_Package", PACKAGE, PKG_SIZE, False)

# Heat pipe
if PIPE_METHOD == "sweep":
    method("Sweep_HeatPipe", groups["solid_heatpipe"], MethodType.Sweep)
    sizing("Body_HeatPipe", groups["solid_heatpipe"], PIPE_SWEEP_SIZE, False)
else:
    tets("Tet_HeatPipe", groups["solid_heatpipe"])
    sizing("Body_HeatPipe", groups["solid_heatpipe"], PIPE_TET_SIZE, False)

# Fin-region sizing (applies to the shared faces, so the ducts and pipe follow it)
sizing("Face_Y45_Y65", plane_y45 + plane_y65, GAP_SIZE, True)
sizing("Edge_Y_Fin", ey_fin, Y_SIZE_FIN, True)

# ============================== generate and report ==============================
if GENERATE:
    mesh.GenerateMesh()
    try:
        log("Nodes: %d   Elements: %d" % (mesh.Nodes, mesh.Elements))
    except Exception:
        pass
    try:
        mesh.MeshMetric = MeshMetricType.OrthogonalQuality
        log("Orthogonal quality  min %.3f  avg %.3f" % (mesh.Minimum, mesh.Average))
        if mesh.Minimum < 0.1:
            log("WARNING: min orthogonal quality < 0.1")
    except Exception:
        pass
    log("Elements per body group:")
    for k in sorted(groups):
        total, empty = 0, []
        for gid in groups[k]:
            try:
                n = tree_of[gid].Elements
            except Exception:
                continue
            total += n
            if n == 0:
                empty.append(tree_of[gid].Name)
        log("  %-18s %9d%s" % (k, total, ("   NOT MESHED: " + ", ".join(empty[:5])) if empty else ""))

log("Done. In Workbench: Mesh > Update, then link to a Fluent system.")
