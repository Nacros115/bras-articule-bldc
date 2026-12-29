# Amélioration 3 (expérimentale) : une carte par moteur pas à pas

> ⚠️ **Prototype jamais fabriqué ni testé.** Vérifié : règles de dessin du PCB (0 erreur d'isolement, 0 piste manquante),
> schéma et PCB identiques (172 broches comparées), encombrement dans les carters J1, J2 et J3, logique du firmware simulée sur PC.
> **Pas vérifié** : la carte réelle, la chauffe, le CAN, la compilation du firmware pour le STM32. Commander 5 cartes au plus pour commencer.

![Carte, côté composants puis côté moteur](hardware/pulpy_stepper_node/pcb_recto_verso.png)

La **PULPY Stepper Node** (42,3 × 42,3 mm, 4 couches) se visse derrière un NEMA 17, dans le carter. Elle remplace le shield CNC
et son TMC2209. D'une carte à l'autre, il ne reste que **4 fils : 12 V, GND, CAN H, CAN L**.

| Bloc | Composant |
|---|---|
| Microcontrôleur | STM32G0B1CBT6, quartz 8 MHz |
| Driver | TMC2209-LA, 1/16 de pas, réglé par UART |
| Bus | SN65HVD230, CAN 500 kbit/s, terminaison 120 Ω par cavalier |
| Alimentation | 12 V, régulateur 3,3 V AP63203, TVS SMAJ15A, 100 µF |
| Encodeur (option) | AS5048A au dos, dans l'axe : seulement avec un moteur **à double arbre** |

## Connecteurs

| Connecteur | Broches |
|---|---|
| J1 moteur (XH 2,5) | B2, B1, A1, A2 |
| J2 et J3 bus (XH 2,5, reliés entre eux) | 12V, GND, H, L |
| J4 secours (2,54) | STEP, DIR, EN, GND, 3V3 |
| J5 SWD (1,27) | 3V3, SWDIO, SWCLK, NRST, GND |

Cavaliers : JP2 et JP3 donnent le numéro de la carte (0 à 3), soudé = 1. JP1 active la terminaison, à souder sur la **dernière** carte
du bus uniquement (l'autre terminaison est côté maître).

## Deux façons de l'utiliser

1. **STEP/DIR (J4), sans programmer le STM32.** La carte se comporte comme un module TMC2209 : le firmware actuel du bras n'a pas à changer.
   Le courant vient du pont R3/R4, environ **0,95 A efficace** : à recalculer selon le moteur avant de brancher.
   Les signaux sont en 3,3 V. C'est le premier essai à faire.
2. **Bus CAN, 4 fils.** Firmware `firmware/pulpy_stepper_node`. Il reste à faire **côté maître** : un transceiver CAN (SN65HVD230)
   sur la FPB-RA6T3 et l'envoi des trames depuis le firmware du bras. Ce n'est pas encore écrit.

| Trame CAN (n = numéro de carte) | Contenu |
|---|---|
| `0x000` | arrêt général : freinage, puis maintien en position |
| `0x100+n` | cible int32 (micro-pas), vitesse max uint16 (pas/s), accélération uint16 (÷ 10) |
| `0x200+n` | 1 = moteur alimenté, 0 = moteur libre |
| `0x300+n` | mise à zéro de la position, à l'arrêt |
| `0x400+n` | état envoyé 20 fois par seconde : position, tension, défauts |

Sans trame pendant 0,5 s, l'axe freine et **reste alimenté** : couper le moteur ferait tomber le bras.

## Fabrication (JLCPCB)

`hardware/pulpy_stepper_node/fabrication/` : gerbers, BOM et placement.
- 4 couches, 1,6 mm. Composants sur les deux faces : L1, C14, C16, C17 (et U5, C18 en option) sont côté moteur.
- Ne pas monter U5 et C18 sans moteur à double arbre.
- **Contrôler la rotation de U1, U2, U3, U4, D1 et C7** dans l'aperçu JLCPCB : le fichier de placement n'a jamais servi.
- Références LCSC à choisir au moment de la commande, selon le stock.

## Montage

- Entretoises de **5 mm** entre moteur et carte (les broches des connecteurs dépassent côté moteur) et 4 vis M3 plus longues.
  Vérifier qu'elles ne touchent pas le fond des trous du moteur.
- La carte prend la place du support d'encodeur actuel du carter. Garder le ventilateur.
- Premier essai : alimentation de labo limitée à 0,5 A, **sans moteur**, mesurer 3,3 V. Ensuite seulement, brancher le moteur.
- **Ne jamais débrancher le moteur sous tension**, le TMC2209 n'y survit pas.
- Le courant de toutes les cartes suivantes traverse les connecteurs de la première : 3 A au total au maximum sur la chaîne.

## Firmware

Arduino IDE + STM32duino, carte « Generic STM32G0 », modèle G0B1CBTx, bibliothèques AccelStepper et TMCStepper, téléversement par SWD (ST-Link).
Régler `COURANT_MA` selon la plaque du moteur. Vitesse bridée à 8 000 micro-pas/s.

## Régénérer la carte

Dans `hardware/pulpy_stepper_node/`, avec KiCad 7 : `place.py`, compiler `router.cpp` (`g++ -O2 -std=c++17 router.cpp -o router`), `route.py`
(plusieurs essais au hasard, quelques minutes), puis `finition.py`, `gen_sch.py`, `verif_netlist.py`, `fabrication.py`.
Pour une simple retouche, ouvrir directement le projet dans KiCad.
