# Maquette LEGO v0 de la plateforme

Première implantation de la plateforme sur la grille LEGO : ossature, bras
tirés, roues, appuis, batterie, lidar, perception avant, électronique, et
volumes réservés pour l'aspiration. Elle applique `docs/PROTOTYPAGE.md` :
**le LEGO tient la géométrie, les pièces imprimées tiennent les efforts.**

![Vue iso](rendus/iso.png)

## Générer et ouvrir

Le script est la source. Le `.blend` et les rendus s'en déduisent et se
régénèrent en une dizaine de secondes.

```
blender --background --python hardware/maquette-lego/maquette.py
blender --background --python hardware/maquette-lego/maquette.py -- --bras 45 --roue 100
blender hardware/maquette-lego/maquette.blend
```

Le `.blend` n'est pas versionné. Tous les réglages sont dans le dictionnaire
`P` en tête de `maquette.py`, exprimés en tenons (8 mm) partout où la grille
s'applique.

| Couleur | Nature |
|---|---|
| gris | ossature LEGO, géométrie seulement |
| orange | pièces imprimées en PETG, tout ce qui porte un effort |
| sombre, vert, violet | composants réels |
| bleu translucide | volumes réservés : bac à poussière, brosse et bouche |
| disque rouge translucide | plan de balayage du lidar |

## Implantation

Repère : X vers l'avant, Y vers la gauche, Z vers le haut, origine au sol au
centre du châssis.

| Zone | Étendue | Contenu |
|---|---|---|
| Pont avant | X 40 à 144 mm, pleine largeur | bac, turbine, paliers de pivot, mât caméra, billes porteuses |
| Épine centrale | \|Y\| <= 56 mm | batterie, **directement au-dessus de la ligne des roues** |
| Baies moteur | X -40 à 40 mm, \|Y\| > 56 mm | motoréducteurs, libres de monter et descendre avec les bras |
| Pont arrière | X -120 à -40 mm, pleine largeur | tiroir ESP32 mouvement, BMS |
| Pont supérieur | X -160 à 48 mm, sur colonnes 2x2 de 5 briques | lidar, carte P4 |
| Module avant imprimé | X 144 à 176 mm | tablier incliné, pare-chocs, support de la matrice ToF |
| Module arrière imprimé | X -176 à -120 mm | rampe de franchissement, chapes des roulettes |

Encombrement : 352 x 327 mm hors tout, lidar à 146 mm de haut.

![Vue de côté](rendus/cote.png)

**Bras tirés (D7).** Pivot à 7 tenons en avant de l'origine et à 72 mm du
sol, entraxe 64 mm (un bras à 9 trous), roue derrière et en dessous. À 30°,
l'axe des roues tombe sur X = 0,6 mm et la garde sous l'ossature est de
30 mm. Le bras, sa bride moteur et le palier sont imprimés : 1,2 N·m par bras
sort du domaine du LEGO.

**Batterie 6S4P.** 24 cellules couchées selon X, 6 de front, 2 couches,
2 de long : 111 x 130 x 37 mm. Elle loge entre les deux moteurs avec 3 mm de
jeu de chaque côté, posée bas et au-dessus des roues, ce qui charge le LEGO
en compression comme le demande `PROTOTYPAGE.md`.

**Appuis.** Deux billes porteuses de 25 mm à l'avant, de part et d'autre de
la brosse, et deux roulettes folles de 50 mm à l'arrière, logées sous la
rampe. Diamètres et positions sont des paramètres, puisque ce sont les
questions 1 et 2 de la liste du prototypage.

![Pont bas, étage supérieur masqué](rendus/dessus-pont-bas.png)

## Ce que le script contrôle

À chaque génération, le script affiche :

```
angle des bras          30 deg
garde sous l'ossature   30.0 mm
axe des roues           X = 0.6 mm
masse estimee           4.00 kg
lest pour 5 kg          1.00 kg, a poser bas au-dessus de la ligne des roues
centre de gravite       X = 1.0  Y = 4.6  Z = 57.8 mm
  ecart a l'axe roues   +0.4 mm (negatif = en arriere)
appuis passifs          au sol
plan de balayage lidar  Z = 131.4 mm
occultation du lidar    aucune, marge 5 mm
```

La masse est une estimation par poste ; elle sert à dimensionner le lest
qui ramène la maquette aux 5 kg des calculs de D7. Le décalage latéral de
4,6 mm vient de la turbine, seule d'un côté.

La nomenclature LEGO sort en fin de rapport : 36 briques 2x2, 24 plaques,
18 poutres Technic pour cette version.

## Ce que la maquette révèle déjà

**Des appuis rigides aux deux bouts annulent la garde pilotable.** C'est le
premier résultat, et il touche D7. Avec quatre appuis fixés à la caisse,
deux devant et deux derrière, la hauteur de caisse est imposée par les
appuis, pas par les bras :

| Angle des bras | Garde visée | Ce qui se passe réellement |
|---|---|---|
| 10° | 9 mm | appuis enfoncés de 21 mm : impossible, les appuis portent et les roues se délestent |
| 30° | 30 mm | appuis au sol, configuration nominale |
| 50° | 47 mm | appuis décollés de 17 mm : seules les roues portent, la caisse bascule |

Le bras pilotable change donc **l'assiette** et la **répartition de
charge**, pas la garde. C'est déjà utile pour poser une roue sur une lèvre
ou délester un bout. Pour qu'il change aussi la garde, il faut l'une des
deux options que D7 mentionnait sans trancher :

- des appuis montés sur ressort, qui suivent la caisse,
- ou un seul bout à appuis, l'autre bout porté par les roues, ce qui
  déplace les roues vers une extrémité et change toute l'implantation.

**À décider avant de construire la maquette physique.**

**Le lidar est haut.** Le plan de balayage est à 131 mm, le sommet à
146 mm, contre une centaine pour un Neato. La hauteur vient de l'empilement
batterie, puis pont supérieur, puis socle du lidar. Passer sous le canapé
n'est pas un objectif de la v0, mais c'est la première cote à regagner.

## Cotes approximatives, à relever sur les pièces

| Pièce | Cotes utilisées |
|---|---|
| Lidar Neato XV | socle 100 x 76 x 20 mm, tourelle 70 mm de diamètre sur 30 mm, plan à 15 mm |
| Turbine Delta | 50 x 48 x 40 mm |
| Motoréducteur | 37 mm de diamètre, 70 mm de corps, type JGB37-520 avec codeur |
| Waveshare ESP32-P4 | 90 x 65 x 16 mm |

## Hors périmètre de la v0

Le vérin à vis sans fin des bras : dans la maquette, l'angle est un
paramètre. Le détail des brides et paliers imprimés, qui sont des volumes.
Le câblage. La forme de la coque.
