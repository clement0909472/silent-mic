# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright 2026 Clement Barberousse
"""Coupes annotees de la variante client (coque fermee, event a deux tours), lues sur les fichiers a imprimer.

    .venv/bin/python cad/coupes_client.py [docs/img/v3-client-coupes.png]
"""
import sys
from pathlib import Path

import matplotlib
import numpy as np

matplotlib.use("Agg")
import matplotlib.pyplot as plt

OUT = Path(__file__).resolve().parent / "out" / "v3-galet-client"
STL = np.dtype([("n", "<f4", 3), ("v", "<f4", (3, 3)), ("a", "<u2")])


def load(path, dz=0.0):
    raw = Path(path).read_bytes()
    tri = np.frombuffer(raw, STL, int.from_bytes(raw[80:84], "little"), 84)["v"].astype(float).copy()
    tri[:, :, 2] += dz
    return tri


def cut(tri, axis, val):
    """Segments de l'intersection des triangles avec le plan axe = val."""
    d = tri[:, :, axis] - val
    return [[t[i] + (t[(i + 1) % 3] - t[i]) * dd[i] / (dd[i] - dd[(i + 1) % 3]) for i in range(3) if (dd[i] < 0) != (dd[(i + 1) % 3] < 0)]
            for t, dd in zip(tri, d) if (dd < 0).any() and (dd >= 0).any()]


def main():
    target = Path(sys.argv[1] if len(sys.argv) > 1 else "docs/img/v3-client-coupes.png")
    web = OUT / "web"
    # coque : fichier d'impression, dos sur le plateau, remis a sa place (dos a z = -55)
    bodies = [(load(OUT / "silent-mic-v3-galet-rear.stl", -55.0), "#222222", 1.0), (load(web / "front.stl"), "#888888", 0.7),
              (load(web / "foam-disc.stl"), "#e08a00", 1.0), (load(web / "mic.stl"), "#1f6fd0", 1.0), (load(web / "bonnette.stl"), "#2a9d4b", 0.8)]
    views = [(0, 9.0, "Coupe verticale, 9 mm à droite du barrage"), (2, -30.0, "Tour du bas (30 mm derrière le plan de joint)"),
             (2, -12.0, "Tour du haut (12 mm derrière le plan de joint)")]
    notes = [[("tour du haut", (-24.5, -12), (-56, 6)), ("remontée : l'air passe\ndu tour du bas au tour du haut", (-24.5, -22), (-57, -34)),
              ("trou de l'amortisseur", (-20.3, -17.5), (-57, -14)), ("poche : bande de mousse\nglissée par le haut", (-17.5, -9), (-22, 14)),
              ("plaque du micro", (-9, -40), (-14, -60)), ("micro et bonnette", (2, -12), (14, 12)), ("mousse du fond,\n2 couches de 10 mm", (6, -42), (20, -59)),
              ("tour du bas", (24.5, -29), (30, -45)), ("dos fermé, 3,8 mm", (-2, -53.5), (-56, -58))],
             [("entrée de l'évent", (-24, -6), (-64, 12)), ("barrage du bas : la sortie\ndu tour du haut le traverse", (-12, -24.5), (-64, -47)),
              ("l'air fait le tour\npar le haut", (0, 26), (-16, 38)), ("remontée vers\nle tour du haut", (12, -23.5), (26, -47)), ("micro", (8, 0), (44, 36))],
             [("barrage du haut", (0, -27.5), (-22, -46)), ("départ du tour du haut\n(au-dessus de la remontée)", (10, -25.5), (8, -50)),
              ("poche de mousse\nde l'amortisseur", (9, -18), (40, -34)), ("vers la sortie unique,\njuste en dessous", (-16, -23), (-64, -40)),
              ("bossage de vis", (22, 13), (40, 38)), ("micro", (-6, 0), (-64, 36))]]
    fig, axs = plt.subplots(1, 3, figsize=(19, 7.4), dpi=110)
    box = dict(boxstyle="round,pad=0.25", fc="white", ec="#888888", lw=0.6)
    for ax, (axis, val, title), note in zip(axs, views, notes):
        o = [i for i in range(3) if i != axis]
        for tri, col, lw in bodies:
            for a, b in cut(tri, axis, val):
                ax.plot([a[o[0]], b[o[0]]], [a[o[1]], b[o[1]]], "-", color=col, lw=lw)
        for text, xy, xytext in note:
            ax.annotate(text, xy=xy, xytext=xytext, fontsize=9.5, bbox=box, arrowprops=dict(arrowstyle="-", color="#111111", lw=0.9))
        ax.set_aspect("equal")
        ax.set_title(title, fontsize=11)
        ax.set_xticks([])
        ax.set_yticks([])
        if axis == 0:
            ax.set_xlim(-60, 46)
            ax.set_ylim(-64, 24)
            ax.set_xlabel("bas (6 h)  <-          ->  haut (12 h)        le visage est en haut de l'image")
        else:
            ax.set_xlim(-66, 66)
            ax.set_ylim(-54, 46)
    fig.suptitle("Silent Mic v3, variante client sans lumière : évent à deux tours (noir : coque arrière, gris : capot avant, orange : mousse du fond, "
                 "bleu : micro, vert : bonnette)", fontsize=11.5)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(target)
    print(target)


if __name__ == "__main__":
    main()
