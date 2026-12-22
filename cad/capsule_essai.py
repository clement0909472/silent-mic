# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright 2026 Clement Barberousse
"""Essais contre la saturation du micro (22 dec. 2026) : baisser la pression juste devant lui, voir acoustics/capsule.py.

capuchon : idee de Clement. Il coiffe le haut du boitier DJI a la place de la bonnette, la ou sont les dix trous du micro
           (manuel DJI v1.0, p. 5 et 10), et y enferme 1 cm3 d'air sous un toit mince. Ni la mousse ni l'aimant ne changent.
           Deux epaisseurs de toit : 0.6 mm (un trou dans la poignee) et 1.0 mm (deux trous).
etrier   : autre idee de Clement. Un berceau qui passe sous le micro et se clipse des deux cotes sur le capuchon : c'est
           lui, et non le ruban, qui arrache le micro a son aimant. Version 2 (22 dec. 2026) apres son premier essai : levres
           qui tiennent le micro d'avant en arriere, crochets en coin qui rattrapent le jeu, languettes pour l'ouvrir,
           fenetre sur les boutons. Imprime a plat, ses bras tirent dans le sens des couches.
boite    : le micro entier dans deux coques a ses formes, bord a bord, fermees par un tour de ruban. Sert de temoin : si elle
           marche et pas le capuchon, le son entre dans le DJI ailleurs que par ses trous.

    cad/guarded.sh -m 6 -t 600 .venv/bin/python cad/capsule_essai.py        # pieces, STL, figure de la doc
    cad/guarded.sh -m 6 -t 900 .venv/bin/python cad/capsule_essai.py fit    # ajustement dans le corps actuel (v17),
                                                                            # ou client avec SILENT_MIC_VARIANT=client devant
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
MIC_W, MIC_H, MIC_T = v0.MIC_SIZE  # fiche DJI du Mic Mini 2 (DMMT02) : 28.58 boutons compris, 28.04 grille comprise, 13.52
# contour de face releve au trait sur la vue de face du manuel (v1.0, p. 17) et cale sur ces cotes, a 0.1 mm pres environ :
# profondeur sous le plat du haut -> demi-largeur ; le bas est symetrique (verifie a 5.5 et 7.5 mm du bas). Les arrondis
# d'avant en arriere n'y sont pas visibles : supposes d'au moins 1 mm
PROFILE = [(0.05, 7.78), (0.1, 8.05), (0.2, 8.45), (0.3, 8.78), (0.5, 9.34), (0.75, 9.88), (1.0, 10.36), (1.5, 11.05), (2.0, 11.63), (2.5, 12.06),
           (3.0, 12.45), (3.5, 12.77), (4.0, 13.04), (4.5, 13.26), (5.0, 13.43), (5.5, 13.57), (6.0, 13.67), (8.0, 13.87), (11.0, 14.02)]
BUMP, BUMP_X = 0.5, 5.0  # la grille depasse du plat du haut
BODY_H = MIC_H - BUMP
BUTTONS = (-21.4, -6.0)  # hauteurs des deux boutons sous le plat du haut ; a droite quand on lit le logo, soit x < 0

# capuchon : z = 0 au plat du haut du micro, y vers l'avant de l'appareil (logo)
LAP, GAP = 5.0, 0.2  # recouvrement (le ruban doit tenir avant les boutons), jeu tout autour
POCKET_X, POCKET_Y, POCKET_H = 21.0, 12.0, 4.0  # fenetre du toit et hauteur d'air
CAP_WALL, CAP_EDGE = 1.6, 0.84  # paroi, bord bas aminci pour que le ruban passe la marche
ROOFS = {"06": (0.6, 1), "10": (1.0, 2)}  # epaisseur du toit, trous de reperage
GRIP_W, GRIP_D, GRIP_Z = 12.0, 10.0, (15.4, 23.4)  # bloc a pincer, au milieu de la bouche
CAP_HALF = 15.1
LEDGE_X, LEDGE_Z = 13.3, 4.0  # epaulement ou les crochets s'appuient, au-dessus du ruban

# etrier
HUG, ARM, HOOK, WEDGE = 0.25, 1.5, 1.6, 0.364  # jeu au micro, epaisseur des bras, prise des crochets, pente de leur dessous (20 degres)
TIGHT = 0.25  # crochets fermes a fond, l'etrier serait trop court d'autant : le coin rattrape donc le jeu, et serre
Y_BACK, Y_FRONT = -(MIC_T / 2 - 0.06), MIC_T / 2 + 1.5  # au ras du disque d'acier derriere, levre devant la facade
# levre avant ; pans a 45 degres sur les aretes arrondies du micro. Derriere, le disque d'acier touche le micro : pas de
# levre possible dans son dos, seulement un bourrelet sur l'arete, qu'on franchit en poussant le micro
FRONT_LIP, FRONT_CUT, BACK_CUT = 1.2, 0.45, 0.5
LIP_TOP = -16.0  # la levre avant s'arrete la : plus haut le capuchon tient deja le micro, et les bras doivent plier
PINCH = 0.2  # quatre nervures serrent les flancs du micro d'autant : il ne glisse ni en avant ni en arriere
# fenetre des boutons : epaisseur du bras a son bord, rayon du creux qui y mene le doigt, epaisseur des deux longerons autour
WINDOW, SCOOP, RAIL = 0.8, 7.5, 2.4

# boite
CAV_X, CAV_Z, CAV_R, DEPTH = 29.4, 28.9, 7.0, MIC_T + 0.8
WALL, BACK, FACE, SPLIT, BEVEL = 1.6, 1.6, 1.4, 7.0, 1.5


def plate(w, h, r, z0, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).rect(w, h).extrude(z1 - z0).edges("|Z").fillet(r)


def outline(offset, y0, y1):
    """Prisme sur le contour de face du boitier, agrandi de `offset`, de y0 a y1."""
    right = [(x, -d) for d, x in PROFILE] + [(x, d - BODY_H) for d, x in reversed(PROFILE)]
    w = cq.Workplane("XZ", origin=(0, y1, 0)).polyline(right + [(-x, z) for x, z in reversed(right)]).close()
    return (w.offset2D(offset) if offset else w).extrude(y1 - y0)


def mic_body(edge=1.0):
    """Boitier, aretes avant et arriere arrondies de `edge` (suppose), traitees en marches inscrites dans l'arrondi."""
    h, body = MIC_T / 2, None
    for u in (0, 0.03, 0.13, 0.29, 0.5, 1.0):
        v = 1 - (1 - (1 - u) ** 2) ** 0.5
        slab = outline(-u * edge, -h + v * edge, h - v * edge)
        body = slab if body is None else body.union(slab)
    grille = cq.Workplane("XY").box(2 * BUMP_X, 7, 2 * BUMP)
    buttons = cq.Workplane("XY").box(2, 6, BUTTONS[1] - BUTTONS[0], centered=(False, True, False)).translate((MIC_W - PROFILE[-1][1] - 2, 0, BUTTONS[0])).mirror("YZ")
    return body.union(grille).union(buttons)


def cap(t, marks):
    hy, wx = MIC_T / 2 + GAP, 2 * CAP_HALF
    wy, top = 2 * (hy + CAP_WALL), POCKET_H + t
    skirt_x = 2 * (13.43 + GAP)  # largeur interieure au bas de la jupe
    low = cq.Sketch().rect(skirt_x + 2 * CAP_EDGE, 2 * hy + 2 * CAP_EDGE).vertices().fillet(2.0)
    high = cq.Sketch().rect(wx, wy).vertices().fillet(2.4)
    body = cq.Workplane("XY", origin=(0, 0, -LAP)).placeSketch(low, high.moved(cq.Location(cq.Vector(0, 0, LAP - 2)))).loft()
    body = body.union(cq.Workplane("XY", origin=(0, 0, -2)).placeSketch(high).extrude(top + 2))
    # interieur : le contour du micro, dont les coins arretent le capuchon, puis la poche d'air ; pans a 45 degres pour
    # l'impression, hors de portee du micro
    inner = plate(2 * CAP_HALF, 2 * hy, 1.2, -LAP - 1, 1).intersect(outline(GAP, -20, 20))
    z1 = GAP + 0.1
    step = z1 + hy - POCKET_Y / 2
    ramp = cq.Workplane("YZ").polyline([(-hy, -1.6), (hy, -1.6), (hy, z1), (POCKET_Y / 2, step), (POCKET_Y / 2, POCKET_H), (-POCKET_Y / 2, POCKET_H), (-POCKET_Y / 2, step), (-hy, z1)]).close().extrude(POCKET_X / 2, both=True)
    body = body.cut(inner).cut(ramp)
    # quatre nervures fines devant et derriere : elles s'ecrasent au montage et suppriment le jeu en epaisseur
    for sx in (1, -1):
        for sy in (1, -1):
            body = body.union(cq.Workplane("XY").box(0.8, GAP + 0.3, LAP - 0.8, centered=(True, True, False)).translate((sx * 8, sy * (hy + 0.15 - GAP / 2), -LAP + 0.8)))
    for s in (1, -1):
        body = body.cut(cq.Workplane("XY").box(10, 40, 10, centered=(False, True, False)).translate((LEDGE_X if s > 0 else -LEDGE_X - 10, 0, LEDGE_Z)))
    # poignee en arche : elle prend sur les murs des bouts, jamais sur le toit mince
    xo, xi, (g0, g1) = LEDGE_X, POCKET_X / 2 + 0.2, GRIP_Z
    legs = cq.Workplane("XZ").polyline([(-xo, top - 1), (-xo, top), (-GRIP_W / 2, g0 + 0.6), (-GRIP_W / 2, g1), (GRIP_W / 2, g1), (GRIP_W / 2, g0 + 0.6), (xo, top), (xo, top - 1),
                                        (xi, top - 1), (xi, top), (3.5, g0 - 1), (-3.5, g0 - 1), (-xi, top), (-xi, top - 1)]).close().extrude(GRIP_D / 2, both=True)
    for i in range(marks):
        legs = legs.cut(cq.Workplane("XZ").center((i - (marks - 1) / 2) * 5.0, (g0 + g1) / 2).circle(1.25).extrude(20, both=True))
    return body.union(legs)


def channel(off, y):
    """Contour du bas du micro, agrandi de `off`, flancs prolonges vers le haut : une section du logement de l'etrier."""
    pts = [(x, d - BODY_H) for d, x in reversed(PROFILE)]
    out = [(pts[0][0] + off, 3.0)]
    for i, (x, z) in enumerate(pts):
        (xa, za), (xb, zb) = pts[max(0, i - 1)], pts[min(len(pts) - 1, i + 1)]
        dx, dz = (0.0, -1.0) if i == 0 else (1.0, 0.0) if i == len(pts) - 1 else (xb - xa, zb - za)
        n = (dx * dx + dz * dz) ** 0.5
        out.append((x - dz / n * off, z + dx / n * off) if i == 0 else (x + abs(dz) / n * off, z - abs(dx) / n * off))
    return cq.Wire.makePolygon([cq.Vector(x, y, z) for x, z in out + [(-x, z) for x, z in reversed(out)]], close=True)


def trough(*sections):
    """Volume regle entre des sections (y, agrandissement) successives."""
    out = None
    for (y0, a), (y1, b) in zip(sections, sections[1:]):
        w = cq.Workplane("XY").newObject([cq.Solid.makeLoft([channel(a, y0), channel(b, y1)], True)])
        out = w if out is None else out.union(w)
    return out


def strap():
    """Etrier : un berceau au contour du micro et deux bras a crochets en coin."""
    h, xb, xc = MIC_T / 2, PROFILE[-1][1] + HUG, CAP_HALF
    body = trough((Y_BACK, HUG + ARM), (Y_FRONT, HUG + ARM)).intersect(cq.Workplane("XY").box(60, 60, 60, centered=(True, True, False)).translate((0, 0, -67.5)))
    root = LEDGE_Z - TIGHT  # dessous du crochet au droit du mur du capuchon
    tip = root + WEDGE * HOOK
    arm = [(xb, -9), (xb, -7.6), (xc, -5.6), (xc, root), (xc - HOOK, tip), (xc - HOOK, tip + 0.5), (xc + 0.4, tip + 3.4), (xc + 1.9, tip + 6.0), (xc + 3.7, tip + 6.0),
           (xc + ARM, tip + 2.4), (xc + ARM, -5.4), (xb + ARM, -7.4), (xb + ARM, -9)]
    for s in (1, -1):
        body = body.union(cq.Workplane("XZ", origin=(0, Y_FRONT, 0)).polyline([(s * x, z) for x, z in arm]).close().extrude(Y_FRONT - Y_BACK))
    y0, y1 = -(h - BACK_CUT - HUG), h - FRONT_CUT - HUG  # entre les deux, le micro ; au-dela, pans a 45 degres sur ses aretes
    body = body.cut(trough((-h - 0.1, -BACK_CUT - 0.1), (y0, HUG), (y1, HUG), (y1 + HUG + FRONT_LIP, -FRONT_LIP), (30, -FRONT_LIP)))
    body = body.cut(cq.Workplane("YZ").polyline([(y1, 0), (30, 0), (30, LIP_TOP - 25), (y1, LIP_TOP)]).close().extrude(xb, both=True))
    for sx in (1, -1):
        for y in (-5.2, 5.0):
            rib = [(xb + 0.3, -8.0), (xb - HUG, -8.6), (xb - HUG - PINCH, -10.5), (xb - HUG - PINCH, -16.0), (xb - HUG, -17.8), (xb + 0.3, -18.4)]
            body = body.union(cq.Workplane("XZ", origin=(0, y + 0.4, 0)).polyline([(sx * x, z) for x, z in rib]).close().extrude(0.8))
    # fenetre des boutons, au fond d'un creux : on les presse etrier ferme ; deux longerons rendent au bras sa raideur
    z0, z1 = BUTTONS[0] - 0.8, BUTTONS[1] + 0.8
    xo = xb + RAIL
    rail = cq.Workplane("XZ", origin=(0, Y_FRONT, 0)).polyline([(-xb + 0.2, z0 - 1.6), (-xb - 0.7, z0 - 1.6), (-xo, z0 + 0.9), (-xo, -7.5), (-xb - 0.5, -7.5), (-xb - 0.5, z0)]).close().extrude(Y_FRONT - Y_BACK)
    upper = cq.Workplane("XZ", origin=(0, Y_FRONT, 0)).polyline([(-xb - 1, -7.6), (-xo, -7.6), (-xc - ARM, -4.6), (-xc - 0.5, -4.6), (-xc - 0.5, -5.8)]).close().extrude(Y_FRONT - Y_BACK)
    body = body.union(rail).union(upper)
    dish = cq.Workplane("XY", origin=(0, 0, z0)).center(-(xb + WINDOW + (SCOOP ** 2 - 16) ** 0.5), 0).circle(SCOOP).extrude(z1 - z0)
    return body.cut(cq.Workplane("XY").box(10, 8, z1 - z0, centered=(False, True, False)).translate((-20, 0, z0))).cut(dish)


def shell(floor, height):
    """Coque de la boite, a plat, ouverture vers le haut ; pan a 45 degres au bord du fond (bossages de vis de l'appareil)."""
    s = plate(CAV_X + 2 * WALL, CAV_Z + 2 * WALL, CAV_R + WALL, 0, floor + height).faces("<Z").edges().chamfer(BEVEL if floor == FACE else 0.6)
    return s.cut(plate(CAV_X, CAV_Z, CAV_R, floor, floor + height + 1))


def parts():
    return {f"capuchon-{n}": cap(*v).translate((0, 0, LAP)) for n, v in ROOFS.items()} | {"etrier": strap().rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 0, -Y_BACK)), "boite-dos": shell(BACK, SPLIT), "boite-face": shell(FACE, DEPTH - SPLIT)}


def closed_box():
    face = shell(FACE, DEPTH - SPLIT).rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, BACK + DEPTH + FACE))
    return shell(BACK, SPLIT), face


def volume(w):
    return sum(s.Volume() for s in w.solids().vals())


def arms(e=3000.0, friction=0.2):
    """Chaque bras en poutre encastree au fond du berceau, raideur lue sur les vraies sections : effort et contrainte pour
    l'ouvrir de HOOK, puis traction totale qui le ferait lacher (porte-a-faux du crochet et pente de 20 degres)."""
    body, out, dz = strap(), {}, 1.0
    tan = (WEDGE - friction) / (1 + WEDGE * friction)  # poussee vers l'exterieur, par newton de traction
    for side, name in ((-1, "cote_boutons"), (1, "cote_plein")):
        half = body.intersect(cq.Workplane("XY").box(20, 60, 80, centered=(False, True, True)).translate((0 if side > 0 else -20, 0, 0)))
        s_m = s_f = 0.0
        section = []
        for k in range(int(BODY_H - PROFILE[4][0] + LEDGE_Z) - 5):
            z = LEDGE_Z - 0.5 - k * dz
            cutz = half.intersect(cq.Workplane("XY").box(60, 60, 0.02).translate((0, 0, z)))
            i_y = cq.Shape.matrixOfInertia(cq.Compound.makeCompound(cutz.solids().vals()))[1][1] / 0.02
            bb, arm = cutz.val().BoundingBox(), 0.5 + k * dz
            s_m, s_f = s_m + arm / (e * i_y) * dz, s_f + arm ** 2 / (e * i_y) * dz
            section.append((arm, i_y, (bb.xmax - bb.xmin) / 2))
        force = HOOK / s_f
        grip = HOOK - TIGHT / WEDGE  # prise restante, crochets serres
        out[name] = {"ouverture_N": round(force, 1), "contrainte_a_l_ouverture_MPa": round(max(force * a * c / i for a, i, c in section)),
                     "traction_avant_decrochage_N": round(2 * grip / ((HOOK / 2 + ARM / 2) * s_m + tan * s_f))}
    return out


def export():
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    m = {}
    for name, p in parts().items():
        assert p.val().isValid() and p.solids().size() == 1, name
        cq.exporters.export(p, str(OUT_DIR / f"{name}.stl"), tolerance=0.02, angularTolerance=0.1)
        bb = p.val().BoundingBox()
        m[name] = {"mm": [round(v, 2) for v in (bb.xlen, bb.ylen, bb.zlen)], "g": round(volume(p) * 1.32e-3, 1)}
    mic = mic_body()
    for n, v in ROOFS.items():
        c = cap(*v)
        assert volume(c.intersect(mic)) < 0.01, n  # le micro entre jusqu'au bout
        # etrier ferme : il ne touche le micro que par ses nervures, et ses crochets serrent le capuchon de TIGHT mm
        m["nervures_sur_le_micro_mm3"] = round(volume(strap().intersect(mic)), 2)
        assert 2 < m["nervures_sur_le_micro_mm3"] < 8, m
        m["serrage_des_crochets_mm3"] = round(volume(strap().intersect(c)), 1)
        assert 1 < m["serrage_des_crochets_mm3"] < 25, m
    m["etrier"] = arms()
    assert min(a["traction_avant_decrochage_N"] for a in m["etrier"].values()) >= 20 and max(a["contrainte_a_l_ouverture_MPa"] for a in m["etrier"].values()) <= 35, m["etrier"]
    hull = cq.Workplane("XY").box(60, 60, LAP + POCKET_H, centered=(True, True, False)).translate((0, 0, -LAP))
    solid = cap(*ROOFS["06"]).union(mic)
    # poche : l'air enferme au-dessus du micro, jeux de la jupe compris (bouchee en bas par le ruban)
    inside = plate(2 * CAP_HALF, MIC_T + 2 * GAP, 1.2, -LAP - 1, 1).intersect(outline(GAP, -20, 20)).union(cq.Workplane("XY").box(POCKET_X, POCKET_Y, POCKET_H + 2, centered=(True, True, False)).translate((0, 0, -2)))
    m["poche_du_capuchon_cm3"] = round(volume(inside.intersect(hull).cut(solid)) / 1000, 2)
    assert 0.9 < m["poche_du_capuchon_cm3"] < 1.7, m
    back, face = closed_box()
    in_box = mic_body().translate(((MIC_W - 28.04) / 2, 0, BODY_H / 2 - BUMP / 2)).rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 0, BACK + 0.1 + MIC_T / 2))
    assert volume(in_box.intersect(back.union(face))) < 0.01 and volume(back.intersect(face)) < 0.01
    m["poche_de_la_boite_cm3"] = round((volume(plate(CAV_X, CAV_Z, CAV_R, 0, DEPTH)) - volume(mic)) / 1000, 2)
    m["boite_fermee_mm"] = [round(v, 1) for v in (CAV_X + 2 * WALL, CAV_Z + 2 * WALL, BACK + DEPTH + FACE)]
    (OUT_DIR / "capsule.json").write_text(json.dumps(m, indent=1))
    print(json.dumps(m, indent=1))


def fit():
    import silent_mic_v3_galet as g
    front_env, rear_env = g.build_envelope()
    front, rear = g.build_front(front_env), g.build_rear(rear_env)
    col = front if g.CLIENT else g.saddle_placed()  # variante client : le col est d'un bloc avec le capot
    disc, mount, foam, liner = g.mic_disc(), g.build_mic_mount(), g.build_foam_disc(rear), g.build_liner()
    rear_np = rear.cut(g.grow(mount, 0.01))
    held = g.union_all([rear_np, front, col])
    y_disc = g.MOUNT_FACE_Y + v0.MIC_STEEL_DISC_THICKNESS
    lift = HUG + ARM - g.MIC_CLEARANCE + 0.05  # l'etrier pose sur les nervures : le micro monte d'autant
    top = g.MIC_Z0 + BODY_H + lift
    mic = mic_body().translate((g.MIC_XC, y_disc + MIC_T / 2, top))
    box = closed_box()[0].union(closed_box()[1]).rotate((0, 0, 0), (1, 0, 0), -90).translate((g.MIC_XC, y_disc, g.MIC_Z0 - g.MIC_CLEARANCE + 0.2 + CAV_Z / 2 + WALL))
    items = {f"capuchon-{n}": cap(*v).union(strap()).translate((g.MIC_XC, y_disc + MIC_T / 2, top)) for n, v in ROOFS.items()} | {"boite": box}
    res = {}
    for name, p in items.items():
        moving = p.union(mic) if name != "boite" else p
        d = {k: round(g.min_distance(p, q), 2) for k, q in {"capot": front, "coque": rear_np, "col": col, "disque": disc, "plaque": mount}.items()}
        r = {"distance_mm": d, "mousse_du_fond_mm3": round(g.vol(p.intersect(foam)), 1), "manchon_mm3": round(g.vol(p.intersect(liner)), 1),
             "sortie_par_la_bouche_mm3": max(round(g.vol(moving.translate((0, 0, h)).intersect(held)), 2) for h in (0.0, 2.0, 5.0, 10.0, 18.0, 30.0, 45.0, 60.0))}
        assert min(d["capot"], d["col"]) >= 0.8 and r["sortie_par_la_bouche_mm3"] < 0.05, (name, r)
        if name != "boite":
            # pouce et index d'adulte sur les flancs du bloc, 5 mm sous son sommet, puis sortie tenue par eux
            zt = p.val().BoundingBox().zmax - 5.0
            hand = g.union_all([g.finger((g.MIC_XC + s * (GRIP_W / 2 + g.FINGER_R[f]), 0, zt), g.FINGER_R[f]) for s, f in ((-1, "pouce"), (1, "index"))])
            r["doigts_contre_le_rigide_mm3"] = max(round(g.vol(hand.translate((0, 0, h)).intersect(held)), 2) for h in (0.0, 5.0, 15.0, 30.0, 60.0))
            assert r["doigts_contre_le_rigide_mm3"] < 0.05 and d["disque"] >= 0.05 and d["plaque"] > 0.3, (name, r)
        res[name] = r
    (OUT_DIR / f"capsule-ajustement{'-client' if g.CLIENT else ''}.json").write_text(json.dumps(res, indent=1))
    print(json.dumps(res, indent=1))


def figure():
    """Coupes des vraies pieces, micro en place (docs/img/v3-capuchon-essai.png)."""
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    from matplotlib.patches import PathPatch
    from matplotlib.path import Path as MPath

    def cut(ax, solid, plane, i, j, color):
        for f in cq.Workplane(plane).add(solid).section().faces().vals():
            verts, codes = [], []
            for w in [f.outerWire()] + f.innerWires():
                pts = [(p.toTuple()[i], p.toTuple()[j]) for p in w.positions([k / 400 for k in range(400)])]
                verts += pts + [pts[0]]
                codes += [MPath.MOVETO] + [MPath.LINETO] * 399 + [MPath.CLOSEPOLY]
            ax.add_patch(PathPatch(MPath(verts, codes), facecolor=color, edgecolor="#2e3440", lw=0.6))

    mic, c, (back, face) = mic_body(), cap(*ROOFS["06"]), closed_box()
    blue, dark, grey, tape = "#5e81ac", "#3b4252", "#c9ccd3", "#d08770"
    fig, (a, b, d) = plt.subplots(1, 3, figsize=(12.5, 6.4), dpi=130, gridspec_kw={"width_ratios": [1.15, 1, 1]})
    for ax, plane, i in ((a, "XZ", 0), (b, "YZ", 1)):
        cut(ax, mic, plane, i, 2, grey)
        cut(ax, c, plane, i, 2, blue)
    cut(a, strap(), "XZ", 0, 2, "#ebcb8b"); cut(b, strap(), "YZ", 1, 2, "#ebcb8b")
    for s in (1, -1):
        a.plot([s * 14.9, s * 14.5, s * 13.4], [-1, -5, -7.3], color=tape, lw=3)
        b.plot([s * 8.7, s * 7.9, s * 6.95], [-1, -5, -7.3], color=tape, lw=3)
    a.plot([-3.9, 3.9], [0, 0], color="#bf616a", lw=4)
    note = lambda ax, t, xy, xt: ax.annotate(t, xy=xy, xytext=xt, fontsize=9, ha="center", va="center", arrowprops=dict(arrowstyle="-", color="#444", lw=0.8))
    note(a, "les dix trous\ndu micro", (0, 0), (0, -9))
    note(a, "bloc à pincer", (0, 19), (-14.5, 21))
    note(a, "étrier clipsé,\nil passe sous le micro", (12, -29), (0, -35.5))
    note(b, "toit mince\n0,6 ou 1,0 mm", (-3, POCKET_H + 0.3), (-15, 10))
    note(b, "air enfermé", (3, 2), (15, 6))
    note(b, "ruban,\ntour complet", (7.9, -5), (15.5, -9))
    a.set_title("Capuchon, vu de face", fontsize=11); b.set_title("Capuchon, vu de côté", fontsize=11); d.set_title("Boîte témoin, vue de côté", fontsize=11)
    m = mic_body().translate(((MIC_W - 28.04) / 2, 0, BODY_H / 2 - BUMP / 2)).rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 0, BACK + 0.1 + MIC_T / 2))
    for q, col in ((back, dark), (face, blue), (m, grey)):
        cut(d, q, "YZ", 2, 1, col)
    for s in (1, -1):
        d.plot([2.6, 14.6], [s * 16.35] * 2, color=tape, lw=3)
    d.text(BACK + 7, 0, "micro entier", ha="center", va="center", fontsize=9)
    a.text(0, -19, "micro DJI", ha="center", fontsize=9)
    note(d, "face mince\n1,4 mm", (BACK + DEPTH + 0.7, 5), (27, 9))
    note(d, "ruban,\ntour complet", (13, 16.4), (24, 21))
    for ax, x in ((a, (21, -21)), (b, (-21, 21)), (d, (-6, 32))):  # a : vu de l'avant, boutons a droite
        ax.set_xlim(*x); ax.set_aspect("equal"); ax.axis("off")
    a.set_ylim(-38, 25); b.set_ylim(-38, 25); d.set_ylim(-27.5, 27.5)
    fig.tight_layout(); fig.savefig(HERE.parent / "docs" / "img" / "v3-capuchon-essai.png")


if __name__ == "__main__":
    fit() if sys.argv[-1] == "fit" else (export(), figure())
