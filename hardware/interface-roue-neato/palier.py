# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Palier imprime entre un module de roue Neato et l'ossature LEGO.

Le script est la source ; les STL, le .blend et le rendu s'en deduisent.

    blender --background --python hardware/interface-roue-neato/palier.py

Le module de roue Neato pivote sur un axe acier de 4 mm x 61 mm. Le palier
tient les deux bouts de cet axe et se pose sur le pont LEGO par son pied.

Unites : 1 unite Blender = 1 mm. Repere local : X vers l'avant du robot,
Y vers l'exterieur (la roue), Z vers le haut, origine sur l'axe de pivot
au milieu du tube du module ; le dessous du pied est a Z = -hauteur_pied.

Le palier est un bloc cale sur la grille Technic du robot, au pas de 8 mm
dans les trois directions :

    dessus      en escalier, marches de 8 mm, tenons LEGO : on construit
                dessus comme sur une brique
    flancs      trous de goujon horizontaux, comme une poutre Technic :
                renforts par la tranche
    pied        trous de goujon verticaux, pose sur des poutres a plat
    interieur   evide par le balayage du module sur toute sa course ; le
                plafond du caisson entre les flasques est la face d'arret
                de la butee de descente

L'axe glisse dans le tube : alesage borgne cote centre du robot, debouchant
cote roue, ou un goujon Technic enfonce bouche la face et fait butee. Le
palier gauche est dessine tel quel, le droit en est le symetrique.
"""

import importlib
import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector
from mathutils.bvhtree import BVHTree

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lib_module_neato as mod   # noqa: E402  cotes relevees du module
importlib.reload(mod)            # une fenetre Blender ouverte garde l'ancienne version sinon

T = 8.0            # pas de la grille Technic
GOUJON_D = 4.8     # trou et goujon Technic
COLLERETTE_D = 6.2 # lamage de la collerette du goujon
COLLERETTE_H = 0.9
POUTRE_H = 8.0     # hauteur d'une poutre Technic
POUTRE_E = 7.2     # epaisseur d'une poutre Technic

# ---------------------------------------------------------------------------
# Parametres. Cotes relevees sur la piece, puis cotes a relever.
# ---------------------------------------------------------------------------

P = {
    # Cotes du module : lib_module_neato.MOD, source unique du depot.
    # L'axe glisse dans le tube : les butees axiales sont au palier.
    "axe_d": mod.MOD["axe_d"],
    "axe_l": mod.MOD["axe_l"],
    "module_largeur": mod.MOD["tube_l"],
    "levier_y": mod.MOD["levier_y"],
    "bras_l": mod.MOD["bras_l"],
    "bras_angle": 30.0,         # sous l'horizontale, au nominal (D7)
    "descente_max": 20.0,       # debattement vers le bas avant que la butee appuie ; 15 au depart,
                                # le 05/10 : la butee doit pouvoir « remonter un peu plus haut »
    "passe_cable": (26.5, 33.5, 14.0),  # fente pour le cable du moteur, au-dessus du bout de la butee
                                # (bras de sortie des fils) : X de debut et de fin, longueur selon Y
                                # (le connecteur passe a plat) ; elle traverse le toit jusqu'au dessus
                                # du plateau, loin de l'axe
    "angle_min": 10.0,          # bras le plus releve, roue rentree (bas de la plage de D7)

    # Jeux d'impression, a regler une fois sur l'imprimante puis a garder
    "jeu_axe": 0.2,             # au diametre ; l'alesage se reprend au foret de 4,1
    "jeu_goujon": 0.15,         # au diametre des trous Technic horizontaux a l'impression (en goutte)
    "jeu_goujon_vertical": 0.35,  # au diametre des trous verticaux a l'impression (flancs, bouchon) :
                                # a 0,15 les goujons n'entraient pas dans les flancs (essai du 06/10) ;
                                # valeur provisoire, a caler sur l'eprouvette
    "tenon_d": 4.8,             # diametre des tenons du dessus (LEGO : 4,8), a caler sur l'eprouvette
    "tenon_h": 1.7,             # hauteur des tenons (LEGO : 1,7)
    "jeu_lateral": 0.5,         # de chaque cote des pieces du module, selon Y
    "jeu_module": 1.0,          # autour des pieces du module, sur toute leur course
    "jeu_butee": 0.3,           # la butee appuie a peine au-dela de descente_max

    # Grille Technic : un centre de tenon, depuis l'axe. Dans la maquette, le
    # pivot est a X = 78 mm et le module a Y = 110 mm, les tenons a 8k + 4.
    "grille_x": 6.0,
    "grille_y": 6.0,

    # Bloc : pied pose sur le pont LEGO, dessus en escalier
    "hauteur_pied": 33.1,       # axe -> dessous du pied ; pont a 48,4 mm, axe a 81,5
    "pied_x": 34.0,             # debut du pied en avant de l'axe : le module s'arrete a 27
    "marches": (6, 6, 6, 6, 6, 5, 4, 3),  # hauteur de chaque colonne de 8 mm, en pas de
                                          # 8 mm au-dessus du dessous du pied, de l'arriere
                                          # vers l'avant
    "bossage_r": 6.0,           # arrondi sous l'axe, a l'arriere
    "fond_borgne": 2.0,         # matiere au fond de l'alesage borgne, au minimum
    "portee_min": 4.0,          # portee minimale de l'axe dans chaque flasque
    "bouchon_prof": 8.0,        # demi-goujon Technic (2780), collerette lamee a la face
    "trou_prof": 8.2,           # profondeur des trous de goujon
    "dessus": "tenons",         # « tenons » ou « trous » ; le 06/10 : comme les Legos, des trous
                                # dessous et des bosses dessus
    "paroi_min": 1.0,           # matiere minimale autour d'un trou de goujon
    "peripherie": True,         # flancs et dessous : ne percer que leur pourtour ; chaque trou
                                # coute ses perimetres a chaque couche, ~1,4 min d'impression
    "lamage": False,            # pas de lamage aux trous de la grille : les poutres Technic ont
                                # le leur pour la collerette, et celui d'une face posee sur le
                                # plateau se remplit de support (trous bouches, essai du 04/10)
    "haut_impression": (0.0, 0.0, 1.0),  # pied sur le plateau (06/10 : tenons verticaux, caisson
                                # ouvert vers le plateau) ; les trous perpendiculaires a cette
                                # direction prennent une goutte pointee vers le haut, ceux qui
                                # montent depuis le plateau un fond conique

    # Pour le controle de pression de contact
    "masse_robot": 5000.0,      # g, masse cible de D7
    "facteur_choc": 3.0,
}


# ---------------------------------------------------------------------------
# Primitives bmesh, reprises de maquette-lego/maquette.py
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


def bm_trou(face, sens, prof, bm=None, segments=32, lamage=True, haut=None):
    """Trou de goujon, lame ou non : collerette a la face, puis le trou sur prof.

    face est le centre du trou sur la face, sens le vecteur unitaire qui
    entre dans la matiere. Si haut est donne et perpendiculaire au trou,
    la section devient une goutte pointee vers lui : flancs a 45 degres
    jusqu'a la pointe, sans pont plat, donc rien a soutenir meme quand les
    ponts sont soutenus (une goutte tronquee recevait un support). Parallele
    a haut, le trou est vertical a l'impression : il sort plus serre et
    prend jeu_goujon_vertical.
    """
    bm = bm or bmesh.new()
    a = Vector(sens).normalized()
    u = a.orthogonal().normalized()
    v = a.cross(u)
    t0, goutte, vertical = 0.0, False, False
    if haut is not None:
        h = Vector(haut) - a * Vector(haut).dot(a)
        if h.length > 0.5:
            t0, goutte = math.atan2(h.dot(v), h.dot(u)), True
        else:
            vertical = True
    jeu = P["jeu_goujon_vertical"] if vertical else P["jeu_goujon"]
    rt, rl = (GOUJON_D + jeu) / 2, COLLERETTE_D / 2

    def rayon(r, t):
        if not goutte:
            return r
        d = abs((t - t0 + math.pi) % (2 * math.pi) - math.pi)
        return r / math.cos(d - math.pi / 4) if d < math.pi / 4 else r

    etages = ((-1.0, rl), (COLLERETTE_H, rl), (COLLERETTE_H, rt), (prof, rt)) if lamage else ((-1.0, rt), (prof, rt))
    anneaux = []
    for d, r in etages:
        c = Vector(face) + a * d
        anneaux.append([bm.verts.new(c + (u * math.cos(t) + v * math.sin(t)) * rayon(r, t))
                        for t in (t0 + 2 * math.pi * i / segments for i in range(segments))])
    bm.faces.new(anneaux[0][::-1])
    for A, B in zip(anneaux, anneaux[1:]):
        for i in range(segments):
            j = (i + 1) % segments
            bm.faces.new((A[i], A[j], B[j], B[i]))
    if vertical and a.dot(Vector(haut)) > 0.5:
        # trou qui monte depuis une face basse : fond conique a 45 degres, qui
        # s'imprime sans pont, donc sans support quand les ponts sont soutenus
        pointe = bm.verts.new(Vector(face) + a * (prof + rt))
        A = anneaux[-1]
        for i in range(segments):
            bm.faces.new((A[i], A[(i + 1) % segments], pointe))
    else:
        bm.faces.new(anneaux[-1])
    bmesh.ops.recalc_face_normals(bm, faces=bm.faces)
    return bm


# ---------------------------------------------------------------------------
# Scene
# ---------------------------------------------------------------------------

def vider_scene():
    for o in list(bpy.data.objects):
        bpy.data.objects.remove(o, do_unlink=True)
    for blocs in (bpy.data.meshes, bpy.data.materials, bpy.data.cameras):
        for b in list(blocs):
            blocs.remove(b)
    s = bpy.context.scene
    s.unit_settings.system = "METRIC"
    s.unit_settings.scale_length = 0.001
    s.unit_settings.length_unit = "MILLIMETERS"


def materiau(nom, rgba):
    m = bpy.data.materials.get(nom) or bpy.data.materials.new(nom)
    m.diffuse_color = rgba
    return m


def objet(nom, bm, mat, visible=True):
    me = bpy.data.meshes.new(nom)
    bm.to_mesh(me)
    bm.free()
    me.materials.append(mat)
    o = bpy.data.objects.new(nom, me)
    bpy.context.scene.collection.objects.link(o)
    o.hide_render = o.hide_viewport = not visible
    return o


def booleen(cible, outil, operation):
    m = cible.modifiers.new(outil.name, "BOOLEAN")
    m.operation = operation
    m.solver = "EXACT"
    m.use_hole_tolerant = True
    m.object = outil


def bvh_objet(o):
    return BVHTree.FromObject(o, bpy.context.evaluated_depsgraph_get())


def bvh_bm(bm):
    t = BVHTree.FromBMesh(bm)
    bm.free()
    return t


# ---------------------------------------------------------------------------
# Geometrie
# ---------------------------------------------------------------------------

def limite(v, origine, sens):
    """Limite de cellule de la grille Technic la plus proche de v, du cote sens (-1 ou +1)."""
    b = origine + T / 2
    k = math.floor((v - b) / T) if sens < 0 else math.ceil((v - b) / T)
    return b + k * T


def cotes():
    """Deduit les cotes du palier des parametres ; leve si l'axe est trop court."""
    demi = P["module_largeur"] / 2
    face_ext = demi + P["jeu_lateral"]
    face_int = demi - P["levier_y"][1] - P["jeu_lateral"]
    ecart = face_ext - face_int
    portee = (P["axe_l"] - ecart) / 2
    if portee < P["portee_min"]:
        raise SystemExit(f"axe trop court : portee de {portee:.1f} mm par flasque, "
                         f"{P['portee_min']} mm au minimum ; revoir module_largeur")
    zb = -P["hauteur_pied"]
    # Le bloc s'arrete sur des limites de cellule : un renfort Technic pose
    # contre une face tombe sur la grille du robot
    y0 = limite(face_int - portee - P["fond_borgne"], P["grille_y"], -1)
    y1 = limite(face_ext + portee + P["bouchon_prof"], P["grille_y"], 1)
    x0 = limite(-P["bossage_r"], P["grille_x"], -1)
    x1 = x0 + len(P["marches"]) * T
    if (P["pied_x"] - x0) % T:
        raise SystemExit(f"pied_x = {P['pied_x']} hors de la grille, qui commence a {x0}")
    C = {
        "ecart": ecart,
        "portee": portee,
        "face_int": face_int,
        "face_ext": face_ext,
        "y_axe": (face_int + face_ext) / 2,      # l'axe glisse : il est centre sur les portees
        "y": (y0, y1),
        "x": (x0, x1),
        "zb": zb,
        "niveaux": [zb + n * T for n in P["marches"]],
        "rangs": [y0 + T / 2 + i * T for i in range(round((y1 - y0) / T))],
        "colonnes": [x0 + T / 2 + i * T for i in range(len(P["marches"]))],
        "noeuds_z": [zb + T / 2 + k * T for k in range(max(P["marches"]))],
    }
    C["fond"] = (face_int - portee - 0.5) - y0
    C["rangs_pied"] = C["rangs"]                 # candidats partout sous le pied ; seul le pourtour reste
    # Couronne de poutres Technic a plat sous le pied, sur le pourtour de sa
    # grille : (premier trou X, premier trou Y, nombre de trous, sens)
    xs = [x for x in C["colonnes"] if x > P["pied_x"]]
    ys = C["rangs_pied"]
    C["couronne"] = [(xs[0], ys[0], len(xs), "X"), (xs[0], ys[-1], len(xs), "X"),
                     (xs[0], ys[1], len(ys) - 2, "Y"), (xs[-1], ys[1], len(ys) - 2, "Y")]
    return C


def profil_exterieur(C):
    """Profil XZ du bloc : escalier dessus, pied devant, jambe et arrondi dessous."""
    (x0, x1), zb, R = C["x"], C["zb"], P["bossage_r"]
    pts = []
    for i, z in enumerate(C["niveaux"]):
        pts += [(x0 + i * T, z), (x0 + (i + 1) * T, z)]
    pts += [(x1, zb), (P["pied_x"], zb), (6.0, -10.0)]
    pts += [(R * math.cos(math.radians(a)), R * math.sin(math.radians(a))) for a in range(270, 179, -10)]
    profil = []
    for p in pts:
        p = (round(p[0], 4), round(p[1], 4))
        if not profil or p != profil[-1]:
            profil.append(p)
    return profil[:-1] if profil[-1] == profil[0] else profil


def course():
    """Angles du bras de angle_min a la fin de la descente, tous les 2 degres environ."""
    a0, a1 = P["angle_min"], P["bras_angle"] + P["descente_max"]
    n = int(math.ceil((a1 - a0) / 2.0)) + 1
    return [a0 + (a1 - a0) * i / (n - 1) for i in range(n)]


def degagement(C):
    """Volume balaye par chaque piece du module sur sa course, elargi du jeu."""
    pieces = {}
    for a in course():
        for nom, cercles, (ya, yb), _ in mod.silhouettes(a):
            pieces.setdefault(nom, [[], (min(ya, yb), max(ya, yb))])[0].extend(cercles)
    out = []
    for nom, (cercles, (ya, yb)) in pieces.items():
        jeu = P["jeu_butee"] if nom == "Butee" else P["jeu_module"]
        profil = mod.enveloppe([(x, z, r + jeu) for x, z, r in cercles], 6)
        out.append((nom, bm_prisme_y(profil, ya - P["jeu_lateral"], yb + P["jeu_lateral"])))
    return out


def caisson(C):
    """Vide devant l'axe, sous la face d'arret de la butee, sur la longueur du tube.

    Il s'arrete aux deux bouts du tube, a jeu_lateral pres : les faces qui le
    bordent guident le module le long de l'axe. Pousse jusqu'a la flasque
    interieure, il creusait autour de l'axe une poche ou le tube glissait de
    10 mm (essai du 2026-10-05). Le levier, au-dela du bout du tube, n'a que
    son propre degagement. Le plafond est le haut du balayage de la butee, si
    bien que la butee porte sur toute sa longueur en fin de descente.
    """
    a1 = P["bras_angle"] + P["descente_max"]
    cercles = []
    for a in course():
        for nom, cs, _, _ in mod.silhouettes(a):
            if nom == "Butee":
                cercles += [(x, z, r + P["jeu_butee"]) for x, z, r in cs]
    bz = mod.reperes(a1)["butee"][1]
    bas = C["zb"] - 20.0
    cercles += [(P["pied_x"], bz, 0.01), (P["pied_x"], bas, 0.01), (0.0, bas, 0.01)]
    demi = P["module_largeur"] / 2 + P["jeu_lateral"]
    return bm_prisme_y(mod.enveloppe(cercles, 6), -demi, demi)


def choisir_trous(palier, C):
    """Trous de goujon de la grille qui logent dans la matiere.

    Un trou est retenu si son cylindre, epaissi de paroi_min, reste dans le
    palier sans en percer la surface, et s'il garde paroi_min de matiere avec
    les trous deja retenus. Ordre : pied, flancs, dessus.
    """
    bvh = bvh_objet(palier)
    (x0, x1), (y0, y1), zb = C["x"], C["y"], C["zb"]
    r = (GOUJON_D + max(P["jeu_goujon"], P["jeu_goujon_vertical"])) / 2
    e, prof = P["paroi_min"], P["trou_prof"]
    Z, Y = Vector((0, 0, 1)), Vector((0, 1, 0))
    candidats = []
    for x in C["colonnes"]:
        if x > P["pied_x"]:
            candidats += [("pied", Vector((x, y, zb)), Z) for y in C["rangs_pied"]]
    for x in C["colonnes"]:
        for z in C["noeuds_z"]:
            candidats += [("flanc int", Vector((x, y0, z)), Y), ("flanc ext", Vector((x, y1, z)), -Y)]
    if P["dessus"] == "trous":
        for x, z in zip(C["colonnes"], C["niveaux"]):
            candidats += [("dessus", Vector((x, y, z)), -Z) for y in C["rangs"]]

    def cylindre(p, d, r_, l0, l1):
        a, b = p + d * l0, p + d * l1
        axe = "XYZ"[max(range(3), key=lambda i: abs(d[i]))]
        return bm_cylindre(r_, (b - a).length, (a + b) / 2, axe, 24)

    haut = Vector(P["haut_impression"])
    retenus, gaines = [], []
    for genre, p, d in candidats:
        # un trou qui monte a l'impression finit en cone : il lui faut r de plus
        fond = prof + (r if d.dot(haut) > 0.99 else 0.0)
        bm = cylindre(p, d, r + e, 0.4, fond + e)
        centre = p + d * (0.4 + fond + e) / 2
        if bvh.overlap(bvh_bm(bm)):
            continue
        # un trou horizontal a l'impression est une goutte : sa pointe monte a
        # r x 1,41 et doit garder paroi_min sous la face du dessus
        if abs(d.dot(haut)) < 0.01 and bvh.overlap(bvh_bm(cylindre(p + haut * (r * math.sqrt(2) - 0.4), d,
                                                                    0.4 + e, 0.4, fond + e))):
            continue
        loc, nor, _, _ = bvh.find_nearest(centre)
        if (loc - centre).dot(nor) <= 0:
            continue
        gaine = bvh_bm(cylindre(p, d, r + e / 2, 0.0, fond + e / 2))
        if any((q - p).length < 2 * prof and gaine.overlap(g) for q, g in gaines):
            continue
        retenus.append((genre, p, d))
        gaines.append((p, gaine))
    return peripherie(retenus, C) if P["peripherie"] else retenus


def choisir_tenons(palier, C):
    """Tenons LEGO sur les noeuds du dessus dont l'embase pose a plat sur la marche.

    Un tenon est garde si des rayons verticaux, tires sur une couronne a
    0,5 mm au-dela de son embase, tombent tous sur la face de sa marche :
    il ne deborde ni d'une arete, ni sur la fente du cable.
    """
    bvh = bvh_objet(palier)
    r = P["tenon_d"] / 2 + 0.5
    tenons = []
    for x, z in zip(C["colonnes"], C["niveaux"]):
        for y in C["rangs"]:
            points = [Vector((x, y, z + 1.0))] + [
                Vector((x + r * math.cos(2 * math.pi * k / 16), y + r * math.sin(2 * math.pi * k / 16), z + 1.0))
                for k in range(16)]
            ok = True
            for q in points:
                loc, _, _, _ = bvh.ray_cast(q, Vector((0, 0, -1)), 2.0)
                if loc is None or abs(loc.z - z) > 0.01:
                    ok = False
                    break
            if ok:
                tenons.append(Vector((x, y, z)))
    return tenons


def peripherie(trous, C):
    """Ne garde, sur chaque flanc et sous le pied, que les trous du pourtour.

    Un trou est au pourtour si l'un de ses quatre voisins de grille, dans le
    plan de sa face, n'est pas perce. Sous le pied, le pourtour tombe sur la
    couronne de poutres qui tient la piece sur la plaque. Le dessus garde
    tous ses trous : on construit dessus.
    """
    def case(genre, p):
        v = p.y - P["grille_y"] if genre == "pied" else p.z - C["zb"] - T / 2
        return round((p.x - P["grille_x"]) / T), round(v / T)

    faces = {}
    for genre, p, _ in trous:
        if genre != "dessus":
            faces.setdefault(genre, set()).add(case(genre, p))
    gardes = []
    for genre, p, d in trous:
        if genre != "dessus":
            a, b = case(genre, p)
            if all(v in faces[genre] for v in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1))):
                continue
        gardes.append((genre, p, d))
    return gardes


def construire(C):
    """Bloc en escalier, evide par le module, perce sur la grille Technic.

    Le pied porte sur le pont LEGO. Les flancs et le dessus recoivent des
    goujons dans le sens qu'on veut : les renforts qui reprennent l'effort de
    la roue y travaillent en cisaillement, pas a l'arrachement.
    """
    petg = materiau("Imprime PETG", (0.95, 0.45, 0.08, 1.0))
    outil = materiau("Outil", (1, 0, 1, 1))
    (y0, y1) = C["y"]
    palier = objet("Palier", bm_prisme_y(profil_exterieur(C), y0, y1), petg)

    # Le module sur toute sa course, puis le caisson entre les flasques
    for nom, bm in degagement(C):
        booleen(palier, objet(f"Degagement {nom}", bm, outil, False), "DIFFERENCE")
    booleen(palier, objet("Caisson", caisson(C), outil, False), "DIFFERENCE")

    # Passe-cable : le cable du moteur sort par le bout de la butee ; une fente
    # au-dessus le mene jusqu'au dessus du plateau, sans passer pres de l'axe
    C["passe_cable"] = None
    if P["passe_cable"]:
        xa, xb, larg = P["passe_cable"]
        yb0, yb1 = sorted(mod.bande(*mod.MOD["butee_y"]))
        # centree sur la bande de la butee, sans entamer la flasque exterieure
        yc = min((yb0 + yb1) / 2, P["module_largeur"] / 2 + P["jeu_lateral"] - larg / 2)
        haut = max(C["niveaux"]) + 1.0
        booleen(palier, objet("Passe-cable", bm_boite(xb - xa, larg, haut + 12.0,
                                                      ((xa + xb) / 2, yc, (haut - 12.0) / 2)), outil, False),
                "DIFFERENCE")
        C["passe_cable"] = (xa, xb, yc - larg / 2, yc + larg / 2)

    # Alesage : borgne cote interieur, debouchant cote roue
    # Horizontal a l'impression (pied sur le plateau), il est en goutte pointee
    # vers le haut, sinon le trancheur remplit sa voute de support : l'axe, que
    # la roue pousse vers le haut, porte alors sur deux flancs a 45 degres, en ve
    d = P["axe_d"] + P["jeu_axe"]
    ya = C["face_int"] - C["portee"] - 0.5
    yb = y1 + 1.0
    haut = Vector(P["haut_impression"])
    if abs(haut.y) < 0.01:
        t0 = math.atan2(haut.z, haut.x)
        profil = []
        for i in range(48):
            t = t0 + 2 * math.pi * i / 48
            e = abs((t - t0 + math.pi) % (2 * math.pi) - math.pi)
            r = d / 2 / math.cos(e - math.pi / 4) if e < math.pi / 4 else d / 2
            profil.append((r * math.cos(t), r * math.sin(t)))
        bm_alesage = bm_prisme_y(profil, ya, yb)
    else:
        bm_alesage = bm_cylindre(d / 2, yb - ya, (0, (ya + yb) / 2, 0), "Y")
    booleen(palier, objet("Alesage", bm_alesage, outil, False), "DIFFERENCE")
    # Bouchon : trou de goujon Technic dans le prolongement de l'alesage ; le
    # goujon enfonce bute contre le bout de l'axe
    booleen(palier, objet("Bouchon", bm_trou((0, y1, 0), (0, -1, 0), P["bouchon_prof"],
                                             haut=P["haut_impression"]), outil, False),
            "DIFFERENCE")

    # Trous de la grille, en une seule operation
    trous = choisir_trous(palier, C)
    bm = bmesh.new()
    for _, p, d in trous:
        bm_trou(p, d, P["trou_prof"], bm, lamage=P["lamage"], haut=P["haut_impression"])
    booleen(palier, objet("Trous de goujon", bm, outil, False), "DIFFERENCE")
    C["trous"] = trous
    C["trous_pied"] = [(p.x, p.y) for genre, p, _ in trous if genre == "pied"]

    # Tenons du dessus, en une seule operation ; ils plongent de 0,3 mm dans la marche
    C["tenons"] = choisir_tenons(palier, C) if P["dessus"] == "tenons" else []
    if C["tenons"]:
        bm = bmesh.new()
        h = P["tenon_h"] + 0.3
        for t in C["tenons"]:
            bm_cylindre(P["tenon_d"] / 2, h, (t.x, t.y, t.z + P["tenon_h"] - h / 2), "Z", 48, bm)
        booleen(palier, objet("Tenons", bm, petg, False), "UNION")
    return palier


def controle(palier, C):
    """Contacts module / palier sur la course, et angle ou la butee porte."""
    bvh = bvh_objet(palier)

    def touche(angle):
        return [nom for nom, bm, _ in mod.volumes(angle, C["y_axe"]) if bvh.overlap(bvh_bm(bm))]

    # tous les degres, entre les positions qui ont servi au degagement
    a0, a1 = P["angle_min"], P["bras_angle"] + P["descente_max"]
    contacts = {}
    for a in [a0 + 0.5 + k for k in range(int(a1 - a0))] + [a1 - 0.25]:
        c = touche(a)
        if c:
            contacts[round(a, 1)] = c
    appui = next((a1 + k * 0.25 for k in range(41) if "Butee" in touche(a1 + k * 0.25)), None)
    C["contacts"], C["appui"] = contacts, appui

    # Guidage du module le long de l'axe : depuis chaque bout du tube, des rayons
    # sur une couronne autour de l'axe doivent trouver la face a jeu_lateral
    pe = palier.evaluated_get(bpy.context.evaluated_depsgraph_get())
    demi = P["module_largeur"] / 2
    C["guidage"] = {}
    for cote, s in (("interieur", -1), ("exterieur", 1)):
        jeux = []
        for r in (3.0, 4.0, 4.8):
            for k in range(24):
                a = 2 * math.pi * k / 24
                ok, loc, _, _ = pe.ray_cast(Vector((r * math.cos(a), s * (demi - 0.5), r * math.sin(a))),
                                            Vector((0, s, 0)))
                jeux.append(abs(loc.y) - demi if ok else 99.0)
        C["guidage"][cote] = (min(jeux), max(jeux))
    me = palier.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
    bm = bmesh.new()
    bm.from_mesh(me)
    C["volume"] = bm.calc_volume() / 1000
    bm.free()
    palier.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh_clear()


def pieces_lego(C):
    """Couronne de poutres Technic sous le pied et goujons de positionnement, pour le rendu."""
    gris = materiau("LEGO gris", (0.63, 0.65, 0.67, 1.0))
    noir = materiau("Goujon", (0.12, 0.12, 0.13, 1.0))
    zb = C["zb"]
    zc = zb - POUTRE_E / 2
    for x0, y0, n, sens in C["couronne"]:
        x1, y1 = (x0 + (n - 1) * T, y0) if sens == "X" else (x0, y0 + (n - 1) * T)
        taille = (x1 - x0, POUTRE_H, POUTRE_E) if sens == "X" else (POUTRE_H, y1 - y0, POUTRE_E)
        bm = bm_boite(*taille, ((x0 + x1) / 2, (y0 + y1) / 2, zc))
        for x, y in ((x0, y0), (x1, y1)):
            bm_cylindre(POUTRE_H / 2, POUTRE_E, (x, y, zc), "Z", 24, bm)
        objet(f"Poutre Technic {n} trous {x0:.0f} {y0:.0f}", bm, gris)
    for x, y in C["trous_pied"]:
        objet(f"Goujon 2780 {x:.0f}-{y:.0f}", bm_cylindre(GOUJON_D / 2, 2 * POUTRE_E, (x, y, zb), "Z", 24), noir)
    C["lego"] = (" + ".join(str(n) for _, _, n, _ in C["couronne"]), len(C["trous_pied"]))


def module_neato(C):
    """Volumes du module de roue, construits par la bibliotheque commune."""
    palette = {"module": ("Module Neato", (0.13, 0.14, 0.16, 1.0)),
               "gomme": ("Bande de roue", (0.38, 0.38, 0.36, 1.0)),
               "moteur": ("Moteur", (0.55, 0.56, 0.58, 1.0)),
               "acier": ("Acier", (0.72, 0.72, 0.75, 1.0))}
    mats = {k: materiau(nom, rgba) for k, (nom, rgba) in palette.items()}
    for nom, bm, matiere in mod.volumes(P["bras_angle"], C["y_axe"]):
        objet(nom, bm, mats[matiere])


# ---------------------------------------------------------------------------
# Sorties
# ---------------------------------------------------------------------------

def exporter(palier, dossier):
    """STL gauche et droit, en position d'impression : pied sur le plateau."""
    dg = bpy.context.evaluated_depsgraph_get()
    me = palier.evaluated_get(dg).to_mesh()
    h = P["hauteur_pied"]
    for cote, sy in (("gauche", 1), ("droit", -1)):
        bm = bmesh.new()
        bm.from_mesh(me)
        for v in bm.verts:
            # le pied est deja en bas : il suffit de poser Z = 0 sur le plateau
            v.co = Vector((v.co.x, sy * v.co.y, v.co.z + h))
        if sy == -1:
            # le cote droit est un miroir : normales a retourner
            bmesh.ops.reverse_faces(bm, faces=bm.faces)
        o = objet(f"STL {cote}", bm, palier.data.materials[0], False)
        o.hide_viewport = False
        for x in bpy.context.scene.objects:
            x.select_set(x == o)
        bpy.context.view_layer.objects.active = o
        bpy.ops.wm.stl_export(filepath=os.path.join(dossier, f"palier-{cote}.stl"),
                              export_selected_objects=True, apply_modifiers=True)
        o.hide_viewport = True
    palier.evaluated_get(dg).to_mesh_clear()


def rendre(dossier):
    s = bpy.context.scene
    s.render.engine = "BLENDER_WORKBENCH"
    sh = s.display.shading
    sh.light = "STUDIO"
    sh.color_type = "MATERIAL"
    sh.show_object_outline = True
    sh.show_cavity = True
    s.render.resolution_x = 1400
    s.render.resolution_y = 1000
    try:
        s.view_settings.view_transform = "Standard"
    except Exception:
        pass
    os.makedirs(dossier, exist_ok=True)
    cible = (-30, 0, -15)
    vues = (("iso", (-260, -330, 230), None),
            ("cote", (0, -500, -15), 230),
            ("ensemble", (170, -250, 140), None))
    for nom, pos, ortho in vues:
        cam = bpy.data.cameras.new(nom)
        if ortho:
            cam.type = "ORTHO"
            cam.ortho_scale = ortho
        else:
            cam.lens = 55
        o = bpy.data.objects.new(f"Vue {nom}", cam)
        o.location = pos
        o.rotation_euler = (Vector(cible) - Vector(pos)).to_track_quat("-Z", "Y").to_euler()
        s.collection.objects.link(o)
        s.camera = o
        s.render.filepath = os.path.join(dossier, f"palier-{nom}.png")
        bpy.ops.render.render(write_still=True)
    s.camera = bpy.data.objects["Vue iso"]


def rapport(C):
    f = P["masse_robot"] / 1000 * 9.81 / 2 * P["facteur_choc"]
    p = f / 2 / (P["axe_d"] * C["portee"])
    if abs(P["haut_impression"][1]) < 0.01:
        p *= math.sqrt(2)            # alesage en goutte : l'axe porte en ve, sur deux flancs a 45 degres
    (x0, x1), (y0, y1) = C["x"], C["y"]
    compte = {g: sum(1 for t in C["trous"] if t[0] == g) for g in ("dessus", "flanc int", "flanc ext", "pied")}
    a1 = P["bras_angle"] + P["descente_max"]
    descente = P["bras_l"] * (math.sin(math.radians(a1)) - math.sin(math.radians(P["bras_angle"])))
    contacts = "; ".join(f"{a} deg : {', '.join(n)}" for a, n in C["contacts"].items()) or "aucun"
    appui = f"{C['appui']:.2f} deg" if C["appui"] is not None else "JAMAIS, la descente n'est pas arretee"
    return [
        f"bloc                     {(x1 - x0) / T:.0f} x {(y1 - y0) / T:.0f} tenons, X {x0:.0f} a {x1:.0f}, "
        f"Y {y0:.0f} a {y1:.0f}, de {C['zb']:.1f} a {max(C['niveaux']):.1f} mm",
        "marches                  " + ", ".join(f"{z:.1f}" for z in C["niveaux"]),
        f"ecart entre flasques     {C['ecart']:.1f} mm, axe decale de {-C['y_axe']:.2f} mm vers le carter",
        f"portee de l'axe          {C['portee']:.2f} mm par flasque, fond borgne {C['fond']:.2f} mm",
        f"trous de goujon          dessus {compte['dessus']}, flancs {compte['flanc int']} + "
        f"{compte['flanc ext']}, pied {compte['pied']} ; diametre {GOUJON_D + P['jeu_goujon']:.2f} en goutte, "
        f"{GOUJON_D + P['jeu_goujon_vertical']:.2f} vertical a l'impression",
        f"tenons du dessus         {len(C['tenons'])}, diametre {P['tenon_d']:.2f}, hauteur {P['tenon_h']:.1f} mm",
        f"contacts sur la course   {contacts} (de {P['angle_min']:.0f} a {a1:.0f} deg)",
        f"butee de descente        porte a {appui}, roue descendue de {descente:.1f} mm a {a1:.0f} deg",
        "guidage du tube          " + ", ".join(f"{c} {j0:.2f} a {j1:.2f} mm"
                                                for c, (j0, j1) in C["guidage"].items()),
        "passe-cable              " + ("fente X {:.0f} a {:.0f}, Y {:.1f} a {:.1f} mm, du caisson au dessus du plateau"
                                       .format(*C["passe_cable"]) if C["passe_cable"] else "aucun"),
        f"montage LEGO             couronne de poutres Technic sous le pied ({C['lego'][0]} trous), "
        f"{C['lego'][1]} goujons 2780 de positionnement",
        f"volume                   {C['volume']:.1f} cm3, soit {C['volume'] * 1.27:.0f} g de PETG plein",
        f"effort par palier        {f:.0f} N ({P['facteur_choc']:.0f} g sur une demi-masse)",
        f"pression sur l'alesage   {p:.1f} MPa, PETG admissible ~10 MPa en statique",
    ]


def main():
    vider_scene()
    C = cotes()
    palier = construire(C)
    module_neato(C)
    pieces_lego(C)
    controle(palier, C)
    ici = os.path.dirname(os.path.abspath(__file__))
    exporter(palier, ici)
    if bpy.app.background:
        rendre(os.path.join(ici, "rendus"))
        bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ici, "palier.blend"))
    print("\n=== palier roue Neato ===")
    for l in rapport(C):
        print(l)


if __name__ == "__main__":
    main()
