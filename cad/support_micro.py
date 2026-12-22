# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright 2026 Clement Barberousse
"""Support final du micro, d'un seul bloc, en PLA (22 dec. 2026) : poignee, attenuateur et cadre rigide.

Rien ne plie dans le plastique. Le micro repose sur une cale de neoprene de 4.5 mm : on l'enfonce de 1.2 mm, on le glisse
droit par l'avant, et il remonte derriere une levre, contre une butee dure, en serrant un anneau du meme neoprene autour
de ses dix trous. L'anneau n'est jamais frotte, il est seulement presse. Pour ressortir le micro, le pincer, l'enfoncer,
le tirer. Il n'entre pas en basculant : trop epais (13.5 mm) pour pivoter dans un cadre de 27.5 mm (essaye au calcul). La
membrane qui laisse passer une fraction de la pression est la face avant de la poche, imprimee contre le plateau
(acoustics/capsule.py).

    cad/guarded.sh -m 6 -t 600 .venv/bin/python cad/support_micro.py          # piece, gabarit du neoprene, controles, figure
    SILENT_MIC_VARIANT=client cad/guarded.sh -m 6 -t 900 .venv/bin/python cad/support_micro.py fit   # dans le corps client
"""
from pathlib import Path
import json
import sys

import cadquery as cq

HERE = Path(__file__).resolve().parent
if str(HERE) not in sys.path:
    sys.path.insert(0, str(HERE))
from capsule_essai import BODY_H, BUMP_X, BUTTONS, MIC_T, MIC_W, OUT_DIR, PROFILE, mic_body, outline, volume

# repere : z = 0 au plat du haut du micro, y vers l'avant (logo), boutons cote x < 0
GAP, WALL, POST = 0.2, 1.7, 2.4
Y0, Y1 = -(MIC_T / 2 - 0.06), 8.0  # au ras du disque d'acier derriere ; plan pose sur le plateau devant
HALF = PROFILE[-1][1]
RISE = GAP  # la cale pousse le micro d'autant, contre deux butees dures : les bords avant et arriere de son plat du haut
NEO = 1.5  # neoprene adhesif de Clement
SEAL_X, SEAL_Y, SEAL_W, SEAL_GAP = 12.2, 5.7, 2.1, 1.1  # demi-cotes de l'anneau, largeur, hauteur une fois serre
PAD, PAD_GAP, TRAVEL = 3 * NEO, 3.1, 1.2  # cale : trois epaisseurs ; hauteur sous le micro (avant RISE) ; course pour passer la levre
LIP, BACK = 0.9, 0.45  # en haut : levre avant, bourrelet arriere a 45 degres
MEMBRANE, POCKET = 0.6, (20.0, 12.0)  # epaisseur et cotes (x, z) de la face mince
POCKET_Z, POCKET_BACK = 2.6, -2.4
BLOCK, GRIP, GRIP_TOP = 12.0, 7.0, 22.0  # demi-largeurs du bloc de la poche et de la prise, sommet
BEAM = 1.8


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def yz(points, half):
    return cq.Workplane("YZ").polyline(points).close().extrude(half, both=True)


def seal_window():
    """Demi-cotes de l'ouverture de l'anneau."""
    return SEAL_X - SEAL_W, SEAL_Y - SEAL_W


def unrolled():
    """Longueur du dessus arrondi du micro, du milieu jusqu'a SEAL_X."""
    arc, pts = 0.0, [(0.0, 0.0)] + [(x, -d) for d, x in PROFILE]
    for (xa, za), (xb, zb) in zip(pts, pts[1:]):
        k = min(1.0, max(0.0, (SEAL_X - xa) / (xb - xa)))
        arc += k * ((xb - xa) ** 2 + (zb - za) ** 2) ** 0.5
    return arc


def holder():
    bottom, top = -BODY_H - PAD_GAP - BEAM, POCKET_Z + POCKET[1] + 2.0
    body = outline(GAP + WALL, Y0, Y1).union(box(-BLOCK, BLOCK, Y0, Y1, -2, top).edges("|Y and >Z").fillet(2.0))
    body = body.union(box(-GRIP, GRIP, Y0 + 1.5, Y1, top - 3, GRIP_TOP).edges("|Y and >Z").fillet(3.0))
    # montant arriere epaissi cote boutons
    body = body.union(outline(GAP + POST, Y0, -3.6).intersect(box(-30, -10, -30, 30, -BODY_H + 1, -1)))
    body = body.union(outline(GAP + WALL, Y0, Y1).translate((0, 0, RISE - TRAVEL)).intersect(box(-20, 20, -20, 20, -60, -BODY_H / 2)))
    body = body.union(box(-12.0, 12.0, Y0, Y1, bottom, -BODY_H + 3).edges("|Y and <Z").fillet(3.0))
    front = MIC_T / 2 + GAP
    # logement du micro ; facade ouverte sous la levre, jusqu'au micro enfonce de TRAVEL
    body = body.cut(outline(GAP, Y0 - 1, front)).cut(outline(GAP, front - 0.1, Y1 + 1).intersect(box(-20, 20, 0, 20, -60, -LIP)))
    # la grille, qui depasse, passe par une encoche de la levre
    body = body.cut(box(-BUMP_X - 0.6, BUMP_X + 0.6, front - 0.1, Y1 + 1, -LIP - 0.1, RISE - TRAVEL + 0.65))
    # place du micro enfonce : le bas du cadre descend d'autant
    body = body.cut(outline(GAP, Y0 - 1, Y1 + 1).translate((0, 0, RISE - TRAVEL)).intersect(box(-20, 20, -20, 20, -60, -BODY_H / 2)))
    # gorge de l'anneau au-dessus, logement de la cale au-dessous
    sx, sy = SEAL_X + 0.15, SEAL_Y + 0.2
    body = body.cut(outline(SEAL_GAP, -sy, sy).translate((0, 0, RISE)).intersect(box(-sx, sx, -sy, sy, -4, 4)))
    wx, wy = seal_window()
    half = unrolled() - SEAL_W + 0.2  # la cale est la chute centrale de l'anneau, a plat
    body = body.cut(box(-half, half, -wy - 0.3, wy + 0.3, -BODY_H - PAD_GAP, -BODY_H + 2))
    # bourrelet arriere du haut : l'arete arrondie du micro s'y cale une fois remonte. Pas en bas, il barrerait l'entree ;
    # la cale y retient le micro par frottement, et le disque d'acier dans l'appareil
    body = body.union(yz([(Y0, GAP + 0.5), (Y0, -BACK), (Y0 + BACK + GAP + 0.5, GAP + 0.5)], 9.0).intersect(box(-9, 9, Y0, 0, -2, GAP + 0.5)))
    # poche d'air : la gorge s'ouvre vers le haut, la face avant de la poche est la membrane
    px, pz = POCKET[0] / 2, POCKET[1]
    body = body.cut(box(-px, px, POCKET_BACK, Y1 - MEMBRANE, POCKET_Z, POCKET_Z + pz)).cut(box(-wx, wx, -wy, wy, -1, POCKET_Z + 1.5))
    # boutons : le flanc est ouvert jusqu'a la facade, sinon ils buteraient dessus a l'entree ; reste un montant derriere
    z0, z1 = -BODY_H + 1.0, -2.0  # tout le flanc ; grands arrondis : le montant s'imprime en pont
    notch = cq.Workplane("XY", origin=(-15, 0, (z0 + z1) / 2)).box(14, 2 * (Y1 + 3.6), z1 - z0).edges("|X").fillet(6.0).translate((0, Y1, 0))
    return body.cut(notch.intersect(box(-30, -11, -30, 30, -60, 30)))


def neoprene():
    """Anneau et cale, serres, pour les controles et la figure."""
    wx, wy = seal_window()
    ring = outline(SEAL_GAP, -SEAL_Y, SEAL_Y).translate((0, 0, RISE)).intersect(box(-SEAL_X, SEAL_X, -20, 20, -4, 6)).cut(outline(0, -20, 20).translate((0, 0, RISE))).cut(box(-wx, wx, -wy, wy, -5, 5))
    half = unrolled() - SEAL_W
    pad = box(-half, half, -wy, wy, -BODY_H - PAD_GAP, -BODY_H + RISE).cut(outline(0, -20, 20).translate((0, 0, RISE)))
    return ring, pad


def template():
    """Gabarit a suivre au cutter, trois fois : un anneau, et trois chutes centrales empilees pour la cale."""
    arc = unrolled()
    t = cq.Workplane("XY").rect(2 * arc, 2 * SEAL_Y).extrude(1.2).cut(cq.Workplane("XY").rect(2 * (arc - SEAL_W), 2 * (SEAL_Y - SEAL_W)).extrude(1.2))
    return t, round(2 * arc, 1)


def export():
    h, mic = holder(), mic_body()
    t, length = template()
    assert h.val().isValid() and h.solids().size() == 1
    for n, p in {"support-micro": h.rotate((0, 0, 0), (1, 0, 0), -90).translate((0, 0, Y1)), "gabarit-neoprene-micro": t}.items():
        cq.exporters.export(p, str(OUT_DIR / f"{n}.stl"), tolerance=0.02, angularTolerance=0.1)
    print("plan du plateau", round(h.rotate((0, 0, 0), (1, 0, 0), -90).translate((0, 0, Y1)).val().BoundingBox().zmin, 3))
    up = mic.translate((0, 0, RISE))
    touch = volume(h.intersect(mic.translate((0, 0, RISE + 0.15))))
    ring, pad = neoprene()
    air = box(-POCKET[0] / 2, POCKET[0] / 2, POCKET_BACK, Y1 - MEMBRANE, POCKET_Z, POCKET_Z + POCKET[1]).union(box(-seal_window()[0], seal_window()[0], -seal_window()[1], seal_window()[1], RISE - 1.5, POCKET_Z + 1.5)).cut(up).cut(h)
    m = {"g": round(volume(h) * 1.32e-3, 1), "mm": [round(v, 1) for v in (h.val().BoundingBox().xlen, h.val().BoundingBox().ylen, h.val().BoundingBox().zlen)],
         "micro_en_place_mm3": round(volume(h.intersect(up)), 3), "butees_a_0_15_mm_plus_haut_mm3": round(touch, 2), "poche_cm3": round(volume(air) / 1000, 2),
         "anneau_mm": [length, 2 * SEAL_Y, SEAL_W], "anneau_serre_pct": round(100 * (1 - SEAL_GAP / NEO)), "cale_serree_pct": round(100 * (1 - (PAD_GAP + RISE) / PAD)),
         "cale_a_l_entree_pct": round(100 * (1 - (PAD_GAP + RISE - TRAVEL) / PAD)), "entree_du_micro_mm3": insertion(h, mic),
         "neoprene_hors_de_sa_place_mm3": round(volume(ring.intersect(h)) + volume(pad.intersect(h)), 2)}
    print(json.dumps(m, indent=1))
    assert m["micro_en_place_mm3"] < 0.1 and touch > 0.2 and m["entree_du_micro_mm3"] < 0.05 and 2.0 < m["poche_cm3"] < 3.0 and m["neoprene_hors_de_sa_place_mm3"] < 1.0, m
    (OUT_DIR / "support-micro.json").write_text(json.dumps(m, indent=1))


def insertion(h, mic):
    """Plus grand recouvrement avec le plastique, micro enfonce de TRAVEL et glisse droit de l'avant jusqu'au ras du dos."""
    return max(round(volume(h.intersect(mic.translate((0, y, RISE - TRAVEL)))), 2) for y in (16.0, 14.0, 12.0, 10.0, 7.0, 4.0, 2.0, 0.0))


def fit():
    """Dans le corps (v17, ou client avec SILENT_MIC_VARIANT=client) : jeux, sortie par la bouche, prise a deux doigts."""
    import silent_mic_v3_galet as g
    import whisper_mask_v0 as v0
    front_env, rear_env = g.build_envelope()
    front, rear = g.build_front(front_env), g.build_rear(rear_env)
    col = front if g.CLIENT else g.saddle_placed()
    disc, mount = g.mic_disc(), g.build_mic_mount()
    rear_np = rear.cut(g.grow(mount, 0.01))
    held = g.union_all([rear_np, front, col])
    lift = 0.0 if g.CLIENT else PAD_GAP + BEAM + RISE - g.MIC_CLEARANCE + 0.05  # nervures du fond de la v17
    at = (g.MIC_XC, g.MOUNT_FACE_Y + v0.MIC_STEEL_DISC_THICKNESS + MIC_T / 2, g.MIC_Z0 + BODY_H - RISE + lift)
    h = holder().translate(at)
    moving = h.union(mic_body().translate((0, 0, RISE)).translate(at))
    d = {k: round(g.min_distance(h, q), 2) for k, q in {"capot": front, "coque": rear_np, "col": col, "disque": disc, "plaque": mount}.items()}
    zt = h.val().BoundingBox().zmax - 5.0
    hand = g.union_all([g.finger((g.MIC_XC + s * (GRIP + g.FINGER_R[f]), 0.75, zt), g.FINGER_R[f]) for s, f in ((-1, "pouce"), (1, "index"))])
    heights = (0.0, 2.0, 5.0, 10.0, 18.0, 30.0, 45.0, 60.0)
    m = {"monte_de_mm": round(lift, 2), "distance_mm": d, "mousse_du_fond_mm3": round(g.vol(h.intersect(g.build_foam_disc(rear))), 1), "manchon_mm3": round(g.vol(h.intersect(g.build_liner())), 1),
         "sortie_par_la_bouche_mm3": max(round(g.vol(moving.translate((0, 0, k)).intersect(held)), 2) for k in heights),
         "doigts_contre_le_rigide_mm3": max(round(g.vol(hand.translate((0, 0, k)).intersect(held)), 2) for k in heights),
         "sommet_sous_la_crete_du_col_mm": round(g.PAD_BASE + g.COLLAR_HEIGHT - h.val().BoundingBox().zmax, 1)}
    print(json.dumps(m, indent=1))
    (OUT_DIR / f"support-micro-ajustement{'-client' if g.CLIENT else ''}.json").write_text(json.dumps(m, indent=1))
    assert min(d["capot"], d["col"]) >= 0.8 and max(m["sortie_par_la_bouche_mm3"], m["doigts_contre_le_rigide_mm3"]) < 0.05 and d["disque"] >= 0.05, m


if __name__ == "__main__":
    fit() if sys.argv[-1] == "fit" else export()
