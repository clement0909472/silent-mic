# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright 2026 Clement Barberousse
"""Capsule d'essai autour du micro (21 dec. 2026) : la voix voisee sature le micro dans la chambre fermee.

Le micro entier est enferme dans une petite boite etanche dont la face avant, mince, est le seul chemin du son :
elle cede un peu sous la pression et n'en transmet qu'une fraction a la poche d'air (acoustics/capsule.py).
Deux pieces a plat sur le plateau, sans support : un dos (fond de 0.6 mm, l'aimant du micro tient le tout sur le
disque d'acier a travers lui) et un couvercle dont le fond est la paroi mince. Joint a mi-bois, affleurant dehors,
ferme par un tour de ruban adhesif. Deux couvercles : 1.0 et 1.4 mm (un et deux trous dans la patte).

    cad/guarded.sh -m 6 -t 600 .venv/bin/python cad/capsule_essai.py        # pieces, STL
    cad/guarded.sh -m 6 -t 900 .venv/bin/python cad/capsule_essai.py fit    # ajustement dans le corps actuel (v17)
    .venv/bin/python cad/capsule_essai.py coupe                             # figure de la doc
"""
from pathlib import Path
import json
import sys

import cadquery as cq

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
import whisper_mask_v0 as v0

OUT_DIR = HERE / "out" / "v3-galet" / "coupons"
MIC_W, MIC_H, MIC_T = v0.MIC_SIZE  # 28.58 x 28.04 x 13.52
CAV = 29.4  # cavite carree : 0.4 mm de jeu par cote en largeur, 1.4 mm en tout en hauteur (le haut du micro reste degage)
WALL, LAP_IN, LAP_GAP, LAP_H = 2.4, 1.1, 0.15, 2.4  # paroi, mi-bois interieur du dos, jeu, hauteur du recouvrement
OUT = CAV + 2 * WALL
BACK = 0.6  # fond du dos : 3 couches, entre l'aimant du micro et le disque d'acier
DEPTH = MIC_T + 0.3 + 1.0  # profondeur de la cavite : micro, jeu, lame d'air devant la paroi mince
SPLIT = 6.0  # part de la cavite dans le dos ; le reste dans le couvercle
R_OUT, R_CAV = 4.0, 1.6
LIDS = {"10": (1.0, 1), "14": (1.4, 2)}  # nom : epaisseur de la paroi mince, nombre de trous de la patte
# patte de prehension en L : une semelle dans le plan de la paroi mince, puis un bloc a pincer qui revient vers l'arriere.
# Le bloc est au milieu de la bouche : dans le plan de la paroi mince, les doigts butaient contre le capot (22 dec. 2026).
TAB_W, TAB_L, TAB_T = 12.0, 18.0, 2.4
GRIP_GAP, GRIP_D = 10.0, 14.0  # passage du ruban sous le bloc, profondeur du bloc
# biseau des deux aretes avant verticales (largeur sur la face, profondeur) : sans lui, les coins avant touchaient de
# 0.6 mm les deux bossages de vis du joint situes devant le micro (centre 21.1 ; 12.4, rayon 5), coque comme capot
BEVEL = (2.0, 3.5)


def rrect(w, h, r, z0, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).rect(w, h).extrude(z1 - z0).edges("|Z").fillet(r)


def tab(marks):
    """Patte dans le repere du couvercle a plat (paroi mince en z = 0) : tout part du plateau, sans support."""
    y0, y1 = OUT / 2 - 1.0, OUT / 2 + TAB_L
    t = cq.Workplane("XY", origin=(0, (y0 + y1) / 2, 0)).rect(TAB_W, y1 - y0).extrude(TAB_T)
    yg = OUT / 2 + GRIP_GAP
    t = t.union(cq.Workplane("XY", origin=(0, (yg + y1) / 2, 0)).rect(TAB_W, y1 - yg).extrude(GRIP_D)).edges("|Z and >Y").fillet(2.0)
    for i in range(marks):
        x = (i - (marks - 1) / 2) * 5.0
        t = t.cut(cq.Workplane("XY", origin=(x, OUT / 2 + GRIP_GAP / 2, -1)).circle(1.3).extrude(TAB_T + 2))
    return t


def bevel(body, z_front, toward):
    """Retire les deux aretes verticales de la face avant (z_front), la matiere etant du cote `toward` (+1 ou -1)."""
    bx, bz = BEVEL
    for s in (1, -1):
        pts = [(s * (OUT / 2 + 0.01), z_front - toward * 0.01), (s * (OUT / 2 - bx), z_front - toward * 0.01), (s * (OUT / 2 + 0.01), z_front + toward * bz)]
        body = body.cut(cq.Workplane("XZ").polyline(pts).close().extrude(OUT, both=True))
    return body


def back_shell():
    top = BACK + SPLIT
    body = rrect(OUT, OUT, R_OUT, 0, top).union(rrect(CAV + 2 * LAP_IN, CAV + 2 * LAP_IN, R_CAV + LAP_IN, top - 0.01, top + LAP_H))
    return body.cut(rrect(CAV, CAV, R_CAV, BACK, top + LAP_H + 1))


def lid(t, marks):
    h = t + DEPTH - SPLIT
    lap = CAV + 2 * (LAP_IN + LAP_GAP)
    body = rrect(OUT, OUT, R_OUT, 0, h).cut(rrect(CAV, CAV, R_CAV, t, h + 1))
    body = body.cut(rrect(lap, lap, R_CAV + LAP_IN + LAP_GAP, h - LAP_H - 0.15, h + 1))  # le joint exterieur ferme en premier
    return bevel(body, 0, 1).union(tab(marks))


def assembled(t, marks=0):
    """Capsule fermee, en place dans le corps : dos contre le disque d'acier, pose sur les nervures du fond."""
    import silent_mic_v3_galet as g
    depth = BACK + DEPTH + t
    blk = bevel(rrect(OUT, OUT, R_OUT, 0, depth), depth, -1).union(tab(marks).rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, depth)))
    y_back = g.MOUNT_FACE_Y + v0.MIC_STEEL_DISC_THICKNESS
    z0 = g.MIC_Z0 - g.MIC_CLEARANCE + 0.2
    return blk.rotate((0, 0, 0), (1, 0, 0), -90).translate((g.MIC_XC, y_back, z0 + OUT / 2))


def export():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    parts = {"capsule-dos": back_shell()} | {f"capsule-couvercle-{n}": lid(t, k) for n, (t, k) in LIDS.items()}
    m = {}
    for name, p in parts.items():
        assert p.val().isValid() and p.solids().size() == 1, name
        cq.exporters.export(p, str(OUT_DIR / f"{name}.stl"), tolerance=0.02, angularTolerance=0.1)
        bb = p.val().BoundingBox()
        m[name] = {"mm": [round(bb.xlen, 2), round(bb.ylen, 2), round(bb.zlen, 2)], "cm3": round(p.val().Volume() / 1000, 2)}
    air = (CAV * CAV - (4 - 3.14159) * R_CAV ** 2) * DEPTH - MIC_W * MIC_H * MIC_T
    m["poche_air_cm3_micro_en_boite_droite"] = round(air / 1000, 2)
    # acoustics/capsule.py compte 2.4 cm3 : cette valeur plus les aretes arrondies du vrai micro (0.2 a 0.6 cm3)
    assert 1.8 < air / 1000 < 2.2, air
    # le recouvrement s'emboite avec du jeu et le joint exterieur porte : dos et couvercle fermes ne se recoupent pas
    t, k = LIDS["10"]
    closed = lid(t, k).rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, BACK + DEPTH + t))
    common = closed.intersect(back_shell())
    m["recoupement_ferme_mm3"] = round(common.val().Volume() if common.solids().size() else 0.0, 3)
    assert m["recoupement_ferme_mm3"] < 0.01, m
    m["exterieur_ferme_mm"] = {n: [OUT, OUT, round(BACK + DEPTH + t, 2)] for n, (t, k) in LIDS.items()}
    (OUT_DIR / "capsule.json").write_text(json.dumps(m, indent=1))
    print(json.dumps(m, indent=1))


def fit():
    import silent_mic_v3_galet as g
    assert not g.CLIENT, "controle prevu sur le corps actuel de Clement (v17, variante lumiere)"
    front_env, rear_env = g.build_envelope()
    front, rear, col = g.build_front(front_env), g.build_rear(rear_env), g.saddle_placed()
    disc, mount = g.mic_disc(), g.build_mic_mount()
    rear_np = rear.cut(g.grow(mount, 0.01))  # la capsule s'appuie sur le disque, colle sur la plaque : juges a part
    held = g.union_all([rear_np, front, col])
    upper = g.box(-60, 60, -60, 60, g.MIC_Z0 + 3, 80)  # au-dessus des nervures du fond, sur lesquelles elle repose
    a, b, notch = g.disc_layer_shape()
    res = {"entaille_de_la_mousse_du_fond_mm": {"x": [round(notch[0], 1), round(notch[1], 1)], "jusqu_a_y": round(notch[2], 1)}}
    for name, (t, k) in LIDS.items():
        cap = assembled(t, k)
        bb = cap.val().BoundingBox()
        r = {"capsule_x_mm": [round(bb.xmin, 2), round(bb.xmax, 2)], "capsule_y_mm": [round(bb.ymin, 2), round(bb.ymax, 2)], "capsule_z_mm": [round(bb.zmin, 2), round(bb.zmax, 2)],
             "haut_de_la_patte_sous_la_crete_du_col_mm": round(g.PAD_BASE + g.COLLAR_HEIGHT - bb.zmax, 1),
             "distance_mm": {"capot": round(g.min_distance(cap, front), 2), "col": round(g.min_distance(cap, col), 2),
                             "coque_au_dessus_des_nervures": round(g.min_distance(cap.intersect(upper), rear_np), 2),
                             "nervures_du_fond": round(g.min_distance(cap, rear_np), 2), "disque": round(g.min_distance(cap, disc), 2), "plaque": round(g.min_distance(cap, mount), 2)},
             "recoupe_mm3": {"corps_rigide": round(g.vol(cap.intersect(held)), 2), "mousse_du_fond": round(g.vol(cap.intersect(g.build_foam_disc(rear))), 1),
                             "manchon_de_mousse": round(g.vol(cap.intersect(g.build_liner())), 1)},
             "sortie_par_la_bouche_mm3": {d: round(g.vol(cap.translate((0, 0, d)).intersect(held)), 2) for d in (1.0, 2.0, 4.0, 8.0, 14.0, 22.0, 32.0, 45.0, 60.0)}}
        # pouce et index d'adulte (g.finger) sur les flancs du bloc, 5 mm sous son sommet, puis sortie tenue par eux
        yc, zt = round(bb.ymax - GRIP_D / 2 - 3.0, 2), bb.zmax - 5.0
        hand = g.union_all([g.finger((s * (TAB_W / 2 + g.FINGER_R[f]), yc, zt), g.FINGER_R[f]) for s, f in ((-1, "pouce"), (1, "index"))])
        r["doigts"] = {"y_mm": yc, "contre_le_corps_de_la_capsule_mm3": round(g.vol(hand.intersect(cap)), 2), "manchon_de_mousse_mm3": round(g.vol(hand.intersect(g.build_liner())), 1),
                       "contre_le_rigide_pendant_la_sortie_mm3": {d: round(g.vol(hand.translate((0, 0, d)).intersect(held)), 2) for d in (0.0, 5.0, 15.0, 30.0, 60.0)}}
        res[name] = r
        assert max(r["doigts"]["contre_le_rigide_pendant_la_sortie_mm3"].values()) < 0.05 and r["doigts"]["contre_le_corps_de_la_capsule_mm3"] < 0.05, r
        assert r["recoupe_mm3"]["corps_rigide"] < 0.05 and max(r["sortie_par_la_bouche_mm3"].values()) < 0.05, r
        assert min(r["distance_mm"]["capot"], r["distance_mm"]["coque_au_dessus_des_nervures"]) >= 1.0 and r["distance_mm"]["plaque"] > 0.25, r
    (OUT_DIR / "capsule-ajustement.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def figure():
    """Coupe legendee par le milieu de la capsule fermee (docs/img/v3-capsule-essai.png)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import Rectangle
    t = 1.4
    D = BACK + DEPTH  # face interieure de la paroi mince
    fig, ax = plt.subplots(figsize=(8.6, 7.4), dpi=150)
    R = lambda x, y, w, h, col, **k: ax.add_patch(Rectangle((x, y), w, h, facecolor=col, edgecolor="none", **k))
    dark, lidc, air, mic, steel, plate = "#3b4252", "#5e81ac", "#e5f1fb", "#c9ccd3", "#8a8f98", "#d8dee9"
    R(-4.3, -3, 4.0, 22.3, plate); R(-0.3, 0.5, 0.3, 18.8, steel)
    R(BACK, WALL, DEPTH, CAV, air)
    R(BACK, WALL + 0.4, MIC_T, MIC_H, mic)
    # dos : fond, parois, mi-bois interieur
    R(0, 0, BACK, OUT, dark)
    for y0, yin in ((0, WALL - LAP_IN), (OUT - WALL, OUT - WALL)):
        R(0, y0, BACK + SPLIT, WALL, dark); R(BACK + SPLIT, yin, LAP_H, LAP_IN, dark)
    # couvercle : paroi mince, parois, mi-bois exterieur, patte
    R(D, 0, t, OUT, lidc)
    x_full = D - (D - BACK - SPLIT - LAP_H - 0.15)
    for y0, yout in ((0, 0), (OUT - WALL, OUT - WALL + LAP_IN + LAP_GAP)):
        R(BACK + SPLIT + LAP_H + 0.15, y0, D - (BACK + SPLIT + LAP_H + 0.15), WALL, lidc)
        R(BACK + SPLIT, yout, LAP_H + 0.15, WALL - LAP_IN - LAP_GAP, lidc)
    R(D + t - TAB_T, OUT, TAB_T, TAB_L, lidc); R(D + t - GRIP_D, OUT + GRIP_GAP, GRIP_D, TAB_L - GRIP_GAP, lidc)
    # ruban
    for y in (-0.45, OUT + 0.15):
        R(2.6, y, 12.0, 0.3, "#d08770")
    ax.text(BACK + MIC_T / 2, WALL + 0.4 + MIC_H / 2, "micro DJI\n(debout, aimant\nvers le disque)", ha="center", va="center", fontsize=10)
    note = lambda s, xy, xt, **k: ax.annotate(s, xy=xy, xytext=xt, fontsize=10, arrowprops=dict(arrowstyle="-", color="#444", lw=0.8), va="center", **k)
    note("paroi mince, 1,0 ou 1,4 mm :\nseul chemin du son,\nelle ne laisse passer\nqu'une fraction de la pression", (D + t / 2, 20), (21.5, 20))
    note("lame d'air 1,3 mm\n(poche de 2,4 cm³ en tout)", (D - 0.65, 9), (21.5, 9))
    note("ruban adhésif\nsur le joint, un tour", (9, OUT + 0.3), (21.5, 33.5))
    note("bloc à pincer entre deux doigts\npour sortir la capsule\n(1 trou : 1,0 mm, 2 trous : 1,4 mm)", (D + t, OUT + 14), (21.5, 46))
    note("fond 0,6 mm :\nl'aimant tient\nà travers", (0.3, 27), (-17.5, 27), ha="left")
    note("disque d'acier\net plaque du micro\n(inchangés)", (-0.15, 12), (-17.5, 12), ha="left")
    note("joint à mi-bois,\naffleurant dehors", (BACK + SPLIT, 1.0), (-17.5, -5.5), ha="left")
    ax.text(8.3, -6.3, "dos", color=dark, fontsize=11, ha="center", weight="bold"); ax.text(D - 1, -6.3, "couvercle", color=lidc, fontsize=11, ha="center", weight="bold")
    ax.annotate("", xy=(D + t + 0.2, 26.5), xytext=(D + t + 4.5, 26.5), arrowprops=dict(arrowstyle="->", color="#bf616a", lw=2))
    ax.text(D + t + 5, 26.5, "voix", color="#bf616a", fontsize=11, va="center")
    ax.set_xlim(-18, 40); ax.set_ylim(-8, 54); ax.set_aspect("equal"); ax.axis("off")
    ax.set_title("Capsule d'essai autour du micro : coupe par le milieu (34 × 34 × 17 mm)", fontsize=12)
    fig.tight_layout(); fig.savefig(HERE.parent / "docs" / "img" / "v3-capsule-essai.png")


if __name__ == "__main__":
    {"fit": fit, "coupe": figure}.get(sys.argv[-1], export)()
