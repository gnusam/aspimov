# Maquette LEGO v0 de la plateforme

Première implantation de la plateforme sur la grille LEGO : ossature, bras tirés, roues, appuis, batterie, lidar, perception avant, électronique, et volumes réservés pour l'aspiration. Elle applique `docs/PROTOTYPAGE.md` : **le LEGO tient la géométrie, les pièces imprimées tiennent les efforts.**

![Vue iso](rendus/iso.png)

## Générer et ouvrir

Le script est la source. Le `.blend` et les rendus s'en déduisent et se régénèrent en une dizaine de secondes. Le palier vient de son propre script : le régénérer d'abord s'il a changé.

```
blender --background --python hardware/interface-roue-neato/palier.py
blender --background --python hardware/maquette-lego/maquette.py
blender --background --python hardware/maquette-lego/maquette.py -- --bras 45 --roue 100
blender hardware/maquette-lego/maquette.blend
```

Dans une fenêtre Blender déjà ouverte, le même script reconstruit la scène sans toucher à la vue, et sans rendus ni sauvegarde. Par le socket BlenderMCP (localhost:9876), pour recharger la fenêtre après chaque modification :

```
python3 -c "import socket,json; s=socket.create_connection(('localhost',9876)); s.sendall(json.dumps({'type':'execute_code','params':{'code':'import runpy; runpy.run_path(\"hardware/maquette-lego/maquette.py\", run_name=\"__main__\")'}}).encode()); print(s.recv(65536).decode())"
```

Le chemin passé à `run_path` est relatif au dossier de lancement de Blender : le donner en absolu en cas de doute.

Le `.blend` n'est pas versionné. Tous les réglages sont dans le dictionnaire `P` en tête de `maquette.py`, exprimés en tenons (8 mm) partout où la grille s'applique. Le sol est transparent et ne se sélectionne pas, pour examiner le robot par dessous.

| Couleur | Nature |
|---|---|
| gris | ossature LEGO, géométrie seulement |
| orange | pièces imprimées en PETG, tout ce qui porte un effort |
| sombre, vert, violet | composants réels |
| bleu translucide | volumes réservés : bac à poussière, brosse et bouche |
| disque rouge translucide | plan de balayage du lidar |

## Implantation

Repère : X vers l'avant, Y vers la gauche, Z vers le haut, origine au sol au centre du châssis.

| Zone | Étendue | Contenu |
|---|---|---|
| Pont avant | X 112 à 144 mm, pleine largeur | bac, turbine, mât caméra, billes porteuses |
| Épine centrale | X -40 à 112 mm, \|Y\| <= 56 mm | batterie, **directement au-dessus de la ligne des roues**, et appui du pont avant |
| Baies des modules | X -40 à 112 mm, \|Y\| > 56 mm | modules de roue Neato, libres de monter et descendre |
| Pont arrière | X -120 à -40 mm, pleine largeur | tiroir ESP32 mouvement, BMS |
| Pont supérieur | X -160 à 48 mm, sur colonnes 2x2 de 5 briques | lidar, carte P4 |
| Pieds de palier | X 112 à 136 mm, au droit de chaque module | couronne de quatre poutres Technic à plat sous le pied de chaque palier, traverse imprimée entre les deux |
| Module avant imprimé | X 144 à 176 mm | tablier incliné, pare-chocs, support de la matrice ToF |
| Module arrière imprimé | X -176 à -120 mm | rampe de franchissement, chapes des roulettes |

Encombrement : 352 x 351 mm hors tout, lidar à 146 mm de haut. La largeur vient des modules : 77 mm chacun, palier compris.

![Vue de côté](rendus/cote.png)

**Modules de roue Neato sur bras tirés (D7).** Le bras n'est plus à dessiner : c'est le module Neato lui-même, moteur à codeur, réducteur et roue de 75 mm compris. Son axe de pivot est à 88 mm de l'axe de roue, à 9,75 tenons en avant de l'origine et à 81,5 mm du sol. À 30°, l'axe des roues tombe sur X = 1,8 mm et la garde sous l'ossature est de 30 mm. Toutes les cotes du module sont dans `hardware/lib_module_neato.py`, source unique partagée avec le palier.

**Palier imprimé, bloc sur la grille Technic.** Il tient les deux bouts de l'axe de 4 x 61 mm et pose sur le pont avant par son pied, en avant du module. Son dessus en escalier et ses flancs sont percés au pas de 8 mm, alignés sur les tenons du robot, pour construire dessus et y goupiller des renforts. La roue pousse l'axe vers le haut : tant qu'aucun renfort ne relie le palier à l'ossature, ce sont les goujons du pied qui le retiennent, à l'arrachement. Le chemin d'effort est à reprendre, voir [interface-roue-neato](../interface-roue-neato). Une **traverse imprimée** relie les deux paliers.

**Ce que les modules imposent à l'implantation.** Ils font 77 mm de large avec leur palier, et s'étendent de l'arrière de la roue jusqu'à 105 mm en avant du pivot. Trois conséquences, toutes visibles dans le script :

- la caisse passe de 256 à **288 mm de large**, sans quoi le carter entre dans l'épine et dans la batterie ;
- le pont avant recule à X 112 : devant lui, les baies sont libres sur toute la hauteur, et c'est l'épine qui le porte ;
- le pied des paliers pose sur le pont avant, sur des poutres Technic à plat : c'est la seule chose que ce pont porte vraiment.

**Batterie 6S4P.** 24 cellules couchées selon X, 6 de front, 2 couches, 2 de long : 111 x 130 x 37 mm. Elle loge entre les deux moteurs avec 3 mm de jeu de chaque côté, posée bas et au-dessus des roues, ce qui charge le LEGO en compression comme le demande `PROTOTYPAGE.md`. Le pack étant assemblé maison, ce bloc n'est qu'une première implantation : les groupes de cellules peuvent être répartis dans le robot (voir `docs/ARCHITECTURE.md`).

**Appuis.** Deux billes porteuses de 25 mm à l'avant, de part et d'autre de la brosse, et deux roulettes folles de 50 mm à l'arrière, logées sous la rampe. Diamètres et positions sont des paramètres, puisque ce sont les questions 1 et 2 de la liste du prototypage.

![Pont bas, étage supérieur masqué](rendus/dessus-pont-bas.png)

## Ce que le script contrôle

À chaque génération, le script affiche :

```
angle des bras          30 deg
garde sous l'ossature   30.0 mm
axe des roues           X = 1.8 mm
masse estimee           4.13 kg
lest pour 5 kg          0.87 kg, a poser bas au-dessus de la ligne des roues
centre de gravite       X = 8.0  Y = 4.6  Z = 58.9 mm
  ecart a l'axe roues   +6.2 mm (negatif = en arriere)
appuis passifs          au sol
plan de balayage lidar  Z = 131.4 mm
occultation du lidar    aucune, marge 5 mm
palier gauche           Turbine Delta (a mesurer)
palier droit            aucune interference
```

La masse est une estimation par poste ; elle sert à dimensionner le lest qui ramène la maquette aux 5 kg des calculs de D7. Le décalage latéral de 4,6 mm vient de la turbine, seule d'un côté.

Les deux dernières lignes listent ce que chaque palier traverse dans la maquette, hors les poutres sur lesquelles il pose. **La turbine traverse le palier gauche**, comme elle traversait déjà le pied de la version précédente : elle est à déplacer, ses cotes sont d'ailleurs encore à relever.

La nomenclature LEGO sort en fin de rapport : 36 briques 2x2, 29 plaques, 36 poutres Technic pour cette version.

## Débattement des roues

**Principe, que j'ai rappelé le 2026-10-04 :** comme sur tout aspirateur robot, la roue est en **butée haute** sur sol plat. Le poids du robot la plaque contre cette butée, qui fixe la hauteur de caisse et donc celle de la brosse ; le ressort ne sert qu'à la faire descendre dans un creux, ou quand on soulève le robot, jusqu'à la butée de descente. Ce n'est pas une suspension complète façon kart. Dans la maquette, la butée haute est au bras nominal, 30°.

La maquette anime les modules de roue autour de leur axe de pivot, caisse fixe. Images 1 à 120, Espace pour lancer ; les repères de la ligne de temps portent l'angle du bras :

| Image | Bras | Position |
|---|---|---|
| 1 | 30° | butée haute, sol plat |
| 60 à 75 | 50,75° | butée de descente en appui sur le plafond du palier |
| 120 | 30° | retour en butée haute |

Le même balayage est contrôlé à chaque génération : le rapport liste, pour chaque pièce de la maquette, les pièces du module qui la touchent et sur quelle plage d'angle, puis ce que la roue toucherait si elle montait au-delà de la butée haute. Le sol est exclu, puisque la roue le traverse caisse fixe. Au 2026-10-05, butée de descente portée de 15 à 20° sous le nominal :

```
course des roues        butee haute 30 deg, butee de descente 50.75 deg, caisse fixe
  Turbine Delta (a mesurer) : Boucle du ressort gauche, Levier du ressort gauche, de 32.3 a 50.5 deg
au-dessus de la butee   contact a 5 deg plus haut : Pont arriere, Traverse arriere -44 0, Traverse arriere -44 1
```

La descente est libre, hormis la turbine déjà signalée. **La butée haute doit être franche** : 5° au-dessus, soit environ 7 mm à la roue, la bande touche le bord avant du pont arrière. Elle reste à placer (voir [interface-roue-neato](../interface-roue-neato)).

Le contact entre le module et son palier est contrôlé par le script du palier, sur la course.

## Ce que la maquette révèle déjà

**Des appuis rigides aux deux bouts annulent la garde pilotable.** C'est le premier résultat, et il touche D7. Avec quatre appuis fixés à la caisse, deux devant et deux derrière, la hauteur de caisse est imposée par les appuis, pas par les bras :

| Angle des bras | Garde visée | Ce qui se passe réellement |
|---|---|---|
| 10° | 9 mm | appuis enfoncés de 21 mm : impossible, les appuis portent et les roues se délestent |
| 30° | 30 mm | appuis au sol, configuration nominale |
| 50° | 47 mm | appuis décollés de 17 mm : seules les roues portent, la caisse bascule |

Le bras pilotable change donc **l'assiette** et la **répartition de charge**, pas la garde. C'est déjà utile pour poser une roue sur une lèvre ou délester un bout. Pour qu'il change aussi la garde, il faut l'une des deux options que D7 mentionnait sans trancher :

- des appuis montés sur ressort, qui suivent la caisse,
- ou un seul bout à appuis, l'autre bout porté par les roues, ce qui déplace les roues vers une extrémité et change toute l'implantation.

**À décider avant de construire la maquette physique.**

**Le lidar est haut.** Le plan de balayage est à 131 mm, le sommet à 146 mm, contre une centaine pour un Neato. La hauteur vient de l'empilement batterie, puis pont supérieur, puis socle du lidar. Passer sous le canapé n'est pas un objectif de la v0, mais c'est la première cote à regagner.

## Cotes approximatives, à relever sur les pièces

| Pièce | Cotes utilisées |
|---|---|
| Lidar Neato XV | socle 100 x 76 x 20 mm, tourelle 70 mm de diamètre sur 30 mm, plan à 15 mm |
| Turbine Delta | 50 x 48 x 40 mm |
| Module de roue Neato | cotes relevées, voir `hardware/lib_module_neato.py` et `interface-roue-neato/cotes-module.svg` |
| Waveshare ESP32-P4 | 90 x 65 x 16 mm |

## Hors périmètre de la v0

Le vérin à vis sans fin des bras : dans la maquette, l'angle est un paramètre. Le câblage. La forme de la coque.
