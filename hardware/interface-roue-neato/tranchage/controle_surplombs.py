# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Couverture des surplombs par les supports, dans le G-code du palier.

    blender -b -P controle_surplombs.py -- <flanc|pied> fichier.gcode...

Chaque face du palier en surplomb a l'impression (normale a plus de 50 deg
sous l'horizontale, soit une pente de moins de 40 deg) est echantillonnee
au mm2 ; un echantillon est couvert si un support passe a moins de 1,5 mm a
l'horizontale et entre 0 et 1,5 mm sous lui. Les zones non couvertes sont
regroupees et listees, les fonds de trous borgnes et les ponts minces des
gouttes compris.
"""
import math, os, random, re, runpy, sys
import bpy
from mathutils import Vector

ns = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "palier.py"), run_name="palier_diag")
ns["vider_scene"](); C = ns["cotes"](); palier = ns["construire"](C)
me = palier.evaluated_get(bpy.context.evaluated_depsgraph_get()).to_mesh()
me.calc_loop_triangles()
args = sys.argv[sys.argv.index("--") + 1:]
orient, fichiers = args[0], args[1:]
haut = Vector((0, 1, 0)) if orient == "flanc" else Vector((0, 0, 1))
bas_piece = min((v.co.dot(haut) for v in me.vertices))
random.seed(1)
ech = []   # (point, aire)
for t in me.loop_triangles:
    n = t.normal
    if n.dot(haut) > -math.cos(math.radians(40)):
        continue
    a, b, c = (me.vertices[i].co.copy() for i in t.vertices)
    if (a + b + c).dot(haut) / 3 < bas_piece + 0.5:
        continue                     # face posee sur le plateau
    aire = t.area
    k = max(1, round(aire))
    for _ in range(k):
        u, v = random.random(), random.random()
        if u + v > 1: u, v = 1 - u, 1 - v
        ech.append((a + (b - a) * u + (c - a) * v, aire / k))
tot = sum(w for _, w in ech)

rx = re.compile(r"([XYZE])(-?[\d.]+)")
def repere(px, py, pz):
    return Vector((px + 26, pz - 38, -py - 9.1)) if orient == "flanc" else Vector((px + 26, py - 2, pz - 33.1))
for f in fichiers:
    grille = {}
    x = y = z = 0.0; typ = ""
    for ligne in open(f):
        if ligne.startswith(";TYPE:"): typ = ligne[6:].strip(); continue
        if not ligne.startswith("G1"): continue
        v = dict((kk, float(c)) for kk, c in rx.findall(ligne.split(";")[0]))
        nx, ny, nz = v.get("X", x), v.get("Y", y), v.get("Z", z)
        if "E" in v and v["E"] > 0 and ("X" in v or "Y" in v) and typ.startswith("Support"):
            L = max(1, int(math.hypot(nx - x, ny - y) / 0.5))
            for i in range(L + 1):
                p = repere(x + (nx - x) * i / L, y + (ny - y) * i / L, nz)
                grille.setdefault(tuple(int(math.floor(c)) for c in p), []).append(p)
        x, y, z = nx, ny, nz
    def couvert(q):
        cx, cy, cz = (int(math.floor(c)) for c in q)
        for dx in (-2, -1, 0, 1, 2):
            for dy in (-2, -1, 0, 1, 2):
                for dz in (-2, -1, 0, 1, 2):
                    for p in grille.get((cx + dx, cy + dy, cz + dz), ()):
                        d = q - p; h = d.dot(haut)
                        if 0.0 <= h <= 1.5 and (d - haut * h).length <= 1.5:
                            return True
        return False
    nc = [(q, w) for q, w in ech if not couvert(q)]
    aire_nc = sum(w for _, w in nc)
    # regroupement des non couverts par cellules de 3 mm connexes
    cel = {}
    for q, w in nc:
        cel.setdefault(tuple(int(math.floor(c / 3)) for c in q), []).append((q, w))
    vus, groupes = set(), []
    for k0 in cel:
        if k0 in vus: continue
        pile, g = [k0], []
        vus.add(k0)
        while pile:
            k = pile.pop(); g += cel[k]
            for d in [(1,0,0),(-1,0,0),(0,1,0),(0,-1,0),(0,0,1),(0,0,-1)]:
                kk = (k[0]+d[0], k[1]+d[1], k[2]+d[2])
                if kk in cel and kk not in vus: vus.add(kk); pile.append(kk)
        groupes.append(g)
    groupes.sort(key=lambda g: -sum(w for _, w in g))
    print(f"{f.split('/')[-1]} | surplombs {tot:.0f} mm2, couverts a {(tot - aire_nc) / tot:.0%}, "
          f"non couverts {aire_nc:.0f} mm2 en {len(groupes)} zones")
    for g in groupes[:8]:
        pts = [q for q, _ in g]; A = sum(w for _, w in g)
        lo = Vector([min(p[i] for p in pts) for i in range(3)]); hi = Vector([max(p[i] for p in pts) for i in range(3)])
        print(f"    {A:6.0f} mm2  x {lo.x:5.1f}..{hi.x:5.1f}  y {lo.y:5.1f}..{hi.y:5.1f}  z {lo.z:5.1f}..{hi.z:5.1f}")
