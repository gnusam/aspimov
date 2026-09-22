# Interface imprimée entre les roues Neato et le LEGO

Le module de roue Neato pivote sur un axe acier de **4 mm de diamètre et
61 mm de long**. La pièce imprimée reprend le rôle du châssis Neato : tenir
les deux bouts de cet axe. Côté robot, elle se fixe sous l'ossature LEGO par
des goujons Technic verticaux, conformément à `docs/PROTOTYPAGE.md` : le LEGO
tient la géométrie, la pièce imprimée tient l'effort.

![Le palier, ses poutres Technic et le module de roue](rendus/palier-ensemble.png)

![Vue de profil](rendus/palier-cote.png)

## Générer

```
blender --background --python hardware/interface-roue-neato/palier.py
```

Sorties : `palier-gauche.stl` et `palier-droit.stl` (le droit est le
symétrique du gauche), en position d'impression, semelle sur le plateau ;
trois rendus dans `rendus` (iso, profil, ensemble) ; le `.blend`, non
versionné. Le module de roue y figure en volumes approchés, construits sur
les cotes relevées : carter, bloc moteur, roue à crampons, levier du
ressort, butée et arbre de sortie. Ils servent aux dégagements, pas à
reproduire la forme du carter. Un contrôle d'interpénétration entre le
palier et chaque volume du module tourne à chaque génération. Tous les réglages
sont dans le dictionnaire `P` en tête du script.

## La pièce

| Élément | Choix | Raison |
|---|---|---|
| Deux flasques | l'axe porte dans chacune, avec 0,5 mm de jeu contre le tube côté roue et contre le levier côté carter | reprend l'appui d'origine aux deux bouts de l'axe |
| Flasque intérieure | alésage **borgne**, 2 mm de fond, placée au-delà du levier du ressort | l'axe ne peut pas migrer vers le centre du robot, et le levier passe entre le tube et la flasque |
| Flasque extérieure | alésage **débouchant**, prolongé par un trou de goujon Technic de 8 mm, lamé pour la collerette | l'axe s'enfile côté roue par ce trou, sans démonter le palier |
| Butées de l'axe | fond borgne côté intérieur ; côté extérieur, un **goujon Technic** (2780) enfoncé dans le prolongement de l'alésage bouche la face et vient en butée contre l'axe | l'axe glisse librement dans le bossage du module : c'est le palier qui l'arrête dans les deux sens. Pas de vis : le goujon se retire à la main pour sortir l'axe, et sa moitié qui dépasse peut accrocher une pièce LEGO |
| Pied | 3 x 4 tenons, 7,2 mm d'épaisseur, 12 trous de goujon lamés, à 33,1 mm sous l'axe | il **porte sur le pont LEGO** : l'effort descend dans la matière imprimée, le LEGO travaille en compression et les goujons ne font que positionner |
| Forme | chevalet : l'axe en haut et en arrière, la jambe qui descend en avant du module jusqu'au pied | une semelle suspendue à des poutres Technic mettrait tout l'effort de la roue dans six goujons, ce que `PROTOTYPAGE.md` interdit |
| Tampon de butée | face inclinée au-dessus de la butée du module, côté roue, parallèle à celle-ci en fin de course | arrête la descente de la roue après 15 degrés, soit 18 mm à la roue ; réglable par `descente_max` |
| Matière | PETG | le PLA flue sous charge permanente |

Impression : pied sur le plateau, les trous de goujon du pied sortent donc
ronds. L'alésage de l'axe et le trou du goujon bouchon sont
alors horizontaux et sortent légèrement ovales : ils se reprennent au foret,
4,1 mm pour l'axe et 4,8 mm pour le goujon, qui doit tenir à frottement
dur.

Contrôle d'effort affiché par le script : 74 N par palier (3 g sur une
demi-masse de 5 kg), soit **1,1 MPa** de pression sur l'alésage pour une
portée de 8,65 mm par flasque. Le PETG en supporte une
dizaine en statique : la portée n'est pas le point faible.

## Le module, d'après les cotes et les photos

**Relevé le 2026-09-22.** L'axe acier fait 4 x 61 mm. Il traverse un bossage
plastique de **33 mm** dans lequel il **glisse librement** : rien ne l'arrête
dans le module, ce sont les deux flasques qui font butée.

**Relevé ensuite, cotes du schéma :**

| Cote | Valeur |
|---|---|
| Diamètre de roue, crampons compris | **75 mm** |
| Largeur de bande | **13,7 mm** |
| Axe de pivot -> axe de roue | **88 mm** |
| Axe de pivot -> trou d'accroche du ressort | **44 mm** |
| Trou du ressort -> axe de roue | **93 mm** |
| Bord de la bande côté carter -> face extérieure du carter | **22 mm** |
| Axe -> carter, en arrière de l'axe, côté carter | **12 mm** (10 mm depuis la surface de l'axe) : la flasque intérieure, qui ne dépasse pas 6 mm derrière l'axe, garde 6 mm de jeu au nominal |
| Face du bossage côté carter -> bord de la bande côté roue | **9 mm** : la bande occupe 24 à 37,7 mm depuis la face côté roue, le carter finit à 59,7 mm |

Le triangle pivot, trou du ressort, axe de roue donne l'angle du levier :
**82 degrés** avec la ligne pivot -> roue. Samuel l'a confirmé sur la pièce : le
levier **descend vers l'avant**. Avec le bras à 30 degrés sous
l'horizontale, il fait 68 degrés sous l'horizontale, et le trou du ressort
est **41 mm sous l'axe et 16 mm devant**, soit à environ 41 mm du sol. L'axe de
pivot, lui, est à 37,5 + 88 x sin 30 = **81,5 mm du sol**.

La roue et le moteur sont du même côté du bossage : c'est la face
extérieure, celle par où l'axe s'enfile. Le codeur du moteur dépasse
d'environ 3 mm au-delà de la face du bossage, à 20-30 mm en arrière de
l'axe : la flasque extérieure ne doit pas s'étendre dans cette zone. C'est
le cas, puisqu'elle ne va pas plus loin que 6 mm derrière l'axe.

**Le tube autour de l'axe** fait 9,7 mm de diamètre. Il est moulé dans un
support de 30 mm et dépasse de 1,8 mm côté roue et de 1 mm côté carter.

**Le levier du ressort** sort **juste après le tube côté carter** : il
occupe de 34 à 42,7 mm depuis le bout du tube côté roue, soit 8,7 mm de
large, crochet compris. Son trou d'accroche fait 2 mm, dans un tube
plastique de 4,5 mm, et le ressort prend sur toute la largeur de
l'extrémité. Le bras de sortie des fils est du même côté que le levier.

Pour plaquer la roue, le ressort tire le levier **vers l'avant** : son
point fixe est devant le module, bas, dans le plan du levier. C'est au
palier de le porter, par un bras qui descend en avant ; il reste à le
placer, avec les cotes du ressort.

**Conséquences sur le palier :**

- la flasque côté carter est reportée au-delà du levier ; l'axe, qui glisse
  dans le tube, est **décalé de 4,85 mm vers le carter** pour garder la même
  portée des deux côtés : **8,65 mm par flasque**, 1,1 MPa sur l'alésage ;
- le levier passe sous l'axe : la semelle, au-dessus, reste pleine.

**La butée de descente** est le bras de sortie des fils : pointe à 28 mm de
l'axe, à 33 mm du trou du ressort, donc à 131 degrés de la ligne pivot ->
roue, vers l'avant et un peu vers le bas. Quand la roue descend, sa pointe
monte ; le châssis Neato l'arrêtait, c'est désormais le tampon du palier.
Elle fait **11 mm** de large ; qu'elle parte du bout du tube côté roue est
encore une hypothèse.

**Le moteur** fait 38,5 mm de diamètre et environ 33 mm de long selon l'axe,
dont 11,5 mm au-delà du bout du tube côté roue.
Son axe est à 30 mm du pivot, à 64 mm de l'axe de roue et à 33,5 mm du trou
du ressort : il est **sous la ligne pivot -> roue**, à 30,5 degrés, du côté
du levier (de l'autre côté, la distance au trou du ressort serait de 62 mm).
Son centre est à 55 mm du sol, son point bas à 36 mm. Sa surface passe à
10,75 mm de l'axe de pivot ; la flasque extérieure, qu'il chevauche en
largeur sur 11 mm, ne s'étend qu'à 6 mm derrière l'axe : 4,75 mm de jeu au
nominal, et il faudrait plus de 90 degrés de compression pour qu'il la
touche.

**L'arbre de sortie qui porte la roue** fait 8 mm de diamètre, avec un
double méplat à 7 mm. C'est un moyeu standard, donc **la roue Neato est
remplaçable par une roue imprimée** montée sur ce même arbre. La piste des
roues souples de D6, bande TPU ou structure compliante façon rover, reste
donc ouverte sans toucher au reste du module. Hors périmètre pour l'instant.

## Montage sur le LEGO

Le pied offre **12 trous de goujon au pas de 8 mm**, 3 en profondeur et 4 en
largeur, lamés pour la collerette. Il repose sur des **poutres Technic
posées à plat** (liftarm 1 x 3, référence 32523), dont les trous sont
verticaux, et se cale dessus par des **goujons à friction 2780**.

Le point important est le sens de l'effort : la roue pousse le palier vers
le haut, le pied appuie sur les poutres, les poutres sur le pont. Le LEGO ne
travaille qu'en compression, comme le demande `PROTOTYPAGE.md`, et les
goujons ne servent qu'à empêcher la pièce de glisser. Dans la maquette, une
**traverse imprimée** relie en plus les deux paliers.

## Schéma des cotes

`schema_cotes.py` génère `cotes-module.svg` et sa version PNG : chaque cote
porte un numéro, en vert si elle est mesurée, en orange si c'est une
hypothèse à mesurer. Les hypothèses de géométrie, notamment la position du
levier du ressort et le sens de traction du ressort, sont écrites sous le
schéma. Une mesure s'inscrit dans la liste `COTES` du script, puis le schéma
se régénère.

```
python3 hardware/interface-roue-neato/schema_cotes.py
```

![Cotes du module de roue Neato](cotes-module.svg)

## Cotes encore à relever

| Cote | Ce qu'elle décide |
|---|---|
| Profil du module, pris dans l'axe du pivot, avec un réglet | l'angle et la longueur des deux leviers, donc la hauteur de la semelle |
| Débattement angulaire du module entre ses butées | les dégagements sous l'ossature |
| Ressort d'origine : longueur libre, diamètre du fil | le second point d'accroche, à ajouter au palier |
| Contacteur de roue pendante, s'il existait sur le châssis Neato | un capteur « roue en l'air » pour B5 |
| Brochage du connecteur, moteur et codeur | le câblage vers l'ESP32 mouvement |

## Ce que ce choix change dans la conception

Reprendre les modules Neato remplace trois choses que la maquette v0
prévoyait : le motoréducteur JGB37, la roue de 80 mm à bande TPU (D6) et le
bras imprimé (D7). Trois conséquences à trancher, une fois les cotes connues :

- **Le diamètre de roue** est celui du Neato, pas 80 mm. La règle du tiers
  en mode dégradé (D7) se recalcule avec lui.
- **La suspension** est celle du Neato : un ressort passif. La garde
  pilotable de D7 devient un actionneur qui déplace le point d'accroche du
  ressort, ce qui est exactement la « précharge pilotée sur une suspension
  passive » que D7 demandait. Le palier devra alors porter ce point
  d'accroche mobile.
- **Le couple disponible** est celui du motoréducteur Neato, dimensionné
  pour la masse d'un Neato, à vérifier contre les 5 kg de la cible.

`maquette-lego/maquette.py` reprendra les modules Neato une fois ces cotes
relevées.
