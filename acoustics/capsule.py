# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright 2026 Clement Barberousse
"""Capsule d'essai autour du micro : attenuation attendue d'une paroi mince devant une petite poche d'air.

    python acoustics/capsule.py            # tableau des couvercles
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
WINDOW = (29.4, 29.4)  # mm, fenetre = fond de la cavite (micro 28.58 x 28.04 + jeux)
POCKET_CM3 = 2.4  # air autour du micro dans la capsule (jeu de face 1.3 mm, jeux de cote, coins)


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


def attenuation_db(c_m, pocket_cm3=POCKET_CM3):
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
    print("couvercle | attenuation, bords encastres | bords articules | resonance | fuite qui annule tout a 90 Hz")
    for t in (0.6, 0.8, 1.0, 1.2, 1.4):
        c, _ = plate_compliance(*WINDOW, t)
        cs, _ = plate_compliance(*WINDOW, t, clamped=False)
        print("  %.1f mm  |  %5.1f dB  |  %5.1f dB  |  %4.0f Hz  |  trou de %.2f mm" % (
            t, attenuation_db(c), attenuation_db(cs), resonance_hz(WINDOW[0], t), leak_hole_mm(c)))
    c, _ = plate_compliance(*WINDOW, 1.2)
    print("poche de %.1f a %.1f cm3 (forme reelle du micro) : %+.1f a %+.1f dB sur le couvercle de 1.2 mm" % (
        POCKET_CM3 - 0.5, POCKET_CM3 + 0.5, attenuation_db(c, POCKET_CM3 - 0.5) - attenuation_db(c), attenuation_db(c, POCKET_CM3 + 0.5) - attenuation_db(c)))


if __name__ == "__main__":
    selfcheck() if "--selfcheck" in sys.argv else main()
