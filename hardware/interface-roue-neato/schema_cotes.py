# SPDX-License-Identifier: CERN-OHL-S-2.0
"""Schema des cotes du module de roue Neato, avec les hypotheses en cours.

    python3 hardware/interface-roue-neato/schema_cotes.py

Produit cotes-module.svg et cotes-module.png. Les valeurs sont dans COTES :
une cote mesuree passe a mesure=True et le schema se regenere.
"""

import math
import os
import subprocess

# (numero, libelle, valeur en mm ou degres, mesure)
COTES = [
    (1, "axe de pivot -> axe de roue", 88, True),
    (2, "diamètre de roue, crampons compris", 75, True),
    (3, "axe de pivot -> centre du trou du ressort", 44, True),
    (4, "centre du trou du ressort -> axe de roue", 93, True),
    (5, "trou du ressort ; tube autour : 4,5 ; le ressort prend sur toute l'extrémité", 2, True),
    (6, "axe de pivot -> pointe de la butée (bras de sortie des fils)", 28, True),
    (7, "diamètre du tube autour de l'axe", 9.7, True),
    (8, "longueur de l'axe acier", 61, True),
    (9, "longueur du tube : 1,8 + 30 de support + 1", 33, True),
    (10, "bout du tube côté carter -> face du levier côté roue", 1, True),
    (11, "largeur de l'extrémité du levier, crochet compris", 8.7, True),
    (12, "face du bossage côté roue -> bord de la bande (33 - 9)", 24, True),
    (13, "largeur de la bande", 13.7, True),
    (14, "bord de la bande côté carter -> face extérieure du carter", 22, True),
    (15, "longueur du moteur selon l'axe, environ", 33, True),
    (16, "ressort : longueur libre, crochets compris", None, False),
    (17, "ressort : diamètre du fil et diamètre extérieur", None, False),
    (18, "axe -> carter, en arrière de l'axe (10 depuis la surface de l'axe)", 12, True),
    (19, "dépassement du moteur au-delà du bout du tube côté roue", 11.5, True),
    (20, "pointe de la butée -> centre du trou du ressort", 33, True),
    (21, "largeur de la butée (supposée partir du bout du tube côté roue)", 11, True),
    (22, "diamètre du moteur, encombrement", 38.5, True),
    (23, "axe de pivot -> axe du moteur", 30, True),
    (24, "axe du moteur -> axe de roue", 64, True),
    (25, "axe du moteur -> centre du trou du ressort", 33.5, True),
    (26, "arbre de sortie qui porte la roue, double méplat à 7", 8, True),
]

HYPOTHESES = [
    "H1  Le levier fait 82 degrés avec la ligne pivot -> roue (cotes 1, 3 et 4) et descend vers l'avant",
    "     (confirmé sur la pièce). Trou du ressort 41 mm sous l'axe, 16 mm devant, à 41 mm du sol environ.",
    "H2  Pour plaquer la roue, le ressort tire le levier vers l'avant : son point fixe est devant le module,",
    "     et c'est au palier de le porter.",
    "H3  Bras à 30 degrés sous l'horizontale au nominal (D7).",
    "H4  Le bras de sortie des fils est la butée de descente : en fin de course, sa pointe appuie sur le châssis.",
    "H5  La butée fait 131 degrés avec la ligne pivot -> roue (cotes 3, 6, 20), comme estimé sur les photos.",
    "H6  L'axe du moteur est sous la ligne pivot -> roue, à 30,5 degrés (cotes 1, 23, 24), du côté du levier :",
    "     la cote 25 le montre (34,7 calculée pour 33,5 mesurée) et j'ai validé la disposition le 22/09.",
]

W, H = 1400, 1490
ENCRE = "#1d2127"
GRIS = "#5f6873"
CORPS = "#d5dae0"
MESURE = "#0b6e3d"
HYPO = "#b0460f"


def v(c):
    return next(x for x in COTES if x[0] == c)


def angle_butee():
    """Angle entre la ligne pivot -> trou du ressort et la ligne pivot -> pointe de la butee."""
    a, b, c = v(3)[2], v(6)[2], v(20)[2]
    return math.acos((a * a + b * b - c * c) / (2 * a * b))


def angle_levier():
    """Angle entre la ligne pivot -> roue et la ligne pivot -> trou du ressort."""
    a, b, c = v(1)[2], v(3)[2], v(4)[2]
    return math.acos((a * a + b * b - c * c) / (2 * a * b))


class Svg:
    def __init__(self):
        self.l = []

    def add(self, s):
        self.l.append(s)

    def ligne(self, a, b, couleur=ENCRE, ep=1.5, tirets=None):
        d = f' stroke-dasharray="{tirets}"' if tirets else ""
        self.add(f'<line x1="{a[0]:.1f}" y1="{a[1]:.1f}" x2="{b[0]:.1f}" y2="{b[1]:.1f}" '
                 f'stroke="{couleur}" stroke-width="{ep}"{d}/>')

    def texte(self, p, t, taille=15, couleur=ENCRE, ancre="start", gras=False):
        g = ' font-weight="700"' if gras else ""
        self.add(f'<text x="{p[0]:.1f}" y="{p[1]:.1f}" font-size="{taille}" fill="{couleur}" '
                 f'text-anchor="{ancre}"{g}>{t}</text>')

    def pastille(self, p, n):
        mesure = v(n)[3]
        c = MESURE if mesure else HYPO
        self.add(f'<circle cx="{p[0]:.1f}" cy="{p[1]:.1f}" r="13" fill="#fff" stroke="{c}" stroke-width="2"/>')
        self.texte((p[0], p[1] + 5), str(n), 14, c, "middle", True)

    def cote(self, a, b, n, decal):
        """Cote entre a et b, decalee perpendiculairement de decal pixels."""
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        nx, ny = -dy / L * decal, dx / L * decal
        a2, b2 = (a[0] + nx, a[1] + ny), (b[0] + nx, b[1] + ny)
        self.ligne(a, a2, GRIS, 1, "3 3")
        self.ligne(b, b2, GRIS, 1, "3 3")
        self.add(f'<line x1="{a2[0]:.1f}" y1="{a2[1]:.1f}" x2="{b2[0]:.1f}" y2="{b2[1]:.1f}" stroke="{GRIS}" '
                 f'stroke-width="1.2" marker-start="url(#f)" marker-end="url(#f)"/>')
        self.pastille(((a2[0] + b2[0]) / 2, (a2[1] + b2[1]) / 2), n)

    def renvoi(self, cible, depuis, n):
        self.ligne(depuis, cible, GRIS, 1)
        self.add(f'<circle cx="{cible[0]:.1f}" cy="{cible[1]:.1f}" r="2.5" fill="{GRIS}"/>')
        self.pastille(depuis, n)


def vue_profil(s):
    k = 3.0                      # px par mm
    P = (330, 360)
    a = math.radians(30)
    W_ = (P[0] + v(1)[2] * k * math.cos(a), P[1] + v(1)[2] * k * math.sin(a))
    # H1 : angle du levier tire du triangle pivot, trou du ressort, axe de roue ;
    # le levier descend vers l'avant (confirme sur la pièce)
    b = a + angle_levier()
    Hk = (P[0] + v(3)[2] * k * math.cos(b), P[1] + v(3)[2] * k * math.sin(b))
    c = a + angle_levier() + angle_butee()
    F = (P[0] + v(6)[2] * k * math.cos(c), P[1] + v(6)[2] * k * math.sin(c))
    R = v(2)[2] / 2 * k

    s.texte((40, 60), "VUE DE PROFIL, dans l'axe du pivot, côté roue et moteur", 19, gras=True)
    s.ligne((40, W_[1] + R + 2), (700, W_[1] + R + 2), GRIS, 1)
    s.texte((690, W_[1] + R - 6), "sol", 13, GRIS, "end")
    s.add(f'<line x1="120" y1="95" x2="50" y2="95" stroke="{ENCRE}" stroke-width="1.5" marker-end="url(#f)"/>')
    s.texte((128, 100), "avant", 14)

    # corps du module, roue, levier, bras
    s.add(f'<line x1="{P[0]}" y1="{P[1]}" x2="{W_[0]:.1f}" y2="{W_[1]:.1f}" stroke="{CORPS}" '
          f'stroke-width="80" stroke-linecap="round"/>')
    s.add(f'<circle cx="{W_[0]:.1f}" cy="{W_[1]:.1f}" r="{R:.1f}" fill="none" stroke="{ENCRE}" stroke-width="7" '
          f'stroke-dasharray="6 4"/>')
    s.add(f'<circle cx="{W_[0]:.1f}" cy="{W_[1]:.1f}" r="{R - 12:.1f}" fill="none" stroke="{ENCRE}" stroke-width="1.5"/>')
    s.add(f'<circle cx="{W_[0]:.1f}" cy="{W_[1]:.1f}" r="{v(26)[2] / 2 * k:.1f}" fill="{ENCRE}"/>')
    s.renvoi((W_[0], W_[1]), (W_[0] + 55, W_[1] + 75), 26)
    s.add(f'<line x1="{P[0]}" y1="{P[1]}" x2="{Hk[0]:.1f}" y2="{Hk[1]:.1f}" stroke="#8a939d" '
          f'stroke-width="22" stroke-linecap="round"/>')
    s.add(f'<line x1="{P[0]}" y1="{P[1]}" x2="{F[0]:.1f}" y2="{F[1]:.1f}" stroke="#8a939d" '
          f'stroke-width="14" stroke-linecap="round"/>')
    s.add(f'<circle cx="{Hk[0]:.1f}" cy="{Hk[1]:.1f}" r="5" fill="#fff" stroke="{ENCRE}"/>')
    s.add(f'<circle cx="{P[0]}" cy="{P[1]}" r="{v(7)[2] / 2 * k:.1f}" fill="#fff" stroke="{ENCRE}" stroke-width="2"/>')
    s.add(f'<circle cx="{P[0]}" cy="{P[1]}" r="6" fill="{ENCRE}"/>')

    # moteur (H6) : sous la ligne pivot -> roue, du cote du levier
    am = math.acos((v(23)[2] ** 2 + v(1)[2] ** 2 - v(24)[2] ** 2) / (2 * v(23)[2] * v(1)[2]))
    M = (P[0] + v(23)[2] * k * math.cos(a + am), P[1] + v(23)[2] * k * math.sin(a + am))
    s.add(f'<circle cx="{M[0]:.1f}" cy="{M[1]:.1f}" r="{v(22)[2] / 2 * k:.1f}" fill="#aeb5bd" fill-opacity="0.55" '
          f'stroke="{ENCRE}" stroke-dasharray="6 3"/>')
    s.add(f'<circle cx="{M[0]:.1f}" cy="{M[1]:.1f}" r="3" fill="{ENCRE}"/>')
    s.texte((M[0] + 14, M[1] - 18), "moteur", 13, ENCRE)

    # ressort (H2) : zigzag vers l'avant
    pts, n, L = [], 12, -150
    for i in range(n + 1):
        x = Hk[0] - 12 + L * i / n
        y = Hk[1] + (0 if i in (0, n) else (-9 if i % 2 else 9))
        pts.append(f"{x:.1f},{y:.1f}")
    s.add(f'<polyline points="{" ".join(pts)}" fill="none" stroke="{HYPO}" stroke-width="2"/>')
    s.ligne(Hk, (Hk[0] - 12, Hk[1]), HYPO, 2)
    fx = Hk[0] - 12 + L
    s.add(f'<circle cx="{fx:.1f}" cy="{Hk[1]:.1f}" r="5" fill="{HYPO}"/>')
    s.texte((fx - 4, Hk[1] + 30), "point fixe du ressort,", 13, HYPO)
    s.texte((fx - 4, Hk[1] + 47), "au palier (H2)", 13, HYPO)

    s.texte((P[0] + 20, P[1] + 40), "pivot", 14)
    s.texte((Hk[0] - 14, Hk[1] - 22), "levier du ressort", 14, ancre="end")
    s.texte((F[0] - 14, F[1] - 12), "butée, sortie des fils", 14, ancre="end")

    # angle H3
    s.ligne(P, (P[0] + 150, P[1]), GRIS, 1, "5 4")
    s.add(f'<path d="M {P[0] + 110} {P[1]} A 110 110 0 0 1 {P[0] + 110 * math.cos(a):.1f} {P[1] + 110 * math.sin(a):.1f}" '
          f'fill="none" stroke="{GRIS}"/>')
    s.texte((P[0] + 158, P[1] + 5), "30 degrés (H3)", 13, GRIS)

    s.cote(P, W_, 1, 95)
    s.ligne(P, M, MESURE, 1.2, "4 3")
    s.pastille(((P[0] + M[0]) / 2 + 14, (P[1] + M[1]) / 2), 23)
    s.ligne(M, W_, MESURE, 1.2, "4 3")
    s.pastille(((M[0] + W_[0]) / 2 + 14, (M[1] + W_[1]) / 2 - 10), 24)
    s.renvoi((M[0] - v(22)[2] / 2 * k * 0.7, M[1] + v(22)[2] / 2 * k * 0.7), (M[0] - 60, M[1] + 110), 22)
    s.ligne(M, Hk, MESURE, 1.2, "4 3")
    s.pastille(((M[0] + Hk[0]) / 2, (M[1] + Hk[1]) / 2 + 14), 25)
    s.cote((W_[0] + R, W_[1] - R), (W_[0] + R, W_[1] + R), 2, -30)
    s.cote(P, Hk, 3, -45)
    s.ligne(Hk, W_, HYPO, 1.2, "7 5")
    m = (Hk[0] + 0.7 * (W_[0] - Hk[0]), Hk[1] + 0.7 * (W_[1] - Hk[1]))
    s.pastille((m[0] + 18, m[1]), 4)
    s.renvoi((Hk[0] - 3, Hk[1] + 4), (Hk[0] - 20, Hk[1] + 70), 5)
    s.cote(P, F, 6, 30)
    s.ligne(F, Hk, MESURE, 1.2, "7 5")
    s.pastille(((F[0] + Hk[0]) / 2 - 18, (F[1] + Hk[1]) / 2), 20)
    s.renvoi((P[0] + 2, P[1] - 17), (P[0] + 20, P[1] - 80), 7)


def vue_dessus(s):
    k = 4.0
    x0, yP = 880, 620            # x0 : face du bossage cote roue ; yP : axe
    s.texte((760, 60), "VUE DE DESSUS, arrière en haut", 19, gras=True)
    s.add(f'<line x1="1330" y1="200" x2="1330" y2="120" stroke="{ENCRE}" stroke-width="1.5" marker-end="url(#f)"/>')
    s.texte((1320, 215), "arrière", 14, ancre="end")
    s.texte((x0 - 8, yP + 150), "côté roue", 14, ancre="end")
    s.texte((x0 - 8, yP + 168), "et moteur", 14, ancre="end")

    xb = x0 + v(9)[2] * k
    lb = v(7)[2] * k
    # carter, moteur, roue
    xc = x0 + (v(12)[2] + v(13)[2] + v(14)[2]) * k
    yc = yP - v(18)[2] * k
    s.add(f'<rect x="{x0 + v(12)[2] * k:.1f}" y="{yP - 330}" width="{xc - x0 - v(12)[2] * k:.1f}" height="{yc - yP + 330:.1f}" '
          f'fill="{CORPS}" stroke="{ENCRE}"/>')
    s.texte((xc - 8, yP - 300), "carter", 14, ancre="end")
    xm = x0 - v(19)[2] * k
    am = math.acos((v(23)[2] ** 2 + v(1)[2] ** 2 - v(24)[2] ** 2) / (2 * v(23)[2] * v(1)[2]))
    ym = yP - v(23)[2] * math.cos(math.radians(30) + am) * k
    rm = v(22)[2] / 2 * k
    s.add(f'<rect x="{xm:.1f}" y="{ym - rm:.1f}" width="{v(15)[2] * k:.1f}" height="{2 * rm:.1f}" fill="#aeb5bd" '
          f'fill-opacity="0.85" stroke="{ENCRE}"/>')
    s.texte((xm + 4, ym + rm - 8), "moteur", 12)
    xr = x0 + v(12)[2] * k
    lr = v(13)[2] * k
    yr0, yr1 = yP - 76 * k - v(2)[2] / 2 * k, yP - 76 * k + v(2)[2] / 2 * k
    s.add(f'<rect x="{xr:.1f}" y="{yr0:.1f}" width="{lr:.1f}" height="{yr1 - yr0:.1f}" rx="6" '
          f'fill="#4a525c" stroke="{ENCRE}"/>')
    s.texte((xr + lr / 2, yr0 - 10), "roue", 14, ancre="middle")

    # bossage et axe
    xa = (x0 + xb) / 2 - v(8)[2] / 2 * k
    s.add(f'<rect x="{xa:.1f}" y="{yP - 8}" width="{v(8)[2] * k:.1f}" height="16" fill="#c9ccd1" stroke="{ENCRE}"/>')
    s.add(f'<rect x="{x0}" y="{yP - lb / 2:.1f}" width="{xb - x0:.1f}" height="{lb:.1f}" fill="#30363d" stroke="{ENCRE}"/>')
    s.texte(((x0 + xb) / 2, yP + 5), "bossage", 13, "#fff", "middle")

    # levier du ressort, juste apres le tube cote carter, qui descend vers l'avant
    xl = xb + v(10)[2] * k
    el = v(11)[2] * k
    avance = v(3)[2] * math.cos(math.radians(180 - 30) - angle_levier()) * k
    yl = yP + avance
    s.add(f'<rect x="{xl:.1f}" y="{yP + lb / 2:.1f}" width="{el:.1f}" height="{avance - lb / 2:.1f}" '
          f'fill="#8a939d" stroke="{ENCRE}"/>')
    s.texte((xl + el + 10, yl - 4), "levier du ressort", 13, ENCRE)
    # butee (bras de sortie des fils), cote roue, qui pointe vers l'avant
    ab = math.radians(180 - 30) - angle_levier() - angle_butee()
    avb = v(6)[2] * math.cos(ab) * k
    s.add(f'<rect x="{x0}" y="{yP + lb / 2:.1f}" width="{v(21)[2] * k:.1f}" height="{avb - lb / 2:.1f}" '
          f'fill="#8a939d" stroke="{HYPO}" stroke-dasharray="5 3"/>')
    s.texte((x0 - 8, yP + avb - 4), "butée", 13, ENCRE, "end")
    s.cote((x0, yP + avb), (x0 + v(21)[2] * k, yP + avb), 21, 22)
    s.texte((xl + el + 10, yl + 12), "(descend vers l'avant)", 13, GRIS)

    s.cote((xa, yP), (xa + v(8)[2] * k, yP), 8, 170)
    s.cote((x0, yP + lb / 2), (xb, yP + lb / 2), 9, 120)
    s.cote((xb, yP + lb / 2), (xl, yP + lb / 2), 10, 40)
    s.cote((xl, yl), (xl + el, yl), 11, 30)
    s.cote((x0, yr0), (xr, yr0), 12, -40)
    s.cote((xr, yr0), (xr + lr, yr0), 13, -40)
    s.cote((xr + lr, yP - lb / 2 - 30), (xc, yP - lb / 2 - 30), 14, -25)
    s.renvoi((xm + 2, ym + rm - 20), (xm - 50, ym + rm + 20), 19)
    s.cote((xm, ym - rm), (xm + v(15)[2] * k, ym - rm), 15, 20)
    s.ligne((xc, yP), (xc + 40, yP), GRIS, 1, "3 3")
    s.cote((xc, yc), (xc, yP), 18, -30)
    s.ligne((x0, yP - 360), (x0, yP + 120), GRIS, 0.8, "2 4")


def legende(s):
    y = 860
    s.ligne((40, y - 30), (W - 40, y - 30), GRIS, 1)
    s.texte((40, y), "COTES, en mm", 17, gras=True)
    s.add(f'<circle cx="220" cy="{y - 5}" r="8" fill="#fff" stroke="{MESURE}" stroke-width="2"/>')
    s.texte((234, y), "mesurée", 14, MESURE)
    s.add(f'<circle cx="330" cy="{y - 5}" r="8" fill="#fff" stroke="{HYPO}" stroke-width="2"/>')
    s.texte((344, y), "hypothèse, à mesurer", 14, HYPO)
    for i, (n, lib, val, mes) in enumerate(COTES):
        col, lig = divmod(i, 13)
        x, yy = 40 + col * 680, y + 32 + lig * 24
        c = MESURE if mes else HYPO
        txt = "?" if val is None else (f"{val:g}")
        s.texte((x, yy), f"{n:>2}", 14, c, gras=True)
        s.texte((x + 30, yy), lib, 14)
        s.texte((x + 620, yy), txt, 14, c, "end", gras=mes)
    y2 = y + 32 + 13 * 24 + 20
    s.texte((40, y2), "HYPOTHÈSES", 17, gras=True)
    for i, h in enumerate(HYPOTHESES):
        s.texte((40, y2 + 26 + i * 20), h.replace("  ", "  "), 14)


def main():
    s = Svg()
    s.add(f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}" '
          f'font-family="DejaVu Sans, Helvetica, Arial, sans-serif">')
    s.add('<defs><marker id="f" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="8" markerHeight="8" '
          f'orient="auto-start-reverse"><path d="M0,0 L10,5 L0,10 z" fill="{GRIS}"/></marker></defs>')
    s.add(f'<rect width="{W}" height="{H}" fill="#ffffff"/>')
    s.ligne((740, 40), (740, 800), GRIS, 1)
    vue_profil(s)
    vue_dessus(s)
    legende(s)
    s.add("</svg>")
    ici = os.path.dirname(os.path.abspath(__file__))
    svg = os.path.join(ici, "cotes-module.svg")
    with open(svg, "w") as f:
        f.write("\n".join(s.l))
    subprocess.run(["rsvg-convert", "-o", os.path.join(ici, "cotes-module.png"), svg], check=True)


main()
