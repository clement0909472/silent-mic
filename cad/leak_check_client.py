# SPDX-License-Identifier: CERN-OHL-S-2.0
# Copyright 2026 Clement Barberousse
"""Controle d'etancheite de la variante client du galet v3 (coque fermee, event a deux tours), sur les STL a imprimer.

Memes voxels de 0.25 mm et memes outils que cad/leak_check.py, avec les reperes de cette variante : l'air de la
chambre ne doit rejoindre l'exterieur que par l'entree du second tour (ou le trou de l'amortisseur), les deux tours
l'un apres l'autre, puis la sortie unique. Un bouchon d'essai a midi dans chaque tour prouve qu'aucun raccourci ne
les contourne. La conductivite du trajet principal (trou de l'amortisseur bouche) est comparee a celle que suppose
le design v3-galet-client d'acoustics/params.json.

    cad/guarded.sh -m 6 -t 900 .venv/bin/python cad/leak_check_client.py
"""

import json

import numpy as np
from scipy import ndimage

import leak_check as lc

OUT = lc.HERE / "out" / "v3-galet-client"
Z_END = -55.0  # dos de la coque, pose sur le plateau
DAMP, TOP2 = 12, 13  # reperes d'air en plus de ceux de leak_check : trou de l'amortisseur, bouchon d'essai du second tour
# cad/silent_mic_v3_galet.py, variante client : tours a 3.15 mm de la peau, 5 mm de large ; cloison jusqu'a 10.8 (11.4 en bas)
TOUR1, TOUR2 = (-20.2, -5.2), (-36.8, -21.8)
P, X, Y = lc.P, lc.XX, lc.YY


def parts():
    stem = OUT / "silent-mic-v3-galet"
    collar = lc.load(f"{stem}-assise-col.stl")
    collar[:, :, 2] += lc.load(OUT / "web" / "assise-col.stl")[:, :, 2].min() - collar[:, :, 2].min()
    return {lc.FRONT: lc.load(f"{stem}-front.stl"), lc.REAR: lc.load(f"{stem}-rear.stl") + np.array([0, 0, Z_END]),
            lc.COLLAR: collar, lc.GASKET: lc.load(OUT / "web" / "gasket.stl")}


def add_marks(mat, axes):
    for k, c in enumerate(lc.ZC):
        air, band = mat[k] == 0, lambda d0, d1: lc.band(axes, k, d0, d1)
        if -32.5 < c < -19.0:  # debouche de la goulotte de sortie
            mat[k][air & band(-1.2, 1.0) & (Y < 0.6) & (X > -30) & (X < -2)] = lc.SLOTS
        if TOUR2[0] - 0.3 < c < -25.0:  # entree du second tour, dans la cloison, a 7 h 30
            mat[k][air & band(9.3, 10.2) & (X < -17) & (Y < 0.5)] = lc.INLET
        if TOUR1[0] < c < -14.3:  # trou de l'amortisseur, dans la cloison du premier tour
            mat[k][air & band(9.0, 10.3) & (X > 4) & (X < 12) & (Y < 0)] = DAMP
        for (z0, z1), d1, pid in ((TOUR1, 8.9, lc.TOP), (TOUR2, 9.3, TOP2)):  # bouchons d'essai a midi
            if z0 - 0.4 < c < z1 + 0.6:
                mat[k][air & band(2.4, d1) & (Y > 0) & (np.abs(X) < 1.5)] = pid


def flood(mat, thick, closed):
    lut = np.zeros(16, bool)
    lut[[0] + [i for i in (lc.MOUTH, lc.SLOTS, lc.INLET, lc.TOP, DAMP, TOP2) if i not in closed]] = True
    return ndimage.label(lut[mat] & ~thick)[0]


def run():
    lc.parts = parts
    mat, thick, axes = lc.voxelize()
    lc.add_plugs(mat, axes, marks=False)
    add_marks(mat, axes)
    chamber, outside = lc.at(0, 10, 0), (0, 0, 0)
    assert mat[chamber] == 0 and mat[outside] == 0 and not thick[chamber] and not thick[outside]
    linked = lambda closed, m=mat, t=thick: bool((lab := flood(m, t, closed))[chamber] == lab[outside])
    M, S, I, T1 = lc.MOUTH, lc.SLOTS, lc.INLET, lc.TOP
    res = {"pas_mm": P,
           "tel_que_dessine_la_chambre_rejoint_l_exterieur": linked({M}),
           "sortie_bouchee_chambre_etanche": not linked({M, S}),
           "entree_et_trou_bouches_chambre_etanche": not linked({M, I, DAMP}),
           "entree_bouchee_le_trou_de_l_amortisseur_debouche": linked({M, I}),
           "trou_bouche_l_entree_debouche": linked({M, DAMP}),
           # tout passe par le premier tour ; trou bouche, tout passe aussi par le second
           "premier_tour_bouche_a_midi_chambre_etanche": not linked({M, T1}),
           "second_tour_et_trou_bouches_chambre_etanche": not linked({M, TOP2, DAMP}),
           # sans epaissir la matiere : un jeu de montage de plus de 0.25 mm entre deux pieces serait un chemin
           "premier_tour_bouche_parois_non_epaissies_chambre_etanche": not linked({M, T1}, t=np.zeros_like(thick))}
    # temoin : un trou de 1 mm2 perce dans la paroi de la chambre (cote 12 h, sous le second tour), sortie bouchee
    k = lc.at(0, 0, -44.0)[0]
    hole = np.zeros_like(thick)
    for kk in range(k - 2, k + 2):
        hole[kk] = lc.band(axes, kk, -0.6, 9.0) & (Y > 0) & (np.abs(X) < 0.5)
    res["temoin_trou_1mm2_detecte"] = linked({M, S}, np.where(hole & (mat == lc.REAR), 0, mat).astype(np.uint8), thick & ~hole)
    del hole

    # trajet principal : trou de l'amortisseur plein, comme derriere sa mousse
    main = np.where(mat == DAMP, lc.REAR, mat).astype(np.uint8)
    lab = flood(main, thick, {M, S, I})
    mid = lambda zz: lc.at(0, axes[lc.at(0, 0, zz)[0]][1] - 5.65, zz)  # milieu d'un tour, a midi
    duct = mid(-12.0)
    assert mat[duct] == T1 and mat[mid(-29.0)] == TOP2 and lab[duct] == lab[mid(-29.0)], "les deux tours ne communiquent pas"
    vol = lambda p: float((lab == lab[p]).sum() * P ** 3 / 1000)
    res["volume_chambre_cm3"] = round(vol(chamber), 1)
    res["volume_conduit_cm3"] = round(vol(duct), 2)

    # sections, sur la matiere echantillonnee au centre des voxels (non epaissie)
    air0 = (mat == 0) | (mat >= lc.SLOTS)
    stations = [round(0.3 + 0.3 * i, 1) for i in range(8)]  # dans la paroi exterieure, de la peau vers le conduit
    slot = {d: 0.0 for d in stations}
    cols = np.abs(lc.XC) < 0.5
    sec = {lc.TOP: 0.0, TOP2: 0.0}
    for k, c in enumerate(lc.ZC):
        if -32.5 < c < -19.0:
            side = air0[k] & (Y < 0.6) & (X > -30) & (X < -2)
            for d in stations:
                slot[d] += float((side & lc.band(axes, k, d, d + 0.3)).sum()) * P ** 3 / 0.3
        for pid in sec:
            sec[pid] += float((mat[k] == pid)[:, cols].sum()) * P ** 3 / (cols.sum() * P)
    res["sortie_section_dans_la_paroi_mm2"] = {str(d): round(v, 1) for d, v in slot.items()}
    res["sortie_section_droite_min_mm2"] = round(min(slot.values()) * lc.OUTLET_COS, 1)
    res["entree_surface_mm2"] = round(float((mat == I).sum() * P ** 3 / 0.9), 1)
    res["trou_amortisseur_surface_mm2"] = round(float((mat == DAMP).sum() * P ** 3 / 1.3), 1)
    res["conduit_section_mm2"] = {"premier_tour": round(sec[lc.TOP], 1), "second_tour": round(sec[TOP2], 1)}

    # demontage, comme leak_check : rien de ce qui reste ne passe au-dessus de la matiere du capot et de son col
    moving, stay = (mat == lc.FRONT) | (mat == lc.COLLAR), mat == lc.REAR
    low = np.where(moving.any(0), moving.argmax(0), lc.NZ)
    top = np.where(stay.any(0), lc.NZ - 1 - stay[::-1].argmax(0), -1)
    for name, z in (("mic", 0.0), ("bonnette", 20.0)):
        tri = lc.load(OUT / "web" / f"{name}.stl")
        top = np.maximum(top, np.where(lc.raster(lc.layer_segments(tri, z)), np.searchsorted(lc.ZC, tri[:, :, 2].max()), -1))
    res["demontage_capot_surface_accrochee_mm2"] = round(float((top > low).sum()) * P * P, 2)

    k3d, n = lc.vent_conductivity(main, lab, chamber, duct, outside, z=(TOUR2[0] - 1.0, -3.0))
    k1d, v1d = lc.model_conductivity("v3-galet-client")
    helmholtz = lambda k, v: round(float(343.2 / (2 * np.pi) * np.sqrt(k * 1e-3 / (v * 1e-6))), 1)
    res["event_conductivite_mm"] = {"pieces_imprimees": round(k3d, 4), "modele_1d": round(float(k1d), 4),
                                    "rapport": round(float(k3d / k1d), 3), "inconnues": n}
    res["volume_chambre_modele_1d_cm3"] = v1d
    res["event_longueur_equivalente_mm"] = round(res["conduit_section_mm2"]["premier_tour"] / k3d, 1)
    res["resonance_helmholtz_hz"] = {"pieces_imprimees": helmholtz(k3d, res["volume_chambre_cm3"]), "modele_1d": helmholtz(k1d, v1d)}
    return res


def main():
    res = run()
    (OUT / "leak-check.json").write_text(json.dumps(res, indent=2, ensure_ascii=False) + "\n")
    print(json.dumps(res, indent=2, ensure_ascii=False))
    want = {k: True for k in res if isinstance(res[k], bool)}
    bad = [k for k in want if not res[k]]
    if res["demontage_capot_surface_accrochee_mm2"] > 0.5:
        bad.append("capot avant accroche : il ne se retire pas droit")
    if not 0.95 <= res["event_conductivite_mm"]["rapport"] <= 1.05:
        bad.append("masse acoustique de l'event : le modele 1D ne decrit pas les pieces imprimees")
    if not 0.94 <= res["volume_chambre_cm3"] / res["volume_chambre_modele_1d_cm3"] <= 1.06:
        bad.append("volume de la chambre : le modele 1D ne decrit pas les pieces imprimees")
    s = res["conduit_section_mm2"]
    if res["sortie_section_droite_min_mm2"] < 66 or res["entree_surface_mm2"] < 62 or res["trou_amortisseur_surface_mm2"] < 12 \
            or not all(63 <= v <= 71 for v in s.values()):
        bad.append("sections")
    if bad:
        raise SystemExit("ECHEC : " + ", ".join(bad))


if __name__ == "__main__":
    main()
