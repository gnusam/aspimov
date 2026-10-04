# Découpage en blocs fonctionnels

Le robot se découpe en **treize blocs fonctionnels et un bloc d'outillage**.
Un bloc est défini par ce qu'il **garantit**, pas par la carte sur laquelle il
tourne : plusieurs blocs partagent l'ESP32 mouvement, et un même bloc peut
avoir une moitié matérielle et une moitié logicielle.

Le découpage suit la règle de D2 : le coût d'un bloc n'est pas son contenu,
c'est **la frontière qu'il crée**. Les frontières retenues sont donc peu
nombreuses, et chacune est un contrat écrit, listé à la fin.

## Vue d'ensemble

```mermaid
flowchart LR
  subgraph MV["ESP32 mouvement, sans wifi"]
    B3["B3 Motricité"]
    B4["B4 Perception réflexe"]
    B5["B5 Réflexes et sécurité"]
  end
  subgraph P4["ESP32-P4 + C6"]
    B6["B6 Vision embarquée et radio"]
  end
  subgraph PC["PC, ROS 2"]
    B7["B7 Passerelle"]
    B8["B8 Localisation et carte"]
    B9["B9 Perception sémantique"]
    B10["B10 Navigation"]
    B11["B11 Téléopération et supervision"]
    B12["B12 Données et apprentissage"]
  end
  B1["B1 Énergie"] --> MV
  B1 --> P4
  B2["B2 Châssis et train roulant"] --- B3
  B13["B13 Aspiration"] --- B5
  B4 --> B5
  B5 --> B3
  B3 --> B5
  MV <-->|"C1 liaison série"| B6
  B6 <-->|"C2 UDP binaire"| B7
  B6 -->|"C3 RTP H.264"| B9
  B6 -->|"C3"| B11
  B7 --> B8
  B7 --> B12
  B8 --> B10
  B9 --> B10
  B10 -->|"consignes"| B7
  B11 -->|"consignes"| B7
  B9 --> B12
```

La flèche qui manque est la règle du projet : **rien ne va du PC vers B3
sans passer par B5.** Le PC dit où aller, B5 décide si c'est permis.

## Répartition

| Bloc | Support | Dossier | Démontré à l'étape |
|---|---|---|---|
| B1 Énergie | pack, BMS, station | `hardware/energie`, `firmware` | 1, 2 |
| B2 Châssis et train roulant | mécanique | `hardware/chassis`, `hardware/maquette-lego` | 3, puis 8 |
| B3 Motricité | ESP32 mouvement | `firmware`, `hardware/electronique` | 3 |
| B4 Perception réflexe | ESP32 mouvement | `firmware`, `hardware/electronique` | 4 |
| B5 Réflexes et sécurité | ESP32 mouvement | `firmware` | 3, puis 4 |
| B6 Vision embarquée et radio | ESP32-P4 + C6 | `video` | 5 |
| B7 Passerelle | PC | `pc/bridge` | 3 |
| B8 Localisation et carte | PC | `pc/carte` (à créer) | 6 |
| B9 Perception sémantique | PC | `pc/perception` | 7 |
| B10 Navigation | PC | `pc/nav` | 8 |
| B11 Téléopération et supervision | PC, navigateur | `pc/teleop` | 3, puis 5 |
| B12 Données et apprentissage | PC | `pc/training`, `datasets` | dès 3, exploité à 7 |
| B13 Aspiration | charge utile | `hardware/aspiration`, `firmware` | 9 |
| B0 Outillage et bancs d'essai | établi | `outils`, `hardware/maquette-lego` | transverse |

## Les blocs à bord

### B1 Énergie

**Garantit** : une alimentation connue cellule par cellule, et une coupure
qui ne dépend d'aucun logiciel.

- Pack 6S4P en 18650 de récupération **triées** (capacité, résistance
  interne, autodécharge, appariement).
- BMS du commerce à liaison série, lu par l'ESP32 mouvement.
- Fusible, précharge, coupure de puissance accessible à la main.
- Conversions : rail moteurs en direct batterie, 5 V et 3,3 V pour les
  cartes et capteurs.
- Station de charge à deux contacts, CC/CV, terminaison par le BMS.

**Sort vers B5** : tensions de cellules, courant, température, état de
charge, défauts. **À décider** : la référence du BMS, la topologie des
convertisseurs.

### B2 Châssis et train roulant

**Garantit** : une géométrie qui ne s'échoue pas. C'est le seul bloc qu'aucun
logiciel ne rattrape.

- Ossature, ventre libre, tablier avant incliné, rampe arrière.
- Deux bras tirés indépendants, pivot en avant et au-dessus de l'axe, réglés
  par vis sans fin irréversible, sur une suspension passive (D7).
- Roues de 80 mm à bande TPU souple et surface fermée (D6).
- Appuis passifs avant et arrière.
- Les deux bouts spécialisés : l'avant perçoit et travaille, l'arrière
  franchit (D8).

**Sort vers B3 et B8** : l'angle mesuré de chaque bras, qui est une entrée de
l'odométrie. **À décider, et bloquant pour la maquette physique** : des
appuis rigides aux deux bouts annulent la garde pilotable (voir
`hardware/maquette-lego/README.md`). Appuis sur ressort, ou appuis à un
seul bout.

### B3 Motricité

**Garantit** : la vitesse demandée à chaque roue, et la mesure de l'effort.

- Deux motoréducteurs à balais avec codeur, ponts en H, shunt de courant sur
  chaque pont.
- Asservissement de vitesse à 1 kHz.
- Deux actionneurs de bras, avec fins de course et capteur de position.
- Odométrie roues, corrigée de l'angle des bras.

**Reçoit de B5** : consignes de vitesse et de hauteur de bras, **déjà
filtrées par l'enveloppe**. **Sort vers B5** : vitesses, courants, positions
de bras, odométrie. B3 n'obéit qu'à B5, jamais directement au lien.

### B4 Perception réflexe

**Garantit** : une géométrie mesurée du champ proche, sans réseau ni modèle.

- Lidar Neato : lecture UART et régulation du plateau en PWM.
- Matrice ToF 8x8 inclinée vers l'avant-bas.
- Trois ToF à zone unique vers le bas au bord avant, un à l'arrière.
- IMU : assiette, roulis, cap.
- Pare-chocs, en arrêt d'urgence de dernier recours.

Tous les capteurs sont datés **par la même horloge**, celle de l'ESP32
mouvement (D2). **Sort vers B5** : scans, grille de hauteurs, distances au
sol, assiette, contacts. **Règle** : une mesure absente vaut danger.

### B5 Réflexes et sécurité

**Garantit** : que le robot ne tombe pas, ne cogne pas et se sort seul d'un
échouage, **PC éteint**. C'est le juge de l'architecture.

- Enveloppe de sécurité : distance libre dans le sens du mouvement, vitesse
  plafonnée par l'horizon de perception.
- Vide, marche, ventre posé, roue en l'air, état « à cheval », interdiction
  de pivoter à cheval sur une lèvre.
- Contact détecté au courant moteur, avant le pare-chocs.
- Blocage détecté par recoupement (codeurs, IMU, courant, lidar), puis sortie
  en rejouant le chemin d'entrée à l'envers.
- Chien de garde du lien : rampe à 200 ms, arrêt à 2 s, repos à 10 s.
- Masquage des capteurs de vide quand les bras sortent.
- Coupure sur défaut B1.

**Reçoit de B6** : consignes du PC. **Sort vers B6** : état, télémétrie,
événements (contact, blocage, sortie de piège). Toute consigne refusée est
signalée, jamais ignorée en silence.

### B6 Vision embarquée et radio

**Garantit** : le flux vidéo et le lien vers le PC, sans jamais toucher à
une décision de sécurité.

- Caméra OV5647 sur MIPI-CSI, ISP, encodage H.264 matériel.
- RTP sur UDP vers le PC.
- Wifi par l'ESP32-C6, Ethernet à l'établi.
- Relais entre la liaison série de l'ESP32 mouvement et l'UDP du PC.
- Mesure de la qualité du lien, remontée au PC.

Le téléphone Android est le **repli désigné** de ce bloc (D4). Il n'est
possible que si C1, C2 et C3 restent indépendants du matériel.

### B13 Aspiration

**Garantit** : la charge utile, en dernier, sans rien imposer aux autres
blocs.

- Turbine Delta, bac, brosse et bouche à l'avant.
- Pilotage de la turbine et de la brosse par l'ESP32 mouvement.
- Courant de brosse surveillé par B5 : un textile qui s'enroule est un
  blocage comme un autre.

Aujourd'hui, le bloc n'est qu'un **volume réservé** dans la maquette et
environ 35 W dans le budget électrique.

## Les blocs sur le PC

### B7 Passerelle

**Garantit** : que ROS 2 ne traverse jamais le wifi.

- Traduction du protocole UDP binaire en topics ROS 2, et retour.
- Horodatage de bout en bout, détection des pertes, mesure de latence.
- Publication de la santé du lien, qui plafonne la vitesse dans B10.

### B8 Localisation et carte

**Garantit** : savoir où l'on est, et se souvenir de ce qui s'est passé à
chaque endroit.

- SLAM à partir du lidar, odométrie fusionnée (roues, angle des bras, IMU,
  et plus tard flux optique).
- Couches de la carte : occupation, qualité du lien, **pièges connus** avec
  décroissance, **recettes de franchissement par lieu** (D8), zones
  interdites posées à la main.

Le dépôt n'a pas encore de dossier pour ce bloc. Le SLAM n'est ni de la
perception ni de la navigation : **`pc/carte/` à créer**.

### B9 Perception sémantique

**Garantit** : savoir **ce que** c'est, là où B4 ne sait que **où** et **à
quelle hauteur**.

- Carte de traversabilité à coûts, et non binaire.
- Segmentation « franchissable / à éviter / ne jamais toucher », entraînée
  sur cette maison.
- Textile léger : on ne touche pas, on signale. Étendoir : volume interdit.
- Profondeur monoculaire pour le lointain.

Ce bloc est la mission, pas un bonus (`ANTI-BLOCAGE.md`) : il passe avant
l'autonomie complète.

### B10 Navigation

**Garantit** : aller où il faut, à la vitesse que la perception et le lien
autorisent.

- Contrôleur à deux régimes, plafonné par l'horizon de perception et par la
  santé du lien.
- Planification point à point et couverture boustrophédon avec mémoire.
- Traversée de lèvre d'équerre et d'un seul élan, choix du sens de marche.
- Jamais de vitesse de transit en terrain non cartographié.

### B11 Téléopération et supervision

**Garantit** : voir et piloter le robot, et comprendre ce qu'il fait.

- FPV : le PC réexpose le flux RTP en WebRTC vers le navigateur.
- Pilotage à la manette, passant par B7 puis par B5 comme toute consigne.
- Tableau de bord : état des blocs, batterie, lien, événements, carte.

### B12 Données et apprentissage

**Garantit** : qu'aucune session n'est perdue, et que chaque modèle sait sur
quoi il a été entraîné.

- Journalisation de tout : images, scans, odométrie, courants, décisions,
  qualité du lien.
- Descripteurs de jeux de données dans `datasets/`, archives hors dépôt.
- Annotation, entraînement, export des modèles vers B9.

À démarrer **dès l'étape 3** : un corpus ne se rattrape pas.

## B0 Outillage et bancs d'essai

Ce bloc n'est pas dans le robot. Il sert à ne pas deviner.

- Maquette LEGO et son script Blender (`hardware/maquette-lego`).
- Banc de caractérisation des ToF, gabarit de lèvre à hauteur réglable.
- Tri des cellules et tableau de tri.
- `outils/vl53-identify`.

## Les contrats entre blocs

Ce sont les frontières qui coûtent. Chacune est spécifiée, versionnée et
testée **avant** que les deux côtés ne soient écrits.

| Contrat | Entre | Contenu | Nécessaire à l'étape |
|---|---|---|---|
| **C1 liaison série** | ESP32 mouvement <-> P4 | consignes, télémétrie, scans lidar, événements, horodatage de l'ESP32 mouvement | 3 |
| **C2 protocole UDP** | P4 <-> PC | le même contenu que C1, avec numéro de séquence, horodatage et battement de cœur pour le chien de garde | 3 |
| **C3 flux vidéo** | P4 -> PC | RTP H.264, horodatage aligné sur l'horloge de C1 | 5 |
| **C4 format de journal** | PC -> B12 | enregistrement de session rejouable, avec descripteur | 3 |
| **C5 couches de carte** | B8 <-> B9, B10 | format commun des couches de coût, de pièges et de recettes | 6 |

C1 et C2 portent le même contenu : le P4 relaie, il n'interprète pas. C'est
ce qui rend le repli sur téléphone possible sans rien réécrire ailleurs.

## Ordre de construction

| Étape | Blocs mobilisés |
|---|---|
| 1 Cellules | B1, B0 |
| 2 Pack | B1, B5 (lecture du BMS) |
| 3 Roulant | B2, B3, B5 (chien de garde), B6, B7, B11, B12, **C1, C2, C4** |
| 4 Réflexes | B4, B5 complet, **PC éteint** |
| 5 FPV | B6, B11, **C3** |
| 6 Carte | B8, **C5** |
| 7 Sémantique | B9, B12 |
| 8 Autonomie | B10, B2 (bras pilotés) |
| 9 Charge utile | B13 |

Deux conséquences sur le calendrier.

**C1 et C2 se spécifient avant l'étape 3.** Ce sont les seuls contrats qui
engagent les trois supports à la fois ; tout le reste peut évoluer bloc par
bloc.

**La question des appuis de B2 se tranche avant la maquette physique**,
puisqu'elle décide où vont les roues.
