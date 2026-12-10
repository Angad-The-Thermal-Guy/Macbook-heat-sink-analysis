"""One-page case study PDF (reportlab). Run: python docs/make_case_study.py -> case_study.pdf"""
import json
from pathlib import Path

import yaml
from reportlab.lib import colors
from reportlab.lib.pagesizes import letter
from reportlab.lib.styles import ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import Image, Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle

ROOT = Path(__file__).resolve().parents[1]
R = json.loads((ROOT / "analysis" / "hand_calcs.json").read_text())
C = yaml.safe_load((ROOT / "results" / "results.yaml").read_text())
cfd, br = C["cfd"], R["cfd_breakdown"]
DP_NOTE = cfd.get("dp_note", "")

body = ParagraphStyle("b", fontName="Helvetica", fontSize=10.5, leading=13.2, spaceAfter=3)
h1 = ParagraphStyle("h1", fontName="Helvetica-Bold", fontSize=17, leading=20)
sub = ParagraphStyle("s", fontName="Helvetica-Oblique", fontSize=10.5, leading=13, textColor=colors.HexColor("#444444"))
h2 = ParagraphStyle("h2", fontName="Helvetica-Bold", fontSize=11.5, leading=14, spaceBefore=4, spaceAfter=2,
                    textColor=colors.HexColor("#1f5fae"))
cap = ParagraphStyle("c", fontName="Helvetica", fontSize=8.5, leading=10, textColor=colors.HexColor("#555555"))


def img(path, w):
    from PIL import Image as PI
    im = PI.open(path)
    return Image(str(path), width=w, height=w * im.height / im.width)


doc = SimpleDocTemplate(str(ROOT / "case_study.pdf"), pagesize=letter, leftMargin=0.55 * inch,
                        rightMargin=0.55 * inch, topMargin=0.45 * inch, bottomMargin=0.4 * inch,
                        title="Laptop heat-pipe cooler: conjugate heat transfer CFD", author="Angad")
W = letter[0] - 1.1 * inch
s = []
s.append(Paragraph("Laptop heat-pipe cooler: conjugate heat transfer CFD", h1))
s.append(Paragraph("Angad · M.Eng. Mechanical &amp; Industrial Engineering, University of Toronto · "
                   "Ansys Meshing, Fluent, CFD-Post 2025 R2 · Python", sub))
s.append(Spacer(1, 6))

left = [
    Paragraph("Problem", h2),
    Paragraph("How hot does a 40 W laptop chip get with one 12 × 2 mm heat pipe and 9 mm-tall fin stacks, "
              "which part limits it, and does a CHT model agree with first principles? Half model "
              "(symmetry), 20 W per side, 35 °C air at 3 m/s.", body),
    Paragraph("Result", h2),
    Paragraph(f"<b>Die hotspot {cfd['T_die_max_K'] - 273.15:.1f} °C</b>; R<sub>th</sub> = {br['R_total']:.3f} K/W per "
              f"half ({br['R_total'] / 2:.3f} K/W device); ceiling ≈ {R['power_limit']['Q_full_W']:.0f} W at a 100 °C die. "
              "Fin convection and die-to-fin conduction each take <b>40 %</b> of the temperature budget, so improving "
              "only one buys at most 40 %.", body),
    Paragraph("Cross-checks", h2),
    Paragraph(f"Air-side resistance within 1 %, fin convection within 0.4 %, fin-base temperature within 0.01 K, "
              f"heat-pipe drop 6.8 K vs 6.2 K by hand. Mass balance 0.003 %, heat balance 0.5 %. "
              f"The 1-D conduction estimate reads 30 % low: the gap is 3-D spreading, the reason to run CFD. {DP_NOTE}", body),
    Paragraph("Meshing", h2),
    Paragraph("Two failed attempts traced to sweepability: shared topology imprints neighbours, so the cold plate "
              "(different top/bottom outlines) and the heat pipe (oblique imprint) cannot be swept. Final: hex sweep "
              "in the fins and 50 fin-gap channels (0.91 M cells, 6 across each 0.9 mm gap), patch-conforming tets "
              "elsewhere, joined by pyramids; 3.05 M elements.", body),
    Paragraph("How I worked", h2),
    Paragraph("I set the direction, ran all meshing and Fluent work, diagnosed the failures and made the calls; "
              "an AI assistant drove the CAD API and drafted scripts and hand calcs, checked line by line.", body),
]
right = [
    img(ROOT / "images" / "post" / "post_01_T_global_all_parts.png", 3.35 * inch),
    Paragraph("Temperature, all parts on one scale (mirrored for display).", cap),
    Spacer(1, 4),
    img(ROOT / "images" / "charts" / "resistance_hand_vs_cfd_light.png", 3.35 * inch),
    Spacer(1, 4),
    img(ROOT / "images" / "mesh" / "mesh_06a_side_section_crop.png", 3.35 * inch),
    Paragraph("Side section through one fin gap: tet air → hex channel → tet air.", cap),
    Spacer(1, 4),
    img(ROOT / "images" / "post" / "post_14_T_side_section_x100.png", 3.35 * inch),
    Paragraph("Air heating along one gap; heat pipe underneath.", cap),
]
t = Table([[left, right]], colWidths=[W - 3.5 * inch, 3.5 * inch])
t.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "TOP"), ("LEFTPADDING", (0, 0), (-1, -1), 0),
                       ("RIGHTPADDING", (0, 0), (0, 0), 12)]))
s.append(t)
s.append(Spacer(1, 6))
s.append(Paragraph("github.com/Angad-The-Thermal-Guy/macbook-heatpipe-cooler-cfd · independent study, not affiliated "
                   "with Apple Inc.; all dimensions and loads are my assumptions.", cap))
doc.build(s)
print("wrote case_study.pdf")
