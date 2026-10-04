# Plateforme robotique open source — architecture

Cadrage du 10/09/2026. Consignes de Sam, dans l'ordre où elles sont
arrivées :

> « le but c'est une plateforme open source, où tout est sur GitHub. Je veux
> faire ma propre batterie, je veux être maître de la navigation, embarquer
> de la vision, de l'apprentissage, de la télécommande FPV, de l'IA et tout.
> Le lidar du Neato on le garde, mais je veux le renforcer avec un flux de
> capture d'images. Je veux un robot rapide quand il faut et précis quand il
> faut, je ne veux plus de robot rebondissant qui se tape partout et qui est
> en PLS dès la moindre bosse ou chose qui traîne. »

> « ça sera de la 18650 de récupe avec un BMS dédié. Le pilotage du robot se
> fera par du petit niveau de calcul type ESP32, le calcul lourd sera
> déporté sur un PC plus musclé via wifi. »

Du stock de robots donneurs, il ne reste que le LDS du Neato, la turbine
Delta et les cellules. Tout le reste de ce document part de la fonction.

## Le principe : réflexe à bord, intelligence déportée

Un robot du commerce se cogne parce que son pare-chocs *est* son capteur
d'obstacle. Il faut inverser les rôles, et le calcul déporté ajoute une
deuxième inversion : ce qui reste à bord n'est pas *un peu* d'intelligence,
c'est **tout le réflexe**.

La ligne de partage est celle du temps de réaction, pas celle de la
difficulté :

| À bord, sur l'ESP32 | Sur le PC, par wifi |
|---|---|
| asservissement de vitesse des roues | SLAM et carte |
| lecture encodeurs, IMU, ToF, pare-chocs | carte de traversabilité |
| lecture du LDS et régulation de son plateau | planification et couverture |
| enveloppe de sécurité locale | segmentation par apprentissage |
| détection de contact au courant moteur | décisions de haut niveau, IA |
| lecture du BMS et coupure | FPV et téléopération |
| chien de garde du lien | entraînement des modèles |

Règle qui découle de tout le reste : **aucune décision dont le retard tue
n'a le droit de traverser le wifi.** Le PC dit où aller, jamais quand
freiner.

## Ce que l'ESP32 doit posséder

**L'enveloppe de sécurité locale.** Le LDS est branché sur l'ESP32 en
série : il consomme peu, et l'ESP32 peut à la fois réguler la vitesse du
plateau en PWM et calculer, sur chaque tour, la distance libre dans la
direction du mouvement. S'il n'y a plus la place de s'arrêter, il s'arrête,
sans demander au PC. Les ToF vers le bas et l'assiette de l'IMU complètent :
bord de marche, ventre qui touche, roue en l'air.

**La détection de contact par le courant.** Un shunt sur chaque pont en H
suffit : un couple qui monte sans que la vitesse suive, c'est un contact ou
un patinage. Le robot le sait en quelques millisecondes, bien avant que le
pare-chocs ne s'écrase. Le pare-chocs redevient ce qu'il aurait toujours dû
être, un arrêt d'urgence de dernier recours.

**Le chien de garde du lien.** Trois seuils, à régler mais à prévoir dès le
premier jour :

| Silence du PC | Comportement |
|---|---|
| au-delà de 200 ms | rampe de décélération vers l'arrêt |
| au-delà de 2 s | arrêt complet, moteurs libres |
| au-delà de 10 s | position de repos, attente, tentative de reconnexion |

**Un piège désormais évité par construction : le wifi et l'asservissement
sur le même cœur.** La pile wifi d'un ESP32 monopolise le processeur par
salves et introduit de la gigue, ce qui est incompatible avec une boucle
serrée. Le partage en deux cartes décrit à la section suivante l'élimine :
**la carte mouvement n'a pas de wifi du tout.** Elle ne parle qu'en série à
la carte de perception, et ses cœurs restent entièrement à elle.

Motorisation : commencer par des moteurs à balais avec réducteur et
encodeurs, boucle de vitesse à 1 kHz. Ça donne déjà les deux régimes et la
détection de contact au courant. Le sans-balais en commande vectorielle est
une amélioration ultérieure, pas un prérequis.

## Les deux cartes de bord

Décision du 10/09, sur proposition de Sam : la carte vidéo est le
**Waveshare ESP32-P4-Module-DEV-KIT**, à 31,99 €. Elle règle mieux que prévu
le problème posé plus haut, parce que le wifi n'y tourne pas sur le
processeur applicatif : un ESP32-C6 s'en charge et parle au P4 en SDIO. La
gigue de la pile wifi ne peut donc plus polluer une boucle de calcul.

Caractéristiques vérifiées sur la documentation Waveshare :

| Poste | Valeur |
|---|---|
| Processeur | ESP32-P4, double cœur RISC-V |
| Mémoire | 32 Mo de PSRAM dans le boîtier, 16 Mo de flash NOR |
| Sans-fil | ESP32-C6 en coprocesseur, wifi 6 et BT 5, liaison SDIO |
| Caméra | MIPI-CSI 2 voies, ISP intégré, compatible OV5647 |
| Encodage | H.264 et JPEG matériels, 1080p à 30 images par seconde |
| Entrées-sorties | 28 GPIO programmables sur l'embase 2×20 |
| Autres | Ethernet, 4 ports USB, MIPI-DSI |

**Mais une seule carte ne suffit pas, et il ne faut pas essayer.** Le P4
pourrait techniquement tout faire, y compris les moteurs. Mêler une boucle
de sécurité à temps de réaction garanti et un pipeline vidéo gourmand en
DMA sur la même puce, c'est créer un couplage qui se paiera tard : un
blocage de bande passante PSRAM ou un bug de pipeline caméra fera de la
gigue sur le frein. Le coût de la séparation est de deux euros.

| Carte | Ce qu'elle possède |
|---|---|
| **ESP32-C6/C3 « mouvement »** (tiroir) | moteurs, encodeurs, shunts de courant, IMU, ToF, BMS, LDS, pare-chocs, arrêt d'urgence, **et l'enveloppe de sécurité** |
| **ESP32-P4 « perception et lien »** | caméra, encodage H.264, wifi, dialogue avec le PC, relais des consignes |

Le LDS est branché sur la carte mouvement, pas sur le P4 : c'est le réflexe
qui en a besoin. Les scans remontent au P4 par la liaison série entre les
deux cartes, ce qui est un filet d'eau à côté de la vidéo.

**Conséquence sur la profondeur, à assumer.** Cette carte donne *une* caméra
couleur, pas de stéréo ni de capteur de profondeur. La profondeur vient donc
de deux sources complémentaires :

- **Estimation monoculaire par réseau, sur le PC.** Les modèles de
  profondeur métrique monoculaire sont bons aujourd'hui, et ils tournent
  exactement là où le calcul se trouve.
- **Une matrice ToF multizone** sur la carte mouvement, décrite en détail à
  la section suivante. Géométrie mesurée, jamais apprise, pour le champ
  proche où une erreur coûte une collision, et disponible sans réseau.

Profondeur apprise pour le lointain, profondeur mesurée pour le proche.
C'est la répartition honnête.

La caméra reste le vrai capteur d'obstacle, comme prévu : le LDS ne fait
que la localisation. Un chiffre suffit à le justifier.

```
LDS Neato ≈ 5 Hz -> à 1,2 m/s, 24 cm parcourus entre deux tours complets
```

**Trois réserves d'achat**, à traiter avant de commander.

1. **La caméra n'est pas incluse**, et un module MIPI quelconque ne
   marchera pas : chaque capteur demande son pilote. Prendre le module
   OV5647 que la documentation de la carte cite, avec sa nappe.
2. **ESP-IDF, pas Arduino.** La documentation renvoie à ESP-IDF pour cette
   carte, donc la chaîne d'outils n'est pas celle du lecteur bq40z50 de ce
   dépôt. Ce n'est pas grave, mais c'est une chaîne à installer et à
   apprendre.
3. **L'écosystème est jeune.** Le pipeline caméra coûtera des soirées. Le
   protocole vidéo doit rester propre pour qu'un repli sur un Pi Zero 2 W
   reste possible sans rien casser ailleurs.

**Cadeau inattendu : le port Ethernet.** Sur l'établi, on développe et on
débogue en filaire, à pleine bande passante et sans aucune variable wifi.
On débranche seulement quand le reste marche. Ça vaut des heures.

**Transport du FPV.** Pas de Linux à bord, donc pas de WebRTC sur le robot.
Le P4 envoie du H.264 en RTP sur UDP, et c'est le PC qui réexpose le flux en
WebRTC vers le navigateur. C'est plus simple et plus propre que l'inverse.

## Le téléphone Android comme grappe de capteurs

Retenu au titre de la décision D4 comme repli caméra, le téléphone a un
second intérêt, plus original : ce n'est pas une caméra, c'est **une grappe
de capteurs déjà assemblée et déjà alimentée**.

| Ce qu'un téléphone apporte | Valeur pour ce robot |
|---|---|
| Caméra et son processeur d'image | meilleure que tout module à ce prix |
| Centrale inertielle et magnétomètre | déjà étalonnés, déjà fusionnés par le système |
| Baromètre, sur beaucoup de modèles | détection de changement d'étage, gratuite |
| Capteur ToF d'autofocus, sur certains | un télémètre de plus |
| Microphone | détection de blocage et de patinage **au son**, piste peu explorée |
| Écran | un visage, un état, un afficheur de diagnostic à bord |
| Batterie | son propre onduleur, il survit à une coupure du pack |
| Un vrai système avec pile réseau | WebRTC, MQTT, mises à jour, journalisation |

**Le critère de choix n'est pas la fiche technique, c'est l'ouverture.** Un
téléphone verrouillé est inutilisable ici. Dans l'ordre d'importance :

1. **Chargeur d'amorçage déverrouillable et ROM libre disponible.** Sans
   ça, impossible de le faire tourner sans services Google, écran éteint,
   éveillé en permanence, et sans mises à jour qui cassent tout un matin.
   Vérification : chercher le modèle exact dans la liste des appareils
   supportés par LineageOS avant d'acheter.
2. **API Camera2 au niveau FULL.** Beaucoup de téléphones bon marché
   déclarent LEGACY, ce qui prive d'exposition manuelle et d'horodatage
   correct. Se vérifie en une minute avec une application de sonde Camera2.
3. **USB hôte (OTG).** C'est le point qui change l'architecture : le
   téléphone peut alors parler à la carte mouvement **en filaire**, sans
   radio dans la boucle, et Android sait faire de l'USB série depuis
   l'espace utilisateur sans root.

**Familles qui satisfont ces critères**, sachant que le marché de
l'occasion bouge et que la vérification par modèle reste obligatoire :

- **Google Pixel d'ancienne génération** (classe 4a, 4a 5G, 5). Chargeur
  d'amorçage entièrement déverrouillable, le meilleur support de ROM libres,
  et la meilleure chaîne caméra du lot. C'est le choix par défaut.
- **Motorola Moto G.** Déverrouillage officiel simple, très bon marché.
- **Xiaomi Redmi Note.** Le moins cher, déverrouillable mais avec un délai
  d'attente imposé, et une couverture ROM inégale selon le modèle.

**Deux pièges matériels à connaître avant de bricoler.**

*Charger et être hôte USB en même temps.* La plupart des téléphones ne
savent pas faire les deux : dès qu'ils alimentent un périphérique, ils ne se
chargent plus. Parades, par ordre de propreté : un concentrateur OTG à
injection d'alimentation quand le modèle l'accepte, la charge par induction,
ou l'alimentation directe aux bornes de la batterie par un convertisseur.
À tester sur le modèle retenu avant de concevoir le support.

*Thermique.* Encoder de la vidéo en continu dans un robot en plastique fait
chauffer, et un téléphone qui chauffe se bride. Prévoir de l'air, ou retirer
la coque arrière.

**Position dans le projet** : expérience menée **en parallèle**, pas en
remplacement. La carte P4 est le chemin principal ; le téléphone est
l'exploration qui pourrait la surclasser, à condition que le protocole vidéo
reste indépendant du matériel qui le produit.

## La matrice ToF, capteur de vérité du champ proche

Le mot juste est matrice, pas barrette : ce n'est pas une rangée de
télémètres mais une petite grille qui rend une image de distances.

**Le principe.** Une diode laser infrarouge éclaire la scène, et le capteur
mesure le **temps de vol** du photon aller-retour, zone par zone. Un
VL53L5CX rend une grille de 8×8, soit 64 distances en millimètres à chaque
mesure. C'est une caméra de profondeur miniature, sans objectif, sans
étalonnage et sans calcul.

**Pourquoi ça change tout par rapport à un capteur de vide d'aspirateur.**
Le capteur de vide classique est une diode infrarouge et un phototransistor
qui mesurent une *intensité réfléchie*. Un tapis noir absorbe la lumière,
donc il renvoie peu, donc le robot croit voir un précipice et refuse
d'avancer : c'est la panne la plus célèbre du genre. Le temps de vol, lui,
mesure une durée, et une durée ne dépend presque pas de la couleur du sol.
On passe d'un signal à interpréter à une distance en millimètres.

**Ce que ça donne concrètement**, avec la grille inclinée vers l'avant-bas :
une petite carte de hauteurs du sol devant les roues. Un câble fait quelques
millimètres, un seuil une quinzaine, une chaussette une trentaine, une
marche descendante une valeur négative. Le réflexe n'a plus besoin de
comprendre ce que c'est pour décider de ralentir ou de contourner.

**La famille VL53 se coupe en deux, et les annonces ne le disent pas.** Une
recherche sur une référence multizone renvoie surtout des capteurs à zone
unique, au même format et avec la même sérigraphie.

| Référence | Ce qu'elle rend | Portée | Prix constaté |
|---|---|---|---|
| VL53L0X | **une** distance | ~2 m, immunité ambiante faible | ~5 € |
| VL53L1X | **une** distance, région d'intérêt déplaçable | jusqu'à 4 m | ~11 € |
| VL53L4CD | **une** distance, très précise de près | ~1,3 m | ~28 € |
| **VL53L5CX** | **grille 8×8**, 63° | jusqu'à 4 m | ~20 € |
| **VL53L7CX** | **grille 8×8**, 90° | jusqu'à 3,5 m | ~20 € |
| **VL53L8CX** | **grille 8×8**, 65°, meilleure immunité au soleil | jusqu'à 4 m | ~27 € |

L'écart de prix entre les deux moitiés du tableau, c'est exactement l'écart
entre un nombre et soixante-quatre. Les trois du bas sont les seules qui
rendent une carte de hauteurs.

**Mais le capteur à zone unique n'est pas inutile : il est parfait pour le
poste du dessous.** Détecter une marche descendante ne demande pas une
grille, seulement une distance au sol qui ne dépende pas de la couleur du
sol. Trois ou quatre VL53L0X ou L1X pointés vers le bas au bord avant
règlent la panne du tapis noir pour le prix d'un seul module multizone. Ils
n'ont pas besoin du micrologiciel de 84 ko, donc leur pilote est trivial.

D'où la répartition retenue, plus économe et mieux allouée que trois
multizones :

| Poste | Capteur | Rôle |
|---|---|---|
| Bord avant, vers le bas | 3 ou 4 à zone unique | y a-t-il encore du sol, marche, seuil |
| Avant, incliné vers l'avant-bas | 1 multizone 8×8 | relief devant les roues, câbles et objets bas |

**Montage.** Le multizone à l'avant, incliné vers le sol, couvre la largeur
utile jusqu'à environ un mètre ; le VL53L7CX et ses 90° couvre plus large
au prix d'un peu de portée, et un deuxième exemplaire s'ajoutera si la
largeur manque. Les capteurs à zone unique se répartissent au bord avant,
regardant droit vers le bas à quelques centimètres du sol.

**Trois pièges à connaître avant de commander.**

*L'adresse.* Tous ces capteurs sortent d'usine avec la **même adresse
I²C**. Pour en mettre plusieurs sur le même bus, il faut câbler leur broche
**LPn** et les réveiller un par un au démarrage pour leur attribuer une
adresse, ou passer par un multiplexeur. C'est dix lignes de code, mais
**la carte de portage doit sortir LPn** : vérifier la sérigraphie avant
d'acheter, toutes ne le font pas.

*Le micrologiciel.* Ces capteurs ne fonctionnent pas seuls : à **chaque
mise sous tension**, l'hôte doit leur téléverser un micrologiciel d'environ
84 ko par I²C, fourni dans le pilote ST. Conséquences pratiques : il faut
utiliser le pilote officiel ST, prévoir la place en flash sur le
microcontrôleur, et oublier les petites cartes 8 bits. Un ESP32 encaisse
sans problème.

*Le nom sur l'annonce ne suffit pas.* « multi-zone » et surtout
« multi-régions » sont aussi employés pour vendre du **VL53L1X**, qui est un
capteur à *une seule* zone dotée d'une région d'intérêt réglable. Ce n'est
pas ce qu'on cherche. Exiger la référence exacte, VL53L5CX, L7CX ou L8CX,
lue sur la puce ou dans la description, jamais déduite du titre.

**Limites, à connaître pour ne pas leur faire confiance à tort.** Le verre
est invisible, comme pour tous les capteurs optiques. Les surfaces très
sombres et mates réduisent la portée sans la supprimer. Le soleil direct
par une baie vitrée dégrade la mesure, et c'est là que le VL53L8CX se
justifie. Enfin la grille est grossière : 64 zones décrivent un relief,
pas une forme. Reconnaître *quoi* est le travail de la caméra ; la matrice
ToF dit seulement *où* et *à quelle hauteur*, mais elle le dit sans réseau,
sans modèle et sans se tromper.

## Détection du vide : ce qu'un capteur vers le bas peut et ne peut pas

Le capteur à zone unique pointé vers le bas au bord avant sert à détecter le
vide, et accessoirement l'inverse. Il faut comprendre précisément sa portée
d'action, parce qu'elle est plus courte qu'on ne le croit.

**Le principe est un seuil, pas un algorithme.** Posé au bord avant à une
hauteur connue, disons 50 mm, le capteur lit cette valeur en permanence
quand il y a du sol.

| Lecture | Interprétation |
|---|---|
| environ 50 mm | sol plat, tout va bien |
| nettement moins | quelque chose monte : seuil, tapis épais, objet |
| nettement plus | le sol s'éloigne : marche descendante |
| aucune cible | **le sol a disparu** : escalier, vide |

Un même capteur donne donc le vide *et* le relief montant, pour le prix
d'un seul. Et comme il rend une distance en millimètres, il distingue ce
qu'un capteur infrarouge ne distingue pas : un seuil de 15 mm qu'on
franchit, d'une marche de 200 mm dont on s'écarte.

**Règle de sûreté du micrologiciel, non négociable : l'absence de mesure
vaut danger.** Sur un escalier, un capteur à faible portée ne renvoie pas
une grande distance, il renvoie *rien*. Une lecture manquante, un délai
dépassé, un capteur qui ne répond plus doivent donc être traités comme
« pas de sol », jamais comme « pas de problème ». C'est le genre de défaut
qui ne se voit qu'une fois, en bas des marches.

**La limite dure : ce capteur voit sous le robot, donc trop tard à vitesse
de transit.** La distance d'arrêt est la somme du temps de réaction et du
freinage. Avec une décélération réaliste de 2 m/s² et 50 ms de réaction :

| Vitesse | Distance d'arrêt |
|---|---|
| 0,3 m/s, régime de travail | environ 4 cm |
| 0,6 m/s | environ 12 cm |
| 1,2 m/s, régime de transit | environ 42 cm |

Un capteur au bord avant offre quelques centimètres de marge. Il suffit donc
au régime de travail, et il **ne suffit pas** au régime de transit : à
1,2 m/s, un trou détecté sous le nez du robot est un trou dans lequel le
robot tombe.

**Conséquences, et elles sont architecturales.**

1. **L'escalier appartient à la carte, pas au réflexe.** C'est un obstacle
   fixe : il doit être cartographié, marqué interdit, et évité par la
   planification. Un escalier découvert par le capteur de vide est un échec
   du niveau supérieur.
2. **La matrice multizone avant et la caméra sont ce qui autorise la
   vitesse**, puisque ce sont les seuls capteurs qui voient à plusieurs
   dizaines de centimètres. C'est la même règle que partout dans ce
   document : la vitesse est plafonnée par l'horizon de perception.
3. **Jamais de vitesse de transit en terrain non cartographié.** Une zone
   inconnue se parcourt au régime de travail, où le filet du bord avant
   reprend sa valeur.
4. **Incliner les capteurs vers l'avant-bas plutôt que droit vers le bas**
   achète de la marge : viser le sol 15 à 25 cm devant multiplie par
   plusieurs le temps disponible. Le prix à payer est une conversion
   géométrique de la distance oblique vers une hauteur, et une sensibilité
   accrue à la couleur du sol en incidence rasante. Compromis à régler à
   l'établi, capteur en main.

## Le lien, qui devient une pièce du robot

**Pas de DDS au-dessus du wifi.** ROS 2 tourne entièrement sur le PC ; le
robot parle un petit protocole binaire en UDP, et un nœud passerelle sur le
PC le traduit. La découverte multicast de DDS et son absence de contrôle de
congestion se comportent mal sur un lien qui perd des paquets, et déboguer
ça coûte plus cher que d'écrire la passerelle.

Deux flux séparés, avec des exigences opposées :

| Flux | Nature |
|---|---|
| télémétrie et commandes | UDP, petits paquets, cadence fixe, horodatés, perte tolérée |
| vidéo | H.264, WebRTC vers le navigateur pour le FPV, et copie vers la perception |

**La vitesse est plafonnée par deux choses**, et c'est la synthèse de tout
le document : par l'horizon de perception, et par la santé du lien. Le robot
roule vite là où il voit loin *et* où le PC répond vite. Ailleurs, il
ralentit, ce qui n'est pas une dégradation mais le comportement correct.

**Idée à exploiter, pas cher et utile** : journaliser la qualité du lien
dans la carte. Le robot apprend où sont les zones mortes de la maison, et le
planificateur cesse d'y prévoir des trajets rapides. Le wifi devient une
couche de coût comme une autre.

Côté infrastructure, un point d'accès en 5 GHz correct suffit, et il faut
savoir que **l'itinérance entre plusieurs points d'accès est le tueur
classique** de ce genre de montage : une coupure d'une seconde à chaque
bascule. Un seul point d'accès bien placé vaut mieux que trois mal
configurés.

## Ce que le calcul déporté fait gagner et perdre

Gagné, et ce n'est pas rien : le PC peut être arbitrairement musclé. Des
modèles qu'aucune carte embarquée ne ferait tourner deviennent possibles,
l'entraînement et l'inférence sont au même endroit, et la boucle
d'itération devient courte. Le FPV est gratuit puisque le flux monte déjà.

Perdu, et à assumer : **l'autonomie du robot est bornée par la couverture
wifi de la maison.** Hors couverture, il ne devient pas bête, il devient
prudent, et c'est tout ce qu'il peut faire. Un robot qui doit sortir du
périmètre ou survivre à une coupure longue n'est pas cette architecture.

## La batterie, cellules de récupération

Cellules de récupération et BMS dédié. La conséquence principale n'est pas
électrique, elle est méthodologique : **des cellules dépareillées, c'est
exactement le défaut qui a coûté deux semaines sur le D800**, où une
cellule plus faible partait en surtension et déclenchait la protection 240
fois de suite. Le protocole de tri n'est donc pas une précaution, c'est du
vécu.

**Tri, dans cet ordre, sur chaque cellule.**

1. Capacité mesurée au Lii-500 en NOR TEST. Rejet en dessous d'environ 70 %
   du nominal.
2. Résistance interne. Les cellules saines du D800 mesuraient de 16 à
   19 mΩ, la faible 41 mΩ : rejeter au-delà d'une quarantaine de milliohms.
3. Autodécharge. Charger, laisser reposer une à deux semaines, remesurer.
   Toute cellule qui perd nettement plus que les autres part au recyclage,
   même si sa capacité était bonne. C'est ce test que personne ne fait et
   qui évite les mauvaises surprises à six mois.
4. Appariement : groupes parallèles à moins de 5 % d'écart de capacité, et
   groupes série équilibrés entre eux.

**Architecture du pack.**

| Choix | Valeur |
|---|---|
| Série | 6S, soit 22,2 V nominal et 25,2 V pleine charge |
| Parallèle | 3P ou 4P selon le tri, 18 ou 24 cellules |
| Capacité attendue avec des cellules de récupe à ~1900 mAh | 5,7 Ah (3P) ou 7,6 Ah (4P) |
| Énergie | environ 126 Wh ou 169 Wh |
| BMS | dédié, **à liaison série**, pour que l'ESP32 lise cellule par cellule |
| Charge | station à deux contacts, alimentation CC/CV, terminaison par le BMS |

Le 6S plutôt que le 4S parce qu'il divise les courants pour la même
puissance. Le bq40z50 du D800 plafonnant à quatre cellules en série, il ne
sert plus ici : le pack et sa jauge restent un banc d'essai SMBus, et le
robot embarque un BMS du commerce à sortie numérique.

Réserve honnête sur ces BMS : leur équilibrage passif ne dissipe que
quelques dizaines de milliampères. Avec des cellules dépareillées, il ne
rattrape rien. **C'est le tri qui fait l'équilibre, pas le BMS.**

Non négociable : soudure par points sur bande nickel et jamais de fer sur
les cellules, fusible et précharge, coupure de puissance accessible à la
main, boîtier qui contient un incident, et aucune charge sans surveillance
avant que la station n'ait fait ses preuves.

**Forme libre.** Le pack est assemblé maison : il n'a pas à prendre la forme d'un bloc compact. Les groupes de cellules peuvent être répartis dans le robot, là où leur masse sert (bas, au-dessus de la ligne des roues) et là où il reste de la place, reliés entre eux par la bande nickel et le câblage de puissance. Précision de Samuel du 2026-10-04 ; les règles de sécurité ci-dessus valent pour chaque groupe.

## La mécanique, qui décide du « plus jamais en PLS »

Irréparable en logiciel, donc à régler en premier. Trois règles.

**Des roues grandes.** On franchit environ un tiers du diamètre. Des roues
de 100 à 125 mm passent les seuils, les tapis épais et les câbles ; les
galets d'aspirateur non.

**Du ventre libre.** Pas de jupe, garde au sol franche. Un robot s'échoue en
posant son ventre, pas en perdant l'adhérence.

**Deux appuis arrière, pas un.** Le patin unique du différentiel classique
est exactement ce qui fait basculer et pivoter dans le vide.

Plus une suspension passive sur les modules de roue : sans elle, la
précision s'écroule au premier tapis.

| Régime | Vitesse visée |
|---|---|
| Transit | 1,0 à 1,5 m/s |
| Travail | 0,2 à 0,3 m/s |
| Manœuvre fine | 0,05 m/s |

## La navigation, « en être maître »

Être maître ne veut pas dire réécrire les repères, le SLAM et une pile de
messages : ça coûte des mois et n'apporte rien. ROS 2 sur le PC fournit le
substrat, la logique est à nous. Trois morceaux à écrire, et ce sont eux le
projet.

1. **Une carte de traversabilité, pas une carte binaire d'obstacles.**
   Chaque cellule reçoit un coût issu de la géométrie et de la vision. Un
   câble n'est pas un mur : à éviter, pas à contourner de trois mètres. Une
   flaque est à ne jamais toucher. Un tapis est franchissable mais lent.
2. **Un contrôleur à deux régimes**, plafonné par l'horizon de perception et
   par la santé du lien.
3. **Un planificateur de couverture.** ROS 2 sait aller d'un point à un
   autre, pas couvrir une surface. Boustrophédon par cellule, avec mémoire.

## L'apprentissage, dans le bon ordre

Le calcul déporté rend cette partie plus facile, pas plus difficile :
l'entraînement et l'inférence vivent au même endroit.

1. **Journaliser d'abord.** Toutes les sessions : images, scans, odométrie,
   courants, décisions, qualité du lien. Sans corpus, rien.
2. **Segmenter ensuite.** Un réseau qui classe le sol en « franchissable /
   à éviter / ne jamais toucher », entraîné sur cette maison-là. C'est
   exactement le cas où l'apprentissage bat le réglage à la main.
3. **Puis les interventions rares** : échouage imminent, reconnaissance des
   pièces, mémoire des endroits qui piègent.
4. **Le renforcement en dernier**, et jamais sur le vrai robot sans
   simulateur en amont.

## Budget électrique

| Poste | Ordre de grandeur |
|---|---|
| Deux moteurs en transit | 30 à 60 W |
| ESP32, LDS, capteurs | 5 W |
| Carte vidéo | 3 W |
| Turbine, si charge utile aspiration | 30 à 40 W |

Autour de 70 W en nettoyage, un pack de 126 Wh donne à peu près une heure
et demie ; sans aspiration, plus du double. Le calcul déporté fait
économiser les 15 à 25 W qu'aurait coûté une carte de calcul embarquée, et
c'est un vrai gain d'autonomie.

## Le dépôt

Un seul dépôt public, tout dedans.

```
firmware/          ESP32 : asservissement, capteurs, sécurité, lien
video/             carte vidéo : capture, encodage, transport
pc/
  bridge/          passerelle UDP vers ROS 2
  perception/      traversabilité, segmentation
  nav/             contrôleur, couverture, planification
  teleop/          FPV et téléopération navigateur
  training/        entraînement et export
hardware/          CAO, nomenclature, câblage, pack et BMS
datasets/          jeux de données annotés
docs/              journal de conception et guides de reproduction
```

Licences à fixer au premier commit, c'est pénible après : Apache 2.0 pour le
logiciel, CERN-OHL pour le matériel, CC BY-SA pour la documentation.

## Les étapes, chacune avec une démonstration

| Étape | Démonstration qui la clôt |
|---|---|
| 1. Cellules | Le lot est trié, mesuré, et le tableau de tri est dans le dépôt |
| 2. Pack | L'ESP32 lit le BMS cellule par cellule, la station charge et termine |
| 3. Roulant | Une manette fait rouler le robot, avec arrêt sur perte de lien |
| 4. Réflexes | Le robot refuse de toucher un mur et un câble, **et se sort seul d'un échouage en ressortant par où il est entré**, PC éteint |
| 5. FPV | Flux vidéo dans le navigateur, téléopération à pleine vitesse |
| 6. Carte | SLAM du LDS, carte de traversabilité, et couche des pièges connus |
| 7. Sémantique | Le réseau distingue un textile d'un seuil et signale la chaussette au lieu de la pousser |
| 8. Autonomie | Trajet entre deux points, deux régimes, traversée de lèvre d'équerre, aucun contact |
| 9. Charge utile | Le module d'aspiration, avec la turbine Delta |

Le détail de l'étape 7 et de la moitié de l'étape 4 vit dans
`ANTI-BLOCAGE.md`, qui part des trois pannes réelles à corriger.

L'étape 4 est la plus importante du projet : c'est celle qui répond au
cahier des charges, et elle se démontre **PC éteint**. Si les réflexes ne
tiennent pas sans le PC, l'architecture est fausse et il faut le savoir
avant d'écrire la navigation.

Rien ne se commande avant que l'étape en cours ne soit démontrée. C'est la
seule protection contre le tiroir de pièces jamais montées.

## Ce qui reste à décider

- **Le module caméra exact** à commander avec la carte P4, et la nappe.
- **Le nom du dépôt**, qui sera aussi celui du robot.
- **L'enveloppe budgétaire**, qui ne conditionne plus grand-chose depuis que
  le calcul est déporté : moteurs, roues et caméra sont les seuls postes
  vraiment élastiques.
