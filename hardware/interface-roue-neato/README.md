# Interface imprimée entre les roues Neato et le LEGO

Le module de roue Neato pivote sur un axe acier de **4 mm de diamètre et 61 mm de long**. La pièce imprimée reprend le rôle du châssis Neato : tenir les deux bouts de cet axe. Côté robot, c'est un **bloc calé sur la grille Technic** : son dessus en escalier et ses flancs reçoivent des goujons, pour construire dessus et pour y fixer des renforts, conformément à `docs/PROTOTYPAGE.md` : le LEGO tient la géométrie, la pièce imprimée tient l'effort.

La façon dont la pièce se construit, ses versions successives et les hypothèses encore en jeu sont racontées dans [CONSTRUCTION.md](CONSTRUCTION.md).

![Le palier, ses poutres Technic et le module de roue](rendus/palier-ensemble.png)

![Vue de profil, flanc intérieur](rendus/palier-cote.png)

## Générer

```
blender --background --python hardware/interface-roue-neato/palier.py
```

Sorties : `palier-gauche.stl` et `palier-droit.stl` (le droit est le symétrique du gauche), en position d'impression, pied sur le plateau ; trois rendus dans `rendus` (iso, profil, ensemble) ; le `.blend`, non versionné. Le module de roue y figure en volumes approchés, construits sur les cotes relevées : carter, bloc moteur, roue à crampons, levier du ressort, butée et arbre de sortie. Ils servent aux dégagements, pas à reproduire la forme du carter. Tous les réglages sont dans le dictionnaire `P` en tête du script.

La maquette importe le STL du palier et lit ses cotes dans ce script : après une modification du palier, régénérer le palier, puis la maquette.

## La pièce

| Élément | Choix | Raison |
|---|---|---|
| Grille Technic | bloc de 8 x 9 tenons, faces sur les limites de cellule, trous au pas de 8 mm dans les trois directions, alignés sur les tenons du robot | un renfort Technic posé contre n'importe quelle face tombe sur la grille du robot |
| Dessus en escalier | plateau de 5 tenons à 14,9 mm au-dessus de l'axe, puis trois marches de 8 mm vers l'avant ; 45 trous de goujon verticaux | on construit dessus et on y monte des renforts ; le plateau couvre la butée avec plus de 10 mm de matière |
| Flancs | 16 trous de goujon horizontaux par face, sur le **pourtour** seulement, lamés pour la collerette, comme une poutre Technic | renforts structurels par la tranche, dont les goujons travaillent en cisaillement ; le pourtour suffit et économise une demi-heure d'impression (choix de Samuel du 2026-10-04) |
| Pied | 3 x 9 tenons, 20 trous de goujon lamés au dessous, sur le **pourtour** | il pose sur une **couronne** de poutres Technic à plat, fixée sur la plaque : seul le pourtour du dessous a besoin de trous (idée de Samuel du 2026-10-04) |
| Caisson | vide sur toute la largeur entre les flasques, devant l'axe, ouvert en dessous | le levier, le ressort, la butée et les fils y passent ; la position de la butée selon Y est encore une hypothèse, le caisson ne dépend pas d'elle |
| Butée de descente | le plafond du caisson est la surface que balaie la butée en fin de course : elle y porte sur toute sa longueur | la butée fait partie du bloc, sous plus de 10 mm de matière, au lieu d'un tampon rapporté |
| Dégagement | le volume balayé par chaque pièce du module, de 10° à 45° de bras, élargi de 1 mm, est retiré du bloc | aucun contact sur toute la course, contrôlé tous les degrés à chaque génération ; le balayage part de 10° par marge, tant que la butée haute n'est pas placée |
| Flasque intérieure | alésage **borgne**, 2,15 mm de fond, au-delà du levier du ressort | l'axe ne peut pas migrer vers le centre du robot, et le levier passe entre le tube et la flasque |
| Flasque extérieure | alésage **débouchant**, prolongé par un trou de goujon Technic lamé | l'axe s'enfile côté roue ; un **goujon 2780** enfoncé dans ce trou bouche la face et vient en butée contre l'axe, sans vis, et se retire à la main |
| Matière | PETG | le PLA flue sous charge permanente |

Impression : **couché sur le flanc intérieur** plutôt que pied sur le plateau. L'alésage de l'axe et les trous des flancs sont alors verticaux et sortent ronds ; ce sont les trous du dessus et du pied qui sortent légèrement ovales et se reprennent au foret de 4,8 mm, les goujons devant tenir à frottement dur. Les supports partent du plateau, sous le plafond du caisson et dans les dégagements.

Mesuré au trancheur le 2026-10-04 (PLA, profil `qqs-pla-prod`, couches de 0,28, 2 périmètres, 15 %, supports depuis le plateau ; durée réelle sur la QQ-S : estimation + 15 % environ) :

| Variante | Estimation | Matière |
|---|---|---|
| pied sur le plateau, avec les 128 trous | 6 h 28 | 62 cm3 |
| pied sur le plateau, remplissage 5 % | 5 h 57 | 57 cm3 |
| pied sur le plateau, sans supports (pour mesurer leur part) | 5 h 05 | 45 cm3 |
| pied sur le plateau, sans les trous de la grille | 3 h 30 | 47 cm3 |
| **sur le flanc, avec les 128 trous** | **5 h 12** | **44 cm3** |
| **sur le flanc, sans les trous de la grille** | **2 h 19** | **31 cm3** |
| sur le flanc, flancs percés au pourtour, dessous partout | 4 h 41 | 43 cm3 |
| **sur le flanc, flancs et dessous percés au pourtour (version actuelle)** | **4 h 33** | **42 cm3** |

**Ce qui coûte, ce sont les trous, pas l'intérieur.** Chaque trou de goujon ajoute ses périmètres à chaque couche : les 128 trous de la grille prennent à eux seuls environ 3 h. L'intérieur, lui, est déjà presque vide : le caisson évide tout le milieu, et les parois restantes font un à deux rangs Technic. Évider en coque de 8 mm ne laisserait de vide qu'au cœur du pied, entre les rangées avant et arrière : environ 4 cm3 sur 89, d'après le calcul de la géométrie ; et le remplissage de 15 % ne coûte qu'une demi-heure en tout. Les leviers sont donc l'orientation et le nombre de trous : ne percer que les faces qui recevront des renforts.

Le script affiche à chaque génération :

```
bloc                     8 x 9 tenons, X -6 a 58, Y -38 a 34, de -33.1 a 14.9 mm
marches                  14.9, 14.9, 14.9, 14.9, 14.9, 6.9, -1.1, -9.1
ecart entre flasques     43.7 mm, axe decale de 4.85 mm vers le carter
portee de l'axe          8.65 mm par flasque, fond borgne 2.15 mm
trous de goujon          dessus 45, flancs 16 + 16, pied 20
contacts sur la course   aucun (de 10 a 45 deg)
butee de descente        porte a 45.75 deg, roue descendue de 18.2 mm a 45 deg
montage LEGO             couronne de poutres Technic sous le pied (3 + 3 + 7 + 7 trous), 20 goujons 2780 de positionnement
volume                   91.8 cm3, soit 117 g de PETG plein
effort par palier        74 N (3 g sur une demi-masse)
pression sur l'alesage   1.1 MPa, PETG admissible ~10 MPa en statique
```

Les trous ne sont pas placés à la main : le script essaie chaque nœud de la grille sur le dessus, les flancs et le pied, et ne garde que ceux qui logent entièrement dans la matière avec 1 mm de paroi, sans croiser l'alésage, le caisson ou un autre trou. Sur les flancs et sous le pied, seul le pourtour est ensuite gardé (paramètre `peripherie`) ; le dessus garde tous ses trous, puisqu'on construit dessus. Une modification du module ou des marches redistribue les trous d'elle-même.

## Le chemin d'effort, à reprendre

**La roue pousse l'axe vers le haut.** Le palier, posé sur le pont, tend donc à s'en soulever : ses goujons verticaux travaillent à l'arrachement, qui est le mode de liaison le plus faible du LEGO. La version précédente, en chevalet, avait le même défaut, et sa description affirmait le contraire.

Deux voies, que les trous des flancs et du dessus ouvrent toutes les deux :

- des **renforts Technic goupillés sur les flancs**, vers l'épine et le pont : l'effort passe alors par des goujons en cisaillement, le cas pour lequel le Technic est fait ;
- une **structure qui repose sur le plateau** : ce qu'elle porte appuie sur le palier, qui travaille alors en compression.

**Choix de Samuel du 2026-10-04 : la première voie**, des renforts goupillés en cisaillement. La traverse imprimée entre les deux paliers reste utile : elle reprend l'écartement.

Point dur avant de dessiner les renforts : les trous des flancs du palier (Z = 52,4 + 8k dans la maquette, calés sur le dessous du pied posé sur des poutres à plat) sont décalés de 2,4 mm par rapport aux trous des poutres du pont (Z = 34 + 8k). Le flanc extérieur du palier est au ras du bord du pont (Y = 144) : une poutre Technic verticale posée contre les deux faces relierait le palier à la poutre de bord du pont par des goujons en cisaillement, à condition d'aligner les deux grilles. Cela revient à poser le pied directement sur les plaques du pont, sans poutres à plat, et à décaler la grille verticale du palier.

## Le module, d'après les cotes et les photos

**Relevé le 2026-09-22.** L'axe acier fait 4 x 61 mm. Il traverse un bossage plastique de **33 mm** dans lequel il **glisse librement** : rien ne l'arrête dans le module, ce sont les deux flasques qui font butée.

**Relevé ensuite, cotes du schéma :**

| Cote | Valeur |
|---|---|
| Diamètre de roue, crampons compris | **75 mm** |
| Largeur de bande | **13,7 mm** |
| Axe de pivot -> axe de roue | **88 mm** |
| Axe de pivot -> trou d'accroche du ressort | **44 mm** |
| Trou du ressort -> axe de roue | **93 mm** |
| Bord de la bande côté carter -> face extérieure du carter | **22 mm** |
| Axe -> carter, en arrière de l'axe, côté carter | **12 mm** (10 mm depuis la surface de l'axe) : le bloc, qui ne dépasse pas 6 mm derrière l'axe, garde 6 mm de jeu au nominal |
| Face du bossage côté carter -> bord de la bande côté roue | **9 mm** : la bande occupe 24 à 37,7 mm depuis la face côté roue, le carter finit à 59,7 mm |

Le triangle pivot, trou du ressort, axe de roue donne l'angle du levier : **82 degrés** avec la ligne pivot -> roue. Samuel l'a confirmé sur la pièce : le levier **descend vers l'avant**. Avec le bras à 30 degrés sous l'horizontale, il fait 68 degrés sous l'horizontale, et le trou du ressort est **41 mm sous l'axe et 16 mm devant**, soit à environ 41 mm du sol. L'axe de pivot, lui, est à 37,5 + 88 x sin 30 = **81,5 mm du sol**.

La roue et le moteur sont du même côté du bossage : c'est la face extérieure, celle par où l'axe s'enfile. Le codeur du moteur dépasse d'environ 3 mm au-delà de la face du bossage, à 20-30 mm en arrière de l'axe : le bloc ne doit pas s'étendre dans cette zone. C'est le cas, puisqu'il ne va pas plus loin que 6 mm derrière l'axe.

**Le tube autour de l'axe** fait 9,7 mm de diamètre. Il est moulé dans un support de 30 mm et dépasse de 1,8 mm côté roue et de 1 mm côté carter.

**Le levier du ressort** sort **juste après le tube côté carter** : il occupe de 34 à 42,7 mm depuis le bout du tube côté roue, soit 8,7 mm de large, crochet compris. Son trou d'accroche fait 2 mm, dans un tube plastique de 4,5 mm, et le ressort prend sur toute la largeur de l'extrémité. Le bras de sortie des fils est du même côté que le levier.

Pour plaquer la roue, le ressort tire le levier **vers l'avant** : son point fixe est devant le module, bas, dans le plan du levier. C'est au palier de le porter, dans le caisson ou dans le pied ; il reste à le placer, avec les cotes du ressort.

**Conséquences sur le palier :**

- la flasque côté carter est reportée au-delà du levier ; l'axe, qui glisse dans le tube, est **décalé de 4,85 mm vers le carter** pour garder la même portée des deux côtés : **8,65 mm par flasque**, 1,1 MPa sur l'alésage ;
- le levier passe sous l'axe, dans le caisson, qui le laisse libre sur toute sa course.

**La butée de descente** est le bras de sortie des fils : pointe à 28 mm de l'axe, à 33 mm du trou du ressort, donc à 131 degrés de la ligne pivot -> roue, vers l'avant et un peu vers le bas. Quand la roue descend, sa pointe monte ; le châssis Neato l'arrêtait, c'est désormais le plafond du caisson. Elle fait **11 mm** de large ; qu'elle parte du bout du tube côté roue est encore une hypothèse.

**Le moteur** fait 38,5 mm de diamètre et environ 33 mm de long selon l'axe, dont 11,5 mm au-delà du bout du tube côté roue. Son axe est à 30 mm du pivot, à 64 mm de l'axe de roue et à 33,5 mm du trou du ressort : il est **sous la ligne pivot -> roue**, à 30,5 degrés, du côté du levier (de l'autre côté, la distance au trou du ressort serait de 62 mm). Son centre est à 55 mm du sol, son point bas à 36 mm. Sa surface passe à 10,75 mm de l'axe de pivot ; le bloc, qu'il chevauche en largeur sur 11 mm, ne s'étend qu'à 6 mm derrière l'axe.

**L'arbre de sortie qui porte la roue** fait 8 mm de diamètre, avec un double méplat à 7 mm. C'est un moyeu standard, donc **la roue Neato est remplaçable par une roue imprimée** montée sur ce même arbre. La piste des roues souples de D6, bande TPU ou structure compliante façon rover, reste donc ouverte sans toucher au reste du module. Hors périmètre pour l'instant.

## Montage sur le LEGO

Le pied offre **20 trous de goujon au pas de 8 mm** sur le pourtour de son dessous (3 x 9 tenons), lamés pour la collerette. Il repose sur une **couronne de poutres Technic posées à plat**, trous verticaux : deux liftarms 1 x 3 (référence 32523) en travers, aux deux bouts, et deux liftarms 1 x 7 (référence 32524) en long, sans recouvrement. La couronne se fixe sur la plaque, le pied s'y cale par des **goujons à friction 2780**. Les trous tombent sur la grille des tenons du pont : X = 116 à 132 mm et Y = 76 à 140 mm au pas de 8 dans la maquette.

Les goujons du pied positionnent la pièce ; ils ne doivent pas tenir l'effort de la roue, qui les met à l'arrachement (voir plus haut). Dans la maquette, une **traverse imprimée** relie en plus les deux paliers, entre leurs faces intérieures.

## Schéma des cotes

`schema_cotes.py` génère `cotes-module.svg` et sa version PNG : chaque cote porte un numéro, en vert si elle est mesurée, en orange si c'est une hypothèse à mesurer. Les hypothèses de géométrie, notamment la position du levier du ressort et le sens de traction du ressort, sont écrites sous le schéma. Une mesure s'inscrit dans la liste `COTES` du script, puis le schéma se régénère.

```
python3 hardware/interface-roue-neato/schema_cotes.py
```

![Cotes du module de roue Neato](cotes-module.svg)

## Cotes encore à relever

| Cote | Ce qu'elle décide |
|---|---|
| Ressort d'origine : longueur libre, diamètre du fil (cotes 16 et 17) | le point fixe du ressort, à ajouter au palier |
| Butée haute : quelle pièce du module porte sur le châssis Neato quand la roue est rentrée, et à quel angle | la butée haute du palier, qui reprend le poids du robot sur sol plat et fixe la hauteur de caisse ; à 5° au-dessus du nominal, la roue toucherait le pont arrière |
| Forme du support moulé autour du tube | le dégagement autour de l'axe, supposé de 10 mm de rayon ; il fixe l'épaisseur du pont au-dessus de l'axe |
| Contacteur de roue pendante, s'il existait sur le châssis Neato | un capteur « roue en l'air » pour B5 |
| Brochage du connecteur, moteur et codeur | le câblage vers l'ESP32 mouvement |

## Ce que ce choix change dans la conception

Reprendre les modules Neato remplace trois choses que la maquette v0 prévoyait : le motoréducteur JGB37, la roue de 80 mm à bande TPU (D6) et le bras imprimé (D7). Trois conséquences à trancher, une fois les cotes connues :

- **Le diamètre de roue** est celui du Neato, pas 80 mm. La règle du tiers en mode dégradé (D7) se recalcule avec lui.
- **La suspension** est celle du Neato : un ressort passif. La garde pilotable de D7 devient un actionneur qui déplace le point d'accroche du ressort, ce qui est exactement la « précharge pilotée sur une suspension passive » que D7 demandait. Le palier devra alors porter ce point d'accroche mobile.
- **Le couple disponible** est celui du motoréducteur Neato, dimensionné pour la masse d'un Neato, à vérifier contre les 5 kg de la cible.
