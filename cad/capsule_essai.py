# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright 2026 Clement Barberousse
"""Essais contre la saturation du micro (22 dec. 2026) : baisser la pression juste devant lui, voir acoustics/capsule.py.

capuchon : idee de Clement. Il coiffe le haut du boitier DJI a la place de la bonnette, la ou sont les dix trous du micro
           (manuel DJI v1.0, p. 5 et 10), et y enferme 1 cm3 d'air sous un toit mince. Ni la mousse ni l'aimant ne changent.
           Deux epaisseurs de toit : 0.6 mm (un trou dans la poignee) et 1.0 mm (deux trous).
etrier   : autre idee de Clement. Un U qui passe sous le micro et se clipse des deux cotes sur le capuchon : c'est lui, et
           non le ruban, qui arrache le micro a son aimant. Imprime a plat, ses bras tirent dans le sens des couches.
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
MIC_W, MIC_H, MIC_T = v0.MIC_SIZE  # 28.58 (boutons compris) x 28.04 x 13.52
# releves sur le dessin de face du manuel, a 0.5 mm pres : arrondi des coins, corps sans les boutons, haut du premier bouton
MIC_R, BODY_W, BUTTON_TOP = 8.0, 27.4, 7.6

# capuchon : z = 0 au haut du micro, y vers l'avant de l'appareil
LAP, GAP_Y, HALF_X = 5.0, 0.2, 14.0  # recouvrement (le ruban doit tenir avant les boutons), jeux
POCKET_X, POCKET_Y, POCKET_H = 23.0, 12.0, 4.0  # fenetre du toit et hauteur d'air
CAP_WALL, CAP_EDGE = 1.6, 0.84  # paroi, bord bas aminci pour que le ruban passe la marche
ROOFS = {"06": (0.6, 1), "10": (1.0, 2)}  # epaisseur du toit, trous de reperage
GRIP_W, GRIP_D, GRIP_Z = 12.0, 10.0, (15.4, 23.4)  # bloc a pincer, au milieu de la bouche
CAP_HALF = POCKET_X / 2 + CAP_WALL + 2.0
LEDGE_X, LEDGE_Z = 13.4, 4.0  # epaulement ou les crochets de l'etrier s'appuient, au-dessus du ruban
STRAP_X, STRAP_T, STRAP_W, HOOK, HOOK_H = CAP_HALF + 0.2, 1.8, 8.0, 1.4, 2.2  # demi-largeur interieure, epaisseur, largeur, prise, hauteur

# boite
CAV_X, CAV_Z, CAV_R, DEPTH = 29.4, 28.9, 7.0, MIC_T + 0.8
WALL, BACK, FACE, SPLIT, BEVEL = 1.6, 1.6, 1.4, 7.0, 1.5


def plate(w, h, r, z0, z1):
    return cq.Workplane("XY", origin=(0, 0, z0)).rect(w, h).extrude(z1 - z0).edges("|Z").fillet(r)


def arch(half, r, top, bottom, depth):
    """Silhouette de face du boitier (haut arrondi), extrudee sur l'epaisseur."""
    return cq.Workplane("XZ").center(0, (top + bottom) / 2).rect(2 * half, top - bottom).extrude(depth / 2, both=True).edges("|Y and >Z").fillet(r)


def mic_body(top=0.0):
    b = arch(BODY_W / 2, MIC_R, top, top - MIC_H, MIC_T).edges("|Y and <Z").fillet(MIC_R)
    x = BODY_W / 2
    return b.union(cq.Workplane("XY").box(MIC_W - BODY_W, 5, 13, centered=(False, True, False)).translate((x, 0, top - BUTTON_TOP - 13)))


def cap(t, marks):
    hy, wx = MIC_T / 2 + GAP_Y, 2 * CAP_HALF
    wy, top = 2 * (hy + CAP_WALL), POCKET_H + t
    skirt_x = 2 * (HALF_X - 0.4)  # largeur interieure au bas de la jupe
    low = cq.Sketch().rect(skirt_x + 2 * CAP_EDGE, 2 * hy + 2 * CAP_EDGE).vertices().fillet(2.0)
    high = cq.Sketch().rect(wx, wy).vertices().fillet(2.4)
    body = cq.Workplane("XY", origin=(0, 0, -LAP)).placeSketch(low, high.moved(cq.Location(cq.Vector(0, 0, LAP - 2)))).loft()
    body = body.union(cq.Workplane("XY", origin=(0, 0, -2)).placeSketch(high).extrude(top + 2))
    # interieur : silhouette du micro, puis la poche d'air ; pans a 45 degres devant et derriere, qui servent de butee
    inner = plate(skirt_x, 2 * hy, 1.2, -LAP - 1, 0.25).intersect(arch(HALF_X, MIC_R, 0.25, -40, 40))
    step = hy - POCKET_Y / 2
    ramp = cq.Workplane("YZ").polyline([(-hy, -2.2), (hy, -2.2), (hy, 0), (POCKET_Y / 2, step), (POCKET_Y / 2, POCKET_H), (-POCKET_Y / 2, POCKET_H), (-POCKET_Y / 2, step), (-hy, 0)]).close().extrude(POCKET_X / 2, both=True)
    body = body.cut(inner).cut(ramp)
    for s in (1, -1):
        body = body.cut(cq.Workplane("XY").box(10, 40, 10, centered=(False, True, False)).translate((LEDGE_X if s > 0 else -LEDGE_X - 10, 0, LEDGE_Z)))
    # poignee en arche : elle prend sur les murs des bouts, jamais sur le toit mince
    xo, xi, (g0, g1) = LEDGE_X, POCKET_X / 2 + 0.2, GRIP_Z
    legs = cq.Workplane("XZ").polyline([(-xo, top - 1), (-xo, top), (-GRIP_W / 2, g0 + 0.6), (-GRIP_W / 2, g1), (GRIP_W / 2, g1), (GRIP_W / 2, g0 + 0.6), (xo, top), (xo, top - 1),
                                        (xi, top - 1), (xi, top), (3.5, g0 - 1), (-3.5, g0 - 1), (-xi, top), (-xi, top - 1)]).close().extrude(GRIP_D / 2, both=True)
    for i in range(marks):
        legs = legs.cut(cq.Workplane("XZ").center((i - (marks - 1) / 2) * 5.0, (g0 + g1) / 2).circle(1.25).extrude(20, both=True))
    return body.union(legs)


def strap():
    """Etrier : crochets a dessous plat, entree en pente ; le bas de la jupe, evase, ecarte les bras au montage."""
    xi, xo, z0, z1 = STRAP_X, STRAP_X + STRAP_T, -MIC_H - 0.1, LEDGE_Z + 0.8  # 0.8 : le capuchon peut rester un peu haut (arrondis du DJI releves sur dessin)
    right = [(xo, z0 - STRAP_T), (xo, z1 + HOOK_H), (xi, z1 + HOOK_H), (xi - HOOK, z1 + HOOK_H - HOOK), (xi - HOOK, z1), (xi, z1), (xi, z0)]
    return cq.Workplane("XZ").polyline(right + [(-x, z) for x, z in reversed(right)]).close().extrude(STRAP_W / 2, both=True).edges("|Y and <Z").fillet(2.0)


def shell(floor, height):
    """Coque de la boite, a plat, ouverture vers le haut ; pan a 45 degres au bord du fond (bossages de vis de l'appareil)."""
    s = plate(CAV_X + 2 * WALL, CAV_Z + 2 * WALL, CAV_R + WALL, 0, floor + height).faces("<Z").edges().chamfer(BEVEL if floor == FACE else 0.6)
    return s.cut(plate(CAV_X, CAV_Z, CAV_R, floor, floor + height + 1))


def parts():
    return {f"capuchon-{n}": cap(*v).translate((0, 0, LAP)) for n, v in ROOFS.items()} | {"etrier": strap().rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 0, STRAP_W / 2)), "boite-dos": shell(BACK, SPLIT), "boite-face": shell(FACE, DEPTH - SPLIT)}


def closed_box():
    face = shell(FACE, DEPTH - SPLIT).rotate((0, 0, 0), (1, 0, 0), 180).translate((0, 0, BACK + DEPTH + FACE))
    return shell(BACK, SPLIT), face


def volume(w):
    return sum(s.Volume() for s in w.solids().vals())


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
        assert volume(strap().intersect(c.union(mic))) < 0.01, n  # l'etrier ferme ne force nulle part, boutons compris
        # tire de 1.2 mm vers le haut, le capuchon porte bien sur les deux crochets
        m["prise_des_crochets_mm3"] = round(volume(c.translate((0, 0, 1.2)).intersect(strap())), 1)
        assert m["prise_des_crochets_mm3"] > 5, m
    # chaque bras est une poutre encastree au fond : effort pour l'ecarter de la prise, et traction qui le ferait lacher
    ei, arm = 3.0e9 * STRAP_W * STRAP_T ** 3 / 12 * 1e-12, (MIC_H + LEDGE_Z) / 1000
    m["etrier"] = {"ecartement_N_par_bras": round(3 * ei * (HOOK - 0.2) / 1000 / arm ** 3, 1), "deformation_pct": round(150 * STRAP_T * (HOOK - 0.2) / (arm * 1000) ** 2, 2),
                   "traction_avant_decrochage_N": round(2 * 2 * ei * (HOOK - 0.2) / arm ** 2 / (HOOK / 2 + STRAP_T / 2))}
    hull = cq.Workplane("XY").box(60, 60, LAP + POCKET_H, centered=(True, True, False)).translate((0, 0, -LAP))
    solid = cap(*ROOFS["06"]).union(mic)
    # poche : l'air enferme au-dessus du micro, jeux de la jupe compris (bouchee en bas par le ruban)
    inside = arch(HALF_X, MIC_R, 0.25, -40, MIC_T + 2 * GAP_Y).union(cq.Workplane("XY").box(POCKET_X, POCKET_Y, POCKET_H + 2, centered=(True, True, False)).translate((0, 0, -2)))
    m["poche_du_capuchon_cm3"] = round(volume(inside.intersect(hull).cut(solid)) / 1000, 2)
    assert 0.9 < m["poche_du_capuchon_cm3"] < 1.7, m
    back, face = closed_box()
    in_box = mic_body().translate((-(MIC_W - BODY_W) / 2, 0, MIC_H / 2)).rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 0, BACK + 0.1 + MIC_T / 2))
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
    lift = STRAP_T + 0.1 - g.MIC_CLEARANCE + 0.05  # l'etrier pose sur les nervures : le micro monte d'autant
    mic = mic_body(g.MIC_Z0 + MIC_H + lift).translate((g.MIC_XC, y_disc + MIC_T / 2, 0))
    box = closed_box()[0].union(closed_box()[1]).rotate((0, 0, 0), (1, 0, 0), -90).translate((g.MIC_XC, y_disc, g.MIC_Z0 - g.MIC_CLEARANCE + 0.2 + CAV_Z / 2 + WALL))
    items = {f"capuchon-{n}": cap(*v).union(strap()).translate((g.MIC_XC, y_disc + MIC_T / 2, g.MIC_Z0 + MIC_H + lift)) for n, v in ROOFS.items()} | {"boite": box}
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
            assert r["doigts_contre_le_rigide_mm3"] < 0.05 and min(d["disque"], d["plaque"]) > 2.0, (name, r)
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
    m = mic_body().translate((-(MIC_W - BODY_W) / 2, 0, MIC_H / 2)).rotate((0, 0, 0), (1, 0, 0), 90).translate((0, 0, BACK + 0.1 + MIC_T / 2))
    for q, col in ((back, dark), (face, blue), (m, grey)):
        cut(d, q, "YZ", 2, 1, col)
    for s in (1, -1):
        d.plot([2.6, 14.6], [s * 16.35] * 2, color=tape, lw=3)
    d.text(BACK + 7, 0, "micro entier", ha="center", va="center", fontsize=9)
    a.text(0, -19, "micro DJI", ha="center", fontsize=9)
    note(d, "face mince\n1,4 mm", (BACK + DEPTH + 0.7, 5), (27, 9))
    note(d, "ruban,\ntour complet", (13, 16.4), (24, 21))
    for ax, x in ((a, (-21, 21)), (b, (-21, 21)), (d, (-6, 32))):
        ax.set_xlim(*x); ax.set_aspect("equal"); ax.axis("off")
    a.set_ylim(-38, 25); b.set_ylim(-38, 25); d.set_ylim(-27.5, 27.5)
    fig.tight_layout(); fig.savefig(HERE.parent / "docs" / "img" / "v3-capuchon-essai.png")


if __name__ == "__main__":
    fit() if sys.argv[-1] == "fit" else (export(), figure())
