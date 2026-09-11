# Prototypage : LEGO pour la géométrie, impression pour les efforts

Proposition de Sam : « le lego comme élément de construction proto rapide,
avec l'impression 3D pour adapter les pièces plus complexes au châssis lego,
comme ça on peut vite itérer sur les stratégies de franchissement ».

Retenue, avec une ligne de partage à respecter, sans quoi les mesures faites
sur la maquette ne voudront rien dire.

## Pourquoi le LEGO est le bon outil ici

Pas « parce que c'est rapide ». Parce que **la grille est un système de
coordonnées**.

| Dimension | Valeur |
|---|---|
| Pas des tenons | 8 mm |
| Hauteur d'une plaque | 3,2 mm |
| Hauteur d'une brique | 9,6 mm |
| Trou et goujon Technic | 4,8 mm |
| Entraxe des trous de poutre | 8 mm |

Une position se note en nombre de tenons, se communique, se reproduit à
l'identique et se compare d'une version à l'autre. « Pivot six tenons en
avant, trois en haut » est une donnée exploitable ; un point de colle chaude
n'en est pas une. C'est exactement ce qu'il faut pour comparer des
géométries.

Et c'est justement la liste des choses que j'ai signalées comme
non rattrapables sur un châssis définitif :

- l'empattement et le diamètre des roues,
- la taille et la position des appuis arrière, qui sont ce qui accroche
  vraiment sur un seuil,
- la hauteur et la forme du tablier avant,
- la position du pivot des bras, si on y revient un jour,
- la position du centre de gravité,
- **et surtout les angles de montage des capteurs**, qui est ce qu'on voudra
  régler le plus souvent.

## La ligne de partage, à ne pas franchir

**Le LEGO tient la géométrie. Il ne tient ni les efforts, ni la précision.**

*Les efforts.* Un axe cruciforme Technic se vrille pour des couples de
l'ordre de quelques dizaines de newton-centimètres. Le pivot du bras
demandait environ 3 N·m, soit 300 N·cm : plus d'un ordre de grandeur
au-dessus. Le mécanisme de franchissement ne peut donc **pas** être en LEGO
s'il doit lever la masse réelle. Sa cinématique, oui ; ses efforts, non.

*La précision.* Un train LEGO a du jeu dans chaque engrenage et de la
flexion dans chaque poutre. Une odométrie mesurée à travers ce jeu ne
transférera pas au châssis définitif. Donc on ne règle pas des gains
d'asservissement sur la maquette, et on n'en tire aucun chiffre de
précision.

*Le poids.* Une ossature LEGO fléchit en porte-à-faux. Corollaire de montage
utile : **le lest se met bas et directement au-dessus de la ligne des
roues**, ce qui charge le LEGO en compression et non en flexion. C'est
d'ailleurs là qu'on veut la masse de toute façon.

## Le point crucial : lester la maquette

C'est l'erreur qui invaliderait tout le travail. **Une maquette légère
n'interagit pas du tout comme le robot final avec un paillasson ou une
chaussette.** Moins de masse, c'est moins d'adhérence donc une lèvre plus
dure à monter, mais c'est aussi un tapis qu'on ne fait pas bourreletter. Les
deux effets vont en sens opposés, et aucun résultat n'est transférable.

Donc : **lester la maquette à la masse cible et au centre de gravité cible**
avant toute expérience de franchissement. Le pack de cellules fait
parfaitement office de lest, ce qui a l'avantage d'être la masse réelle au
bon endroit.

## Impression 3D : imprimer l'interface, pas la brique

Règle générale : la **fonction** est dans votre géométrie, l'**interface**
est en géométrie LEGO. On n'imprime pas des briques, on imprime sa pièce avec
une semelle à tenons ou des trous de goujon dessus.

Quelques points qui font gagner une soirée :

- **Privilégier les liaisons par goujon Technic aux liaisons par tenons.**
  Une assemblage par goujons est beaucoup plus rigide qu'un empilement de
  tenons, et c'est ce qui manque à une ossature LEGO.
- **Orienter les trous de goujon axe vertical** à l'impression, pour qu'ils
  sortent ronds et non ovales.
- **Régler le jeu une fois, puis le réutiliser partout** sous forme de
  paramètre. Les tolérances LEGO sont plus serrées que celles d'une
  imprimante courante ; les stries de couche rétrécissent un trou.
- **PETG ou ABS plutôt que PLA** pour tout ce qui porte une charge ou vit
  près d'un moteur. Le PLA fluue sous charge prolongée, ce qui est exactement
  le cas d'un support qui tient une position.
- **Les moteurs sont les vrais moteurs**, jamais des moteurs LEGO : trop
  faibles et à interfaces propriétaires. Leur support est donc la première
  pièce à imprimer.

## Un troisième usage, meilleur que le châssis

Le LEGO est encore plus utile en **banc d'essai** qu'en robot, parce que là
les efforts sont nuls et le réglage est tout.

- **Un support de capteur à hauteur et angle réglables au tenon près**, pour
  caractériser la matrice ToF sur carrelage, parquet, tapis clair et tapis
  noir. C'est la mesure qui décidera de l'inclinaison définitive.
- **Un gabarit qui présente une lèvre à hauteur réglable**, pour rejouer le
  franchissement du paillasson à 10, 15, 20 et 30 mm sans attendre de
  tomber sur le vrai.

## Discipline, pour que la maquette ne devienne pas le projet

Le risque est réel et il a un nom : passer trois mois à faire un beau robot
en LEGO au lieu de construire le vrai.

Donc la maquette existe pour répondre à **une liste écrite de questions**, et
elle est démontée quand elles ont une réponse. Première version de la liste :

1. Quel diamètre de roue motrice, 80 ou 100 mm, et surtout **quel diamètre
   d'appui passif**, rendent la lèvre du paillasson non-événementielle ? Les
   appuis n'ont pas de bras pour les soulever : c'est sur eux que la règle du
   tiers de diamètre continue de mordre.
2. Quelle taille et quelle position d'appui arrière n'accroche jamais ?
3. À quelle inclinaison et quelle hauteur monter la matrice ToF pour voir une
   chaussette assez tôt sans être aveuglé par le sol en incidence rasante ?
4. Où placer les capteurs de vide pour que la marge d'arrêt soit suffisante
   au régime de travail ?
5. Quelle forme de tablier avant franchit une lèvre sans avaler un textile ?

Chaque réponse est une cote à figer dans la CAO du châssis définitif. Le jour
où les cinq sont écrites, le LEGO a fini son travail.
