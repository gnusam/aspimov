# Construction des supports moteurs

Le support moteur, ou palier, tient le module de roue Neato sous l'ossature LEGO du robot. Cette page raconte comment il se construit : la chaîne d'outils, les versions successives, les hypothèses encore en jeu et ce que l'impression d'essai doit vérifier. Le détail de la pièce et de ses cotes est dans le [README du dossier](README.md).

![Le palier v2, son module de roue et sa couronne de poutres Technic](rendus/palier-ensemble.png)

## La chaîne de construction

Rien n'est dessiné à la main : chaque pièce sort d'un script, et chaque génération se contrôle elle-même.

1. **Relever le module.** Un schéma coté numéroté (`schema_cotes.py` -> `cotes-module.svg`) montre en vert ce qui est mesuré et en orange ce qui est supposé. Les mesures reviennent sous la forme « numéro : valeur » et vont dans `hardware/lib_module_neato.py`, source unique des cotes pour tous les scripts.
2. **Modéliser par script.** `palier.py` construit la pièce dans Blender (bpy, bmesh, booléens). Tous les réglages sont dans le dictionnaire `P` ; les STL, les rendus et le `.blend` s'en déduisent.
3. **Dégager le module par balayage.** Les pièces du module sont décrites comme des cercles dans le plan de profil. Le script les fait tourner sur toute la course du bras, prend leur enveloppe, l'élargit de 1 mm et la retire du bloc : la pièce ne peut pas toucher le module, par construction.
4. **Caler la pièce sur la grille Technic.** Le bloc tombe sur la grille du robot, au pas de 8 mm dans les trois directions. Chaque nœud de la grille est essayé comme trou de goujon ; un trou n'est gardé que s'il loge entièrement dans la matière avec 1 mm de paroi. Sur les flancs et sous le pied, seul le pourtour est percé.
5. **Contrôler à chaque génération.** Le script vérifie, tous les degrés, qu'aucune pièce du module ne touche le palier sur la course, trouve l'angle où la butée de descente porte, calcule la pression sur l'alésage et le volume imprimé.
6. **Intégrer dans la maquette.** `maquette-lego/maquette.py` importe le STL du palier et lit ses cotes dans `palier.py`. Il liste ce que chaque palier traverse, anime le débattement des roues et contrôle ce que la roue touche sur sa course.
7. **Regarder la pièce vivante.** Une fenêtre Blender reste ouverte sur la maquette et se recharge à chaque itération, sans être fermée (addon BlenderMCP, port 9876). Le sol y est transparent pour examiner le robot par dessous.
8. **Trancher et imprimer.** PrusaSlicer en ligne de commande avec le profil de la FLSun QQ-S, plusieurs variantes chiffrées, puis impression pilotée par Klipper et suivie à distance.

![Débattement : roue en butée de descente, sol transparent](../maquette-lego/rendus/cote-descente.png)

## Les versions

### v1, 2026-09-22 : la semelle suspendue, puis le chevalet

La toute première version suspendait le palier sous deux poutres Technic en porte-à-faux : l'effort de la roue et son bras de levier passaient dans six goujons, ce que `docs/PROTOTYPAGE.md` interdit. Elle a été écartée le jour même au profit d'un **chevalet** : l'axe en haut et en arrière, une jambe qui descend en avant du module, un pied posé sur le pont avant.

![v1 : le chevalet](rendus/historique/v1-chevalet-ensemble.png)

Le chevalet était décrit comme chargeant le LEGO en compression. C'était faux, et l'erreur a été relevée le 2026-10-04 : la roue pousse l'axe vers le haut, donc un palier posé sur le pont tend à s'en soulever, et ses goujons verticaux travaillent à l'arrachement, le mode de liaison le plus faible du LEGO.

### v2, 2026-10-04 : le bloc sur la grille Technic

Refait selon ce que je voulais pouvoir faire de la pièce :

- **dessus en escalier**, pour monter des renforts ou construire le reste du robot dessus : un plateau puis trois marches de 8 mm, percés de trous de goujon verticaux ;
- **flancs percés comme une poutre Technic**, pour des renforts structurels par la tranche, dont les goujons travaillent en cisaillement ;
- **butée de descente intégrée** au bloc : c'est le plafond du caisson entre les flasques, sous plus de 10 mm de matière, au lieu d'un tampon rapporté jugé trop fragile ;
- **trous au pourtour seulement** sur les flancs et sous le pied, qui pose sur une **couronne** de poutres Technic fixée sur la plaque. Chaque trou coûte environ 1,4 min d'impression : les 128 trous de la grille complète prenaient à eux seuls 3 h.

Le chemin d'effort retenu est celui des renforts Technic goupillés sur les flancs. La suspension suit le principe des aspirateurs robots : sur sol plat, la roue est en butée haute, et le ressort ne la fait descendre que dans un creux ou quand on soulève le robot.

![v2 : profil côté flanc intérieur](rendus/palier-cote.png)

### Impression d'essai, 2026-10-04

Palier gauche en PLA sur la FLSun QQ-S, couché sur le flanc intérieur pour que l'alésage et les trous des flancs sortent ronds : couches de 0,28 mm, 2 périmètres, 15 % de remplissage, supports depuis le plateau. Lancée le 2026-10-04 à 16 h 48, terminée en **5 h 05** (4 h 33 estimées, soit +12 %), pour 17,4 m de filament, environ 42 cm3 et 52 g.

**Résistance : bonne dès ce premier réglage.** En manipulant la pièce, j'ai constaté que le premier proto imprimé était déjà très résistant. Le réglage de 2 périmètres et 15 % de remplissage est donc conservé pour les impressions suivantes ; le passage au PETG pour la pièce définitive répond au fluage du PLA sous charge permanente, pas à un manque de résistance.

**Défaut : le toit du caisson s'est effondré en boucles de filament.** Couché sur le flanc, le caisson a pour fond la flasque intérieure, pas le plateau : avec des supports « depuis le plateau seulement », aucun support n'y est monté, et la face intérieure de la flasque extérieure a été tirée en pont dans le vide sur plus de 30 mm. Le reste est sorti propre : la face côté plateau, l'alésage borgne bien rond, le plan incliné de la butée et les parois. Leçon : une cavité dont le fond est la pièce elle-même ne reçoit pas de support « depuis le plateau » ; il faut des supports partout, ou une orientation où la cavité s'ouvre vers le plateau.

**Second défaut : les trous de la face posée sur le plateau sont bouchés.** Le trancheur a soutenu le petit épaulement de leur lamage, et ce support a fermé l'entrée des trous. Vérifié dans le G-code : les supports tombent dans les trous du flanc intérieur, et une impression « supports partout » en aurait mis aussi dans tous les trous du dessus et du dessous.

**Correction, pour la deuxième impression :** plus de lamage aux trous de la grille (les poutres Technic ont le leur pour la collerette) ; trous horizontaux à l'impression en goutte tronquée pointée vers le haut ; supports partout avec un seuil de 40°, qui soutient le toit plat du caisson et laisse les trous vides. Contrôlé avant impression en recherchant les supports à l'intérieur de chaque trou dans le G-code : aucun. 4 h 55 estimées, 48 cm3.

**Troisième défaut, au montage : le module glisse de 10 mm le long de l'axe, et sa rotation coince.** Le dégagement du levier du ressort supposait une racine qui entoure l'axe, et le caisson allait jusqu'à la flasque intérieure : les deux creusaient, côté intérieur, une encoche autour de l'axe où le tube s'engageait. La face qui doit guider le bout du tube était absente. Sur la pièce, l'espace nécessaire a bien été dégagé pour que l'emplacement de l'axe puisse se positionner et battre, mais d'un des deux côtés une espèce d'encoche laisse le moteur sortir de son emplacement et se déplacer latéralement.

**Correction :** le caisson s'arrête aux bouts du tube, et le levier n'a plus que le dégagement de son bras, pris à 11 mm de l'axe. Contrôle ajouté : des rayons tirés depuis le bout du tube, sur une couronne autour de l'axe, trouvent la face à 0,5 mm des deux côtés, sur les 72 rayons. 5 h 00 estimées, 48 cm3.

### Débattement et passage du câble, 2026-10-05

Au montage, deux changements s'imposent : le bras de sortie des fils, qui sert de butée de descente, doit pouvoir remonter plus haut pour que la roue descende davantage, et le câble du moteur doit ressortir sans passer près de l'axe de rotation. `descente_max` passe de 15 à 20° : la butée porte à 50,75° de bras et la roue descend de 23,4 mm, toujours sans contact sur la course. Une fente de 7 x 14 mm, au-dessus du bout de la butée, traverse le toit jusqu'au dessus du plateau ; elle prend la place de deux trous du dessus (44 au lieu de 46).

**Piège au tranchage : les supports en grille sortent par les ouvertures.** La fente débouche sur le dessus, le caisson sous le pied. Couché sur le flanc, le support de leur plafond est élargi au-delà du surplomb par le style en grille ; il sort de la pièce et descend jusqu'au plateau le long de ces faces, en remplissant au passage, sur 1,4 mm, l'entrée de dix trous du dessus et d'un trou du pied. Le contrôle des trous dans le G-code l'a trouvé avant l'impression. La documentation de PrusaSlicer le dit : la grille « fuit » le long des parois, les supports serrés (*snug*) gardent la forme du surplomb, au prix d'une stabilité moindre pour les piliers hauts et minces, ce qui n'est pas le cas ici.

**Correction :** supports serrés (`--support-material-style snug`). Le plafond du caisson et la fente restent soutenus, le support hors de la pièce disparaît (22 points d'extrusion contre 2 416), et il ne reste qu'une miette d'interface à moins de 0,9 mm de l'entrée de deux trous de la marche, que la reprise au foret de 4,8 mm enlève. 4 h 50 estimées au lieu de 5 h 18, 46 cm3, 19 m de filament. Lancée le 2026-10-05 à 20 h 31, sans surveillance, terminée sans incident à 1 h 55 en **5 h 22** d'impression (+11 % sur l'estimation, comme la première), pour 19,0 m de filament.

| Variante tranchée | Estimation | Matière |
|---|---|---|
| pied sur le plateau, grille complète de 128 trous | 6 h 28 | 62 cm3 |
| couché sur le flanc, grille complète | 5 h 12 | 44 cm3 |
| couché sur le flanc, sans trous de grille | 2 h 19 | 31 cm3 |
| couché sur le flanc, pourtours seulement (imprimée le 2026-10-04) | 4 h 33 | 42 cm3 |
| supports partout en grille, butée à 20°, fente du câble | 5 h 18 | 50 cm3 |
| idem, supports serrés (imprimée le 2026-10-05) | 4 h 50 | 46 cm3 |
| **pied sur le plateau, tenons au dessus, supports arborescents, ponts soutenus (v4)** | **4 h 52** | **46 cm3** |

### Retour sur la troisième impression, 2026-10-06 : v4, pied sur le plateau

Trois remarques, la pièce en main :

- **Sur un LEGO, il y a des trous dessous et des bosses dessus ; là, il y avait des trous partout.** Le dessus portait des trous de goujon verticaux ; il porte maintenant **70 tenons** LEGO (4,8 mm, hauteur 1,7), un par nœud de la grille dont l'embase pose à plat sur sa marche, hors de la fente du câble.
- **Les trous des côtés ne s'emboîtent pas dans les pièces LEGO.** Couchée sur le flanc, la pièce avait ses trous de flanc verticaux à l'impression, et un trou vertical sort plus serré que dessiné ; ceux du dessus et du dessous, horizontaux, en goutte, entraient bien. Un trou vertical à l'impression reçoit désormais son propre jeu (`jeu_goujon_vertical`), à caler sur l'éprouvette.
- **Les supports n'étaient que des parois, donc le plafond avait le même problème que sans support.** Sous le plafond du caisson, il n'y avait qu'une paroi en diagonale et un îlot près de l'axe, soit **12 %** de sa surface. Le profil a `dont_support_bridges = 1` : PrusaSlicer ne soutient pas une surface tenue des deux côtés, qu'il croit pouvoir faire en pont, et le plafond du caisson en est une. Mon contrôle d'avant l'impression comptait des points de support dans le caisson sans vérifier qu'ils couvraient le plafond ; il l'annonçait soutenu à tort.

**Correction : la pièce s'imprime pied sur le plateau, avec des supports arborescents et les ponts soutenus.** Pied sur le plateau, les tenons sont verticaux et sortent sans support ; le caisson s'ouvre vers le plateau, ses supports en partent et se retirent par dessous. Soutenir les ponts aurait rempli tout ce qui en forme un : la géométrie est donc reprise pour n'en laisser aucun ailleurs. Les trous des flancs, horizontaux, sont des **gouttes pointues** sans pont plat ; ceux du pied, qui montent depuis le plateau, finissent en **cône à 45°** ; l'**alésage** de l'axe et le lamage du bouchon sont en goutte eux aussi : l'axe, que la roue pousse vers le haut, porte alors dans un vé, à 1,5 MPa au lieu de 1,1. La pointe d'une goutte monte à 1,41 fois son rayon : le choix des trous garde 1 mm de matière au-dessus d'elle, ce qui retire le rang du haut sur chaque flanc (11 trous par flanc au lieu de 15).

Contrôle refait sur le G-code, dans le repère de la pièce : **aucun** support dans un trou, dans l'alésage ni contre un tenon ; tous les surplombs soutenus sauf les rampes sous les flasques, à 40° pile, qui s'impriment sans. 4 h 52 estimées, 46 cm3.

**Éprouvette avant la v4** (`eprouvette.py`, 33 min) : un bloc de 6 x 2 tenons imprimé comme le palier, avec six trous verticaux de 4,95 à 5,45 mm sous la pièce et trois carrés de 2 x 2 tenons de 4,70, 4,80 et 4,90 mm, du plus petit au plus grand depuis le coin chanfreiné. Le trou où un goujon 2780 entre à la main et tient, et le carré qui tient une brique 2 x 2 comme une brique LEGO, donnent `jeu_goujon_vertical` et `tenon_d`.

**Je valide le tranchage avant toute impression.** Après trois impressions de 5 h ratées par des supports mal générés, je regarde d'abord ce que le trancheur a produit. `tranchage/trancher.sh palier` régénère le palier, le tranche, passe les deux contrôles (`controle_surplombs.py`, `controle_trous_tenons.py`) et dessine `rendus/supports-palier.png` : vue de côté entre les flasques et couches juste sous le toit du caisson, sous le plafond du tube et au pied des arbres. Le G-code s'ouvre ensuite dans la visionneuse de PrusaSlicer. Rien n'est lancé tant que je n'ai pas vu les supports ; ceux de la v4 ont été validés le 2026-10-06.

![Supports de la v4 : gris la pièce, rouge les supports, orange l'interface](rendus/supports-palier.png)

## Ce que l'essai doit vérifier

- l'axe de 4 mm glisse dans l'alésage, avec un jeu axial de moins d'un millimètre entre le fond borgne et le goujon bouchon ;
- le goujon bouchon tient à frottement dur dans le flanc extérieur et se retire à la main ;
- le module est guidé le long de l'axe, sans encoche où le tube s'engage ;
- le module tourne librement de la butée haute à la butée de descente, et la butée porte sur le plafond du caisson vers 50,75° de bras ;
- le câble du moteur sort par la fente sans frotter sur l'axe ni être pincé en fin de course ;
- les goujons 2780 tiennent dans les trous des flancs et du dessous, et une brique LEGO tient sur les tenons du dessus ;
- la couronne de poutres Technic s'emboîte sous le pied.

Les jeux d'impression (0,2 mm au diamètre de l'axe, 0,15 mm aux trous de goujon) se corrigent une fois sur cette pièce, puis restent les mêmes pour toutes les suivantes.

## Hypothèses en cours

| Hypothèse | Valeur retenue | Ce qu'elle décide | Comment la lever |
|---|---|---|---|
| Butée haute | au bras nominal, 30° | la hauteur de caisse sur sol plat ; 5° plus haut, la roue toucherait le pont arrière | identifier la pièce du module qui porte sur le châssis Neato roue rentrée |
| Bas de la course balayée | 10° de bras | la matière retirée autour du module, par marge | placer la butée haute |
| Support moulé autour du tube | 10 mm de rayon | l'épaisseur du pont au-dessus de l'axe, 3,9 mm | mesurer le module |
| Position de la butée de descente selon Y | partant du bout du tube côté roue (cote 21) | la position de la fente du câble, centrée sur la butée et arrêtée à la flasque extérieure | vérifier sur la pièce que le câble tombe dans la fente |
| Ressort d'origine | non mesuré (cotes 16 et 17) | le point fixe du ressort, encore absent du palier | mesurer longueur libre et diamètre du fil |
| Effort de dimensionnement | 74 N par palier, 3 g sur une demi-masse de 5 kg | la portée de l'axe : 1,5 MPa sur l'alésage en vé | mesures sur le robot roulant |
| Jeux LEGO imprimés | trous verticaux à l'impression 5,15 mm, tenons 4,80 mm | l'emboîtement des goujons sous le pied et des briques sur le dessus | éprouvette du 2026-10-06 |
| Grille verticale | trous des flancs décalés de 2,4 mm par rapport aux poutres du pont | le raccord des renforts Technic | à résoudre en dessinant les renforts |
| Turbine | bloc de 50 x 48 x 40 mm, position provisoire | elle traverse le palier gauche dans la maquette | relever la turbine et la déplacer |

## Prochaines étapes

- tirer les enseignements de l'impression d'essai et corriger les jeux ;
- placer la butée haute, puis le point fixe du ressort ;
- dessiner les renforts Technic goupillés sur les flancs ;
- imprimer le palier droit, symétrique du gauche, puis passer en PETG pour la pièce définitive, avec le même réglage de périmètres et de remplissage.
