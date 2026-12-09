# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Maquette LEGO v0 de la plateforme aspimov, generee dans Blender.

Le script est la source ; le fichier .blend et les rendus s'en deduisent.

    blender --background --python hardware/maquette-lego/maquette.py
    blender --background --python hardware/maquette-lego/maquette.py -- --bras 45

Unites : 1 unite Blender = 1 mm. Repere : X vers l'avant, Y vers la gauche,
Z vers le haut, origine au sol a l'aplomb du centre du chassis.

Tout ce qui est structure se positionne en tenons (8 mm) et en hauteurs
LEGO, pour que chaque cote se lise, se note et se reproduise sur la vraie
maquette. Code couleur :

    gris      ossature LEGO (geometrie seulement, aucun effort)
    orange    pieces imprimees, PETG (tout ce qui porte un effort)
    sombre    composants reels, cotes a relever sur les pieces
    bleu      volumes reserves (bac, brosse)
"""

import importlib
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

HARDWARE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HARDWARE)
sys.path.insert(0, os.path.join(HARDWARE, "interface-roue-neato"))
import lib_module_neato as mod   # noqa: E402  cotes relevees du module de roue
import palier as pal             # noqa: E402  cotes du palier imprime
# une fenetre Blender ouverte garde sinon les versions deja importees
importlib.reload(mod)
importlib.reload(pal)

# ---------------------------------------------------------------------------
# Grille LEGO
# ---------------------------------------------------------------------------

T = 8.0      # pas des tenons
PL = 3.2     # hauteur d'une plaque
BR = 9.6     # hauteur d'une brique
POUTRE_H = 8.0
POUTRE_E = 7.2
TENON_D = 4.8
TENON_H = 1.7


def t(n):
    """n tenons en mm."""
    return n * T


# ---------------------------------------------------------------------------
# Parametres. Tout ce que la maquette doit faire varier est ici.
# ---------------------------------------------------------------------------

P = {
    # Ossature, en tenons. Le chassis fait 40 x 32 tenons hors modules
    # imprimes avant et arriere.
    "demi_largeur": 18,            # Y = +-18 tenons = +-144 mm : les modules sont larges
    "pont_avant": (14, 18),        # X de 112 a 144 mm : les modules occupent le reste
    "epine_avant": 14,             # l'epine centrale va jusqu'a 14 tenons, entre les modules
    "pont_arriere": (-15, -5),     # X de -120 a -40 mm
    "epine_demi_largeur": 7,       # epine centrale, |Y| <= 56 mm
    "garde_nominale": 30.0,        # dessous de l'ossature au sol, bras a l'angle nominal
    "pont_haut_briques": 5,        # hauteur des colonnes du pont superieur
    "pont_haut": (-20, 6),         # X du pont superieur, en tenons

    # Modules de roue Neato sur bras tires (D6, D7). Cotes : lib_module_neato
    "roue_d": mod.MOD["roue_d"],   # 75 mm, roue du module
    "bras_l": mod.MOD["bras_l"],   # 88 mm, axe de pivot -> axe de roue
    "bras_angle": 30.0,            # degres sous l'horizontale, 10 = bas, 50 = haut
    "bras_angle_nominal": 30.0,
    "pivot": (9.75, 81.5),         # pivot : X en tenons, Z en mm au nominal
    "module_y": 110.0,             # axe du tube du module, depuis l'axe du robot

    # Appuis passifs (question 1 et 2 de PROTOTYPAGE.md)
    "appui_av_d": 25.0,            # billes porteuses
    "appui_av_pos": (128.0, 105.0),
    "appui_ar_d": 50.0,            # roulettes folles, gros diametre
    "appui_ar_pos": (-148.0, 100.0),

    # Modules imprimes
    "tablier_fin": (176.0, 50.0),  # X, Z du bord avant du tablier
    "rampe_fin": (-176.0, 62.0),   # X, Z du bord arriere de la rampe

    # Batterie 6S4P, cellules couchees selon X : 6 de large, 2 couches, 2 de long
    "cellule_d": 18.5,
    "cellule_l": 65.0,
    "pack": (6, 2, 2),

    # Lidar Neato XV : cotes approximatives, A RELEVER sur la piece
    "lidar_x": -70.0,
    "lidar_socle": (100.0, 76.0, 20.0),
    "lidar_tourelle_d": 70.0,
    "lidar_tourelle_h": 30.0,
    "lidar_plan": 15.0,            # hauteur du plan de balayage dans la tourelle

    # Perception avant
    "camera_mat_briques": 6,
    "camera_inclinaison": 15.0,
    "tof_inclinaison": 35.0,

    # Masse cible utilisee dans les calculs de D7
    "masse_cible": 5000.0,
}


def lire_arguments():
    argv = sys.argv[sys.argv.index("--") + 1:] if "--" in sys.argv else []
    for i, a in enumerate(argv):
        if a == "--bras":
            P["bras_angle"] = float(argv[i + 1])
        if a == "--roue":
            P["roue_d"] = float(argv[i + 1])


# ---------------------------------------------------------------------------
# Scene
# ---------------------------------------------------------------------------

def vider_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for c in list(bpy.data.collections):
        bpy.data.collections.remove(c)
    for blocs in (bpy.data.meshes, bpy.data.materials, bpy.data.curves, bpy.data.cameras, bpy.data.lights,
                  bpy.data.actions):
        for b in list(blocs):
            blocs.remove(b)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    s.unit_settings.scale_length = 0.001
    s.unit_settings.length_unit = "MILLIMETERS"


COLL = {}


def collection(nom):
    if nom not in COLL:
        c = bpy.data.collections.new(nom)
        bpy.context.scene.collection.children.link(c)
        COLL[nom] = c
    return COLL[nom]


MAT = {}


def materiau(nom, rgba):
    if nom in MAT:
        return MAT[nom]
    m = bpy.data.materials.new(nom)
    m.diffuse_color = rgba
    try:
        bsdf = m.node_tree.nodes.get("Principled BSDF")
        bsdf.inputs["Base Color"].default_value = rgba
        bsdf.inputs["Alpha"].default_value = rgba[3]
    except Exception:
        pass
    if rgba[3] < 1.0:
        try:
            m.surface_render_method = "BLENDED"
        except Exception:
            pass
    MAT[nom] = m
    return m


def couleurs():
    materiau("LEGO gris", (0.63, 0.65, 0.67, 1.0))
    materiau("LEGO gris fonce", (0.35, 0.37, 0.40, 1.0))
    materiau("LEGO trou", (0.08, 0.08, 0.09, 1.0))
    materiau("Imprime PETG", (0.95, 0.45, 0.08, 1.0))
    materiau("Composant", (0.13, 0.14, 0.16, 1.0))
    materiau("Pneu TPU", (0.05, 0.05, 0.05, 1.0))
    materiau("Moteur", (0.72, 0.72, 0.75, 1.0))
    materiau("Batterie", (0.10, 0.45, 0.25, 1.0))
    materiau("Carte", (0.05, 0.30, 0.15, 1.0))
    materiau("Capteur", (0.60, 0.10, 0.45, 1.0))
    materiau("Reserve", (0.20, 0.45, 0.95, 0.25))
    materiau("Plan lidar", (0.95, 0.15, 0.15, 0.07))
    materiau("Sol", (0.88, 0.87, 0.84, 0.12))         # transparent : on voit le dessous du robot
    materiau("Centre de gravite", (0.90, 0.05, 0.05, 1.0))
    materiau("Etiquette", (0.02, 0.02, 0.02, 1.0))


# ---------------------------------------------------------------------------
# Primitives. Tout est construit par bmesh, sans bpy.ops, pour rester rapide.
# ---------------------------------------------------------------------------

OBJETS = []   # (objet, masse en g, collection)
MODULE = []   # pieces des modules de roue, qui tournent autour de leur pivot


def objet(nom, bm, mat, coll, masse=0.0, loc=(0, 0, 0), rot=(0, 0, 0)):
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(MAT[mat])
    o = bpy.data.objects.new(nom, me)
    o.location = loc
    o.rotation_euler = rot
    collection(coll).objects.link(o)
    OBJETS.append((o, masse, coll))
    return o


def bm_boite(sx, sy, sz, centre=(0, 0, 0), bm=None):
    bm = bm or bmesh.new()
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r["verts"]:
        v.co = Vector((v.co.x * sx + centre[0], v.co.y * sy + centre[1], v.co.z * sz + centre[2]))
    return bm


def bm_cylindre(r, h, centre=(0, 0, 0), axe="Z", segments=32, bm=None):
    """Cylindre de rayon r, hauteur h, centre donne, axe X, Y ou Z."""
    bm = bm or bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=r, radius2=r, depth=h)
    for v in res["verts"]:
        x, y, z = v.co
        if axe == "X":
            x, y, z = z, y, x
        elif axe == "Y":
            x, y, z = x, z, y
        v.co = Vector((x + centre[0], y + centre[1], z + centre[2]))
    return bm


def bm_prisme_y(profil_xz, y0, y1, bm=None):
    """Profil (X, Z) extrude selon Y."""
    bm = bm or bmesh.new()
    bas = [bm.verts.new((x, y0, z)) for x, z in profil_xz]
    haut = [bm.verts.new((x, y1, z)) for x, z in profil_xz]
    bm.faces.new(bas[::-1])
    bm.faces.new(haut)
    n = len(profil_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bas[i], bas[j], haut[j], haut[i]))
    return bm


def boite(nom, taille, centre, mat, coll, masse=0.0):
    return objet(nom, bm_boite(*taille, centre=centre), mat, coll, masse)


def cylindre(nom, r, h, centre, axe, mat, coll, masse=0.0, segments=32):
    return objet(nom, bm_cylindre(r, h, centre, axe, segments), mat, coll, masse)


def etiquette(texte, pos, coll="Etiquettes", taille=7.0):
    cu = bpy.data.curves.new(texte, type="FONT")
    cu.body = texte
    cu.size = taille
    cu.align_x = "CENTER"
    o = bpy.data.objects.new("Etiquette " + texte, cu)
    o.location = pos
    o.data.materials.append(MAT["Etiquette"])
    collection(coll).objects.link(o)
    return o


# ---------------------------------------------------------------------------
# Ossature LEGO
# ---------------------------------------------------------------------------

NOMENCLATURE = {}


def compter(piece, n=1):
    NOMENCLATURE[piece] = NOMENCLATURE.get(piece, 0) + n


POUTRES_STD = (15, 13, 12, 11, 9, 7, 5, 3, 2)
LARGEURS_PLAQUE = (6, 4, 2, 1)
LONGUEURS_PLAQUE = (16, 14, 12, 10, 8, 6, 4, 3, 2, 1)


def decouper(n, tailles):
    """Decoupe n en tailles standard, en evitant de laisser un reste de 1
    quand une autre taille le permet."""
    out = []
    while n > 0:
        choix = [s for s in tailles if s <= n and (n - s != 1 or s == 1)] or [s for s in tailles if s <= n]
        out.append(choix[0])
        n -= choix[0]
    return out


def poutre(nom, x0, y0, z0, n, axe, masse_trou=0.9):
    """Poutre Technic de n trous. (x0, y0) est le centre du premier trou,
    z0 le dessous de la poutre. axe = 'X' ou 'Y' : direction de la poutre."""
    bm = bmesh.new()
    zc = z0 + POUTRE_H / 2
    if axe == "X":
        bm_boite(t(n), POUTRE_E, POUTRE_H, (x0 + t(n - 1) / 2, y0, zc), bm)
    else:
        bm_boite(POUTRE_E, t(n), POUTRE_H, (x0, y0 + t(n - 1) / 2, zc), bm)
    objet(nom, bm, "LEGO gris fonce", "Chassis LEGO", n * masse_trou)
    # Trous : disques sombres affleurants sur les deux faces
    trous = bmesh.new()
    for i in range(n):
        if axe == "X":
            bm_cylindre(2.4, POUTRE_E + 0.2, (x0 + t(i), y0, zc), "Y", 12, trous)
        else:
            bm_cylindre(2.4, POUTRE_E + 0.2, (x0, y0 + t(i), zc), "X", 12, trous)
    objet(nom + " trous", trous, "LEGO trou", "Chassis LEGO")
    compter(f"poutre Technic {n} trous")


def poutre_plat(nom, x0, y0, z0, n, axe):
    """Poutre Technic posee a plat : trous verticaux, au pas de 8 mm.

    C'est la piece sur laquelle se goupille la semelle d'un palier imprime.
    (x0, y0) est le centre du premier trou, z0 le dessous de la poutre.
    """
    bm = bmesh.new()
    zc = z0 + POUTRE_E / 2
    if axe == "X":
        bm_boite(t(n), POUTRE_H, POUTRE_E, (x0 + t(n - 1) / 2, y0, zc), bm)
    else:
        bm_boite(POUTRE_H, t(n), POUTRE_E, (x0, y0 + t(n - 1) / 2, zc), bm)
    objet(nom, bm, "LEGO gris fonce", "Chassis LEGO", n * 0.9)
    trous = bmesh.new()
    for i in range(n):
        cx = (x0 + t(i), y0) if axe == "X" else (x0, y0 + t(i))
        bm_cylindre(2.4, POUTRE_E + 0.2, (cx[0], cx[1], zc), "Z", 12, trous)
    objet(nom + " trous", trous, "LEGO trou", "Chassis LEGO")
    compter(f"poutre Technic {n} trous")


def poutres_ligne(nom, x0, y0, z0, n, axe):
    pos = 0
    for k, s in enumerate(decouper(n, POUTRES_STD)):
        if axe == "X":
            poutre(f"{nom} {k}", x0 + t(pos), y0, z0, s, axe)
        else:
            poutre(f"{nom} {k}", x0, y0 + t(pos), z0, s, axe)
        pos += s


def pont_plaques(nom, tx0, tx1, ty0, ty1, z0, trous=()):
    """Couvre le rectangle [tx0, tx1] x [ty0, ty1] (en tenons) de plaques
    standard, avec tenons. z0 = dessous des plaques. trous = rectangles en
    tenons laisses libres (passage d'un appui, par exemple)."""
    bm = bmesh.new()
    tenons = bmesh.new()
    n_plaques = 0
    x = tx0
    for w in decouper(tx1 - tx0, LARGEURS_PLAQUE):
        y = ty0
        for l in decouper(ty1 - ty0, LONGUEURS_PLAQUE):
            libre = [(i, j) for i in range(x, x + w) for j in range(y, y + l)
                     if not any(a <= i < b and c <= j < d for a, b, c, d in trous)]
            if len(libre) == w * l:
                bm_boite(t(w) - 0.2, t(l) - 0.2, PL, (t(x + w / 2), t(y + l / 2), z0 + PL / 2), bm)
                compter(f"plaque {min(w, l)}x{max(w, l)}")
                n_plaques += w * l
            else:
                for i, j in libre:
                    bm_boite(t(1) - 0.2, t(1) - 0.2, PL, (t(i + 0.5), t(j + 0.5), z0 + PL / 2), bm)
                    compter("plaque 1x1")
                    n_plaques += 1
            for i, j in libre:
                bm_cylindre(TENON_D / 2, TENON_H, (t(i + 0.5), t(j + 0.5), z0 + PL + TENON_H / 2), "Z", 10, tenons)
            y += l
        x += w
    objet(nom, bm, "LEGO gris", "Chassis LEGO", n_plaques * 0.35)
    objet(nom + " tenons", tenons, "LEGO gris", "Chassis LEGO")


def colonne(nom, tx, ty, z0, n_briques):
    """Colonne de briques 2x2 centree sur (tx, ty) en tenons."""
    h = n_briques * BR
    boite(nom, (t(2) - 0.2, t(2) - 0.2, h), (t(tx), t(ty), z0 + h / 2), "LEGO gris", "Chassis LEGO", n_briques * 4.5)
    compter("brique 2x2", n_briques)


# ---------------------------------------------------------------------------
# Construction
# ---------------------------------------------------------------------------

def construire():
    dl = P["demi_largeur"]
    ep = P["epine_demi_largeur"]
    fa0, fa1 = P["pont_avant"]
    ar0, ar1 = P["pont_arriere"]

    # Hauteur de caisse : les bras fixent la garde. Au nominal, dessous de
    # l'ossature a garde_nominale ; ailleurs, elle suit l'angle des bras.
    L = P["bras_l"]
    r = P["roue_d"] / 2
    piv_x = t(P["pivot"][0])
    piv_dz_nom = P["pivot"][1] - P["garde_nominale"]          # pivot au-dessus du dessous d'ossature
    a = math.radians(P["bras_angle"])
    # la roue touche le sol : z_axe = r ; pivot = axe + L sin a
    piv_z = r + L * math.sin(a)
    z0 = piv_z - piv_dz_nom                                   # dessous de l'ossature
    roue_x = piv_x - L * math.cos(a)

    z_poutre = z0
    z_pont = z0 + POUTRE_H
    z_pont_dessus = z_pont + PL
    z_haut = z_pont_dessus + P["pont_haut_briques"] * BR
    z_haut_dessus = z_haut + PL

    H = {"z0": z0, "z_haut": z_haut, "z_pont_dessus": z_pont_dessus, "z_haut_dessus": z_haut_dessus,
         "roue_x": roue_x, "piv_z": piv_z}

    # --- Ossature basse : cadres de poutres sous chaque pont -------------
    yb = t(dl) - T / 2          # axe des poutres de bord
    for nom, (a0, a1) in (("avant", (fa0, fa1)), ("arriere", (ar0, ar1))):
        poutres_ligne(f"Poutre {nom} gauche", t(a0) + T / 2, yb, z_poutre, a1 - a0, "X")
        poutres_ligne(f"Poutre {nom} droite", t(a0) + T / 2, -yb, z_poutre, a1 - a0, "X")
        for xb in (t(a0) + T / 2, t(a1) - T / 2):
            poutres_ligne(f"Traverse {nom} {int(xb)}", xb, -yb + T, z_poutre, 2 * dl - 2, "Y")
    # Epine : deux poutres qui relient les ponts par-dessus les baies moteur
    ye = t(ep) - T / 2
    ea = P["epine_avant"]
    for s in (1, -1):
        poutres_ligne(f"Epine {'gauche' if s > 0 else 'droite'}", t(ar1) + T * 1.5, s * ye, z_poutre,
                      ea - ar1 - 2, "X")

    # --- Ponts de plaques ---------------------------------------------------
    pont_plaques("Pont avant", fa0, fa1, -dl, dl, z_pont)
    pont_plaques("Pont arriere", ar0, ar1, -dl, dl, z_pont)
    # L'epine passe entre les deux modules et porte le pont avant
    pont_plaques("Epine", ar1, P["epine_avant"], -ep, ep, z_pont)

    # --- Pont superieur sur colonnes ---------------------------------------
    h0, h1 = P["pont_haut"]
    nb = P["pont_haut_briques"]
    for tx, ty in ((-14.5, 16.5), (-14.5, -16.5), (-6.5, 16.5), (-6.5, -16.5), (5.5, 5.5), (5.5, -5.5)):
        colonne(f"Colonne {tx} {ty}", tx, ty, z_pont_dessus, nb)
    pont_plaques("Pont superieur", h0, h1, -dl, dl, z_haut)

    # --- Module avant imprime : tablier incline et pare-chocs --------------
    xa = t(fa1)
    tx_, tz_ = P["tablier_fin"]
    profil = [(xa, z0), (tx_, z0 + (tz_ - P["garde_nominale"])), (tx_ + 2, z_pont_dessus + 40),
              (xa, z_pont_dessus + 40)]
    objet("Module avant (tablier + pare-chocs)", bm_prisme_y(profil, -t(dl), t(dl)),
          "Imprime PETG", "Pieces imprimees", 260)

    # --- Module arriere imprime : rampe de franchissement et nacelles -------
    xr = t(ar0)
    rx, rz = P["rampe_fin"]
    rz_rel = z0 + (rz - P["garde_nominale"])
    profil = [(xr, z0), (xr, z_pont_dessus), (rx, rz_rel + 10), (rx, rz_rel)]
    objet("Module arriere (rampe)", bm_prisme_y(profil, -t(dl), t(dl)),
          "Imprime PETG", "Pieces imprimees", 220)

    # --- Modules de roue Neato, paliers imprimes et leur traverse -----------
    # Le palier est un bloc imprime sur la grille Technic : il tient l'axe de
    # 4 x 61 mm, pose sur le pont par son pied, et ses flancs et son dessus en
    # escalier recoivent des goujons pour les renforts. Une traverse imprimee
    # relie les deux paliers. Ses cotes viennent de son propre script.
    y_mod = P["module_y"]
    C = pal.cotes()
    hauteur_pied = pal.P["hauteur_pied"]              # axe -> dessous du pied
    z_pied = piv_z - hauteur_pied                     # dessus des poutres du pied
    H["z_pied"] = z_pied
    axe_y = C["y_axe"]                                # l'axe glisse, il est decale
    palette = {"module": "Composant", "gomme": "Pneu TPU", "moteur": "Moteur", "acier": "Moteur"}
    stl = os.path.join(HARDWARE, "interface-roue-neato", "palier-gauche.stl")
    for s_, cote in ((1, "gauche"), (-1, "droit")):
        # Chaque piece du module a son origine sur l'axe de pivot : elle tourne
        # autour de lui pour l'animation et le controle de course
        for nom, bm, matiere in mod.volumes(P["bras_angle"], axe_y):
            for v in bm.verts:
                v.co = Vector((v.co.x, s_ * v.co.y, v.co.z))
            masse = mod.MOD["masse"] if nom == "Carter" else 0.0
            MODULE.append(objet(f"{nom} {cote}", bm, palette[matiere], "Composants", masse,
                                loc=(piv_x, s_ * y_mod, piv_z)))
        # Le palier vient de son propre script, tel qu'il sera imprime
        if os.path.exists(stl):
            bpy.ops.wm.stl_import(filepath=stl)
            o = bpy.context.selected_objects[0]
            o.name = f"Palier {cote}"
            o.data.materials.append(MAT["Imprime PETG"])
            o.location = (piv_x, s_ * y_mod, piv_z - hauteur_pied)
            o.scale = (1, s_, 1)
            for c in list(o.users_collection):
                c.objects.unlink(o)
            collection("Pieces imprimees").objects.link(o)
            OBJETS.append((o, 45.0, "Pieces imprimees"))
        # Couronne de poutres a plat sous le pied, sur le pourtour de sa grille :
        # elle pose sur le pont et cale la piece. Cote droit, le miroir inverse
        # le sens des poutres selon Y.
        for k, (x0, y0, n, sens) in enumerate(C["couronne"]):
            if sens == "Y" and s_ < 0:
                y0 = y0 + (n - 1) * T
            poutre_plat(f"Poutre pied {cote} {k}", piv_x + x0, s_ * (y_mod + y0), z_pied - POUTRE_E, n, sens)
    # Traverse imprimee : elle relie les deux pieds, entre leurs faces interieures
    boite("Traverse d'essieu", (24, 2 * (y_mod + C["y"][0]) - 0.2, 10),
          (piv_x + 46, 0, z_pied + 5), "Imprime PETG", "Pieces imprimees", 90)

    # --- Appuis passifs --------------------------------------------------
    # Rigides, solidaires de l'ossature : dessines au sol pour la garde
    # nominale, ils suivent la caisse quand l'angle des bras change.
    dz = z0 - P["garde_nominale"]
    H["appuis_dz"] = dz
    ax, ay = P["appui_av_pos"]
    d = P["appui_av_d"]
    for s in (1, -1):
        cylindre(f"Bille porteuse avant {s:+d}", d / 2, d, (ax, s * ay, dz + d / 2), "Z", "Moteur", "Composants", 25,
                 segments=24)
        cylindre(f"Boitier bille avant {s:+d}", d / 2 + 4, z0 - dz - d * 0.8,
                 (ax, s * ay, dz + (z0 - dz + d * 0.8) / 2), "Z", "Imprime PETG", "Pieces imprimees", 6)
    ax, ay = P["appui_ar_pos"]
    d = P["appui_ar_d"]
    for s in (1, -1):
        cylindre(f"Roulette folle arriere {s:+d}", d / 2, 18, (ax, s * ay, dz + d / 2), "Y", "Pneu TPU",
                 "Composants", 35)
        boite(f"Chape roulette arriere {s:+d}", (d * 0.7, 26, 8), (ax, s * ay, dz + d + 2), "Imprime PETG",
              "Pieces imprimees", 10)

    # --- Batterie 6S4P, directement au-dessus de la ligne des roues --------
    nl, nc, nx = P["pack"]
    cd, cl = P["cellule_d"], P["cellule_l"]
    pack = bmesh.new()
    for i in range(nl):
        for k in range(nc):
            for j in range(nx):
                bm_cylindre(cd / 2 - 0.2, cl - 1, ((j - (nx - 1) / 2) * cl, (i - (nl - 1) / 2) * cd,
                                                   z_pont_dessus + cd / 2 + k * cd), "X", 16, pack)
    objet("Batterie 6S4P", pack, "Batterie", "Composants", nl * nc * nx * 46)
    boite("BMS", (50, 40, 10), (-92, -40, z_pont_dessus + 5), "Carte", "Composants", 40)

    # --- Aspiration : bac et turbine, volume reserve pour l'etape 9 --------
    boite("Bac a poussiere (reserve)", (64, 118, 60), (110, 0, z_pont_dessus + 30), "Reserve", "Volumes reserves",
          120)
    boite("Turbine Delta (a mesurer)", (50, 48, 40), (125, 78, z_pont_dessus + 20), "Composant", "Composants",
          180)
    boite("Brosse et bouche (reserve)", (40, 200, z0 - 4), (128, 0, 2 + (z0 - 4) / 2), "Reserve",
          "Volumes reserves")

    # --- Electronique ------------------------------------------------------
    boite("Tiroir ESP32 mouvement", (50, 64, 22), (-92, 30, z_pont_dessus + 11), "Carte", "Composants", 60)
    boite("Waveshare ESP32-P4", (90, 65, 16), (-2, 0, z_haut_dessus + 8), "Carte", "Composants", 60)

    # --- Lidar sur le pont superieur -------------------------------------
    lx = P["lidar_x"]
    sx, sy, sz = P["lidar_socle"]
    z_adapt = z_haut + PL
    boite("Adaptateur lidar", (sx + 10, sy + 14, 4), (lx, 0, z_adapt + 2), "Imprime PETG", "Pieces imprimees", 25)
    z_socle = z_adapt + 4
    boite("Lidar Neato - socle", (sx, sy, sz), (lx, 0, z_socle + sz / 2), "Composant", "Composants", 120)
    td, th = P["lidar_tourelle_d"], P["lidar_tourelle_h"]
    tour_x = lx + sx / 2 - td / 2
    cylindre("Lidar Neato - tourelle", td / 2, th, (tour_x, 0, z_socle + sz + th / 2), "Z", "Composant",
             "Composants", 80, segments=48)
    z_scan = z_socle + sz + P["lidar_plan"]
    H["z_scan"] = z_scan
    H["tour_x"] = tour_x
    disque = bm_cylindre(230, 0.5, (tour_x, 0, z_scan), "Z", 96)
    objet("Plan de balayage lidar", disque, "Plan lidar", "Reperes")

    # --- Perception avant : camera sur mat, matrice ToF, ToF de vide --------
    nm = P["camera_mat_briques"]
    colonne("Mat camera", 17, 0, z_pont_dessus, nm)
    z_cam = z_pont_dessus + nm * BR + 8
    ci = math.radians(P["camera_inclinaison"])
    boite("Support camera", (14, 32, 16), (t(17), 0, z_cam - 2), "Imprime PETG", "Pieces imprimees", 6)
    objet("Camera OV5647", bm_boite(10, 25, 24), "Capteur", "Composants", 8,
          loc=(t(17) + 10, 0, z_cam), rot=(0, ci, 0))
    ti = math.radians(P["tof_inclinaison"])
    z_tof = z_pont_dessus + 40
    boite("Support ToF", (16, 32, 6), (t(P["pont_avant"][1]) + 14, 0, z_tof + 3), "Imprime PETG",
          "Pieces imprimees", 4)
    objet("Matrice ToF VL53L5CX", bm_boite(5, 25, 20), "Capteur", "Composants", 5,
          loc=(t(P["pont_avant"][1]) + 16, 0, z_tof + 14), rot=(0, ti, 0))
    for y in (-90, 0, 90):
        boite(f"ToF vide avant {y}", (13, 20, 3), (t(P["pont_avant"][1]) - 8, y, z0 - 1.5), "Capteur",
              "Composants", 3)
    boite("ToF vide arriere", (13, 20, 3), (t(P["pont_arriere"][0]) + 8, 0, z0 - 1.5), "Capteur", "Composants", 3)

    # --- Sol ---------------------------------------------------------------
    sol = bm_boite(900, 900, 1, (0, 0, -0.5))
    objet("Sol", sol, "Sol", "Reperes").hide_select = True   # un clic par en dessous traverse le sol

    return H


# ---------------------------------------------------------------------------
# Controles : centre de gravite, lest, occultations du lidar
# ---------------------------------------------------------------------------

def centre_objet(o):
    bb = [o.matrix_world @ Vector(c) for c in o.bound_box]
    return sum(bb, Vector()) / 8.0, bb


def controles(H):
    lignes = []
    m_tot = 0.0
    g = Vector()
    for o, m, _ in OBJETS:
        if m <= 0:
            continue
        c, _ = centre_objet(o)
        m_tot += m
        g += c * m
    g /= m_tot
    cg = bmesh.new()
    bmesh.ops.create_uvsphere(cg, u_segments=16, v_segments=8, radius=6)
    objet("Centre de gravite", cg, "Centre de gravite", "Reperes", loc=g)

    lest = P["masse_cible"] - m_tot
    lignes.append(f"angle des bras          {P['bras_angle']:.0f} deg")
    lignes.append(f"garde sous l'ossature   {H['z0']:.1f} mm")
    lignes.append(f"axe des roues           X = {H['roue_x']:.1f} mm")
    lignes.append(f"masse estimee           {m_tot / 1000:.2f} kg")
    lignes.append(f"lest pour 5 kg          {max(lest, 0) / 1000:.2f} kg, a poser bas au-dessus de la ligne des roues")
    lignes.append(f"centre de gravite       X = {g.x:.1f}  Y = {g.y:.1f}  Z = {g.z:.1f} mm")
    lignes.append(f"  ecart a l'axe roues   {g.x - H['roue_x']:+.1f} mm (negatif = en arriere)")
    dz = H["appuis_dz"]
    if abs(dz) < 0.5:
        etat = "au sol"
    elif dz > 0:
        etat = f"DECOLLES de {dz:.1f} mm : seules les roues portent, la caisse bascule"
    else:
        etat = f"ENFONCES de {-dz:.1f} mm : les appuis portent, les roues se delestent"
    lignes.append(f"appuis passifs          {etat}")
    lignes.append(f"plan de balayage lidar  Z = {H['z_scan']:.1f} mm")

    genants = []
    for o, _, coll in OBJETS:
        if o.name.startswith("Lidar") or coll in ("Reperes",) or o.name.startswith("Adaptateur lidar"):
            continue
        _, bb = centre_objet(o)
        zmax = max(v.z for v in bb)
        if zmax > H["z_scan"] - 5:
            genants.append(f"{o.name} (sommet {zmax:.1f})")
    lignes.append("occultation du lidar    " + (", ".join(genants) if genants else "aucune, marge 5 mm"))

    # Paliers contre le reste de la maquette, hors poutres sur lesquelles ils posent
    bpy.context.view_layer.update()
    dg = bpy.context.evaluated_depsgraph_get()
    for p in [o for o, _, _ in OBJETS if o.name.startswith("Palier")]:
        bp = bvh_monde(p, dg)
        gene = [o.name for o, _, coll in OBJETS
                if o.type == "MESH" and coll != "Reperes" and not o.name.startswith(("Palier", "Poutre pied"))
                and bp.overlap(bvh_monde(o, dg))]
        lignes.append(f"{p.name.lower():24s}" + (", ".join(gene) if gene else "aucune interference"))
    return lignes


def bvh_monde(o, dg):
    """Arbre de collision de l'objet evalue, en coordonnees du monde."""
    oe = o.evaluated_get(dg)
    me = oe.to_mesh()
    m = o.matrix_world
    arbre = BVHTree.FromPolygons([m @ v.co for v in me.vertices], [tuple(f.vertices) for f in me.polygons])
    oe.to_mesh_clear()
    return arbre


def boite_monde(o):
    _, bb = centre_objet(o)
    return (Vector([min(v[i] for v in bb) for i in range(3)]), Vector([max(v[i] for v in bb) for i in range(3)]))


def se_recouvrent(a, b):
    return all(a[0][i] <= b[1][i] and b[0][i] <= a[1][i] for i in range(3))


# ---------------------------------------------------------------------------
# Course des modules de roue : controle et animation
# ---------------------------------------------------------------------------

def tourner(angle):
    """Met les modules au bras donne, caisse fixe.

    Un bras qui descend tourne en sens direct dans le plan XZ, soit une
    rotation negative autour de Y.
    """
    for o in MODULE:
        o.rotation_euler[1] = -math.radians(angle - P["bras_angle"])
    bpy.context.view_layer.update()


def touches(fixes, dg):
    """[(objet fixe, piece du module)] en contact dans la position courante."""
    out = []
    for m in MODULE:
        bm_, boite = bvh_monde(m, dg), boite_monde(m)
        out += [(o, m) for o, bo, bb in fixes if se_recouvrent(boite, bb) and bm_.overlap(bo)]
    return out


def course(H):
    """Ce que touchent les modules, de la butee haute a la butee de descente.

    Sur sol plat, la roue est en butee haute : le poids du robot la plaque
    contre elle et fixe la hauteur de caisse, comme sur tout aspirateur
    robot. Elle ne fait que descendre, dans un creux ou quand on souleve le
    robot, jusqu'a la butee de descente. La butee haute est au bras nominal.
    La caisse reste fixe et le module tourne autour de son pivot ; le sol est
    exclu, la roue le traverse.
    """
    dg = bpy.context.evaluated_depsgraph_get()
    fixes = [(o, bvh_monde(o, dg), boite_monde(o)) for o, _, coll in OBJETS
             if o.type == "MESH" and o not in MODULE and coll != "Reperes"]
    a_min = P["bras_angle"]

    # Au-dessus de la butee haute : ce que la roue toucherait si la butee cedait
    au_dessus = None
    for k in range(1, 21):
        tourner(a_min - k)
        t = touches(fixes, dg)
        if t:
            au_dessus = (k, sorted({o.name for o, _ in t}))
            break

    # Appui de la butee sur son palier : le bout de la descente
    appui = None
    butee = next((o for o in MODULE if o.name == "Butee gauche"), None)
    palier = next((o for o in OBJETS if o[0].name == "Palier gauche"), (None,))[0]
    if butee and palier:
        bp = bvh_monde(palier, dg)
        a0 = pal.P["bras_angle"] + pal.P["descente_max"] - 1.0
        for k in range(60):
            tourner(a0 + k * 0.25)
            if bp.overlap(bvh_monde(butee, dg)):
                appui = a0 + k * 0.25
                break
    a_max = appui if appui is not None else pal.P["bras_angle"] + pal.P["descente_max"]
    H["appui"] = a_max

    contacts = {}
    n = int(math.ceil((a_max - 0.25 - a_min) / 2.5))
    for i in range(n + 1):
        a = a_min + (a_max - 0.25 - a_min) * i / n
        tourner(a)
        for o, m in touches(fixes, dg):
            c = contacts.setdefault(o.name, [a, a, set()])
            c[0], c[1] = min(c[0], a), max(c[1], a)
            c[2].add(m.name)
    tourner(P["bras_angle"])

    lignes = [f"course des roues        butee haute {a_min:.0f} deg, butee de descente {a_max:.2f} deg, caisse fixe"
              + ("" if appui is not None else " (butee jamais en appui)")]
    if not contacts:
        lignes.append("  aucun contact")
    for nom, (a0, a1, pieces) in sorted(contacts.items(), key=lambda c: c[1][0]):
        lignes.append(f"  {nom} : {', '.join(sorted(pieces))}, de {a0:.1f} a {a1:.1f} deg")
    lignes.append("au-dessus de la butee   " + (f"contact a {au_dessus[0]} deg plus haut : {', '.join(au_dessus[1])}"
                                               if au_dessus else "rien a moins de 20 deg"))
    return lignes


def animer(H):
    """Animation du debattement : de la butee haute a la butee de descente, puis retour.

    Les reperes de la ligne de temps portent l'angle du bras.
    """
    a0, a_max = P["bras_angle"], H["appui"]
    cles = [(1, a0, "butee haute"), (60, a_max, "butee de descente"), (75, a_max, None), (120, a0, None)]
    for o in MODULE:
        for f, a, _ in cles:
            o.rotation_euler[1] = -math.radians(a - a0)
            o.keyframe_insert("rotation_euler", index=1, frame=f)
    s = bpy.context.scene
    s.frame_start, s.frame_end = 1, 120
    s.timeline_markers.clear()
    for f, a, nom in cles:
        if nom:
            s.timeline_markers.new(f"{nom} {a:.1f} deg", frame=f)
    s.frame_set(1)


# ---------------------------------------------------------------------------
# Vues et rendus
# ---------------------------------------------------------------------------

def camera(nom, loc, cible, ortho=None):
    cam = bpy.data.cameras.new(nom)
    cam.clip_start = 1
    cam.clip_end = 20000
    if ortho:
        cam.type = "ORTHO"
        cam.ortho_scale = ortho
    else:
        cam.lens = 60
    o = bpy.data.objects.new(nom, cam)
    o.location = loc
    o.rotation_euler = (Vector(cible) - Vector(loc)).to_track_quat("-Z", "Y").to_euler()
    collection("Vues").objects.link(o)
    return o


def rendre(dossier, H):
    s = bpy.context.scene
    s.render.engine = "BLENDER_WORKBENCH"
    sh = s.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL"
    sh.show_object_outline = True
    sh.show_cavity = True
    sh.show_shadows = False
    s.render.resolution_x = 1600
    s.render.resolution_y = 1100
    s.render.film_transparent = False
    try:
        s.view_settings.view_transform = "Standard"
    except Exception:
        pass
    vues = {
        "iso": camera("Vue iso", (820, -700, 560), (0, 0, 60)),
        "iso-arriere": camera("Vue iso arriere", (-820, 700, 560), (0, 0, 60)),
        "cote": camera("Vue de cote", (0, -1000, 80), (0, 0, 80), ortho=440),
        "dessus": camera("Vue de dessus", (0, 0, 1000), (0, 0.01, 0), ortho=500),
    }
    vues["dessus-pont-bas"] = vues["dessus"]
    # Etage superieur : tout ce qui commence au niveau du pont superieur
    haut = [o for o, _, _ in OBJETS
            if min((o.matrix_world @ Vector(c)).z for c in o.bound_box) >= H["z_haut"] - 0.5]
    et_haut, et_bas = collection("Etiquettes haut"), collection("Etiquettes bas")
    os.makedirs(dossier, exist_ok=True)
    for nom, cam in vues.items():
        et_haut.hide_render = nom != "dessus"
        et_bas.hide_render = nom != "dessus-pont-bas"
        for o in haut:
            o.hide_render = nom == "dessus-pont-bas"
        s.camera = cam
        s.render.filepath = os.path.join(dossier, f"{nom}.png")
        bpy.ops.render.render(write_still=True)
    for o in haut:
        o.hide_render = False
    # Profil roue en butee de descente, pour montrer le debattement
    et_haut.hide_render = et_bas.hide_render = True
    s.frame_set(60)
    s.camera = vues["cote"]
    s.render.filepath = os.path.join(dossier, "cote-descente.png")
    bpy.ops.render.render(write_still=True)
    s.frame_set(1)
    s.camera = vues["iso"]


def etiquettes(H):
    z = H["z_haut_dessus"] + 60
    for texte, x, y in (("lidar", H["tour_x"], 0), ("P4", -2, 0), ("bac", 96, 0), ("turbine", 105, 100),
                        ("camera", 150, 30), ("roue", H["roue_x"], 150), ("roue", H["roue_x"], -150),
                        ("rampe", -165, 60), ("tablier", 165, -60)):
        etiquette(texte, (x, y - 4, z), "Etiquettes haut")
    for texte, x, y in (("bac", 96, 0), ("turbine", 105, 100), ("camera", 150, 30),
                        ("tiroir ESP32", -92, 30), ("BMS", -92, -40), ("batterie 6S4P", 0, 0),
                        ("moteur", H["roue_x"], 95), ("moteur", H["roue_x"], -95),
                        ("pivot", t(P["pivot"][0]) + 8, 112), ("pivot", t(P["pivot"][0]) + 8, -112),
                        ("rampe", -165, 60), ("tablier", 165, -60)):
        etiquette(texte, (x, y - 4, z), "Etiquettes bas")


# ---------------------------------------------------------------------------

def main():
    lire_arguments()
    vider_scene()
    couleurs()
    H = construire()
    etiquettes(H)
    rapport = controles(H)
    rapport += course(H)
    animer(H)

    # Sans interface : rendus et .blend. Dans une fenetre ouverte, la scene
    # se reconstruit seule, sans toucher a la vue en cours.
    if bpy.app.background:
        ici = os.path.dirname(os.path.abspath(__file__))
        rendre(os.path.join(ici, "rendus"), H)
        # Vue 3D ouverte sur la vue iso quand on ouvre le .blend
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ici, "maquette.blend"))
    else:
        for o in bpy.context.selected_objects:
            o.select_set(False)

    print("\n=== maquette aspimov v0 ===")
    for l in rapport:
        print(l)
    print("\n--- nomenclature LEGO ---")
    for k in sorted(NOMENCLATURE):
        print(f"{NOMENCLATURE[k]:4d}  {k}")


main()
