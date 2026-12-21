# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright 2026 Clement Barberousse
"""Coupes annotees de la variante client (coque fermee, event a deux tours), lues sur les fichiers a imprimer.

    .venv/bin/python cad/coupes_client.py [docs/img/v3-client-coupes.png]
    .venv/bin/python cad/coupes_client.py bloc [docs/img/v3-client-bloc.png]   -> le bloc avant et le passage de la cle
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


def bloc(target):
    """Coupe par l'axe de deux vis du joint : la cle de 2.5 descend dans le col jusqu'aux tetes."""
    web = OUT / "web"
    screws = load(web / "joint-screws.stl")
    y = float(screws[:, :, 1][screws[:, :, 1] > 0].mean())  # les deux vis du haut
    xs = sorted({round(float(v), 0) for v in screws[screws[:, :, 1].mean(axis=1) > 0][:, :, 0].mean(axis=1)})
    x_l, x_r = (float(np.mean([v for v in xs if v < 0])), float(np.mean([v for v in xs if v > 0])))
    bodies = [(load(OUT / "silent-mic-v3-galet-rear.stl", -55.0), "#222222", 1.0), (load(web / "front.stl"), "#888888", 1.2),
              (screws, "#c0392b", 1.2), (load(web / "joint-nuts.stl"), "#c0392b", 1.0), (load(web / "gasket.stl"), "#2a9d4b", 1.0)]
    fig, ax = plt.subplots(figsize=(9.5, 8.6), dpi=110)
    for tri, col, lw in bodies:
        for a, b in cut(tri, 1, y):
            ax.plot([a[0], b[0]], [a[2], b[2]], "-", color=col, lw=lw)
    for x in (x_l, x_r):  # cle six pans de 2.5 : tige de 2.9 mm sur angles, du haut de la tete jusqu'au-dessus du col
        ax.fill_betweenx([7.5, 70], x - 1.45, x + 1.45, color="#1f6fd0", alpha=0.35, lw=0)
    box = dict(boxstyle="round,pad=0.25", fc="white", ec="#888888", lw=0.6)
    for text, xy, xytext in (("clé six pans de 2,5 :\nelle descend dans le col", (x_r, 48), (30, 72)), ("col", (-34.3, 50), (-62, 62)),
                             ("assise du coussin", (-45, 37), (-70, 46)), ("cône sous le col :\ns'imprime sans support", (-39, 22), (-72, 26)),
                             ("tête de vis et rondelle", (x_l, 6), (-72, 10)), ("plan de joint, mousse 3 × 2", (-36.5, 1.5), (-72, -4)),
                             ("écrou prisonnier", (x_r + 2, -3), (44, -8)), ("coque arrière", (40, -16), (48, -22)),
                             ("bloc avant d'une pièce", (47, 20), (50, 30))):
        ax.annotate(text, xy=xy, xytext=xytext, fontsize=10, bbox=box, arrowprops=dict(arrowstyle="-", color="#111111", lw=0.9))
    ax.set_aspect("equal")
    ax.set_xlim(-76, 76)
    ax.set_ylim(-30, 80)
    ax.set_xticks([])
    ax.set_yticks([])
    ax.set_title("Variante client : capot, assise et col d'une pièce, 4 vis serrées à travers le col\n"
                 f"(coupe verticale par l'axe de deux vis, {y:.1f} mm au-dessus du centre ; le visage est en haut)", fontsize=11)
    fig.tight_layout()
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(target)
    print(target)


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "bloc":
        return bloc(Path(sys.argv[2] if len(sys.argv) > 2 else "docs/img/v3-client-bloc.png"))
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
    fig.suptitle("Silent Mic v3, variante client sans lumière : évent à deux tours (noir : coque arrière, gris : bloc avant, orange : mousse du fond, "
                 "bleu : micro, vert : bonnette)", fontsize=11.5)
    fig.tight_layout(rect=(0, 0, 1, 0.95))
    target.parent.mkdir(parents=True, exist_ok=True)
    fig.savefig(target)
    print(target)


if __name__ == "__main__":
    main()
