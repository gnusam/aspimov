# aspimov

Une plateforme robotique d'intérieur, libre, qui ne se plante pas.

Le nom dit les deux moitiés du projet : un aspirateur, et les robots
d'Asimov. La seconde référence n'est pas qu'un clin d'œil. Ce robot est
construit autour d'une couche de réflexes qu'il applique lui-même, en local,
et qui tient même quand le cerveau n'est pas joignable.

## Pourquoi

Un robot aspirateur du commerce se cogne parce que son pare-chocs **est** son
capteur d'obstacle. Tout en découle : la lenteur, les trajectoires en
tâtonnement, l'échouage quotidien sur une chaussette, un étendoir à linge ou
la lèvre d'un paillasson.

Et quand le fabricant éteint ses serveurs, il ne reste qu'un bouton. C'est ce
qui est arrivé aux Neato en octobre 2025.

`aspimov` inverse les deux. Les capteurs changent de rôle, et rien de ce qui
compte ne dépend d'un service distant.

## Les deux principes

**1. Inverser les rôles des capteurs.**

| Capteur | Rôle |
|---|---|
| Lidar 2D | localisation et carte, rien d'autre |
| Caméra | le vrai capteur d'obstacle |
| Matrice ToF | relief mesuré du champ proche |
| Courant moteur | détection de contact, sans contact mécanique |
| Pare-chocs | arrêt d'urgence de dernier recours |

Un lidar à 5 Hz laisse 24 cm d'angle mort par tour à 1,2 m/s. Naviguer vite
sur ce capteur est impossible par construction. D'où la règle de conduite :
**la vitesse est plafonnée par l'horizon de perception**, pas par une
constante.

**2. Réflexe à bord, intelligence déportée.**

Le calcul lourd vit sur un PC, par wifi. Ce qui reste à bord n'est donc pas
*un peu* d'intelligence, c'est **tout le réflexe**. La ligne de partage est
celle du temps de réaction, pas celle de la difficulté :

> Aucune décision dont le retard tue n'a le droit de traverser le wifi.
> Le PC dit où aller, jamais quand freiner.

## Architecture

| Élément | Rôle |
|---|---|
| ESP32 « mouvement », sans wifi | moteurs, encodeurs, shunts, IMU, ToF, BMS, lidar, arrêt d'urgence, **enveloppe de sécurité** |
| Waveshare ESP32-P4 + C6 | caméra, encodage H.264, wifi, dialogue avec le PC |
| PC | ROS 2, SLAM, traversabilité, planification, apprentissage, FPV |

Liaison en UDP binaire avec passerelle côté PC, **jamais de DDS au-dessus du
wifi**. Vidéo en RTP/H.264 vers le PC, qui réexpose en WebRTC.

## Mécanique

- Deux roues motrices de 80 à 100 mm, **bande de roulement souple à surface
  fermée**, sur des **bras tirés à hauteur pilotable**, pivot en avant et
  au-dessus de l'axe.
- La compliance de la bande remplace la suspension : un mécanisme supprimé
  vaut mieux qu'un mécanisme protégé, dans un robot plein de cheveux.
- Les deux bouts sont spécialisés. L'avant perçoit et travaille, l'arrière
  franchit.
- Batterie 6S en cellules 18650 de récupération **triées**, avec un BMS à
  liaison série. C'est le tri qui fait l'équilibre, pas le BMS.

## État

Projet en conception. Rien n'est construit. Le dépôt contient pour l'instant
les documents de conception et un premier outil.

| Fichier | Contenu |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | l'architecture complète, capteurs, liaison, batterie, étapes |
| [docs/DECISIONS.md](docs/DECISIONS.md) | une entrée par décision structurante, **avec son motif** |
| [docs/ANTI-BLOCAGE.md](docs/ANTI-BLOCAGE.md) | le vrai cahier des charges : les trois pannes à corriger |
| [docs/FRANCHISSEMENT.md](docs/FRANCHISSEMENT.md) | séquence de franchissement d'une marche |
| [docs/PROTOTYPAGE.md](docs/PROTOTYPAGE.md) | LEGO pour la géométrie, impression pour les efforts |
| [outils/vl53-identify](outils/vl53-identify) | identifier les capteurs ToF reçus, L0X ou L1X |

`DECISIONS.md` est le fichier à lire en premier si vous vous demandez
« pourquoi pas plutôt… ». Les chenilles, la stéréo par caméras de portable,
la multiplication des microcontrôleurs et quelques autres pistes y sont
écartées avec leurs raisons.

## Étapes, chacune avec sa démonstration

| # | Démonstration qui la clôt |
|---|---|
| 1 | Les cellules sont triées et le tableau de tri est dans le dépôt |
| 2 | L'ESP32 lit le BMS cellule par cellule, la station charge et termine |
| 3 | Une manette fait rouler le robot, avec arrêt sur perte de lien |
| 4 | Le robot refuse de toucher un mur et un câble, et se sort seul d'un échouage, **PC éteint** |
| 5 | Flux vidéo dans le navigateur, téléopération à pleine vitesse |
| 6 | Carte SLAM, carte de traversabilité, couche des pièges connus |
| 7 | Le réseau distingue un textile d'un seuil et signale la chaussette au lieu de la pousser |
| 8 | Trajet à deux régimes, traversée de lèvre d'équerre, aucun contact |
| 9 | Le module d'aspiration |

L'étape 4 est le juge de l'architecture, et elle se démontre PC éteint. Si les
réflexes ne tiennent pas sans le PC, l'architecture est fausse.

Rien ne se commande avant que l'étape en cours ne soit démontrée.

## Origine

Le lidar vient d'un Neato XV-14 dont la carte mère est morte. L'enquête qui a
mené ici est racontée dans un billet séparé, sur l'erreur 4202 des Neato de
dernière génération et sur ce que raconte une batterie qui ment.

## Licences

| Contenu | Licence |
|---|---|
| Logiciel et micrologiciel | Apache-2.0 |
| Matériel, CAO, schémas | CERN-OHL-S-2.0 |
| Documentation | CC-BY-SA-4.0 |

Les textes complets restent à déposer dans `LICENSES/`, voir le fichier
d'instructions qui s'y trouve.
