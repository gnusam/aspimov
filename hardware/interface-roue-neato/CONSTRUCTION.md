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

Refait sur les demandes de Samuel :

- **dessus en escalier**, pour monter des renforts ou construire le reste du robot dessus : un plateau puis trois marches de 8 mm, percés de trous de goujon verticaux ;
- **flancs percés comme une poutre Technic**, pour des renforts structurels par la tranche, dont les goujons travaillent en cisaillement ;
- **butée de descente intégrée** au bloc : c'est le plafond du caisson entre les flasques, sous plus de 10 mm de matière, au lieu d'un tampon rapporté jugé trop fragile ;
- **trous au pourtour seulement** sur les flancs et sous le pied, qui pose sur une **couronne** de poutres Technic fixée sur la plaque. Chaque trou coûte environ 1,4 min d'impression : les 128 trous de la grille complète prenaient à eux seuls 3 h.

Le chemin d'effort retenu est celui des renforts Technic goupillés sur les flancs. La suspension suit le principe des aspirateurs robots : sur sol plat, la roue est en butée haute, et le ressort ne la fait descendre que dans un creux ou quand on soulève le robot.

![v2 : profil côté flanc intérieur](rendus/palier-cote.png)

### Impression d'essai, 2026-10-04

Palier gauche en PLA sur la FLSun QQ-S, couché sur le flanc intérieur pour que l'alésage et les trous des flancs sortent ronds : couches de 0,28 mm, 2 périmètres, 15 % de remplissage, supports depuis le plateau, 4 h 33 estimées pour 42 cm3. Lancée le 2026-10-04 à 16 h 48.

| Variante tranchée | Estimation | Matière |
|---|---|---|
| pied sur le plateau, grille complète de 128 trous | 6 h 28 | 62 cm3 |
| couché sur le flanc, grille complète | 5 h 12 | 44 cm3 |
| couché sur le flanc, sans trous de grille | 2 h 19 | 31 cm3 |
| **couché sur le flanc, pourtours seulement (imprimée)** | **4 h 33** | **42 cm3** |

## Ce que l'essai doit vérifier

- l'axe de 4 mm glisse dans l'alésage, avec un jeu axial de moins d'un millimètre entre le fond borgne et le goujon bouchon ;
- le goujon bouchon tient à frottement dur dans le flanc extérieur et se retire à la main ;
- le module tourne librement de la butée haute à la butée de descente, et la butée porte sur le plafond du caisson vers 45,75° de bras ;
- les goujons 2780 tiennent dans les trous du dessus et du dessous, après reprise au foret de 4,8 mm ;
- la couronne de poutres Technic s'emboîte sous le pied.

Les jeux d'impression (0,2 mm au diamètre de l'axe, 0,15 mm aux trous de goujon) se corrigent une fois sur cette pièce, puis restent les mêmes pour toutes les suivantes.

## Hypothèses en cours

| Hypothèse | Valeur retenue | Ce qu'elle décide | Comment la lever |
|---|---|---|---|
| Butée haute | au bras nominal, 30° | la hauteur de caisse sur sol plat ; 5° plus haut, la roue toucherait le pont arrière | identifier la pièce du module qui porte sur le châssis Neato roue rentrée |
| Bas de la course balayée | 10° de bras | la matière retirée autour du module, par marge | placer la butée haute |
| Support moulé autour du tube | 10 mm de rayon | l'épaisseur du pont au-dessus de l'axe, 3,9 mm | mesurer le module |
| Position de la butée de descente selon Y | partant du bout du tube côté roue (cote 21) | rien de critique : le caisson couvre toute la largeur | mesurer le module |
| Ressort d'origine | non mesuré (cotes 16 et 17) | le point fixe du ressort, encore absent du palier | mesurer longueur libre et diamètre du fil |
| Effort de dimensionnement | 74 N par palier, 3 g sur une demi-masse de 5 kg | la portée de l'axe : 1,1 MPa sur l'alésage | mesures sur le robot roulant |
| Grille verticale | trous des flancs décalés de 2,4 mm par rapport aux poutres du pont | le raccord des renforts Technic | à résoudre en dessinant les renforts |
| Turbine | bloc de 50 x 48 x 40 mm, position provisoire | elle traverse le palier gauche dans la maquette | relever la turbine et la déplacer |

## Prochaines étapes

- tirer les enseignements de l'impression d'essai et corriger les jeux ;
- placer la butée haute, puis le point fixe du ressort ;
- dessiner les renforts Technic goupillés sur les flancs ;
- imprimer le palier droit, symétrique du gauche, puis passer en PETG pour la pièce définitive.
