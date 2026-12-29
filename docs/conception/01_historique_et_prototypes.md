# 1 · Historique, premières idées et prototypes

[← Sommaire de la conception](README.md)

## L'idée de départ

Le projet est parti d'une envie simple : **un petit bras articulé où chaque axe est un moteur BLDC suivi d'un réducteur
planétaire imprimé**, piloté par une seule carte, la **Renesas FPB-RA6T3** (déjà possédée). Le firmware devait exister
en deux versions, FSP / e2 studio et Arduino.

**À la base, l'idée était d'utiliser uniquement le matériel déjà en stock** : les moteurs gimbal d'un kit de cardan
3 axes Storm32 (2 × 2206 et 1 × 2805), des moteurs FlyCat 5010 750 KV et l'ESC PULPY conçu pour le drone. **Au final,
il a fallu racheter une bonne partie de la motorisation, parce que certains composants sont tombés en panne en cours
de route** : un 2805 cassé, puis l'ESC et le 5010 grillés (voir la frise plus bas).

## Les croquis des premières idées

Ces croquis sont redessinés pour la documentation à partir des idées successives. Ce ne sont pas des plans.

| Idée n°1 : 3 axes tout BLDC | Idée n°2 : + poignet et pince tactile | Idée n°3 : pince à biellettes |
|---|---|---|
| ![](img/croquis_1_trois_axes_gimbal.png) | ![](img/croquis_2_poignet_pince_vis.png) | ![](img/croquis_3_pince_biellettes.png) |

1. **3 axes « tout BLDC »** : base (lacet), épaule, coude. Un gimbal + un planétaire par axe, drivers SimpleFOC,
   une seule carte. Les moteurs gimbal ont été choisis parce qu'ils étaient là, et parce qu'ils tournent lentement
   avec beaucoup de pôles, ce qui se marie bien avec un réducteur modeste.
2. **Ajout d'un poignet 2 axes** (tangage + rotation) **et d'une pince tactile** : la première pince était entraînée
   par une vis, avec un capteur tactile DFRobot SEN0705 (4 × 8) sous un patin TPU dans chaque doigt.
3. **Pince à biellettes** (style Makeblock) : doigts longs à bouts recourbés, montés sur parallélogrammes. Elle ouvre
   plus large qu'une pince à vis, pour un encombrement comparable. C'est celle qui a été gardée.

## Les premiers prototypes CAO (15/12)

Première version complète, générée en CadQuery : 5 axes tout BLDC, réducteurs planétaires, pince tactile, simulation
de prise / dépose.

![Planche d'évolution](img/planche_evolution.jpg)

Les images de la version du 15/12 sont aussi en grand dans `img/v1_15-12_*.jpg`.

## Ce qui a cassé, ce qu'il a fallu racheter

![Frise de la motorisation](img/frise_motorisation.png)

| Date | Événement | Conséquence |
|---|---|---|
| nov. 2026 | départ avec le kit cardan Storm32 (2206 × 2 + 2805), matériel déjà possédé | carters et adaptateurs dessinés pour ces moteurs (cotes mesurées le 21/11) |
| 10/12 | **le 2805 casse** | J1 et J2 passent en **FlyCat 5010 750 KV**, pilotés par l'ESC PULPY G40A du drone (déjà possédés) |
| 17/12 | **l'ESC grille sur le 5010** (condensateur de bus éclaté, carte et moteur ont fumé) | plus aucun 5010 ni ESC assez puissant : **J1–J3 passent en NEMA 17 + TMC2209, rachetés** (pancakes 42 × 23 pour J1 / J3, 42 × 40 de 42 N·cm pour J2), avec un shield CNC V3. [Rapport d'incident](../incident_2026-12-17_esc_5010.md) |
| 21/12 | poignet et pince à motoriser | **achetés** : 2 × 2805 pour le poignet, un kit 2804 + SimpleFOC Mini pour la pince |
| 27/12 | pilotage complet | firmware FPB-RA6T3 + appli Processing 3D |
| 28–29/12 | capteurs | 3 × AS5048A lus en PWM, 2 capteurs tactiles, premiers essais sur le vrai bras ([vidéos](../videos/)) |

Ce qui est resté de l'idée de départ : la carte unique FPB-RA6T3, les réducteurs planétaires imprimés (rapports
identiques pour tous les moteurs), les BLDC au poignet et à la pince, les capteurs tactiles, et le pilotage en sinus
« maison ».

## La forme du bras

- **Bras anthropomorphe 5 axes + pince** : J1 lacet de base, J2 épaule, J3 coude, J4 tangage du poignet, J5 rotation de
  la pince.
- Bras et avant-bras de **100 mm** d'entraxe chacun : un bras compact, pour garder des couples de gravité raisonnables
  avec des réducteurs imprimés (voir [2 · Réducteurs et charge utile](02_reducteurs_et_charge_utile.md)).
- **Actionneurs cylindriques** (carter Ø 67, Ø 57,5 au poignet) : le moteur, son encodeur et le réducteur sont dans le
  même boîtier, la bride de sortie sert directement d'attache au segment suivant.
- **Poignet « à console »** : la console en C ramène l'axe de J5 dans le plan de l'avant-bras, si bien que les axes
  de J4 et J5 se coupent (centre de poignet). Ça simplifie la cinématique inverse.
