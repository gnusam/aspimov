# Franchissement d'une marche

> **Statut au 11/09/2026 : le mécanisme décrit ici est abandonné comme pièce
> séparée**, remplacé par les bras de suspension à hauteur pilotable
> (`DECISIONS.md`, D7), qui rendent la même fonction sans appendice
> supplémentaire. Ce qui reste valable et transposé tel quel : le calcul de
> couple, le choix de la vis sans fin irréversible, la séquence en sept
> temps, la règle de mise d'équerre et l'avertissement sur la descente.

Consigne de Sam : « je déteste que mes robots ne puissent pas monter une
marche de quelques centimètres, on pourrait pas leur ajouter un outil qui
leur permette de monter une petite marche, genre un bras avec une roue au
bout qui puisse relever le robot quand il est proche d'une margelle ? »

Réponse courte : oui, et c'est même une famille de mécanismes éprouvée. Mais
avant d'en ajouter un, il faut savoir que **les premiers centimètres sont
gratuits** et ne demandent aucune pièce mobile.

Le choix chenilles contre roues est tranché séparément, dans `DECISIONS.md`
au point D5 : roues à l'intérieur, chenilles seulement si la mission sort de
la maison. Le présent document suppose un train à roues.

## D'abord la solution sans mécanisme

Une roue franchit une marche jusqu'à environ **un tiers de son diamètre**,
avec du couple et de l'adhérence.

| Diamètre de roue | Marche franchissable, sans rien d'autre |
|---|---|
| 70 mm, galet d'aspirateur | environ 23 mm |
| 100 mm | environ 33 mm |
| 125 mm | environ 40 mm |
| 150 mm | environ 50 mm |

Trois réglages gratuits améliorent encore ce chiffre :

- **Un tablier avant incliné**, qui transforme un contact vertical en plan
  incliné et laisse la roue mordre au lieu de buter.
- **Le centre de gravité bas et légèrement en arrière**, ce qui allège
  l'avant à la montée et empêche le salto à la descente.
- **La compliance de la bande de roulement**, qui s'ajoute au diamètre au
  lieu de s'y substituer : une roue souple se déforme sur l'arête et l'aborde
  en roulant au lieu de la percuter. Voir `DECISIONS.md`, D6, qui remplace
  aussi la suspension passive initialement prévue.

**Donc si l'objectif est « quelques centimètres », il se règle en choisissant
des roues de 125 mm, pas en ajoutant un bras.** C'est la décision la moins
chère et la plus fiable du projet, et elle est déjà dans l'architecture.

Le bras devient utile au-delà : un seuil de terrasse, une margelle, une
pièce surélevée, tout ce qui dépasse la cinquantaine de millimètres.

## Le principe du bras, correctement énoncé

L'intuition de la roue au bout du bras est bonne, mais le mécanisme ne
fonctionne pas comme on le dit spontanément. **Le bras ne soulève pas le
robot : il plante un point d'appui en avant, et ce sont les roues motrices
qui poussent le corps par-dessus.** C'est le principe des bras basculants
des robots d'intervention à chenilles, et c'est pour ça que ça marche avec
un moteur modeste.

La roue au bout du bras a deux rôles, tous deux réels :

- **Rouler au lieu de frotter** contre la face de la marche pendant la
  montée.
- **Devenir un appui roulant** qui avance sous le robot pendant que le corps
  progresse, au lieu de se planter.

Une roue **passive** suffit. Une roue motorisée demanderait d'amener la
puissance dans le bras, pour un gain marginal quand les roues principales
poussent déjà.

## Le couple, qui décide de tout le reste

C'est le calcul à faire avant de dessiner quoi que ce soit. Ordre de
grandeur pour un robot de 5 kg, dont l'avant porte la moitié du poids, avec
un bras de 120 mm :

```
charge à lever  ≈ 25 N
bras de levier  = 0,12 m
couple requis   ≈ 3 N·m
```

À comparer à ce qui existe :

| Actionneur | Couple |
|---|---|
| Servo standard | 0,2 N·m |
| Gros servo numérique | 0,5 à 0,8 N·m |
| Moteur à courant continu avec réducteur à vis sans fin | plusieurs N·m |

**Conclusion : le servo est hors jeu**, d'un facteur quatre à quinze. Il faut
un moteur avec réducteur, et **la vis sans fin est le bon choix** pour une
raison qui vaut plus que le couple : elle est **irréversible**. Le bras tient
sa position moteur éteint. Il ne consomme rien en attente et il ne laisse pas
retomber le robot en cas de coupure.

## Architecture mécanique retenue

**Un seul moteur, un seul arbre, deux bras.** Un bras central unique fait
rouler le robot de façon imprévisible ; deux bras solidaires du même arbre
gardent le châssis d'équerre, pour un moteur de plus, zéro.

Instrumentation minimale du bras : deux fins de course, rentré et sorti, plus
un capteur de position s'il faut des positions intermédiaires. Le courant du
moteur sert de détection d'effort, comme pour les roues.

## La séquence de montée

C'est ici que vit la difficulté réelle, et elle est logicielle.

1. **Détecter la marche et mesurer sa hauteur** avec la matrice ToF avant et
   la caméra. Une marche plus haute que la course des bras est une marche
   qu'on n'aborde pas.
2. **Se mettre d'équerre.** Une approche en biais est exactement ce qui
   échoue : un côté monte, l'autre non, le robot se met en travers. Cette
   étape n'est pas une politesse, c'est la condition du succès.
3. **Avancer jusqu'au contact**, confirmé par le courant moteur et non par
   l'odométrie.
4. **Descendre les bras** jusqu'à ce que les roues de bout posent sur le
   dessus de la marche.
5. **Continuer la rotation**, ce qui lève l'avant du châssis et amène les
   roues avant à hauteur du nez de marche.
6. **Avancer** : les roues avant accrochent, les bras se rétractent
   progressivement pendant que le corps progresse.
7. **Les roues arrière montent en dernier**, aidées au besoin par le tablier
   incliné.

## La descente est la moitié dangereuse

Personne n'y pense, et c'est là que les robots se cassent. En descendant une
marche, le robot **pique du nez** : il peut faire un salto ou retomber
lourdement sur l'avant. Les bras doivent donc servir de **frein et
d'appui à la descente**, ce qui veut dire que le mécanisme est conçu pour
les deux sens et que le contrôle sait dans lequel il travaille.

Corollaire : le centre de gravité en arrière, déjà recommandé, devient
obligatoire.

## Ce que cette capacité change ailleurs

Une compétence de franchissement n'est pas un module isolé, elle modifie le
reste du robot.

- **Le robot peut désormais aller là d'où il ne sait pas revenir.** La carte
  doit donc mémoriser ce qu'il a franchi, et dans quel sens il sait le
  refaire.
- **Il peut tomber de plus haut.** Les classes « ne jamais toucher »
  s'enrichissent d'une catégorie : marche trop haute pour les bras.
- **Les bras entrent dans le champ des capteurs de vide.** Déployés, ils
  seront lus comme du sol présent ou absent. Il faut masquer les zones
  concernées quand les bras sortent, sans quoi le réflexe se déclenchera sur
  son propre mécanisme. Piège classique, à câbler dans le micrologiciel dès
  la première version.
- **Le poids augmente** de quatre à six cents grammes, moteur, réducteur,
  arbre, bras et roues comprises.

## Position dans le projet

Le franchissement est une **étape tardive**, après l'autonomie. Mais il y a
une chose à faire **maintenant**, et une seule : **prévoir la géométrie**. Le
point de pivot des bras, le dégagement à l'avant et la position du centre de
gravité ne se rattrapent pas sur un châssis déjà construit.

Donc : dessiner le châssis avec les portées de pivot et le dégagement avant,
le construire sans les bras, les ajouter plus tard. Le coût aujourd'hui est
de quelques trous et un peu de place réservée.

## Ce qu'il faut savoir pour dimensionner

Une seule question ouverte, et elle décide de la course des bras : **quelle
est la hauteur réelle de la margelle à franchir ?**

| Hauteur | Réponse |
|---|---|
| jusqu'à 40 mm | des roues de 125 mm, aucun mécanisme |
| 40 à 100 mm | les bras décrits ici |
| au-delà de 150 mm | ce n'est plus une marche, c'est un escalier, et c'est un autre robot |
