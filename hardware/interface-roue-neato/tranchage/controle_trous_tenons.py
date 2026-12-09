# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Controle des supports d'un G-code du palier : rien dans les trous, rien contre les tenons.

    blender --background --python controle_trous_tenons.py -- <pied|flanc> fichier.gcode...


Repere : flanc (rotate-x 90) x = X + 26, y = Z - 38, z = -Y - 9.1 ; pied x = X + 26, y = Y - 2, z = Z - 33.1.
1. extrusions de support dans un trou de goujon ;
2. extrusions de support contre un tenon ;
(la couverture des surplombs est dans controle_surplombs.py)
"""
import os, re, runpy, sys
from mathutils import Vector

ns = runpy.run_path(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "palier.py"), run_name="palier_diag")
P = ns["P"]
ns["vider_scene"](); C = ns["cotes"](); palier = ns["construire"](C)
trous, tenons, prof = C["trous"], C["tenons"], P["trou_prof"]
rt = P["tenon_d"] / 2
demi = P["module_largeur"] / 2 + P["jeu_lateral"]

rx = re.compile(r"([XYZE])(-?[\d.]+)")
args = sys.argv[sys.argv.index("--") + 1:]
orient = args[0]
for f in args[1:]:
    x = y = z = 0.0; typ = ""; dans_trous = {}; contre_tenons = {}; couvert = set(); n = 0
    for ligne in open(f):
        if ligne.startswith(";TYPE:"): typ = ligne[6:].strip(); continue
        if not ligne.startswith("G1"): continue
        v = dict((k, float(c)) for k, c in rx.findall(ligne.split(";")[0]))
        nx, ny, nz = v.get("X", x), v.get("Y", y), v.get("Z", z)
        if "E" in v and v["E"] > 0 and ("X" in v or "Y" in v) and typ.startswith("Support"):
            for i in range(5):
                px = x + (nx - x) * i / 4; py = y + (ny - y) * i / 4
                p = (Vector((px + 26, nz - 38, -py - 9.1)) if orient == "flanc" else Vector((px + 26, py - 2, nz - 33.1))); n += 1
                for genre, o, d in trous:
                    t = (p - o).dot(d); r = ((p - o) - d * t).length
                    if 0.3 < t <= prof and r < 2.3:
                        k = (genre, round(o.x), round(o.y), round(o.z)); dans_trous[k] = dans_trous.get(k, 0) + 1
                        break
                for o in tenons:
                    if o.z - 0.1 < p.z < o.z + P["tenon_h"] + 0.6 and (Vector((p.x, p.y)) - Vector((o.x, o.y))).length < rt + 0.6:
                        k = (round(o.x), round(o.y), round(o.z)); contre_tenons[k] = contre_tenons.get(k, 0) + 1
                        break
        x, y, z = nx, ny, nz
    print(f"{f.split('/')[-1]} | points {n} | trous touches {len(dans_trous)} | tenons touches {len(contre_tenons)}")
    for k, c in sorted(dans_trous.items()): print("    trou", k, c)
    for k, c in sorted(contre_tenons.items()): print("    tenon", k, c)
