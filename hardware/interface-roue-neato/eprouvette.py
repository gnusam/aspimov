# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Eprouvette de calibrage des jeux LEGO, imprimee comme le palier (pied sur le plateau).

    blender --background --python hardware/interface-roue-neato/eprouvette.py

Bloc de 6 x 2 tenons, 12 mm de haut, avec :

    dessous   6 trous de goujon borgnes, verticaux a l'impression, a fond
              conique comme ceux du pied du palier, du plus serre au plus
              large depuis le coin chanfreine : jeu de 0,15 a 0,65 mm au
              diametre (4,95 a 5,45 mm), un par colonne, sur le rang du chanfrein
    dessus    12 tenons en trois carres de 2 x 2, pour une brique 2 x 2 :
              4,70, 4,80 et 4,90 mm de diametre depuis le coin chanfreine

On retient le trou ou un goujon 2780 entre a la main et tient, et le carre
de tenons qui tient une brique 2 x 2 comme une brique LEGO ; les valeurs vont
dans palier.P (jeu_goujon_vertical, tenon_d).
"""
import os
import sys

import bpy
import bmesh

ici = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, ici)
import palier as pal   # noqa: E402  memes primitives et memes trous que le palier

T = pal.T
JEUX = (0.15, 0.25, 0.35, 0.45, 0.55, 0.65)
TENONS = (4.70, 4.80, 4.90)
L, LARG, H = 6 * T, 2 * T, 12.0


def construire():
    pal.vider_scene()
    pla = pal.materiau("Imprime", (0.95, 0.45, 0.08, 1.0))
    outil = pal.materiau("Outil", (1, 0, 1, 1))
    bloc = pal.objet("Eprouvette", pal.bm_boite(L, LARG, H, (L / 2, LARG / 2, H / 2)), pla)
    # chanfrein sur l'arete verticale du coin x = 0, y = 0 : repere du plus serre
    bm = bmesh.new()
    tri = [(-1, -1), (2.5, -1), (-1, 2.5)]
    bas = [bm.verts.new((x, y, -1)) for x, y in tri]
    dessus = [bm.verts.new((x, y, H + 1)) for x, y in tri]
    bm.faces.new(bas[::-1])
    bm.faces.new(dessus)
    for i in range(3):
        j = (i + 1) % 3
        bm.faces.new((bas[i], bas[j], dessus[j], dessus[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    pal.booleen(bloc, pal.objet("Chanfrein", bm, outil, False), "DIFFERENCE")
    # trous verticaux, un jeu par colonne, rang y = 4
    bm = bmesh.new()
    haut = pal.P["haut_impression"]
    for i, jeu in enumerate(JEUX):
        pal.P["jeu_goujon_vertical"] = jeu
        pal.bm_trou((T / 2 + i * T, T / 2, 0.0), (0, 0, 1), pal.P["trou_prof"], bm, lamage=False, haut=haut)
    pal.booleen(bloc, pal.objet("Trous", bm, outil, False), "DIFFERENCE")
    # tenons : trois carres de 2 x 2
    bm = bmesh.new()
    h = pal.P["tenon_h"] + 0.3
    for g, d in enumerate(TENONS):
        for i in range(2):
            for j in range(2):
                x, y = T / 2 + (2 * g + i) * T, T / 2 + j * T
                pal.bm_cylindre(d / 2, h, (x, y, H + pal.P["tenon_h"] - h / 2), "Z", 48, bm)
    pal.booleen(bloc, pal.objet("Tenons", bm, pla, False), "UNION")
    return bloc


def main():
    bloc = construire()
    for x in bpy.context.scene.objects:
        x.select_set(x == bloc)
    bpy.context.view_layer.objects.active = bloc
    sortie = os.path.join(ici, "eprouvette.stl")
    bpy.ops.wm.stl_export(filepath=sortie, export_selected_objects=True, apply_modifiers=True)
    print("eprouvette :", sortie)
    print("trous (depuis le chanfrein) :", ", ".join(f"{pal.GOUJON_D + j:.2f}" for j in JEUX))
    print("tenons (depuis le chanfrein, par carre de 2 x 2) :", ", ".join(f"{d:.2f}" for d in TENONS))


if __name__ == "__main__":
    main()
