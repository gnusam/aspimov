"""Palier imprime entre un module de roue Neato et l'ossature LEGO.

Le script est la source ; les STL, le .blend et le rendu s'en deduisent.

    blender --background --python hardware/interface-roue-neato/palier.py

Le module de roue Neato pivote sur un axe acier de 4 mm x 61 mm. Le palier
tient les deux bouts de cet axe dans deux flasques et se fixe sous
l'ossature par des goujons Technic verticaux.

Unites : 1 unite Blender = 1 mm. Repere local : X vers l'avant du robot,
Y vers l'exterieur (la roue), Z vers le haut, origine sur l'axe de pivot
au milieu du tube du module ; le pied du chevalet est a Z = -hauteur_pied.

L'axe glisse dans le tube : il est decale vers le carter pour que la
flasque interieure passe au-dela du levier du ressort, qui sort juste
apres le tube, et pour equilibrer la portee dans les deux flasques.
Le palier gauche est dessine tel quel, le droit en est le symetrique.

    flasque interieure  cote centre du robot, alesage borgne
    flasque exterieure  cote roue, alesage debouchant par ou l'axe s'enfile,
                        termine par un trou de goujon Technic : un goujon
                        enfonce dedans bouche la face et fait butee
"""

import math
import os
import sys

import bmesh
import bpy
from mathutils import Vector

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import lib_module_neato as mod   # noqa: E402  cotes relevees du module

T = 8.0            # pas des tenons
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
    "oreille_r": mod.MOD["tube_d"] / 2,
    "carter_r": mod.MOD["carter_r"],
    "levier_y": mod.MOD["levier_y"],
    "levier_ressort_r": mod.MOD["levier_r"],
    "levier_angle": mod.MOD["levier_angle"],
    "butee_r": mod.MOD["butee_r"],
    "butee_angle": mod.MOD["butee_angle"],
    "butee_y": mod.MOD["butee_y"],
    "bras_l": mod.MOD["bras_l"],
    "moteur_d": mod.MOD["moteur_d"],
    "moteur_r": mod.MOD["moteur_r"],
    "bras_angle": 30.0,         # sous l'horizontale, au nominal (D7)
    "descente_max": 15.0,       # debattement vers le bas avant que la butee appuie

    # Jeux d'impression, a regler une fois sur l'imprimante puis a garder
    "jeu_axe": 0.2,             # au diametre ; l'alesage se reprend au foret de 4,1
    "jeu_goujon": 0.15,         # au diametre des trous Technic
    "jeu_lateral": 0.5,         # de chaque cote du module entre les flasques

    # Geometrie du palier, en chevalet : l'axe en haut et en arriere, le pied
    # en avant du module, pose sur le pont LEGO
    "hauteur_pied": 33.1,       # axe -> dessous du pied ; pont a 48,4 mm, axe a 81,5
    "pied_x": 34.0,             # debut du pied en avant de l'axe : le module s'arrete a 27
    "pied_nx": 3,               # longueur du pied en tenons
    "butee_demi_ep": 5.0,       # demi-epaisseur de la butee : la face d'appui la degage
    "dessus_x": 16.0,           # longueur du dessus, du bossage au depart de la jambe
    "semelle_e": 7.2,           # epaisseur du pied : un demi-goujon y loge entier
    "bossage_r": 6.0,           # rayon de matiere autour de l'alesage
    "fond_borgne": 2.0,         # matiere au fond de l'alesage borgne
    "portee_min": 4.0,          # portee minimale de l'axe dans chaque flasque
    "bouchon_prof": 8.0,        # demi-goujon Technic (2780), collerette lamee a la face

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


# ---------------------------------------------------------------------------
# Geometrie
# ---------------------------------------------------------------------------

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
    C = {
        "ecart": ecart,
        "portee": portee,
        "e_int": portee + P["fond_borgne"],
        "e_ext": portee + P["bouchon_prof"],
    }
    C["y_int"] = (face_int - C["e_int"], face_int)
    C["y_ext"] = (face_ext, face_ext + C["e_ext"])
    C["y_axe"] = (face_int + face_ext) / 2      # l'axe glisse : il est centre sur les portees
    C["y_levier"] = (demi - P["levier_y"][1], demi - P["levier_y"][0])
    phi = math.radians(180 + P["bras_angle"] + P["levier_angle"] + P["butee_angle"] + P["descente_max"])
    C["butee_appui"] = (P["butee_r"] * math.cos(phi), P["butee_r"] * math.sin(phi))
    # Pied : il porte sur le pont, en avant du module, et relie les deux flasques
    C["y_pied"] = (C["y_int"][0], C["y_ext"][1])
    C["x_pied"] = (P["pied_x"], P["pied_x"] + P["pied_nx"] * T)
    C["z_pied"] = -P["hauteur_pied"]
    return C


def construire(C):
    """Chevalet : deux flasques qui tiennent l'axe, une jambe et un pied.

    Le pied porte sur le pont LEGO : l'effort de la roue descend dans la
    matiere imprimee et charge le LEGO en compression, jamais en flexion.
    Les goujons ne font que positionner la piece.
    """
    R, e = P["bossage_r"], P["semelle_e"]
    xp0, xp1 = C["x_pied"]
    zp = C["z_pied"]
    petg = materiau("Imprime PETG", (0.95, 0.45, 0.08, 1.0))
    outil = materiau("Outil", (1, 0, 1, 1))

    # Pied : une plaque qui joint les deux flasques, posee sur le pont
    palier = objet("Palier", bm_boite(xp1 - xp0, C["y_pied"][1] - C["y_pied"][0], e,
                                      ((xp0 + xp1) / 2, sum(C["y_pied"]) / 2, zp + e / 2)), petg)

    # Flasques : le bossage de l'axe, le dessus, puis la jambe qui descend au pied.
    # Elle reste en avant de X = 6 pour laisser passer le moteur, juste en dessous.
    arc = [(R * math.cos(math.radians(a)), R * math.sin(math.radians(a))) for a in range(90, 271, 10)]
    profil = ([(P["dessus_x"], R)] + arc
              + [(6.0, -10.0), (xp0, zp), (xp1, zp), (xp1, zp + e)])
    for nom, (ya, yb) in (("Flasque int", C["y_int"]), ("Flasque ext", C["y_ext"])):
        booleen(palier, objet(nom, bm_prisme_y(profil, ya, yb), petg, False), "UNION")

    # Butee de descente : la pointe du bras de sortie des fils monte quand la roue
    # descend ; un tampon la stoppe apres descente_max degres
    xc, zc = C["butee_appui"]
    ba = P["module_largeur"] / 2 - P["butee_y"][1] - P["jeu_lateral"]
    bb = C["y_ext"][0] + 0.5
    # La face d'appui epouse le dessus de la butee en fin de course : la pente
    # est celle du bras a descente_max, decalee de sa demi-epaisseur.
    pente = zc / xc
    dz = P["butee_demi_ep"]
    x_t0, x_t1 = P["dessus_x"], xc + 4.0
    profil_t = [(x_t0, x_t0 * pente + dz), (x_t1, x_t1 * pente + dz), (x_t1, R + 4), (x_t0, R + 4)]
    booleen(palier, objet("Tampon butee", bm_prisme_y(profil_t, ba, bb), petg, False), "UNION")

    # Alesages : debouchant cote exterieur, borgne cote interieur
    d = P["axe_d"] + P["jeu_axe"]
    ya = C["y_int"][1] - C["portee"] - 0.5
    yb = C["y_ext"][1] + 1.0
    booleen(palier, objet("Alesage", bm_cylindre(d / 2, yb - ya, (0, (ya + yb) / 2, 0), "Y"), outil, False),
            "DIFFERENCE")

    # Bouchon : trou de goujon Technic dans le prolongement de l'alesage, au-dela
    # du bout de l'axe ; le goujon enfonce bute contre l'axe
    dg = GOUJON_D + P["jeu_goujon"]
    gy0, gy1 = C["y_ext"][1] - P["bouchon_prof"], C["y_ext"][1] + 1.0
    booleen(palier, objet("Bouchon", bm_cylindre(dg / 2, gy1 - gy0, (0, (gy0 + gy1) / 2, 0), "Y", 32),
                          outil, False), "DIFFERENCE")
    booleen(palier, objet("Bouchon lamage", bm_cylindre(COLLERETTE_D / 2, 2 * COLLERETTE_H,
                                                         (0, C["y_ext"][1], 0), "Y", 32),
                          outil, False), "DIFFERENCE")

    # Goujons de positionnement dans le pied, une rangee sur deux
    ny = math.floor((C["y_pied"][1] - C["y_pied"][0]) / T)
    y0 = sum(C["y_pied"]) / 2 - (ny - 1) * T / 2
    trous = []
    for i in range(P["pied_nx"]):
        for j in range(0, ny, 2):
            x, y = xp0 + T / 2 + i * T, y0 + j * T
            trous.append((x, y))
            booleen(palier, objet(f"Goujon {i}-{j}", bm_cylindre(dg / 2, e + 2, (x, y, zp + e / 2), "Z", 32),
                                  outil, False), "DIFFERENCE")
            booleen(palier, objet(f"Lamage {i}-{j}",
                                  bm_cylindre(COLLERETTE_D / 2, 2 * COLLERETTE_H, (x, y, zp), "Z", 32),
                                  outil, False), "DIFFERENCE")
    C["trous"] = trous
    return palier


def pieces_lego(C):
    """Poutres Technic sous le pied et goujons de positionnement, pour le rendu."""
    gris = materiau("LEGO gris", (0.63, 0.65, 0.67, 1.0))
    noir = materiau("Goujon", (0.12, 0.12, 0.13, 1.0))
    zp, e = C["z_pied"], P["semelle_e"]
    lignes = sorted({y for _, y in C["trous"]})
    xs = sorted({x for x, _ in C["trous"]})
    zc = zp - POUTRE_E / 2
    for y in lignes:
        bm = bm_boite(max(xs) - min(xs), POUTRE_H, POUTRE_E, ((min(xs) + max(xs)) / 2, y, zc))
        for x in (min(xs), max(xs)):
            bm_cylindre(POUTRE_H / 2, POUTRE_E, (x, y, zc), "Z", 24, bm)
        objet(f"Poutre Technic y={y:.0f}", bm, gris)
    for x, y in C["trous"]:
        objet(f"Goujon 2780 {x:.0f}-{y:.0f}", bm_cylindre(GOUJON_D / 2, 2 * POUTRE_E, (x, y, zp), "Z", 24), noir)
    C["lego"] = (len(lignes), len(xs), len(C["trous"]))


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
    cible = (-40, 0, -20)
    vues = (("iso", (-260, -330, 230), None),
            ("cote", (0, -500, -20), 230),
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
    return [
        f"ecart entre flasques     {C['ecart']:.1f} mm, axe decale de {-C['y_axe']:.2f} mm vers le carter",
        f"portee de l'axe          {C['portee']:.2f} mm par flasque",
        f"butee de descente        appui apres {P['descente_max']:.0f} deg, roue descendue de "
        f"{P['bras_l'] * (math.sin(math.radians(P['bras_angle'] + P['descente_max'])) - math.sin(math.radians(P['bras_angle']))):.1f} mm",
        f"moteur -> axe            {P['moteur_r'] - P['moteur_d'] / 2:.2f} mm, flasque ext a {P['bossage_r']:.0f} mm derriere l'axe",
        f"jeu flasque int / carter {P['carter_r'] - P['bossage_r']:.1f} mm derriere l'axe, au nominal",
        f"flasque int / ext        {C['e_int']:.2f} / {C['e_ext']:.2f} mm",
        f"pied                     {P['pied_nx']} x {C['lego'][0]} tenons a {-C['z_pied']:.1f} mm sous l'axe, "
        f"pose sur le pont",
        f"montage LEGO             {C['lego'][0]} poutres Technic de {C['lego'][1]} trous sous le pied, "
        f"{C['lego'][2]} goujons 2780 de positionnement",
        f"effort par palier        {f:.0f} N ({P['facteur_choc']:.0f} g sur une demi-masse)",
        f"pression sur l'alesage   {p:.1f} MPa, PETG admissible ~10 MPa en statique",
    ]


def main():
    vider_scene()
    C = cotes()
    palier = construire(C)
    module_neato(C)
    pieces_lego(C)
    ici = os.path.dirname(os.path.abspath(__file__))
    exporter(palier, ici)
    rendre(os.path.join(ici, "rendus"))
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ici, "palier.blend"))
    print("\n=== palier roue Neato ===")
    for l in rapport(C):
        print(l)


main()
