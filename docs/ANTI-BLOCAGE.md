# Ne plus se planter : le vrai cahier des charges

Énoncé par Sam, et c'est la mission réelle du robot :

> « il se plantait tous les jours sur la moindre chaussette ou étendoir à
> linge et parfois se plantait même sur le bord du paillasson. c'est ça que
> je veux adresser »

Avec une précision qui corrige une conclusion trop rapide de ma part :

> « quand il monte dessus il aspire sans pb sur le paillasson »

**Aucune de ces trois pannes n'est une panne de motricité.** Ni les
chenilles (`DECISIONS.md`, D5) ni le bras basculant
(`FRANCHISSEMENT.md`) n'y répondent. Elles se rangent en deux familles qui
demandent deux traitements opposés.

## Famille 1 — le paillasson : une transition à exécuter, pas à éviter

Le point important est que le robot **aspire très bien une fois dessus**.
Interdire le paillasson serait donc une régression : on perdrait de la
surface nettoyée pour résoudre un problème qui n'est pas là. Le problème est
sur le **bord**, et le mot « parfois » en donne la clé.

Pourquoi parfois, et pas toujours :

| Cause | Ce qui se passe |
|---|---|
| **Approche en biais** | une roue monte, l'autre non ; le robot part en lacet et finit à cheval sur le bord, ventre posé |
| **Le tapis glisse** | la roue pousse sur la lèvre, le tapis part au lieu que le robot monte |
| **Le tapis bourrelette** | l'échec du premier essai crée un bourrelet plus haut que la lèvre d'origine, donc le deuxième essai est plus dur que le premier |
| **La lèvre se replie** | le robot roule sur un rabat et perd l'adhérence |

Les deux dernières lignes sont le mécanisme vicieux : **réessayer plus fort
aggrave la situation.** C'est ce qui transforme une hésitation en blocage.

**Les quatre règles qui règlent la famille 1.**

1. **Traverser une lèvre perpendiculairement, jamais en biais.** Détecter le
   bord, se mettre d'équerre, traverser droit. C'est la même règle que pour
   une marche, appliquée à quinze millimètres, et c'est le correctif le plus
   rentable des quatre.
2. **Interdire le pivot à cheval sur une lèvre.** Tant que les deux roues ne
   sont pas au même niveau, aucune rotation. Le roulis de l'IMU et la grille
   ToF détectent l'état « à cheval » sans ambiguïté. Pivoter à cheval est
   exactement ce qui coince le ventre.
3. **Traverser d'un seul élan.** S'arrêter au milieu de la lèvre puis
   repartir, c'est faire glisser le tapis. Un bref supplément de couple et de
   vitesse pour la traversée, puis retour au régime de travail.
4. **Sur échec, reculer par le chemin d'entrée, et ne pas insister.** Le
   trajet d'entrée est connu par l'odométrie : on ressort exactement par là.
   Puis on retente avec un autre angle, ou on note l'endroit.

**Et la géométrie fait le reste gratuitement.** Une lèvre de quinze
millimètres est un non-événement pour une roue de 125 mm, alors qu'elle est
marginale pour un galet d'aspirateur de 70 mm. C'est bien pour ça que
l'échec dépendait de l'angle et du frottement du tapis : le robot était au
bord de sa capacité. En augmentant le diamètre, on sort de la zone où le
détail décide.

**Mémoire, et pas interdiction.** Le paillasson est un point de passage
connu : la carte ne retient pas « il y a une lèvre ici » mais **« à cet
endroit, cette manœuvre-là fonctionne »** — sens de marche, point de passage,
cap, vitesse, hauteur des bras. Une recette apprise par lieu, révisée quand
elle échoue. Voir `DECISIONS.md`, D8, sur le sens de marche comme degré de
liberté. C'est un bien meilleur usage de la mémoire que de tracer une zone
interdite.

## Famille 2 — la chaussette et l'étendoir : des objets à reconnaître

Ceux-là ne sont pas de la géométrie. Une chaussette est petite, molle,
glissante et **elle bouge quand on la touche** : elle passe sous le châssis,
s'enroule, bloque une roue ou la brosse. Un étendoir a des pieds de quelques
millimètres de large, il est haut, instable, et il fait tomber du tissu
jusqu'au sol.

Aucun capteur de distance ne dira jamais qu'une surface va **se déplacer, se
draper ou avaler le robot**. C'est une propriété de l'objet, pas de sa forme.

**Conséquence sur le projet : la couche sémantique n'est plus un bonus, elle
est la mission.** Le réseau qui classe le sol en « franchissable / à éviter /
ne jamais toucher », entraîné sur cette maison, était prévu comme une
amélioration tardive. Il passe **avant l'autonomie complète**, parce qu'une
autonomie sans lui reproduit exactement la panne quotidienne.

Deux règles simples en découlent, et elles valent mieux qu'un réglage fin :

- **Textile léger et isolé : on ne touche pas, on ne pousse pas, on ne monte
  pas dessus, et on le signale.** « J'ai trouvé une chaussette au salon » est
  un service, pas un échec. La panne devient une fonction.
- **Étendoir : volume interdit, pas obstacle à longer.** On ne cherche pas à
  passer entre ses pieds. Reconnu une fois, il devient une zone d'exclusion
  avec marge, et comme il vit toujours aux mêmes endroits, une zone
  persistante posée à la main suffit même avant que la reconnaissance
  fonctionne.

Noter l'inversion par rapport à la famille 1 : le paillasson, on apprend à
le traverser ; la chaussette, on apprend à ne pas y toucher. La grille ToF
dit dans les deux cas « il y a un relief de trente millimètres ». Seule la
caméra sait lequel des deux c'est.

## Famille 3 — se sortir d'affaire, et s'en souvenir

C'est la partie qui coûte le moins et qui rapporte le plus, parce qu'elle
ne demande **aucun capteur supplémentaire** et qu'elle attrape aussi les
pannes qu'on n'a pas anticipées.

**Détecter le blocage en moins d'une seconde**, par recoupement :

| Signal | Ce qu'il dit |
|---|---|
| encodeurs qui tournent, IMU qui ne bouge pas | patinage ou robot échoué |
| courant moteur élevé sans vitesse | quelque chose bloque |
| assiette ou roulis anormal | ventre posé, roue en l'air, à cheval |
| scène lidar qui ne change plus alors qu'on avance | on n'avance pas |

Aucun de ces signaux n'est fiable seul ; recoupés, ils ne se trompent pas.

**Sortir en revenant par où on est entré.** L'odométrie des dernières
secondes est connue : on la rejoue à l'envers. C'est très supérieur au
gigotement aléatoire des robots du commerce, qui aggrave un enroulement de
textile au lieu de le défaire.

**Puis marquer l'endroit.** Une couche « je me suis piégé ici », avec
décroissance dans le temps pour ne pas condamner définitivement une zone
après un incident isolé. C'est cette mémoire, à elle seule, qui répond au
« tous les jours » : un robot qui se plante une fois au même endroit est un
incident, un robot qui s'y plante tous les jours est un robot sans mémoire.

## Ce que ça change dans l'ordre des étapes

La détection de blocage et la sortie de piège n'exigent que les encodeurs et
l'IMU. Elles arrivent donc à l'étape 4, avec les réflexes, **avant toute
navigation**, et elles rendent déjà le robot vivable.

| Étape | Contenu révisé |
|---|---|
| 4 | réflexes, **plus détection de blocage et sortie par le chemin d'entrée** |
| 6 | carte, **plus la couche des pièges connus** |
| 7 | **couche sémantique : textiles et volumes interdits** — remontée avant l'autonomie |
| 8 | autonomie, avec la traversée de lèvre d'équerre et l'interdiction de pivot à cheval |

Le franchissement par bras basculant redescend après tout ça : il ne répond
à aucune des trois pannes citées, et il ne devient intéressant que le jour où
une vraie marche sépare deux pièces.
