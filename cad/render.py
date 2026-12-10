"""
Renders of the verified CadQuery geometry (pyvista, off-screen).
Writes PNG/GIF files to images/renders/.

Run: python cad/render.py
"""
import sys
from pathlib import Path

import imageio.v2 as imageio
import numpy as np
import pyvista as pv

sys.path.insert(0, str(Path(__file__).resolve().parent))
import build_heatsink as B  # noqa: E402

OUT = B.ROOT / "images" / "renders"
OUT.mkdir(parents=True, exist_ok=True)
pv.OFF_SCREEN = True

COLORS = {
    "Substrate": "#3f6b46", "SoC_Die": "#4a4e55", "DRAM": "#1f1f22",
    "ColdPlate": "#c07a3e", "HeatPipe": "#c98a4b", "FinStack": "#b9bec4",
    "Fluid": "#4da6ff",
}


def color_for(name):
    for k, c in COLORS.items():
        if name.startswith(k):
            return c
    return "#999999"


def to_pv(wp, tol=0.02):
    shape = wp.val()
    verts, tris = shape.tessellate(tol, 0.2)
    pts = np.array([[v.x, v.y, v.z] for v in verts])
    faces = np.hstack([[3, *t] for t in tris]).astype(np.int64)
    return pv.PolyData(pts, faces)


def new_plotter(size=(1600, 1000)):
    pl = pv.Plotter(off_screen=True, window_size=size)
    pl.set_background("white")
    pl.enable_anti_aliasing("ssaa")
    return pl


def add_bodies(pl, bodies, offsets=None, fluid_opacity=0.18, edges=True):
    meshes = {}
    for name, wp in bodies.items():
        m = to_pv(wp)
        if offsets and name in offsets:
            m = m.translate(offsets[name], inplace=False)
        meshes[name] = m
        fluid = name.startswith("Fluid")
        pl.add_mesh(m, color=color_for(name), opacity=fluid_opacity if fluid else 1.0,
                    smooth_shading=False, specular=0.3 if not fluid else 0.0,
                    show_edges=False)
        if edges and not fluid:
            fe = m.extract_feature_edges(feature_angle=30, boundary_edges=True,
                                         non_manifold_edges=False, manifold_edges=False)
            pl.add_mesh(fe, color="#222222", line_width=1.0)
    return meshes


def iso_camera(pl, focal, dist, elev=28, azim=-60, zoom=1.45):
    """Orthographic view from (elev, azim), framed on everything in the scene."""
    e, a = np.radians(elev), np.radians(azim)
    d = np.array([np.cos(e) * np.cos(a), np.cos(e) * np.sin(a), np.sin(e)])
    pl.camera.parallel_projection = True
    pl.camera.focal_point = focal
    pl.camera.position = tuple(np.array(focal) + dist * d)
    pl.camera.up = (0, 1, 0) if elev > 85 else (0, 0, 1)
    pl.reset_camera()
    pl.camera.zoom(zoom)


def shot(bodies, fname, focal, dist, elev=28, azim=-60, size=(1600, 1000), zoom=1.45, **kw):
    pl = new_plotter(size)
    add_bodies(pl, bodies, **kw)
    iso_camera(pl, focal, dist, elev, azim, zoom)
    pl.screenshot(str(OUT / fname))
    pl.close()
    print("wrote", fname)


def main():
    s2 = B.stage_full("S2")
    s4 = B.stage_half(split=True)

    # 1. Hero: full cooler
    shot(s2, "hero_full_cooler.png", focal=(0, 25, 5), dist=330, elev=32, azim=-62, size=(1800, 900), zoom=2.1)
    # 2. Top view
    shot(s2, "top_view.png", focal=(0, 25, 5), dist=330, elev=89.9, azim=-90)
    # 3. Package close-up (exploded vertically)
    pk = {k: s2[k] for k in ["Substrate", "SoC_Die", "DRAM_L", "DRAM_R", "ColdPlate"]}
    pk["HeatPipe"] = s2["HeatPipe"].intersect(B.box(-40, 40, -20, 30, 0, 10))
    off = {"Substrate": (0, 0, -16), "SoC_Die": (0, 0, -8), "DRAM_L": (0, 0, -8), "DRAM_R": (0, 0, -8),
           "ColdPlate": (0, 0, 0), "HeatPipe": (0, 0, 8)}
    shot(pk, "package_exploded.png", focal=(0, 10, 0), dist=150, elev=22, azim=-60, offsets=off)
    # 4. Fin stack close-up
    fins = {"FinStack_R": s2["FinStack_R"],
            "HeatPipe": s2["HeatPipe"].intersect(B.box(55, 140, 20, 70, 0, 10))}
    shot(fins, "fin_stack_closeup.png", focal=(100, 55, 8), dist=95, elev=30, azim=-120)
    # 5. CFD half model with the air domain
    shot(s4, "cfd_half_model.png", focal=(65, 30, 6), dist=260, elev=30, azim=-58, fluid_opacity=0.22)
    # 6. Air domain split (upstream / channels / downstream), fluid only, opaque
    fl = {k: v for k, v in s4.items() if k.startswith("Fluid") or k == "FinStack_R"}
    shot(fl, "fluid_domain_split.png", focal=(100, 55, 9), dist=110, elev=35, azim=-125, fluid_opacity=0.55)

    # 7. Stage strip S0..S4
    frames = []
    labels = {"S0": "S0  two 8 mm pipes", "S1": "S1  single 8 mm pipe", "S2": "S2  single 12 mm pipe",
              "S3": "S3  half model + air box", "S4": "S4  air split for meshing"}
    for st, fn in B.STAGES.items():
        bodies = fn()
        pl = new_plotter((1000, 700))
        add_bodies(pl, bodies, fluid_opacity=0.22)
        if st in ("S3", "S4"):
            iso_camera(pl, (65, 30, 6), 270, 32, -60)
        else:
            iso_camera(pl, (0, 25, 5), 330, 32, -62)
        pl.add_text(labels[st], position="upper_left", font_size=16, color="black")
        img = pl.screenshot(return_img=True)
        imageio.imwrite(OUT / f"stage_{st}.png", img)
        frames.append(img)
        pl.close()
    strip = np.concatenate(frames, axis=1)
    imageio.imwrite(OUT / "stages_strip.png", strip[::2, ::2])
    imageio.mimsave(OUT / "stages_slideshow.gif", [f[::2, ::2] for f in frames], duration=1.6, loop=0)
    print("wrote stage images")

    # 8. Turntable GIF of the full cooler
    pl = new_plotter((800, 520))
    add_bodies(pl, s2)
    pl.show(auto_close=False)
    gif = []
    for k in range(48):
        iso_camera(pl, (0, 25, 5), 330, 30, -62 + k * 7.5)
        pl.render()
        gif.append(pl.screenshot(return_img=True))
    pl.close()
    imageio.mimsave(OUT / "turntable.gif", gif, duration=0.08, loop=0)
    print("wrote turntable.gif")


if __name__ == "__main__":
    main()
