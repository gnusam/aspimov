# Journal des décisions d'architecture

Une entrée par décision structurante, avec son motif. L'architecture
elle-même est dans `ARCHITECTURE.md` ; ce fichier dit *pourquoi*, pour que
personne, nous compris dans six mois, ne rouvre un débat déjà tranché.

---

## D1. Le calcul lourd est déporté sur un PC par wifi

Consigne de Sam. Conséquence structurante : ce qui reste à bord n'est pas un
peu d'intelligence, c'est **tout le réflexe**. Aucune décision dont le
retard tue ne traverse le wifi.

---

## D2. Deux cartes à bord, pas cinq

Proposition de Sam : « on pourrait multiplier les esp32, un chargé de com
wifi, un qui se charge des roues, un qui se charge du lidar, l'autre de la
cam, et un qui synchronise ».

**Refusée, et voici le raisonnement.** L'intuition derrière est juste : on
veut que rien ne bloque rien. Mais le coût d'une carte n'est pas son prix,
c'est **la frontière qu'elle crée**. Chaque frontière ajoute un protocole à
concevoir, encadrer, versionner et déboguer, et un décalage d'horloge.

Trois objections, par ordre de gravité.

**L'horloge.** La fusion de capteurs vaut ce que valent ses horodatages. Sur
une seule carte, encodeurs, IMU et lidar sont datés par la même horloge,
gratuitement. Répartis sur quatre cartes, il faut synchroniser les horloges,
et tout écart résiduel dégrade directement l'odométrie et le recalage de
scans. On paierait en précision exactement ce que le cahier des charges
demande.

**La carte « qui synchronise » est un anti-motif.** Une carte dont le métier
est de coordonner les autres ajoute un saut, ajoute de la latence, et devient
le point unique de panne où toutes les enquêtes finissent. La coordination
appartient à celui qui tient la boucle de commande, pas à un arbitre séparé.

**Le besoin n'existe pas.** Lire le LDS, c'est un UART à 115200 bauds, un
filet d'eau. Une boucle de vitesse à 1 kHz sur deux moteurs occupe une
fraction de cœur. Un ESP32-S3 fait les deux sans transpirer, et il a deux
cœurs et du DMA pour que rien ne bloque rien. Le goulot d'étranglement n'est
jamais le nombre de microcontrôleurs.

**Le bon critère pour séparer** n'est pas « une fonction par puce ». C'est :

| Séparer si… | Exemple ici |
|---|---|
| temps de réaction garanti contre travail au long cours | boucle moteurs contre pipeline vidéo |
| domaine de panne distinct pour la sécurité | la carte mouvement doit survivre au plantage du reste |
| silicium fondamentalement différent | encodeur H.264 matériel |
| contrainte de câblage physique | un capteur au bout d'un long faisceau |

Appliqué au robot, ce critère donne **deux** cartes, et une troisième
seulement si la motorisation passe un jour sur des variateurs qui ont déjà
leur propre microcontrôleur.

---

## D3. Pas de stéréo à partir de deux caméras désynchronisées

Proposition de Sam : « la caméra stéréo c'est quand même intéressant, avec
des caméras de récup de laptop par ex. »

**La stéréo, oui. Cette stéréo-là, non**, et pour une raison qui n'est pas
une question de qualité d'image.

La profondeur stéréo se calcule à partir de la base, l'écart entre les deux
objectifs. Si les deux images ne sont pas prises **au même instant**, un
robot qui roule ajoute à cette base une erreur égale à sa vitesse multipliée
par le décalage.

```
base réelle       ≈ 10 cm  (deux caméras montées écartées)
erreur de base    = v × Δt = 1 m/s × 30 ms = 3 cm
⇒ 30 % d'erreur sur la base, donc ~30 % d'erreur sur la profondeur
```

Or des caméras USB de portable tournent en roue libre, chacune sur son
oscillateur : le décalage n'est ni nul, ni constant, ni mesurable. Trois
autres défauts s'ajoutent, chacun suffisant à lui seul :

- **Obturateur roulant.** L'image est balayée ligne par ligne. En mouvement,
  les deux caméras déforment la scène différemment, et l'appariement
  stéréo n'aime pas ça du tout.
- **Exposition automatique indépendante.** Deux boucles d'exposition
  séparées donnent deux luminosités différentes, ce qui casse l'appariement.
  La stéréo veut deux images identiques à la parallaxe près.
- **Base non rigide.** La profondeur est proportionnelle à la base : le
  moindre fléchissement du support change l'étalonnage.

**Ce qu'il faut si on veut de la vraie stéréo** : une seule carte portant
deux capteurs à **obturateur global**, déclenchés par le **même signal
matériel**, avec exposition liée et étalonnage fourni. C'est ce que sont les
modules stéréo du commerce, et c'est précisément ce qu'on paie dedans.

**Mais la question préalable est : a-t-on besoin de stéréo ?** Le besoin réel
est de voir un câble, une chaussette, un seuil et un pied de chaise, jusqu'à
1,2 m/s. Il est déjà couvert :

| Distance | Source de profondeur |
|---|---|
| 0 à 1 m | barrette ToF multizone, géométrie **mesurée**, sans réseau ni calcul |
| 1 à 4 m | profondeur monoculaire apprise sur le PC, plus le LDS pour les murs |
| en mouvement | structure à partir du mouvement, gratuite puisque le robot roule et que son odométrie donne l'échelle |

La stéréo dupliquerait surtout ce que ces trois-là donnent déjà. Elle reste
une amélioration légitime plus tard, avec du matériel fait pour ça.

**Un bon emploi pour les caméras de portable, en revanche**, parce qu'aucun
de ces deux-là n'exige de synchronisation :

- **Une caméra vers le bas, pour l'odométrie par flux optique.** C'est le
  principe de la souris optique. Elle corrige le patinage des roues, qui est
  exactement ce qui ruine la précision sur carrelage et sur tapis.
- **Une caméra vers l'arrière, pour l'accostage** sur la station de charge.

Et un troisième, immédiat : servir de banc d'essai pour écrire la chaîne de
perception côté PC pendant que le matériel définitif n'est pas là.

---

## D4. Le téléphone Android est un candidat sérieux, mais pour un seul poste

Proposition de Sam : « peut être que l'esp n'est finalement pas la bonne
plateforme, peut être une paire de tel Android hackée pour livrer un flux
vidéo ? »

**En paire pour de la stéréo : non**, et c'est pire que deux caméras USB.
On ajoute l'ordonnanceur d'Android entre le capteur et l'horodatage. Deux
appareils distincts ne se synchronisent pas au niveau matériel, point final.
À noter pour la culture : Android expose bien une notion de synchronisation,
`LOGICAL_MULTI_CAMERA_SENSOR_SYNC_TYPE`, mais elle concerne **les caméras
d'un même téléphone**, et la plupart des appareils y déclarent
`APPROXIMATE`, pas `CALIBRATED`.

**En exemplaire unique comme module caméra : oui, c'est crédible**, et c'est
même l'objet le moins cher qui réunisse un bon capteur, son processeur
d'image, un encodeur matériel, une radio, une centrale inertielle et une
batterie. À trente euros d'occasion, c'est difficile à battre.

Comparaison honnête pour ce poste précis :

| | Téléphone Android | Waveshare ESP32-P4 |
|---|---|---|
| Qualité d'image | bien supérieure | correcte |
| Latence du flux | plus élevée, pipeline Android | plus faible, chaîne nue |
| GPIO | aucun | 28 broches |
| Reproductibilité pour un tiers | mauvaise, « prends le même modèle » | bonne, une référence commandable |
| Travail à fournir | une application Android | de l'ESP-IDF |
| Prix | occasion, très bas | 31,99 € |

Deux remarques qui pèsent plus que le tableau. Un téléphone n'a **pas de
GPIO**, donc il ne peut jamais être la carte de pilotage : il reste un module
capteur et radio, exactement le rôle du P4. Et pour une plateforme dont le
but affiché est que d'autres la reproduisent depuis GitHub, « procure-toi ce
modèle de téléphone » est une mauvaise ligne de nomenclature.

**Décision** : on garde le P4 comme chemin principal, puisqu'il est commandé
et qu'il coûte trente euros. Le téléphone devient le **repli désigné** si le
pipeline caméra du P4 se révèle trop pénible, et l'expérience se fera à
protocole vidéo inchangé, ce qui est justement pourquoi ce protocole doit
rester propre et documenté.

---

## D5. Chenilles ou roues : roues à l'intérieur, chenilles seulement si la mission sort

Proposition de Sam : « au final je m'orienterais plus vers des chenilles, ce
n'est pas pour rien que c'est ce qu'utilisent les militaires et le BTP pour
les terrains variés ».

Le raisonnement est bon, et c'est en le poussant qu'on trouve la réponse :
**pourquoi** les militaires et le BTP les utilisent-ils ?

### Ce que la chenille apporte réellement, et à quelle condition

| Avantage | Mécanisme | Vaut-il sur un sol dur ? |
|---|---|---|
| Ne pas s'enfoncer | répartit le poids sur une grande surface, d'où une faible pression au sol | **non**, un parquet ne s'enfonce pas |
| Adhérence | les crampons cisaillent un sol déformable, boue, sable, gravier, neige | **non**, sur sol rigide l'adhérence ne dépend que du coefficient de frottement et de la charge, pas de la surface de contact |
| Franchissement | l'angle d'attaque du barbotin avant permet de monter plus haut que ne le permettrait un rayon de roue | **oui, celui-là est réel** |
| Enjambement | traverse un vide allant jusqu'à une bonne fraction de sa longueur de contact | oui, mais rarement utile à l'intérieur |

Deux des quatre avantages viennent de la **déformabilité du terrain**. Sur un
sol rigide, ils n'ont pas d'équivalent : ils ne se dégradent pas, ils
disparaissent. Un pneu de caoutchouc sur du carrelage adhère aussi bien
qu'une chenille de caoutchouc, parce que sur sol dur l'adhérence est le
produit du frottement par la charge, et élargir le contact n'augmente pas la
charge.

### Ce que la chenille coûte, et l'un des coûts est disqualifiant

**Elle tourne en dérapant.** Un engin chenillé pivote en traînant ses
chenilles en travers du sol. Trois conséquences, dont la première contredit
directement le cahier des charges.

1. **La précision s'effondre.** Le dérapage est mal modélisable et dépend du
   revêtement : la voie effective change entre carrelage, parquet et tapis.
   L'erreur de cap d'un train chenillé en virage se compte en degrés, celle
   d'un différentiel à roues sur sol dur en fractions de degré. Or la moitié
   du cahier des charges est « précis quand il faut ». **La chenille échange
   de la motricité qu'on ne peut pas utiliser contre de la précision dont on
   a besoin.**
2. **Elle marque les sols et malmène les tapis.** Chaque pivot est un
   frottement en travers. Sur parquet ou vinyle, ça marque ; sur un tapis, ça
   le chiffonne et le déplace.
3. **Chaque pivot coûte cher en énergie**, puisqu'il faut cisailler toute la
   surface de contact.

Trois autres coûts, moins fondamentaux mais bien réels dans une maison.

- **Les cheveux et les poussières.** Une chenille multiplie les interfaces
  mobiles : barbotin, galets, tendeur, maillons. Ce sont exactement les
  endroits où s'enroulent cheveux, poils et fibres de tapis. Dans
  l'environnement d'un aspirateur, c'est le pire choix possible.
- **Le déchenillage.** Une chenille saute, et particulièrement en pivotant
  sur un tapis ou en travers d'un seuil. La remettre demande des mains.
  C'est la panne classique des robots chenillés amateurs.
- **Le poids, la complexité et le bruit**, pour une machine de cinq kilos.

### Décision

**Roues motrices de grand diamètre pour l'intérieur.** Deux roues motrices de
125 à 150 mm, suspension passive, et surtout **de gros appuis arrière** :
c'est presque toujours la petite roulette ou la jupe qui accroche sur un
seuil, pas les roues motrices. Ce train tourne sur place sans râcler,
puisque les appuis arrière pivotent librement, et il garde l'odométrie
propre.

Pour aller plus haut que le tiers de diamètre, le bras basculant décrit dans
`FRANCHISSEMENT.md` reste la bonne réponse, et il peut d'ailleurs porter une
petite chenille à son extrémité plutôt qu'une roue. C'est l'architecture des
robots d'intervention : un train qui roule, des chenilles auxiliaires pour
les passages difficiles.

**Cette décision s'inverse entièrement si la mission sort de la maison.** Sur
gravier, terre, pelouse, chantier ou neige, tout le tableau du haut redevient
vrai et la chenille est le bon choix, précision réduite comprise. La question
qui tranche n'est donc pas mécanique, elle est de destination : ce robot
vit-il seulement à l'intérieur, ou aussi dehors ?

---

## D6. Roues souples : le principe des rovers est transférable, leur forme ne l'est pas

Proposition de Sam : « les robots NASA, leurs roues sont la réponse
universelle. Les roues molles de l'ESA aussi ».

Retenue, mais il faut séparer ce qui transfère de ce qui ne transfère pas,
parce que ce n'est pas la même chose que dans le cas des chenilles (D5) : ici
il reste beaucoup.

### Pourquoi les rovers ont des roues souples

Quatre raisons, et elles ne se valent pas pour nous.

| Raison | Transfère à l'intérieur ? |
|---|---|
| Pas de pneumatique possible : vide, températures, crevaison, durée de vie en années | sans objet, mais c'est ce qui a forcé l'invention |
| Régolithe meuble : la compliance élargit le contact et abaisse la pression au sol | **non**, un parquet ne s'enfonce pas |
| Rochers coupants : la roue se déforme autour au lieu d'encaisser | partiellement, sous la forme de l'absorption des chocs |
| Franchissement : la roue se déforme **sur l'arête** et l'aborde en roulant au lieu de buter | **oui, et c'est l'essentiel pour nous** |

### Ce qui transfère, et c'est plus que je ne l'aurais dit

**La compliance augmente la hauteur franchissable, pour un même diamètre.**
Une roue souple se déforme autour de la lèvre : la normale au contact tourne
favorablement et la roue monte dessus au lieu de la percuter. C'est la même
raison qui fait qu'un vélo à gros pneus peu gonflés monte un trottoir mieux
qu'un pneu dur et fin. Autrement dit, la compliance s'ajoute au diamètre au
lieu de s'y substituer.

**Elle absorbe les chocs, donc elle protège la mesure.** Une petite roue dure
qui franchit un seuil envoie une secousse dans tout le châssis : le scan du
lidar se brouille et l'IMU sature. Pour un robot dont la moitié du cahier des
charges est la précision, c'est un gain direct.

**Et surtout, elle remplace la suspension.** Une roue compliante est une
suspension sans pièce mobile, sans pivot, sans entretien. Dans un
environnement plein de cheveux et de fibres, **supprimer un mécanisme vaut
mieux que le protéger.** Ça annule le besoin de la suspension passive que
j'avais prévue sur les modules de roue.

### Une nuance que je dois corriger au passage

En écartant les chenilles (D5), j'ai écrit que sur sol rigide l'adhérence est
le produit du frottement par la charge, et que la surface de contact n'y
change rien. C'est le modèle de Coulomb, et il est une bonne approximation
pour du caoutchouc dur. Pour un élastomère souple, il est incomplet : une
part de l'adhérence vient du contact réel avec la micro-rugosité du sol, et
elle croît avec la conformation. Une roue souple adhère donc **un peu** mieux
qu'une roue dure sur carrelage.

Cela ne réhabilite pas la chenille, dont la pression de contact est trop
faible pour conformer quoi que ce soit, et qui reste disqualifiée par le
dérapage en virage et par les cheveux dans le barbotin. Mais l'argument
mérite d'être énoncé correctement.

### Ce qui ne transfère pas : la forme

Les roues à ressorts entrelacés et les jantes métalliques flexibles sont le
pire choix possible ici. Une maille, ce sont mille pièges à cheveux et à
fibres, exactement l'objection qui a tué la chenille. Bruit et marquage des
sols en prime.

**La bonne traduction indoor est une roue de grand diamètre à bande de
roulement souple et à surface fermée.** Le principe des rovers, compliance
sans air, dans une forme qui ne piège rien.

### Le prix à payer, et il touche la précision

Une roue souple a un **rayon de roulement variable sous charge**, ce qui
dégrade l'odométrie : la distance parcourue par tour n'est plus constante.
C'est le compromis central, et il se règle à la dureté de la gomme.

| Gomme | Effet |
|---|---|
| plus dure | odométrie plus propre, franchissement moins bon, plus de chocs |
| plus souple | franchit mieux, absorbe mieux, odométrie plus bruitée |

Mitigation : mesurer le rayon effectif sous la charge réelle, et s'appuyer
sur l'IMU et le recalage de scans pour le cap. Et éviter les élastomères très
souples et collants, qui marquent certains sols.

### L'expérience à faire, et elle est gratuite

C'est la rencontre parfaite avec le plan de prototypage : **des pneus
imprimés en TPU, à structure interne compliante.** C'est le descendant
direct, imprimable et gratuit, du pneu à ressorts de la NASA. On imprime
plusieurs variantes et on les compare sur le gabarit à lèvre réglable.

Paramètres à balayer, un seul à la fois :

- la dureté du TPU, de 85A à 95A,
- la géométrie interne : rayons imprimés, nid d'abeille, gyroïde, épaisseur
  de paroi,
- l'épaisseur de la bande de roulement,
- le dessin de surface, en gardant une surface **fermée**.

Mesures à relever pour chaque variante : hauteur de lèvre franchie, rayon
effectif sous charge nominale, dérive d'odométrie sur dix mètres en ligne
droite, et marquage éventuel sur un chute de parquet.

Cette expérience répond d'un coup à la question 1 de la liste du prototypage
et remplace la question de la suspension.

---

## D7. Bras tirés à hauteur pilotable, et ils remplacent le bras de franchissement

Proposition de Sam : « avoir des petites roues compliantes avec des axes
déportés plus haut comme c'est le cas sur tous les robots actuels me paraît
un combo particulièrement performant, surtout si on aboutit à un bras de
suspension contrôlable en hauteur ».

Trois réponses distinctes, une par élément de la proposition.

### Le bras déporté : oui, et voici pourquoi ça marche

L'intuition est bonne et la raison est géométrique, pas empirique.

Prenons un **bras tiré** : le pivot est en avant et en haut, la roue en
arrière et en bas. Pensez à un pendule suspendu au pivot, la roue au bout.
Quand la roue heurte une lèvre, l'obstacle la repousse vers l'arrière. Sur un
bras tiré, pousser la roue vers l'arrière la fait **remonter**, puisqu'elle
s'éloigne du point bas du pendule. La réaction de l'obstacle travaille donc
*pour* le franchissement.

Un **bras poussé**, pivot en arrière et roue en avant, fait exactement le
contraire : la poussée vers l'arrière ramène la roue vers le point bas, donc
elle s'enfonce dans la marche. C'est la mauvaise moitié du choix, et elle est
facile à faire par inadvertance en dessinant un châssis.

D'où la cote à respecter : **pivot en avant et au-dessus de l'axe de roue.**
S'y ajoutent les bénéfices classiques, débattement, roue maintenue en charge,
et une adhérence réglée par la précharge du ressort.

### Le diamètre : 80 mm est défendable, et la règle du tiers ne s'applique plus

Précision de Sam, qui recadre le débat : « quand je dis petites roues, je
pense à 80 mm, et plus de 100 ou 120 pour grandes ». Une partie du désaccord
était un écart de vocabulaire, « petit » ayant été compris au sens galet
d'aspirateur, 70 mm.

**Et l'argument du diamètre s'effondre dès que les bras sont pilotables.**

La règle du tiers de diamètre décrit une roue **passive poussée** contre un
obstacle : elle bute, et seul l'angle du contact décide. Une roue **placée**
par un bras actif relève d'un autre mécanisme. Le robot se soutient sur ses
appuis et sur la lèvre, allège une roue motrice, l'avance, la repose sur le
dessus. La hauteur franchissable n'est alors plus bornée par le diamètre mais
par la **course du bras**.

| Mode | Ce qui borne la hauteur franchissable |
|---|---|
| Roue passive poussée | environ un tiers du diamètre, soit ~27 mm à 80 mm |
| Roue placée par un bras actif | la course du bras et la géométrie de pose |

Donc 80 mm passe, et le combo proposé est cohérent.

### La contrainte se déplace vers les appuis passifs

C'est là qu'il faut regarder maintenant. Les roues motrices ont un bras qui
les soulève ; **les appuis avant et arrière n'en ont pas**. Ce sont eux qui
touchent la lèvre en premier et qui, sur le robot de Sam, accrochaient. La
règle du tiers continue de s'appliquer à eux, entière.

Trois réponses possibles, à trancher sur le banc d'essai :

- des appuis de grand diamètre, ce qui est le plus simple,
- un tablier avant incliné qui les fait monter en pente douce,
- ou des appuis eux aussi portés par un bras, ce qui ajoute des actionneurs.

### Ce qui reste comme argument pour 100 mm

Trois choses, dont une seule compte vraiment.

- **Le mode dégradé.** Si un actionneur de bras tombe en panne, on retombe
  sur une suspension passive, donc sur la règle du tiers. Le diamètre est
  alors la marge de sécurité : 27 mm à 80 mm, 33 mm à 100 mm. C'est
  l'argument le plus sérieux, et c'est un argument de fiabilité, pas de
  performance.
- **La résistance au roulement sur tapis épais**, où une roue plus grande
  s'enfonce moins dans les fibres.
- **L'absorption des chocs**, déjà largement couverte par la compliance de la
  bande (D6).

**Décision : 80 mm retenu comme hypothèse de travail, 100 mm gardé en
alternative, et c'est le banc d'essai à lèvre réglable qui tranche.** Les deux
sont compatibles avec un châssis bas.

### La hauteur pilotable : oui, et c'est la meilleure idée de la soirée

Parce qu'elle **rend le bras de franchissement inutile**. Au lieu d'ajouter un
appendice qui plante un appui devant, on pilote le mécanisme qui doit exister
de toute façon. Ce que ça débloque :

1. **La garde au sol devient une variable.** Basse pour passer sous le
   canapé, haute pour franchir un seuil. Le conflit le plus ancien des robots
   d'intérieur cesse d'être un compromis figé.
2. **Poser la roue sur la lèvre au lieu de pousser dedans.** C'est exactement
   la fonction du bras basculant, obtenue sans bras supplémentaire, sans
   poids en plus et sans masquer les capteurs de vide.
3. **Se dépiéger tout seul en soulevant son ventre.** C'est la réponse
   directe à l'échouage quotidien.
4. **Transférer la charge** vers l'avant ou l'arrière pour aider une montée.
5. **Garder le lidar à plat** sur un tapis ou un dévers, ce qui améliore la
   qualité des scans.

**Deux bras indépendants, pas un arbre commun.** L'argument est la panne
elle-même : « une roue monte, l'autre non ». Un actionneur unique ne peut
rien contre une asymétrie ; deux bras indépendants permettent de remettre le
châssis à plat alors qu'on est à cheval sur une lèvre.

### Comment le construire pour que ça ne se retourne pas contre nous

**Précharge pilotée sur une suspension passive, pas une jambe asservie.** La
nuance est essentielle. Le bras reste un bras à ressort, avec son
amortissement ; l'actionneur ne fait que déplacer sa position d'équilibre ou
sa butée. Conséquences :

- Une panne d'actionneur laisse **une suspension passive qui fonctionne**, pas
  un robot par terre.
- Un asservissement naïf ne peut pas déstabiliser la machine en luttant
  contre le terrain.

**Vis sans fin, donc irréversible.** Le bras tient sa hauteur moteur éteint,
ne consomme rien en maintien et ne s'affaisse pas à la coupure. Ordre de
grandeur du couple, pour 5 kg dont 70 % sur les roues motrices et un bras de
70 mm :

```
charge par roue ≈ 17 N  ×  0,07 m  →  environ 1,2 N·m par bras
```

Un gros servo numérique plafonne vers 0,8 N·m : insuffisant, comme pour le
bras de franchissement. Moteur à courant continu et réducteur à vis sans fin.

**Gearbox scellée, montée haut et à l'intérieur**, loin du sol et des
cheveux.

### Conséquence logicielle à ne pas oublier

**L'angle des bras entre dans le modèle d'odométrie.** Quand un bras bouge,
le point de contact se déplace en avant ou en arrière et le rayon effectif
change légèrement. Le capteur de position du bras n'est donc pas seulement un
organe de commande, c'est une **entrée de l'odométrie**. À prévoir dès le
premier modèle cinématique, sinon on cherchera longtemps une dérive
inexplicable.

### Ce que cette décision retire au projet

Le mécanisme décrit dans `FRANCHISSEMENT.md` est **abandonné comme pièce
séparée**. Ce qui en est conservé et transposé aux bras de suspension : le
calcul de couple, le choix de la vis sans fin, la séquence en sept temps, la
règle de mise d'équerre, et l'avertissement sur la descente. Le document
reste comme référence de la séquence, pas du mécanisme.

---

## D8. Le sens de franchissement est un degré de liberté, et les deux bouts du robot se spécialisent

Remarque de Sam : « ce qui est bien, c'est que sur un robot on peut choisir
de franchir un obstacle en marche arrière ».

Juste, et ça oblige à préciser un point de D7 qui restait implicite.

### La géométrie du bras tiré est directionnelle

Le mécanisme favorable décrit en D7 ne fonctionne que dans un sens. Avec un
pivot en avant et au-dessus, la roue derrière et en dessous :

| Sens de marche | Force de l'obstacle sur la roue | Ce que fait le bras |
|---|---|---|
| Avant | vers l'arrière | la roue monte et recule : **le bras aide** |
| Arrière | vers l'avant | la roue descend et avance : **le bras s'enfonce** |

En marche arrière, la roue s'écrase contre la marche au lieu de monter
dessus. Ce n'est pas un détail : c'est l'inverse exact du bénéfice recherché.

**Règle qui en découle : un franchissement en marche arrière doit toujours
être un franchissement où la roue est *posée* par le bras actif, jamais
*poussée*.** Le mode passif, lui, ne franchit qu'en avant. Et comme un
actionneur peut tomber en panne, cette asymétrie fait partie du mode dégradé
à connaître.

### Pourquoi reculer est quand même souvent le bon choix

Quatre raisons, dont deux qui touchent directement les pannes réelles.

1. **La brosse et la bouche d'aspiration sont à l'avant.** Franchir en avant,
   c'est traîner la brosse sur la lèvre, exactement là où un textile se fait
   avaler. Reculer garde l'aspiration loin de l'arête jusqu'à ce que le corps
   soit passé. C'est un argument anti-bourrage direct.
2. **Le terrain derrière est connu.** Le robot en vient : l'odométrie est
   fraîche et la zone est vérifiée. Reculer sur un endroit d'où l'on sort est
   plus sûr qu'avancer sur un endroit qu'on découvre.
3. **On peut préparer la manœuvre.** Voir l'obstacle en avançant, le mesurer,
   puis faire demi-tour et franchir. Ce n'est pas un franchissement à
   l'aveugle, c'est un franchissement documenté avant d'être exécuté.
4. **Les deux bouts n'ont pas les mêmes contraintes.** L'avant porte les
   capteurs, la brosse et l'aspiration. L'arrière ne porte rien.

### La conséquence de conception : spécialiser les deux bouts

C'est le vrai apport de la remarque. Plutôt que de chercher un robot
symétrique moyennement bon partout :

| Bout | Rôle | Conséquence de forme |
|---|---|---|
| **Avant** | percevoir et travailler | capteurs, brosse, aspiration, et un tablier qui ne doit surtout rien avaler |
| **Arrière** | franchir | longue rampe basse, gros appuis, rien qui accroche, rien qui aspire |

Le franchissement en marche arrière cesse alors d'être un repli : c'est **le
comportement conçu**. Et l'arrière n'a plus à faire de compromis avec
l'aspiration, donc il peut être dessiné uniquement pour monter.

Réserve à lever au banc d'essai : l'arrière n'a qu'un seul capteur, le
quatrième ToF à zone unique déjà prévu pour ne pas reculer dans une marche.
Un franchissement arrière préparé s'appuie sur la carte et sur la mesure
faite en avançant, pas sur une perception arrière en temps réel. Si cela se
révèle insuffisant, une caméra arrière est de toute façon dans la liste des
bons emplois des caméras de portable.

### La généralisation, qui vaut plus que le cas particulier

Un robot ne subit pas ses manœuvres, il les choisit. Le sens de marche n'est
qu'un des paramètres :

- le **sens**, avant ou arrière,
- le **point de passage** le long de la lèvre, tous ne se valent pas,
- le **cap** de présentation, qui doit être perpendiculaire,
- la **vitesse** et l'élan,
- la **hauteur des bras** au moment du contact,
- et le **nombre d'essais** avant de renoncer.

C'est un espace de manœuvres, pas une capacité binaire. Donc l'entrée
correspondante dans la carte n'est pas « il y a une lèvre ici » mais **« à cet
endroit, cette manœuvre-là fonctionne »** : sens, point, cap, vitesse,
hauteur. Une recette apprise par lieu, révisée quand elle échoue.

C'est la même mémoire que la couche des pièges connus, remplie par le
succès au lieu de l'échec.
