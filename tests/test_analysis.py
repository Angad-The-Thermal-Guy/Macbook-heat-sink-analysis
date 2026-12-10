"""pytest checks: correlations hit their textbook limits, the energy balance closes,
the CFD resistance split adds up, the geometry counts match the CAD, and the GCI code
reproduces Celik et al. (2008)'s worked example."""
import json
import math
import sys
from pathlib import Path

import pytest
import yaml

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "analysis"))
import gci as G  # noqa: E402
import hand_calcs as H  # noqa: E402

CFD = yaml.safe_load((ROOT / "results" / "results.yaml").read_text())["cfd"]


# ---------------- correlation limits
def test_shah_london_limits():
    assert H.shah_london_fRe_rect(0.0) == pytest.approx(24.0)
    assert H.shah_london_fRe_rect(1.0) == pytest.approx(14.23, abs=0.02)


def test_apparent_friction_tends_to_fully_developed():
    assert H.shah_apparent_fRe_plates(10.0) == pytest.approx(24.0, rel=0.02)
    assert H.shah_apparent_fRe_plates(0.005) > 30.0          # developing flow costs more


def test_stephan_nu_limit():
    assert H.stephan_Nu_plates(50.0, 0.7) == pytest.approx(7.55, abs=0.01)
    assert H.stephan_Nu_plates(0.01, 0.7) > 7.55


def test_fin_efficiency_limits():
    eta, _ = H.fin_efficiency(1e-6, 200.0, 0.3e-3, 8.6e-3)
    assert eta == pytest.approx(1.0, abs=1e-6)
    eta, _ = H.fin_efficiency(1e5, 200.0, 0.3e-3, 8.6e-3)
    assert eta < 0.1


# ---------------- energy and mass balance of the CFD
def test_cfd_mass_balance_below_0p1_percent():
    assert abs(CFD["mass_imbalance_kg_s"]) / CFD["mdot_kg_s"] < 1e-3


def test_cfd_heat_balance_below_1_percent():
    assert abs(CFD["heat_balance_W"]) / CFD["Q_W"] < 0.01


def test_air_enthalpy_rise_matches_source_within_2_percent():
    br = H.cfd_breakdown(CFD)
    assert br["Q_air_W"] == pytest.approx(CFD["Q_W"], rel=0.02)


def test_inlet_mass_flow_confirms_default_air():
    hc = H.calc()
    assert hc["air"]["mdot_kg_s"] == pytest.approx(CFD["mdot_kg_s"], rel=1e-4)


# ---------------- resistance network
def test_cfd_resistances_sum_to_total():
    br = H.cfd_breakdown(CFD)
    s = br["R_air_caloric"] + br["R_conv"] + br["R_cond_path"]
    assert s == pytest.approx(br["R_total"], rel=1e-12)
    assert br["R_total"] == pytest.approx(CFD["R_th_K_W"], rel=1e-6)


def test_hand_calcs_agree_with_cfd_on_air_side():
    hc, br = H.calc(), H.cfd_breakdown(CFD)
    assert hc["resistances_K_W"]["R_air_caloric"] == pytest.approx(br["R_air_caloric"], rel=0.02)
    assert hc["resistances_K_W"]["R_conv"] == pytest.approx(br["R_conv"], rel=0.05)


def test_1d_conduction_underpredicts_3d_cfd():
    """The 1-D chain has no spreading resistance, so it must come out below the CFD."""
    hc, br = H.calc(), H.cfd_breakdown(CFD)
    assert hc["resistances_K_W"]["R_cond_path_1d"] < br["R_cond_path"]


# ---------------- geometry counts match the CAD
def test_geometry_counts_match_cad():
    ver = json.loads((ROOT / "cad" / "verification.json").read_text())
    assert ver["stages"]["S4"]["bodies"] == 58
    assert ver["worst_rel_error"] < 1e-6
    g = yaml.safe_load((ROOT / "params" / "heatsink.yaml").read_text())["fin_stack"]
    gap = g["fin_pitch"] - g["fin_t"]
    assert gap == pytest.approx(0.9)
    channels = [k for k in ver["stages"]["S4"]["per_body"] if k.startswith("Fluid_Channel")]
    assert len(channels) == g["fin_n"]


# ---------------- GCI against Celik et al. (2008)
def test_gci_reproduces_celik_example():
    r = G.gci((18000, 8000, 4500), (6.063, 5.972, 5.863), dim=2)
    assert r["p"] == pytest.approx(1.53, abs=0.01)
    assert r["phi_ext"] == pytest.approx(6.1685, abs=5e-4)
    assert r["ea21"] == pytest.approx(0.015, abs=5e-4)
    assert r["eext21"] == pytest.approx(0.017, abs=5e-4)
    assert r["gci_fine"] == pytest.approx(0.022, abs=5e-4)
