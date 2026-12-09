# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Cotes relevees du module de roue Neato et volumes approches.

Source unique pour les deux scripts Blender du depot :

    hardware/interface-roue-neato/palier.py   la piece imprimee
    hardware/maquette-lego/maquette.py        la plateforme entiere

Repere du module : X vers l'avant du robot, Y vers l'exterieur (le cote de
la roue et du moteur), Z vers le haut, origine sur l'axe de pivot au milieu
du tube. Les distances en Y sont donnees depuis le bout du tube cote roue,
comme sur `cotes-module.svg`.

Les volumes sont approches : ils servent aux degagements et a la lecture
d'ensemble, pas a reproduire la forme du carter.
"""

import math

import bmesh
from mathutils import Vector

# Cotes relevees les 2026-09-22 sur le module, numeros du schema cotes-module
MOD = {
    "axe_d": 4.0,               # 8  axe acier de pivot
    "axe_l": 61.0,
    "tube_l": 33.0,             # 9  tube : 1,8 + 30 de support + 1
    "tube_d": 9.7,              # 7
    "bras_l": 88.0,             # 1  axe de pivot -> axe de roue
    "roue_d": 75.0,             # 2
    "roue_y": (24.0, 37.7),     # 12, 13
    "carter_y": (37.7, 59.7),   # 14
    "carter_r": 12.0,           # 18 axe -> carter, en arriere
    "levier_r": 44.0,           # 3  axe -> trou du ressort
    "levier_angle": 82.3,       # 1, 3, 4 : avec la ligne pivot -> roue, vers l'avant et le bas
    "levier_y": (34.0, 42.7),   # 10, 11
    "ressort_trou_d": 2.0,      # 5
    "ressort_tube_d": 4.5,      # 5
    "butee_r": 28.0,            # 6  axe -> pointe de la butee (sortie des fils)
    "butee_angle": 48.6,        # 3, 6, 20 : entre le levier et la butee
    "butee_y": (0.0, 11.0),     # 21
    "moteur_d": 38.5,           # 22
    "moteur_l": 33.0,           # 15
    "moteur_r": 30.0,           # 23 axe de pivot -> axe du moteur
    "moteur_roue": 64.0,        # 24 axe du moteur -> axe de roue
    "moteur_depasse": 11.5,     # 19
    "arbre_d": 8.0,             # 26 arbre de sortie, double meplat
    "arbre_meplat": 7.0,
    "crampons": 24,
    "crampon_h": 4.0,
    "masse": 260.0,             # g, estimation du module complet
}


# ---------------------------------------------------------------------------
# Primitives bmesh, autonomes pour que la bibliotheque n'importe rien du depot
# ---------------------------------------------------------------------------

def bm_boite(sx, sy, sz, centre=(0, 0, 0), bm=None):
    bm = bm or bmesh.new()
    r = bmesh.ops.create_cube(bm, size=1.0)
    for v in r["verts"]:
        v.co = Vector((v.co.x * sx + centre[0], v.co.y * sy + centre[1], v.co.z * sz + centre[2]))
    return bm


def bm_cylindre(r, h, centre=(0, 0, 0), axe="Z", segments=48, bm=None):
    bm = bm or bmesh.new()
    res = bmesh.ops.create_cone(bm, cap_ends=True, segments=segments, radius1=r, radius2=r, depth=h)
    for v in res["verts"]:
        x, y, z = v.co
        if axe == "X":
            x, y, z = z, y, x
        elif axe == "Y":
            x, y, z = x, z, y
        v.co = Vector((x + centre[0], y + centre[1], z + centre[2]))
    # permuter deux axes est une symetrie : sans ce recalcul, le cylindre est
    # retourne et les booleens le traitent comme un vide
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def bm_prisme_y(profil_xz, y0, y1, bm=None):
    bm = bm or bmesh.new()
    bas = [bm.verts.new((x, y0, z)) for x, z in profil_xz]
    haut = [bm.verts.new((x, y1, z)) for x, z in profil_xz]
    bm.faces.new(bas[::-1])
    bm.faces.new(haut)
    n = len(profil_xz)
    for i in range(n):
        j = (i + 1) % n
        bm.faces.new((bas[i], bas[j], haut[j], haut[i]))
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


def enveloppe(cercles, pas=12):
    """Silhouette convexe autour d'une liste de cercles (x, z, rayon)."""
    pts = sorted({(round(x + r * math.cos(math.radians(t)), 3),
                   round(z + r * math.sin(math.radians(t)), 3))
                  for x, z, r in cercles for t in range(0, 360, pas)})

    def demi(points):
        pile = []
        for p in points:
            while len(pile) >= 2:
                (ax, az), (bx, bz) = pile[-2], pile[-1]
                if (bx - ax) * (p[1] - az) - (bz - az) * (p[0] - ax) <= 0:
                    pile.pop()
                else:
                    break
            pile.append(p)
        return pile

    return demi(pts)[:-1] + demi(pts[::-1])[:-1]


# ---------------------------------------------------------------------------
# Geometrie du module
# ---------------------------------------------------------------------------

def angle_moteur():
    """Angle entre la ligne pivot -> roue et la ligne pivot -> axe du moteur."""
    a, b, c = MOD["moteur_r"], MOD["bras_l"], MOD["moteur_roue"]
    return math.acos((a * a + b * b - c * c) / (2 * a * b))


def reperes(bras_angle):
    """Points remarquables du module, bras a bras_angle degres sous l'horizontale."""
    a = math.radians(180 + bras_angle)
    roue = (MOD["bras_l"] * math.cos(a), MOD["bras_l"] * math.sin(a))
    am = angle_moteur()
    moteur = (MOD["moteur_r"] * math.cos(a + am), MOD["moteur_r"] * math.sin(a + am))
    b = a + math.radians(MOD["levier_angle"])
    ressort = (MOD["levier_r"] * math.cos(b), MOD["levier_r"] * math.sin(b))
    c = b + math.radians(MOD["butee_angle"])
    butee = (MOD["butee_r"] * math.cos(c), MOD["butee_r"] * math.sin(c))
    return {"bras": a, "roue": roue, "moteur": moteur, "levier": b, "ressort": ressort,
            "butee_angle": c, "butee": butee}


def bande(d0, d1):
    """Etendue en Y d'une zone donnee en distances depuis le bout du tube cote roue."""
    demi = MOD["tube_l"] / 2
    return demi - d1, demi - d0


def silhouettes(bras_angle):
    """Pieces du module voisines du pivot : [(nom, cercles, (y0, y1), matiere)].

    Chaque piece est l'extrusion selon Y de l'enveloppe convexe de ses cercles
    (x, z, rayon). La maquette en tire les volumes, le palier son degagement :
    il balaie ces cercles sur toute la course du bras.
    """
    R = reperes(bras_angle)
    xr, zr = R["roue"]
    xm, zm = R["moteur"]
    demi = MOD["tube_l"] / 2
    ym = demi + MOD["moteur_depasse"]
    xn = (MOD["carter_r"] + 9.0) * math.cos(R["bras"])
    zn = (MOD["carter_r"] + 9.0) * math.sin(R["bras"])

    def rayon(r, angle, ep):
        return (r * math.cos(angle), r * math.sin(angle), ep)

    return [
        # Carter d'engrenages : il part en arriere du pivot, a la distance relevee
        ("Carter", [(xn, zn, 9.0), (xr, zr, 31.0)], bande(*MOD["carter_y"]), "module"),
        # Corps central : relie le tube au moyeu, entre le tube et la roue
        ("Corps", [(0, 0, 9.0), (xr, zr, 14.0)], bande(MOD["tube_l"], MOD["roue_y"][0]), "module"),
        # Bloc moteur : son flasque reste dans la largeur du tube, seul le moteur deborde
        ("Flasque moteur", [(0, 0, 10.0), (xm, zm, MOD["moteur_d"] / 2 + 1.5)], bande(0.0, MOD["tube_l"]),
         "module"),
        ("Moteur", [(xm, zm, MOD["moteur_d"] / 2)], (ym - MOD["moteur_l"], ym), "moteur"),
        ("Tube de pivot", [(0, 0, MOD["tube_d"] / 2)], (-demi, demi), "module"),
        # Levier du ressort, cote carter. Sa racine n'entoure PAS l'axe : une
        # racine supposee autour de l'axe a creuse, a l'essai du 2026-10-05, une
        # poche ou le tube glissait de 10 mm. La flasque doit guider le bout du tube :
        # le bras est pris a partir de 11 mm de l'axe (suppose), au-dela du tube.
        ("Levier du ressort", [rayon(11.0, R["levier"], 4.0), rayon(MOD["levier_r"], R["levier"], 4.0)],
         bande(*MOD["levier_y"]), "module"),
        ("Boucle du ressort", [(*R["ressort"], MOD["ressort_tube_d"] / 2)], bande(*MOD["levier_y"]), "module"),
        # Butee de descente, cote roue, qui porte aussi la sortie des fils
        ("Butee", [rayon(6.0, R["butee_angle"], 4.5), rayon(MOD["butee_r"], R["butee_angle"], 4.5)],
         bande(*MOD["butee_y"]), "module"),
    ]


def volumes(bras_angle, axe_y=0.0):
    """Volumes du module : [(nom, bmesh, matiere)].

    matiere vaut 'module', 'gomme', 'moteur' ou 'acier' ; a chaque script de
    la traduire dans sa propre palette.
    """
    R = reperes(bras_angle)
    xr, zr = R["roue"]
    out = []

    for nom, cercles, (y0, y1), matiere in silhouettes(bras_angle):
        if len(cercles) == 1:
            x, z, r = cercles[0]
            bm = bm_cylindre(r, abs(y1 - y0), (x, (y0 + y1) / 2, z), "Y")
        else:
            bm = bm_prisme_y(enveloppe(cercles), y0, y1)
        out.append((nom, bm, matiere))

    # Roue : jante et bande a crampons
    y0, y1 = bande(*MOD["roue_y"])
    rj = MOD["roue_d"] / 2 - MOD["crampon_h"]
    out.append(("Jante", bm_cylindre(rj, y1 - y0, (xr, (y0 + y1) / 2, zr), "Y", 48), "module"))
    bm = bmesh.new()
    n = MOD["crampons"]
    for i in range(n):
        t = 2 * math.pi * i / n
        rc = rj + MOD["crampon_h"] / 2
        bm_prisme_y(enveloppe([(xr + rc * math.cos(t), zr + rc * math.sin(t), MOD["crampon_h"])], 30),
                    y0 + 1, y1 - 1, bm)
    out.append(("Crampons", bm, "gomme"))

    # Arbre de sortie, 8 mm a double meplat : il pourra porter une roue imprimee
    r_, m_ = MOD["arbre_d"] / 2, MOD["arbre_meplat"] / 2
    profil = [(xr + r_ * math.cos(math.radians(t)),
               zr + max(-m_, min(m_, r_ * math.sin(math.radians(t))))) for t in range(0, 360, 10)]
    out.append(("Arbre de roue", bm_prisme_y(profil, y0 - 6, y1 + 2), "acier"))

    # Axe acier, qui glisse dans le tube
    out.append(("Axe acier", bm_cylindre(MOD["axe_d"] / 2, MOD["axe_l"], (0, axe_y, 0), "Y"), "acier"))
    return out


def encombrement():
    """Etendue en Y du module, du carter au bout du moteur, en mm."""
    return bande(MOD["carter_y"][1], 0.0)[0], MOD["tube_l"] / 2 + MOD["moteur_depasse"]
