# aspimov

![aspimov : le robot s'arrête tout seul devant un obstacle, et le projet se construit en boucle : lire, reproduire, améliorer, partager](docs/media/aspimov.svg)

Une plateforme robotique d'intérieur, libre, qui ne se plante pas.

Le nom dit les deux moitiés du projet : un aspirateur, et les robots d'Asimov. La seconde référence n'est pas qu'un clin d'œil. Ce robot est construit autour d'une couche de réflexes qu'il applique lui-même, en local, et qui tient même quand le cerveau n'est pas joignable.

## En bref

aspimov est un robot d'intérieur autonome, conçu pour rester sûr sans réseau. La caméra repère les obstacles, le lidar sert à se localiser, et les réflexes de sécurité tournent sur une carte à bord, sans wifi. Le projet est au stade de la conception et du prototypage mécanique : le robot n'existe pas encore, et la conception électronique arrive. Ce qui est publié : l'architecture en 13 blocs, les décisions avec leurs motifs, la maquette LEGO et le palier de roue, tous deux générés par script.

## Pourquoi

Un robot aspirateur du commerce se cogne parce que son pare-chocs **est** son capteur d'obstacle. Tout en découle : la lenteur, les trajectoires en tâtonnement, l'échouage quotidien sur une chaussette, un étendoir à linge ou la lèvre d'un paillasson.

Et quand le fabricant éteint ses serveurs, il ne reste qu'un bouton. C'est ce qui est arrivé aux Neato en octobre 2025.

`aspimov` inverse les deux. Les capteurs changent de rôle, et rien de ce qui compte ne dépend d'un service distant.

## Philosophie

- **Une plateforme, pas seulement un aspirateur.** L'aspiration est un module parmi d'autres. Le robot sert aussi de banc pour la vision, l'apprentissage, la téléopération en vue subjective et une navigation qu'on maîtrise de bout en bout.
- **Ouvert de bout en bout.** Matériel, CAO, logiciel et documentation sont publiés ici, sous licences libres, et le robot ne dépend d'aucun serveur. Quand Neato a coupé les siens en octobre 2025, il n'est resté qu'un bouton à ses robots : c'est exactement le scénario que le projet refuse.
- **Être maître de sa machine.** Sa propre batterie, sa propre navigation, sa propre perception. Rien de ce qui compte n'est une boîte noire, et tout ce qui décide d'un freinage tourne à bord, sans attendre le wifi.
- **Réemployer avant d'acheter.** Le lidar, la turbine et les modules de roue viennent de robots Neato hors service, les cellules 18650 de batteries de récupération triées une à une. Le reste se conçoit à partir de la fonction, pas à partir d'un catalogue.
- **Avancer par démonstrations.** Chaque étape se clôt par une démonstration, et rien ne se commande avant qu'elle soit faite. Le prototype se monte en LEGO et en pièces imprimées : le LEGO tient la géométrie, l'impression tient les efforts, et une pièce ratée se refait dans la soirée.
- **Tout se reconstruit, tout se justifie.** Chaque pièce sort d'un script, et chaque décision est écrite avec son motif dans [DECISIONS.md](docs/DECISIONS.md). Les hypothèses encore ouvertes sont listées, pas cachées : qui reprend le projet peut tout régénérer et comprendre pourquoi c'est ainsi.
- **Ne plus se planter.** Rapide quand il faut, précis quand il faut, et plus jamais coincé à la moindre bosse ou au moindre objet qui traîne. C'est le vrai cahier des charges, détaillé dans [ANTI-BLOCAGE.md](docs/ANTI-BLOCAGE.md).

## État du projet

Le projet est en cours et le robot n'existe pas encore. La phase actuelle est la conception et le prototypage mécanique : la maquette LEGO générée sous Blender, le palier de roue imprimé en 3D et les outils de contrôle du tranchage. Le dépôt contient aussi les documents de conception. La conception électronique (cartes ESP32 de mouvement, lecture du BMS, firmware) arrive bientôt.

`pc/` (cinq sous-dossiers), `firmware/`, `video/` et `datasets/` sont aujourd'hui des squelettes avec un README. Le seul code embarqué à ce jour est [outils/vl53-identify](outils/vl53-identify), qui identifie les capteurs ToF reçus ; les scripts Python de `hardware/` génèrent le palier et la maquette sous Blender.

Rien n'est encore démontré sur le robot lui-même : les étapes de la table « Étapes, chacune avec sa démonstration », plus bas, ne sont pas franchies, la première étant le tri des cellules.

## Les deux principes

**1. Inverser les rôles des capteurs.**

| Capteur | Rôle |
|---|---|
| Lidar 2D | localisation et carte, rien d'autre |
| Caméra | le vrai capteur d'obstacle |
| Matrice ToF | relief mesuré du champ proche |
| Courant moteur | détection de contact, sans contact mécanique |
| Pare-chocs | arrêt d'urgence de dernier recours |

Un lidar à 5 Hz laisse 24 cm d'angle mort par tour à 1,2 m/s. Naviguer vite sur ce capteur est impossible par construction. D'où la règle de conduite : **la vitesse est plafonnée par l'horizon de perception**, pas par une constante.

**2. Réflexe à bord, intelligence déportée.**

Le calcul lourd vit sur un PC, par wifi. Ce qui reste à bord n'est donc pas *un peu* d'intelligence, c'est **tout le réflexe**. La ligne de partage est celle du temps de réaction, pas celle de la difficulté :

> Aucune décision dont le retard tue n'a le droit de traverser le wifi. Le PC dit où aller, jamais quand freiner.

## Architecture

```mermaid
flowchart LR
  subgraph bord["À bord, sans wifi"]
    M["ESP32 mouvement : moteurs, encodeurs, IMU, ToF, BMS, lidar, arrêt d'urgence, enveloppe de sécurité"]
    V["ESP32-P4 + C6 : caméra, H.264, wifi"]
  end
  PC["PC : ROS 2, SLAM, traversabilité, planification, apprentissage, FPV"]
  M <-->|"liaison série"| V
  V <-->|"UDP binaire (commandes)"| PC
  V -->|"RTP / H.264 (vidéo)"| PC
  classDef sur fill:#e8f1f8,stroke:#1f4e79,color:#111
  classDef pc fill:#f3f3f3,stroke:#666,color:#111
  class M,V sur
  class PC pc
```

Le détail des 13 blocs est dans [BLOCS.md](docs/BLOCS.md).

| Élément | Rôle |
|---|---|
| ESP32 « mouvement », sans wifi | moteurs, encodeurs, shunts, IMU, ToF, BMS, lidar, arrêt d'urgence, **enveloppe de sécurité** |
| Waveshare ESP32-P4 + C6 | caméra, encodage H.264, wifi, dialogue avec le PC |
| PC | ROS 2, SLAM, traversabilité, planification, apprentissage, FPV |

Liaison en UDP binaire avec passerelle côté PC, **jamais de DDS au-dessus du wifi**. Vidéo en RTP/H.264 vers le PC, qui réexpose en WebRTC.

## Mécanique

- Deux roues motrices de 80 à 100 mm, **bande de roulement souple à surface fermée**, sur des **bras tirés à hauteur pilotable**, pivot en avant et au-dessus de l'axe.
- La compliance de la bande remplace la suspension : un mécanisme supprimé vaut mieux qu'un mécanisme protégé, dans un robot plein de cheveux.
- Les deux bouts sont spécialisés. L'avant perçoit et travaille, l'arrière franchit.
- Batterie 6S en cellules 18650 de récupération **triées**, avec un BMS à liaison série. C'est le tri qui fait l'équilibre, pas le BMS.
- Pour le prototype, les roues motrices sont des **modules de roue Neato repris tels quels** : moteur à codeur, réducteur, roue de 75 mm et ressort. Comme sur tout aspirateur robot, la roue est en butée haute sur sol plat et ne fait que descendre, dans un creux ou quand on soulève le robot. Ce que ce choix change dans D6 et D7 est détaillé dans [hardware/interface-roue-neato](hardware/interface-roue-neato).
- Le pack est assemblé maison : ses groupes de cellules peuvent être répartis dans le robot, là où leur masse sert.

## Avancement

| Date | Avancement |
|---|---|
| 2026-09-11 | conception : architecture, décisions, cahier des charges anti-blocage |
| 2026-09-21 | maquette LEGO v0 de la plateforme, générée par script dans Blender, avec contrôle de masse, de centre de gravité et d'occultation du lidar |
| 2026-09-22 | reprise des modules de roue Neato : cotes relevées, premier support imprimé, maquette élargie en conséquence |
| 2026-10-04 | support v2 calé sur la grille Technic, débattement des roues animé et contrôlé, première impression d'essai en PLA |

Les hypothèses encore ouvertes sur le support des roues, et la façon dont il se construit, sont dans [la page de construction des supports moteurs](hardware/interface-roue-neato/CONSTRUCTION.md).

| Fichier | Contenu |
|---|---|
| [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) | l'architecture complète, capteurs, liaison, batterie, étapes |
| [docs/BLOCS.md](docs/BLOCS.md) | le découpage en blocs fonctionnels et les contrats entre eux |
| [docs/DECISIONS.md](docs/DECISIONS.md) | une entrée par décision structurante, **avec son motif** |
| [docs/ANTI-BLOCAGE.md](docs/ANTI-BLOCAGE.md) | le vrai cahier des charges : les trois pannes à corriger |
| [docs/FRANCHISSEMENT.md](docs/FRANCHISSEMENT.md) | séquence de franchissement d'une marche |
| [docs/PROTOTYPAGE.md](docs/PROTOTYPAGE.md) | LEGO pour la géométrie, impression pour les efforts |
| [outils/vl53-identify](outils/vl53-identify) | identifier les capteurs ToF reçus, L0X ou L1X |
| [hardware/maquette-lego](hardware/maquette-lego) | maquette LEGO v0 de la plateforme, débattement des roues animé |
| [hardware/interface-roue-neato](hardware/interface-roue-neato) | support imprimé des modules de roue Neato, et [sa construction](hardware/interface-roue-neato/CONSTRUCTION.md) |

`DECISIONS.md` est le fichier à lire en premier si vous vous demandez « pourquoi pas plutôt… ». Les chenilles, la stéréo par caméras de portable, la multiplication des microcontrôleurs et quelques autres pistes y sont écartées avec leurs raisons.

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

L'étape 4 est le juge de l'architecture, et elle se démontre PC éteint. Si les réflexes ne tiennent pas sans le PC, l'architecture est fausse.

Rien ne se commande avant que l'étape en cours ne soit démontrée.

## Origine

Le lidar vient d'un Neato XV-14 dont la carte mère est morte. L'enquête qui a mené ici est racontée dans un billet séparé, sur l'erreur 4202 des Neato de dernière génération et sur ce que raconte une batterie qui ment.

## Licences

| Contenu | Licence |
|---|---|
| Logiciel et micrologiciel | Apache-2.0 |
| Matériel, CAO, schémas | CERN-OHL-S-2.0 |
| Documentation | CC-BY-SA-4.0 |

Les textes complets restent à déposer dans `LICENSES/`, voir le fichier d'instructions qui s'y trouve.
