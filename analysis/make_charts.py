"""
Charts for the README (light + dark PNG pairs, used with <picture>).
Palette: validated categorical slots 1-3 (dataviz reference palette); values are
direct-labelled on every bar (light-mode contrast relief).

Run: python analysis/make_charts.py
"""
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "images" / "charts"
OUT.mkdir(parents=True, exist_ok=True)
R = json.loads((ROOT / "analysis" / "hand_calcs.json").read_text())

THEMES = {
    "light": {"bg": "#ffffff", "text": "#191919", "muted": "#666666", "grid": "#e6e6e6",
              "s": ["#257de0", "#f47230", "#00b894"]},
    "dark": {"bg": "#191919", "text": "#efefef", "muted": "#9c9c9c", "grid": "#333333",
             "s": ["#338ced", "#e76624", "#00a888"]},
}


def style(ax, t):
    ax.set_facecolor(t["bg"])
    for sp in ["top", "right"]:
        ax.spines[sp].set_visible(False)
    for sp in ["left", "bottom"]:
        ax.spines[sp].set_color(t["grid"])
    ax.tick_params(colors=t["muted"], labelsize=10)
    ax.grid(axis="x", color=t["grid"], linewidth=0.8)
    ax.set_axisbelow(True)


def save(fig, name, mode):
    fig.savefig(OUT / f"{name}_{mode}.png", dpi=200, facecolor=fig.get_facecolor(), bbox_inches="tight")
    plt.close(fig)


def resistance_comparison(mode):
    t = THEMES[mode]
    hand = R["hand"]["resistances_K_W"]
    cfd = R["cfd_breakdown"]
    rows = [("Air heats up\n(inlet to stack mean)", hand["R_air_caloric"], cfd["R_air_caloric"]),
            ("Fins to air\n(convection)", hand["R_conv"], cfd["R_conv"]),
            ("Die to fin base\n(conduction)", hand["R_cond_path_1d"], cfd["R_cond_path"])]
    fig, ax = plt.subplots(figsize=(7.2, 3.9), facecolor=t["bg"])
    style(ax, t)
    h = 0.36
    for i, (lab, hv, cv) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.barh(y + h / 2 + 0.01, hv, h - 0.02, color=t["s"][0], edgecolor=t["bg"], linewidth=2)
        ax.barh(y - h / 2 - 0.01, cv, h - 0.02, color=t["s"][1], edgecolor=t["bg"], linewidth=2)
        ax.text(hv + 0.008, y + h / 2, f"{hv:.3f}", va="center", color=t["text"], fontsize=10)
        diff = (hv - cv) / cv * 100
        ax.text(cv + 0.008, y - h / 2, f"{cv:.3f}   (hand {diff:+.0f} %)", va="center", color=t["text"], fontsize=10)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1], color=t["text"], fontsize=10)
    ax.set_xlim(0, 0.75)
    ax.set_xlabel("Thermal resistance (K/W), half model, 20 W", color=t["muted"], fontsize=10)
    ax.set_title("Hand calculation vs CFD, each link of the heat path", color=t["text"],
                 fontsize=12, loc="left", pad=22)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=t["s"][0], label="Hand calculation (1-D)"),
                       Patch(color=t["s"][1], label="Fluent CFD")],
              loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False,
              labelcolor=t["text"], fontsize=9.5, handlelength=1.2, borderaxespad=0.2)
    ax.text(0.0, -0.30, "Conduction: the 1-D chain has no 3-D spreading, so it reads low by design.",
            transform=ax.transAxes, color=t["muted"], fontsize=9)
    save(fig, "resistance_hand_vs_cfd", mode)


def temperature_budget(mode):
    t = THEMES[mode]
    c = R["cfd_breakdown"]
    Q = 20.0
    parts = [("Air heats up", c["R_air_caloric"] * Q), ("Fins to air", c["R_conv"] * Q),
             ("Die to fin base", c["R_cond_path"] * Q)]
    fig, ax = plt.subplots(figsize=(7.2, 1.9), facecolor=t["bg"])
    style(ax, t)
    ax.grid(False)
    left = 0
    for i, (lab, dT) in enumerate(parts):
        ax.barh(0, dT, 0.5, left=left, color=t["s"][i], edgecolor=t["bg"], linewidth=2)
        ax.text(left + dT / 2, 0.42, f"{lab}\n{dT:.1f} K  ({dT / sum(p[1] for p in parts) * 100:.0f} %)",
                ha="center", va="bottom", color=t["text"], fontsize=9.5)
        left += dT
    ax.set_xlim(0, left)
    ax.set_ylim(-0.3, 0.95)
    ax.set_yticks([])
    ax.spines["left"].set_visible(False)
    ax.set_xlabel("Temperature rise above the 35 C inlet air (K)", color=t["muted"], fontsize=10)
    ax.set_title(f"Where the {left:.1f} K between inlet air and die hotspot goes (CFD, 20 W)",
                 color=t["text"], fontsize=12, loc="left")
    save(fig, "temperature_budget", mode)


def sensitivity(mode):
    t = THEMES[mode]
    s = R["sensitivity_T_die_K"]
    items = sorted(s.items(), key=lambda kv: max(abs(kv[1]["minus50_K"]), abs(kv[1]["plus50_K"])))
    fig, ax = plt.subplots(figsize=(7.2, 3.2), facecolor=t["bg"])
    style(ax, t)
    for y, (name, v) in enumerate(items):
        ax.barh(y, v["minus50_K"], 0.6, color=t["s"][1], edgecolor=t["bg"], linewidth=2)
        ax.barh(y, v["plus50_K"], 0.6, color=t["s"][0], edgecolor=t["bg"], linewidth=2)
        ax.text(v["minus50_K"] + 0.15, y, f"+{v['minus50_K']:.1f} K", va="center", color=t["text"], fontsize=9.5)
        ax.text(v["plus50_K"] - 0.15, y, f"{v['plus50_K']:.1f} K", va="center", ha="right", color=t["text"], fontsize=9.5)
    ax.axvline(0, color=t["muted"], linewidth=1)
    ax.set_yticks(range(len(items)))
    ax.set_yticklabels([k for k, _ in items], color=t["text"], fontsize=10)
    ax.set_xlim(-5, 12)
    ax.set_xlabel("Change in die temperature (K)", color=t["muted"], fontsize=10)
    ax.set_title("Which unknown matters most? Each input varied by 50 %", color=t["text"],
                 fontsize=12, loc="left", pad=22)
    from matplotlib.patches import Patch
    ax.legend(handles=[Patch(color=t["s"][1], label="input x 0.5"), Patch(color=t["s"][0], label="input x 1.5")],
              loc="lower left", bbox_to_anchor=(0, 1.0), ncol=2, frameon=False, labelcolor=t["text"],
              fontsize=9.5, handlelength=1.2, borderaxespad=0.2)
    save(fig, "sensitivity_tornado", mode)


def pressure_drop(mode):
    t = THEMES[mode]
    p = R["hand"]["pressure"]
    rows = [("Fluent CFD (inlet - outlet)", 30.13),
            ("Parallel plates, fully developed", p["dp_parallel_plate_Pa"]),
            ("Rectangular duct, fully developed", p["dp_fully_dev_rect_Pa"]),
            ("Developing flow + entry/exit", p["dp_total_Pa"])]
    fig, ax = plt.subplots(figsize=(7.2, 2.9), facecolor=t["bg"])
    style(ax, t)
    for i, (lab, v) in enumerate(rows):
        y = len(rows) - 1 - i
        ax.barh(y, v, 0.6, color=t["s"][1] if i == 0 else t["s"][0], edgecolor=t["bg"], linewidth=2)
        ax.text(v + 0.4, y, f"{v:.1f} Pa", va="center", color=t["text"], fontsize=10)
    ax.set_yticks(range(len(rows)))
    ax.set_yticklabels([r[0] for r in rows][::-1], color=t["text"], fontsize=10)
    ax.set_xlim(0, 36)
    ax.set_xlabel("Pressure drop across the fin stack (Pa)", color=t["muted"], fontsize=10)
    ax.set_title("Pressure drop: CFD vs three hand estimates", color=t["text"], fontsize=12, loc="left")
    save(fig, "pressure_drop", mode)


if __name__ == "__main__":
    for m in THEMES:
        resistance_comparison(m)
        temperature_budget(m)
        sensitivity(m)
        pressure_drop(m)
    print("charts written to", OUT)
