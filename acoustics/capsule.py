# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright 2026 Clement Barberousse
"""Capuchon et boite d'essai du micro : attenuation attendue d'une paroi mince devant une petite poche d'air.

    python acoustics/capsule.py            # tableau des pieces
    python acoustics/capsule.py --selfcheck

La paroi (plaque encastree) cede un volume C_m par pascal, la poche d'air C_p = V / (rho c2). Sous la resonance de
la plaque, la pression dans la poche vaut celle de la chambre multipliee par C_m / (C_m + C_p), a toute frequence.
Une fuite entre chambre et poche (resistance R) annule cette attenuation sous 1 / (2 pi R C_m).

shortcut: bords supposes parfaitement encastres (borne haute de l'attenuation ; la borne basse, bords articules,
est donnee a cote) et module du PLA mat suppose, a recaler sur la premiere prise faite avec la capsule.
"""
from __future__ import annotations

import sys

import numpy as np
from scipy.sparse import diags, identity, kron
from scipy.sparse.linalg import spsolve

RHO_C2 = 1.42e5  # Pa, air a 20 degres
E_PLA, NU, RHO_PLA = 3.0e9, 0.36, 1320.0  # module suppose (PLA mat charge), densite du filament de Clement
MU = 1.81e-5


def plate_compliance(a_mm, b_mm, t_mm, clamped=True, n=60):
    """Volume cede par pascal (m3/Pa) par une plaque rectangulaire sous pression uniforme, differences finies."""
    a, b = a_mm / 1000, b_mm / 1000
    d = E_PLA * (t_mm / 1000) ** 3 / (12 * (1 - NU ** 2))
    hx, hy = a / (n + 1), b / (n + 1)

    def d2(h):
        return diags([1.0, -2.0, 1.0], [-1, 0, 1], shape=(n, n)) / h ** 2

    def d4(h):  # noeud fantome = +voisin (encastre) ou -voisin (articule)
        main = np.full(n, 6.0)
        main[[0, -1]] = 7.0 if clamped else 5.0
        return diags([1.0, -4.0, main, -4.0, 1.0], [-2, -1, 0, 1, 2], shape=(n, n)) / h ** 4

    eye = identity(n)
    op = kron(d4(hx), eye) + kron(eye, d4(hy)) + 2 * kron(d2(hx), d2(hy))
    w = spsolve(op.tocsc(), np.full(n * n, 1.0 / d))
    return w.sum() * hx * hy, w.max()


def resonance_hz(a_mm, t_mm):
    """Premier mode d'une plaque carree encastree."""
    d = E_PLA * (t_mm / 1000) ** 3 / (12 * (1 - NU ** 2))
    return 35.99 / (2 * np.pi * (a_mm / 1000) ** 2) * np.sqrt(d / (RHO_PLA * t_mm / 1000))


def attenuation_db(c_m, pocket_cm3):
    return 20 * np.log10(c_m / (c_m + pocket_cm3 * 1e-6 / RHO_C2))


def leak_hole_mm(c_m, f=90.0, length_mm=3.0):
    """Diametre du trou (long de length_mm) dont la fuite annule l'attenuation a la frequence f."""
    r = 1 / (2 * np.pi * f * c_m)
    return (128 * MU * length_mm / 1000 / (np.pi * r)) ** 0.25 * 1000


def selfcheck():
    c, wmax = plate_compliance(30, 30, 1.0)
    d = E_PLA * 1e-9 / (12 * (1 - NU ** 2))
    assert abs(wmax * d / 0.03 ** 4 - 0.00126) < 4e-5, wmax * d / 0.03 ** 4  # Timoshenko, plaque carree encastree
    _, wss = plate_compliance(30, 30, 1.0, clamped=False)
    assert abs(wss * d / 0.03 ** 4 - 0.00406) < 1e-4, wss * d / 0.03 ** 4  # plaque carree articulee
    assert abs(attenuation_db(1e-12, 1.42) + 20 * np.log10(11)) < 1e-6  # C_p = 1e-11 : un onzieme
    print("selfcheck ok")


def main():
    """Pieces de cad/capsule_essai.py : la baisse reelle est entre les deux colonnes."""
    boxed = lambda clamped: sum(plate_compliance(29.4, 28.9, t, clamped)[0] for t in (1.4, 1.6))  # face et dos
    rows = [("capuchon, toit de %.1f mm" % t, lambda k, t=t: plate_compliance(21, 12, t, k)[0], 1.1) for t in (0.6, 1.0)] + [("boite, face et dos", boxed, 1.81)]
    # support final (cad/support_micro.py) : membrane de 20 x 12 x 0.6, et flancs du joint de neoprene (2.1 mm de large, 1.1 de
    # haut, 68 de tour, module suppose de 0.6 ou 0.2 MPa) qui cedent aussi
    rows.append(("support d'un bloc", lambda k: plate_compliance(20, 12, 0.6, k)[0] + 2.1e-3 * 1.1e-3 * 68e-3 / (0.6e6 if k else 0.2e6), 2.72))
    print("piece | bords encastres | bords articules | fuite qui annule tout a 90 Hz")
    for name, compliance, pocket in rows:
        c, cs = compliance(True), compliance(False)
        print("%s | %.0f dB | %.0f dB | trou de %.2f mm" % (name, attenuation_db(c, pocket), attenuation_db(cs, pocket), leak_hole_mm(c)))


if __name__ == "__main__":
    selfcheck() if "--selfcheck" in sys.argv else main()
