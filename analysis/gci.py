"""
Grid Convergence Index (Celik et al., 2008, J. Fluids Eng. 130, 078001) for three meshes.
Use it for the pending mesh-independence study (6 -> 9 -> 12 cells per fin gap).
"""
import math


def gci(N, phi, dim=3, Fs=1.25):
    """N = cell counts (fine, medium, coarse); phi = the solution value on each.
    Returns observed order p, extrapolated value, relative errors and GCI_fine (fractions)."""
    N1, N2, N3 = N
    f1, f2, f3 = phi
    h1, h2, h3 = (1 / N1) ** (1 / dim), (1 / N2) ** (1 / dim), (1 / N3) ** (1 / dim)
    r21, r32 = h2 / h1, h3 / h2
    e21, e32 = f2 - f1, f3 - f2
    s = math.copysign(1, e32 / e21)
    p = 1.0
    for _ in range(200):                       # fixed-point iteration, Celik eq. (3)
        q = math.log((r21**p - s) / (r32**p - s))
        p_new = abs(math.log(abs(e32 / e21)) + q) / math.log(r21)
        if abs(p_new - p) < 1e-12:
            p = p_new
            break
        p = p_new
    f_ext = (r21**p * f1 - f2) / (r21**p - 1)
    ea21 = abs((f1 - f2) / f1)
    eext21 = abs((f_ext - f1) / f_ext)
    gci21 = Fs * ea21 / (r21**p - 1)
    return {"r21": r21, "r32": r32, "p": p, "phi_ext": f_ext, "ea21": ea21, "eext21": eext21, "gci_fine": gci21}


if __name__ == "__main__":
    # Celik et al. (2008), Table 1, first column
    print(gci((18000, 8000, 4500), (6.063, 5.972, 5.863), dim=2))
