# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Vues des supports d'un G-code du palier, pied sur le plateau. Repere palier : x = X + 26, y = Y - 2, z = Z - 33.1."""
import re, sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.collections import LineCollection

f, sortie = sys.argv[1], sys.argv[2]
rx = re.compile(r"([XYZE])(-?[\d.]+)")
x = y = z = 0.0; typ = ""
segs = []   # (z, type, x0, y0, x1, y1)
for l in open(f):
    if l.startswith(";TYPE:"): typ = l[6:].strip(); continue
    if not l.startswith("G1"): continue
    v = dict((k, float(c)) for k, c in rx.findall(l.split(";")[0]))
    nx, ny, nz = v.get("X", x), v.get("Y", y), v.get("Z", z)
    if "E" in v and v["E"] > 0 and ("X" in v or "Y" in v):
        segs.append((nz - 33.1, typ, x + 26, y - 2, nx + 26, ny - 2))
    x, y, z = nx, ny, nz
sup = lambda t: t.startswith("Support")
couches = sorted(set(round(s[0], 2) for s in segs))

def couche(ax, zc, titre):
    zz = min(couches, key=lambda c: abs(c - zc))
    piece = [((a, b), (c, d)) for s0, t, a, b, c, d in segs if round(s0, 2) == zz and not sup(t)]
    supp = [((a, b), (c, d)) for s0, t, a, b, c, d in segs if round(s0, 2) == zz and t == "Support material"]
    inter = [((a, b), (c, d)) for s0, t, a, b, c, d in segs if round(s0, 2) == zz and t == "Support material interface"]
    ax.add_collection(LineCollection(piece, colors="#9aa0a6", linewidths=0.6))
    ax.add_collection(LineCollection(supp, colors="#d93025", linewidths=0.8))
    ax.add_collection(LineCollection(inter, colors="#f29900", linewidths=0.8))
    ax.set_xlim(-10, 62); ax.set_ylim(-42, 38); ax.set_aspect("equal")
    ax.set_title(f"{titre}\ncouche a z = {zz:.1f} mm (repere du palier)", fontsize=10)
    ax.set_xlabel("x : vers l'avant (mm)"); ax.set_ylabel("y : vers la roue (mm)")

fig, axes = plt.subplots(2, 2, figsize=(15, 14))
# Vue de cote : coupe dans la longueur du tube (|y| < 15), x horizontal, z vertical
ax = axes[0][0]
piece = [((a, s0), (c, s0)) for s0, t, a, b, c, d in segs if not sup(t) and abs(b) < 15 and abs(d) < 15]
supp = [((a, s0), (c, s0)) for s0, t, a, b, c, d in segs if sup(t) and abs(b) < 15 and abs(d) < 15]
ax.add_collection(LineCollection(piece, colors="#9aa0a6", linewidths=0.3))
ax.add_collection(LineCollection(supp, colors="#d93025", linewidths=0.5))
ax.set_xlim(-10, 62); ax.set_ylim(-35, 18); ax.set_aspect("equal")
ax.set_title("Vue de cote, tranche entre les flasques (|y| < 15 mm)\ngris : piece, rouge : supports", fontsize=10)
ax.set_xlabel("x : vers l'avant (mm)"); ax.set_ylabel("z : hauteur (mm)")
couche(axes[0][1], 4.6, "Juste sous le toit du caisson (butee de descente)")
couche(axes[1][0], 9.9, "Juste sous le plafond au-dessus du tube")
couche(axes[1][1], -20.0, "Bas de la piece : pieds des arbres")
for a in axes.flat:
    a.grid(True, linewidth=0.2)
fig.suptitle(f"{f.split('/')[-1]} : gris = piece, rouge = support, orange = interface de support", fontsize=12)
fig.tight_layout()
fig.savefig(sortie, dpi=110)
print("ok", sortie, "couches", len(couches))
