# Amélioration 1 (expérimentale)

> ⚠️ **Rien ici n'a encore été imprimé ni monté.** La CAO est contrôlée (aucune collision entre les pièces) et le firmware
> est simulé sur PC, c'est tout. La version qui marche est celle de la racine du dépôt.

| Partie | But |
|---|---|
| [Base J1 creuse](#1-base-j1-creuse-et-slip-ring) | faire passer tous les câbles **à l'intérieur** de J1, avec un slip ring |
| [Changeur d'outil](#2-changeur-doutil) | remplacer la pince par **une autre main** (main à 5 doigts, ventouse…) en 2 vis |
| [Pince v2](#3-pince-v2-à-crémaillères) | ouverture par crémaillères, sans vis ni biellettes |
| [Firmware](#4-firmware) | mesure des paires de pôles, tension de tenue de la pince, options `J1_CREUX` et `PINCE_V2` |

CAO : `cad/` (CadQuery, utilise les modules de `cad/` à la racine). Pièces : `stl/` et `step/`.

## 1. Base J1 creuse et slip ring

![Base J1 creuse](img/j1_creux.png)
![Coupe : slip ring au centre, en rouge](img/j1_creux_coupe.png)

**Pourquoi une nouvelle base ?** Dans le J1 actuel, l'arbre du moteur, le solaire et les porte-satellites occupent le centre :
aucun slip ring ne peut y passer. Ici le même NEMA 17 pancake est décalé de 48 mm et entraîne la tourelle par un engrenage
16 / 80 dents. Le rapport reste 5:1 et l'épaule garde la même hauteur.

**Slip ring choisi** : capsule **Ø22 mm, 36 fils, 2 A par fil** :
[AliExpress](https://aliexpress.com/i/32907256858.html), option « 36 wires 2A ». Avant de commander, vérifier sur le plan du vendeur
la longueur du corps (91 mm maximum) et la collerette (Ø45 maximum, sous la bague d'arrêt).
Le prix affiché dépend de l'option choisie.

| Fils à travers J1 | Nombre |
|---|---|
| Moteurs J2 et J3 (pas à pas, 4 fils chacun) | 8 |
| Moteurs J4, J5 et pince (3 phases chacun) | 9 |
| 3 × AS5048A : 3 PWM + 3,3 V + GND | 5 |
| 2 × capteurs tactiles : 2 TX + 2 RX + 5 V | 5 |
| Ventilateurs J2 et J3 : 12 V + GND | 2 |
| **Total** | **29** |

Les 7 fils restants servent à doubler les GND et l'alimentation. J2 est réglé vers 1,5 A : rester sous 2 A par fil.

**Pièces** : `j1_creux_fut`, `j1_creux_tourelle_80_dents`, `j1_creux_pignon_16_dents`, `j1_creux_bague_arret`,
`j1_creux_collier_slip_ring`, `j1_creux_equerre_epaule_percee`.

**Quincaillerie** : 2 × 6806-2RS, 8 inserts M3, 4 × M3×8 (moteur), 4 × M3×10 (fût sur socle), 4 × M3×10 (équerre), 3 × M3×16
(collier), 4 vis sans tête M3×6 (3 pour la bague, 1 pour le pignon).

**Montage**
1. Presser les deux 6806 dans le fût : un par le dessus, un par le dessous.
2. Descendre la tourelle, glisser la bague par le dessous, la plaquer contre le roulement et serrer ses 3 vis par les trous du fût.
   La tourelle doit tourner sans jeu ni point dur.
3. Passer les fils du slip ring par le haut de la tourelle, monter le collier, serrer ses 3 vis **juste au contact**.
4. Monter le moteur et le pignon. Les trous oblongs servent à régler le jeu entre dents.
5. Visser le fût sur le socle par le dessous, fils sortis par la fenêtre côté électronique.
6. Dans l'équerre, attacher les fils du côté tournant avec un peu de mou.

**Limites**
- Seul J1 est traité. J2, J3 et J4 tournent de moins d'un tour : une boucle courte suffit, à cacher ensuite sous un capot.
  J5 a le même problème de centre bouché que J1.
- **Ne jamais débrancher un moteur pas à pas sous tension** vaut aussi pour un slip ring : une coupure de contact peut tuer un TMC2209.
  Tester chaque fil au multimètre en tournant l'axe avant de mettre le 12 V.
- Garder les fils des capteurs loin de ceux des moteurs, et vérifier la lecture des AS5048A moteurs en marche.
- Le ventilateur de J1 n'est pas prévu : le moteur est à l'air libre.

## 2. Changeur d'outil

![Changeur ouvert](img/changeur_ouvert.png)
![Changeur avec la pince v2](img/changeur_avec_pince_v2.png)

- `changeur_cote_bras` se visse sur la bride de J5 (4 × M3×10 fraisées, 2 inserts M3 sur le côté) et y reste.
- `changeur_cote_outil` : **un par outil**. Son dessus reproduit la bride de J5 (4 inserts M3 sur un cercle de Ø32), donc la pince
  actuelle et la pince v2 s'y vissent telles quelles.
- Pour changer : couper le 12 V, retirer 2 vis M3×12, tourner de 60°, tirer. Les 2 vis ne tombent en face que dans un seul sens.
- Il ajoute 21,4 mm. La pince v2 est 29 mm plus courte que l'actuelle, l'ensemble reste donc plus court.

**Connecteur proposé** (2 × 8 broches, un côté sur le bras, un côté par outil) :

| Broches | Signal |
|---|---|
| 1, 2, 3 | phases du moteur de l'outil |
| 4, 5 | 3,3 V, GND |
| 6 | PWM de l'AS5048A |
| 7, 8 | 5 V, GND |
| 9, 10 / 11, 12 | TX, RX doigt 1 / TX, RX doigt 2 |
| 13 à 16 | libres (GND et 5 V doublés, par exemple) |

**Pour une main à 5 doigts** : elle n'est pas encore dessinée. Elle doit reprendre la fixation ci-dessus, rester légère (le poids s'ajoute au
bout du bras) et se piloter par une liaison série avec sa propre alimentation 5 V si elle utilise des servos : la FPB-RA6T3 n'a plus de sorties
PWM libres pour 5 moteurs.

## 3. Pince v2 à crémaillères

![Pince v2 : fermée, ouverte, mécanisme](img/pince_v2.png)

- Garde la plaque, le socle, le moteur 2804, l'AS5048A, les patins et les capteurs tactiles.
- Réducteur 5:1 (pièces du poignet : `couronne_1etage_poignet`, `flasque_porte_sat_poignet`, `solaire_entree_poignet`,
  3 × `satellite_poignet`), puis un pignon et 2 crémaillères. Ouverture de 0 à 60 mm, environ 4 N par doigt (estimation).
- **Réversible : sans courant, elle lâche l'objet.**
- **Réducteur planétaire à chevrons** lui aussi (solaire, 3 satellites, couronne ; hélice 25°, pointe à mi-hauteur des
  satellites). Pièces propres à la pince (le poignet du bras garde les siennes) : `pince_v2_solaire_chevron`,
  `pince_v2_satellite_chevron_x3`, `pince_v2_couronne_chevron_bas` / `_haut`. Seule la flasque vient du poignet.
  La couronne est coupée en deux à la pointe : chaque moitié n'a qu'une hélice et **se visse en tournant** sur les satellites.
  Montage de la cage : flasque à plat, solaire au milieu, puis les 3 satellites (2 × 623ZZ chacun) amenés **de côté** jusqu'à
  engrener (impossible par le dessus), vis M3×16 + rondelle par-dessous, rondelles sur les satellites, porte-satellites, serrer.
  Astuce : chaque entrée ne demande qu'environ 6° de rotation (moins d'une dent) en poussant.
  Couronne bas sur l'embase → descendre la cage sur l'hexagone en tournant le pignon → couronne haut en tournant jusqu'à ce
  que ses 6 trous tombent en face de ceux du bas (sinon la ressortir et décaler d'une dent).
- **Tutoriel 3D interactif, étape par étape** : `tuto_3d/index.html` (ouvrir avec un petit serveur local, ex. `python3 -m http.server`).
- Jeu des chevrons du réducteur porté à 0,6 mm par engrènement (`CHEV_JEU`) : nécessaire en FDM, sinon les 2 moitiés de couronne restent écartées.
- **Montage du réducteur** (couronne en 2 moitiés, cage des satellites) : [4 étapes](img/pince_v2_montage_reducteur.png).
- **Montage du carter** (corps, crémaillères, couvercle, tirants) : [4 étapes](img/pince_v2_montage_carter.png).
- **Inserts** : [planche](img/pince_v2_inserts.png). Embase : 4 × M3 longueur 5 à 5,7, Ø ext. 4,5–4,6 (trous Ø4,0, par le dessus).
  Doigts : 2 × M2 longueur 3, Ø ext. 3,2 chacun (trous Ø3,1, côté patin).
- **Pignon et crémaillères à chevrons** (herringbone, hélice 25°) : se centrent tout seuls en hauteur, engrènent en douceur,
  s'impriment sans support. Les crémaillères se glissent **par les bouts du canal** (pas par le dessus).
- **Nappe du capteur dans le doigt** (cotes de la photo DFRobot : film 50 mm, partie large 12 × ~29, queue ~6,7 mm ; trajet 42 mm, ~4 mm de mou) : la tête se glisse
  par le haut du patin, la queue traverse patin + doigt par une fente sous la tête, remonte le dos du doigt et entre **par le bas**
  dans le connecteur ([coupe](img/pince_v2_trajet_nappe.png)). ~3 mm de mou prévus.
- **Carte clipsée debout** au dos du doigt, puce et connecteur tournés vers le doigt : 2 lèvres en bas, 2 clips en haut, ni vis
  ni colle ([gros plan](img/pince_v2_clips_carte.png)). Même chose sur le doigt de la pince v1. **Patins TPU à réimprimer**
  (`cad/out/stl/pince_patin_TPU_x2.stl` : fente à la largeur du vrai film). Épaisseur de carte prévue 1,6 mm (`CARTE_EP`, à mesurer).
- Compacte : embase de 6 mm, toutes les têtes noyées (−2 mm de hauteur).
- Quincaillerie : 7 × 623ZZ, 4 inserts M3 (embase), 4 inserts M2 × 3 mm Ø3,2 (patins, 2 par doigt), 6 rondelles M3 (Ø7 × 0,5) ; **tête bombée** : 4 × M3×40 (tirants), 3 × M3×16 (satellites),
  4 × M3×8 (embase) ; **CHC** : 1 × M3×16 (pignon), 4 × M3×12 (doigts) ; 4 × M2×8 (patins, dans les inserts M2).
- Glisser les crémaillères par les deux bouts du canal (A à gauche, B à droite), pousser jusqu'à doigts fermés et symétriques, puis le couvercle ([vue éclatée](img/pince_v2_eclate.png)).
- Où vont les inserts et les vis : [planche](img/pince_v2_vis_inserts.png). Aucune pièce de la v2 n'a besoin de support : [orientation sur le plateau](img/pince_v2_orientation_impression.png) (doigts couchés sur le côté plat, le reste tel qu'exporté). Inserts : 4 × M3 dans l'embase (tirants), 4 × M2 dans les doigts (patins) ;
  les vis des satellites, du pignon et des doigts sont taraudées directement dans le plastique.


### Premier montage réel (30/12/2026)

La pince v2 a été imprimée (PETG noir) et le bas est monté sur le bras : embase avec ses inserts, réducteur à chevrons,
corps et couvercle.

| | |
|---|---|
| ![Cage des satellites et porte-satellites à chevrons](photos/pince_v2_cage_et_pignon.jpg) | ![Réducteur monté et graissé sur le poignet](photos/pince_v2_reducteur_graisse.jpg) |
| ![Corps et couvercle vus de dessus, tirants posés](photos/pince_v2_dessus_couvercle.jpg) | ![Écart entre les 2 moitiés de couronne](photos/pince_v2_couronnes_ecart.jpg) |

Vidéo : [pose à chaud des inserts M3 dans l'embase](photos/pose_inserts_embase.mp4).

Ce qu'on a appris :
- Le montage à chevrons marche dans l'ordre du tutoriel : solaire d'abord, satellites amenés de côté, cage et couronnes
  vissées en tournant d'environ 6°.
- Avec le premier jeu (0,3 mm par engrènement), les 2 moitiés de couronne restaient **écartées** (photo en bas à droite) :
  trop juste en FDM pour des hélices. Jeu porté à **0,6 mm** et dégagement de 0,4 mm au joint ; solaire, satellites et
  couronnes à réimprimer. Ne pas fermer l'écart en serrant les tirants : ça bloque le réducteur.
- 31/12 : pince montée sur le bras, encodeurs de la boucle fermée et capteurs tactiles fonctionnels ([vidéos](../../README.md#pince-v2-montée-sur-le-bras-capteurs-en-place-3112)).
  Les nouveaux patins TPU n'ont pas pu être imprimés, faute de temps.

## 4. Firmware

`firmware_bras_complet/` : même protocole que la version principale, même appli.

| Réglage | Effet |
|---|---|
| `J1_CREUX` = 1 | base J1 creuse : inverse le sens de J1 |
| `PINCE_V2` = 1 | course de la pince à crémaillères et tension de tenue à l'arrêt |
| `TENSION_TENUE` | tension quand la pince est bloquée sur un objet (1,3 V) |

`MODE C` mesure aussi le nombre de paires de pôles de chaque BLDC et corrige le réglage. Si un 2804 à 7 paires est déclaré à 11, la boucle
fermée se bloque après une fraction de tour (vu en simulation) : à essayer **avant** de refaire la pince.
