# Bras articulé BLDC 5 axes + pince tactile

> **Guide complet (installation, câblage, firmware, appli, tests, dépannage) : [docs/GUIDE.md](docs/GUIDE.md)**

![Appli de pilotage du bras](docs/img/appli_animation.gif)


**PULPY** · bras imprimé en 3D, moteurs brushless avec encodeurs AS5048A, réducteurs planétaires
imprimables, carte **Renesas FPB-RA6T3** (FSP / e² studio), pince à biellettes avec deux capteurs tactiles
DFRobot SEN0705.

![Le bras en fonctionnement (simulation)](docs/img/anim_bras.gif)

*Simulation non interactive : prise et dépose d'un objet de 25 mm, avec la simulation des deux capteurs tactiles.*

> 🌐 **Page OSHWLab :** https://oshwlab.com/nkhouatra4/project_hnwfqyts — carte de commande : `hardware/pulpy_arm_shield/`

> ## ⚠️ Mise à jour du 17/12/2026 : J1, J2 et J3 passent en moteurs pas à pas
> L'ESC du FlyCat 5010 a grillé : le condensateur de bus a éclaté, et la carte et le moteur ont fumé. La cause est un firmware SimpleFOC avec un temps mort trop court, un alignement jusqu'à 2 V et un boost jusqu'à 25 A. Le récit complet, le code responsable et l'analyse sont dans **[docs/incident_2026-12-17_esc_5010.md](docs/incident_2026-12-17_esc_5010.md)**.
>
> **Nouvelle configuration :**
> - **J1 et J3** : pancake NEMA 17 42×23 ;
> - **J2** : NEMA 17 42 Ncm, 42×42×39 ;
> - un driver **TMC2209** par axe ;
> - un **ventilateur 30×30×10** par carter.
>
> Il n'y a pas d'encodeur pour l'instant (homing par StallGuard), mais la place est gardée. La CAO est dans [`cad/nema17.py`](cad/nema17.py).
>
> Planches de montage : [actionneur](docs/img/montage_actionneur_pas_a_pas.png), [option encodeur](docs/img/montage_option_encodeur_clip.png), [ventilateur](docs/img/ventilo_carter.png).
>
> ### Mise à jour du 22 au 27/12 : pilotage complet, appli Processing, socle large, supports électronique
>
> - **Firmware complet** (`firmware_bras_complet/`) pour la FPB-RA6T3 : J1–J3 en pas à pas (TMC2209 STEP/DIR, AccelStepper, non bloquant), pince 2804, J4 et J5 (2805) sur **3 SimpleFOC Mini v2** commandés **sans SimpleFOC** (sinus centré + PWM GPT `PwmOut`), **boucle ouverte ou boucle fermée** (FOC en tension avec 3 AS5048A lus par leur sortie PWM), 2 capteurs tactiles DFRobot SEN0705 (un sur `Serial1`, l'autre sur une UART logicielle à 115200 bauds). Protocole série ligne par ligne (voir l'en-tête du fichier). Alimentation 12 V pour tout.
> - **Appli de pilotage** (`appli_processing/bras_pulpy_controle/`, Processing 4) : attend la connexion du bras (détection automatique du port), curseurs J1–J5 + pince en direct, choix boucle ouverte **ou** fermée, modèle 3D du bras (consigne en fantôme + position mesurée), cartes de chaleur des 2 capteurs tactiles, thème foncé.
> - **Pince** : test `firmware_tests_pince/pince_2804_openloop_maison/` (fonctionne sur la carte : phase 3 sur **D6**, PWM par `PwmOut`, mise à jour à 20 kHz). Variante **vis M3** (`pince_adaptateur_vis_M3_2804`, `pince_chariot_M3`, `pince_fourche_M3`).
> - **Réducteurs** : fraisage des flasques porte-satellites approfondi (Ø7,2 × 2 mm, les têtes fraisées M3 finissent sous la surface) ; J1 en option avec **couronne +3 mm** (`couronne_1etage_O67_entretoise_4mm_J1_plus3`) + **solaire +3 mm** (tirants M3×35) ; adaptateur rotor 2805 v2 (doigt 4,2 sur plats).
> - **Structure** : avant-bras v2 à **trous oblongs** (rattrape Ø37 à Ø45 aux deux bouts), adaptateurs universels pour un ancien J4, **socle large 240 × 240** (nervures arrondies + congés, 4 poches de lest, 7 logements de patins Ø21), **supports électronique** FPB (clips) + 2 Mini v2 (vis M2 auto-taraudeuses) dont une **plaque unique** pour le quart +X du socle (`cad/support_cartes.py`).

> ### Mise à jour du 19 au 21/12 : entretoise du réducteur, pièces Ø64, poignet en 2805
> - **Entretoise de 1 mm entre la flasque NEMA et la couronne** : les têtes des vis fraisées du premier porte-satellites frottaient sur la flasque au serrage et bloquaient le réducteur. Couronnes disponibles avec l'entretoise **intégrée** (`couronne_*_entretoise_integree`) ou anneau séparé (`entretoise_1mm_reducteur_*`). Les **solaires NEMA font +1 mm** (dents en face des satellites) et leur méplat en D est à ras (il dépassait de 1 mm). Tirants inchangés : M3×30 / M3×45. `ARM_H` passe à 147,8 mm.
> - **Deux familles de pièces NEMA, à ne pas mélanger** :
>   - **Ø64** (`*_O64*`) : diamètre d'origine, vis flasque → carter à 27 mm du centre, carré du carter ajusté au moteur (sans encodeur). Flasques et couvercles Ø64 avec toutes les têtes CHC noyées. `carter_nema17_42x23_O64_J3`.
>   - **Ø67** : passage du carter élargi à 47,6 mm pour descendre le moteur **avec** le clip encodeur monté (clip rogné à Ø54,6), vis flasque → carter à 29 mm.
> - **Poignet J4/J5 en 2805-140KV** (plan vendeur : Ø34,2 × 14,2, stator 4× M2,5 sur Ø19, rotor 4× M2 sur Ø12, arbre creux) ; le **2804** va à la **pince**. Pièces : `carter_moteur_2805_poignet`, `adaptateur_rotor_2805_poignet`, `support_encodeur_2805_poignet`, `porte_aimant_alesage_5.4_2805_poignet` ; le reste du réducteur du poignet est inchangé.
> - **Pince sans tige filetée** : l'adaptateur rotor → tige accepte une **vis M4×35 tête en bas** (tête logée dans l'adaptateur, bloquée par l'écrou M4 du haut). Fixation sur le rotor du 2804 : 4× M2,5×5.
> - **Plans cotés de la pince** : `docs/plans/plans_pince_cotes.pdf` (11 planches, générées par `cad/plans_pince.py`).
> - **Images** (`docs/img/`) : `assemblage_actionneur_nema17_42x23.png`, `assemblage_actionneur_42x23_couronne_integree.png`, `entretoise_1mm_montage.png`, `inserts_actionneur_nema.png` (12 inserts M3×4×Ø5 par actionneur), `montage_main_complete.png`, `solaire_languette_a_couper.png`.
> - **Pas à pas (UNO + CNC Shield V3 + TMC2209, sans UART)** : cavaliers M0+M1 (1/16), Vref ≈ 1,1 V (pancake) / 1,4 V (J2). Si le moteur vibre sans tourner : alimentation limitée en courant (prévoir ≥ 3 A) ou paires de bobines inversées. S'il décroche une fois le réducteur serré : vérifier l'entretoise et l'absence de point dur à la main.
>
> ### Mise à jour du 18/12 : têtes de vis noyées, M3 partout, passages de câbles
> - **Toutes les vis de structure sont en M3.** Les trous de passage font Ø3,4. Là où on visse dans le plastique, on utilise des **inserts M3 à chaud** (trous de Ø4,0) : sous les carters, en haut des flasques et des carters, sur les brides de sortie et dans la plaque de la pince. La base passe aussi en M3, au lieu de M4.
>   Seules exceptions, imposées par le matériel : la tige filetée M4 de la pince (c'est le mécanisme), les 2 vis M2 du patin TPU et les vis d'origine des moteurs 2804.
> - **Toutes les têtes de vis sont noyées.** Elles se logent dans des lamages de Ø6,4 × 3,3 mm : les tirants dans le couvercle (le haut, avec le roulement), le plancher de l'équerre, la platine de J2, le bras, l'avant-bras, la console du poignet et la base. Pour la pince, prévoir des têtes **bouton ISO 7380**.
> - Pour avoir la place de ces lamages, le **diamètre extérieur des réducteurs** passe de 64 à **67 mm** (de 54 à 57,5 mm au poignet). L'entraxe des tirants ne change pas.
> - **Longueur des tirants** du réducteur, tête noyée, avec environ 5 mm dans l'insert : **M3×30 pour 1 étage** (J1) et **M3×45 pour 2 étages** (J2, J3, poignet).
> - **Câbles : tout passe côté −X**, du même côté que les fenêtres des carters.
>   - Pontets pour colliers : 2 sur le bras, 2 sur l'avant-bras (loin du poignet, pour son débattement), 2 sur l'équerre et 2 sur la base.
>   - Une encoche au bord de la base pour descendre vers l'électronique.
>   - Laisser une boucle de câble au niveau de J1, qui tourne.
> - **Connecteurs des NEMA.** Chaque carter a une **rainure verticale côté −X**, de 20 mm de large et 8,5 mm de profondeur. Le connecteur 6 broches, ou le bloc plastique du câble déjà soudé, descend avec le moteur jusqu'à la fenêtre.
> - **Où va la flasque NEMA** (`flasque_nema17_*`) : c'est le **couvercle du carter**, entre le moteur et le réducteur. Le moteur se visse **dessous**, avec 4× M3×8 ; le carter s'emboîte dessous avec 2× M3×12 ; la couronne et le reste du réducteur se posent **dessus**, avec les 6 tirants dans ses inserts. Il ne faut pas la confondre avec les `flasque_porte_sat`, qui sont les petits disques des satellites, à l'intérieur du réducteur.
>
> Ce changement a décalé tout le reste du projet : toutes les nouvelles pièces sont à racheter. **Avec la deadline du 24/12, il est très compliqué de faire mieux.** Le firmware STEP/DIR des axes J1–J3 est encore à écrire. Le tutoriel ci-dessous décrit toujours la version BLDC pour ces axes, sauf pour le montage des actionneurs, qui suit les planches ci-dessus.

## Sommaire

- **[Dossier de conception](docs/conception/README.md)** : historique et prototypes, réducteurs et charge utile, asservissement des moteurs, architecture du code (et pourquoi pas SimpleFOC)
- **[Plans 2D cotés](docs/plans/)** : PDF + DXF Fusion 360 de toutes les pièces
- [Le robot](#le-robot)
- [Contenu du dépôt](#contenu-du-dépôt)
- [Électronique et câblage](#électronique-et-câblage)
- [Liste du matériel (BOM)](#liste-du-matériel-bom) : toutes les pièces avec les liens, et le [fichier Excel](docs/BOM_bras_PULPY.xlsx)
- [Firmware](#firmware)
- [Capteurs tactiles + interface Processing](#capteurs-tactiles--interface-processing)
- [Tutoriel de montage](#tutoriel-de-montage)
- [Premiers essais sur le vrai bras (29/12)](#premiers-essais-sur-le-vrai-bras-2912)
- [FlyCat 5010, ESC PULPY G40A et banc de test boucle fermée](#flycat-5010-esc-pulpy-g40a-et-banc-de-test-boucle-fermée)
- [Alimentation conseillée](#alimentation-conseillée) · [Protéger le port USB du PC](#protéger-le-port-usb-du-pc)
- [Améliorations prévues](#améliorations-prévues) · expérimentales : [1](experimental/amelioration_1/README.md) · [2, habillage](experimental/amelioration_2_habillage/README.md) · [3, cartes moteur](experimental/amelioration_3_cartes_moteur/README.md)
- [Ce qui est vérifié, ce qui ne l'est pas](#ce-qui-est-vérifié-ce-qui-ne-lest-pas)

## Le robot

| Axe | Moteur | Réducteur | Rôle |
|---|---|---|---|
| J1 | FlyCat 5010 750 KV | 1 étage, 5:1 | base (lacet) |
| J2 | FlyCat 5010 750 KV | 2 étages, 25:1 | épaule |
| J3 | MiToot 2206 | 2 étages, 25:1 | coude |
| J4 | 2804 (kit SimpleFOC) | 2 étages, 25:1 | tangage du poignet |
| J5 | 2804 | 1 étage, 5:1 | rotation de la pince |
| Pince | 2804 | tige M4 + chariot + biellettes | 1 à 60 mm d'ouverture |

Réducteur planétaire module 1 (poignet : module 0,8), solaire 12 dents, 3 satellites de 18 dents sur 2 × 623ZZ,
couronne fixe de 48 dents : 5:1 par étage. Bras 100 mm + 100 mm, axe d'épaule à 117,7 mm au-dessus de la base.

![Bras complet](docs/img/c10_bras_complet.webp)

## Contenu du dépôt

| Dossier | Contenu |
|---|---|
| `cad/` | CAO paramétrique CadQuery (`params.py`, `gears.py`, `gearbox.py`, `arm.py`, `gripper.py`, `build.py`, `check_interferences.py`, `couples.py`) |
| `cad/out/stl` | toutes les pièces à imprimer (STL) |
| `docs/conception` | dossier de conception : historique et croquis, calculs de réducteurs et de charge utile, asservissement, architecture du code |
| `docs/plans` | mises en plan de toutes les pièces actuelles : `plans_2D_bras_PULPY.pdf` (A3, cadre et cartouche, projection européenne, 3 vues à l'échelle + vue isométrique, cotation, engrenages avec tableau de denture) et `dxf/` (mêmes vues en DXF pour Fusion 360, calques VISIBLE / CACHE / COTES), générés par `cad/plans_cad.py` |
| `cad/out/step` | toutes les pièces en STEP. Les assemblages STEP (lourds) sont dans la **release** |
| `firmware_core/` | cœur portable en C : FOC en tension, calibration, trajectoires, cinématique, pince, console |
| `firmware_ra6t3/` | couche FSP pour la FPB-RA6T3 + guide de création du projet e² studio (`FSP_CONFIG.md`) |
| `firmware_arduino/bras3axes_simplefoc/` | version Arduino / SimpleFOC (ESP32-S3) |
| `firmware_arduino/capteurs_tactiles_dfrobot/` | lecture des 2 capteurs tactiles (librairie DFRobot_TactileSensor) |
| `processing/interface_tactile/` | interface PC Processing : cartes de pression 4×8, forces, historique |
| `experimental/` | améliorations en cours d'étude, pas encore validées sur le vrai bras |
| `test/` | simulation PC du firmware (`make sim`, `make sim6`, `make pince`) |
| `docs/` | images du tutoriel, animation, schéma de câblage |

**Release** : chaque version publie `firmware.zip` (code), `cad_stl.zip`, `cad_step_pieces.zip` et
`cad_step_assemblages.zip`. Prenez la dernière dans l'onglet *Releases*.

### Pièces modifiées récemment

| Fichier | Changement |
|---|---|
| `carter_moteur_5010` | alésage Ø52 ouvert jusqu'en haut, 5 tirants traversants sur écrous M3 pris dans le plancher |
| `carter_moteur_5010` (15/12) | trous du stator pour **vis CHC M3** (lamage Ø6,2 de 1 mm) au lieu de têtes fraisées |
| `entretoise_carter_5010_6/7/8/10/12mm` | **le vrai FlyCat est plus haut que prévu** : anneau entre carter et couronne (6 trous de tirants) |
| `carter_moteur_5010_plus6/7/8/10/12mm` | alternative à l'entretoise : carter dont la chambre moteur est plus profonde d'autant |
| `adaptateur_rotor_5010` | doigt hexagonal allongé de 2 mm (à monter avec `solaire_entree` v2) |
| `solaire_entree` | v2 : alésage hexagonal plus profond (jusqu'à 7,5 mm). Compatible avec tous les adaptateurs |
| `adaptateur_rotor_5010` | 2 vis T-Mount à 12 mm, dégagement des têtes M3 |
| `porte_aimant_arbre_4mm_5010` | capuchon emmanché sur l'arbre plein Ø4, aimant 6×4 dans la poche |
| `porte_aimant_alesage_3.4_MiToot_2204_2206_teton+0.2` | téton 3,45 mm si la version normale est lâche |
| `pince_patin_TPU_plein_3.5mm_x2` | patin TPU plein affiné à 3,5 mm (au lieu de 4) |
| `pince_patin_TPU_x2` | patin à fente : le film tactile se glisse dedans |
| `pince_plaque` | v2 : lamages pour les têtes des vis du support encodeur |

## Électronique et câblage

![Schéma de câblage simplifié](docs/schema_cablage.png)

- La **FPB-RA6T3** pilote les 3 axes du bras (9 sorties PWM sur GPT1 à GPT5, 3 encodeurs sur un bus SPI).
  Le poignet et la pince ont besoin de 18 PWM : ils attendent une carte plus grande (`WITH_WRIST=1`).
- **J1 et J2 (5010 750 KV)** : moteurs de drone à très faible résistance de phase. Ils demandent un driver
  3 phases PWM d'au moins ~10 A. En commande en tension sans mesure de courant, le courant vaut à peu près
  U / R : le firmware démarre à **`U_LIMIT` = 1 V** sur ces deux axes. Mesurez la résistance entre deux fils
  (R_phase = R / 2) et ne montez pas au-delà de I_max_driver × R_phase (commande `ulim n volts` de la console).
- Brochage détaillé : `firmware_ra6t3/FSP_CONFIG.md`. Le schéma se régénère avec `python3 docs/schema_cablage.py`.

## Liste du matériel (BOM)

**[Télécharger la BOM Excel](docs/BOM_bras_PULPY.xlsx)** : elle concerne uniquement la **dernière version** du robot
(J1 à J3 en NEMA 17 + TMC2209, J4 et J5 en 2805, pince en 2804, carte FPB-RA6T3). Elle contient aussi les quantités
conseillées à l'achat, les remarques et la liste des pièces à imprimer.

✔ = fiche d'un produit. Les autres liens ouvrent une recherche : comparez les cotes avant de commander.
Les prix et les stocks changent, ils ne sont pas indiqués.

<!-- BOM:debut -->

**Moteurs**

| Pièce | Référence / cotes | Qté | Où | Liens |
|---|---|---|---|---|
| Moteur pas à pas NEMA 17 pancake | iMetrx 42×23, 13 N·cm, 1 A, arbre Ø5 en D | 2 | J1 (base), J3 (coude) | [Amazon](https://www.amazon.fr/iMetrx-Moteurs-dimprimante-3D-Nema/dp/B0CCF663Z1) ✔ · [AliExpress](https://fr.aliexpress.com/w/wholesale-nema-17-42x23-17HS4023.html) |
| Moteur pas à pas NEMA 17 | STEPPERONLINE 42×42×39, 42 N·cm, 1,5 A | 1 | J2 (épaule) | [Amazon](https://www.amazon.fr/STEPPERONLINE-bipolaire-connecteur-imprimante-fraiseuse/dp/B0B38GX54H) ✔ · [AliExpress](https://fr.aliexpress.com/w/wholesale-stepperonline-nema-17-42x42x39-1.5A.html) |
| Moteur gimbal 2805 140 KV | Ø34,2 × 14,2, arbre creux Ø5,4 | 2 | J4, J5 (poignet) | [Amazon](https://www.amazon.fr/s?k=moteur+gimbal+brushless+2805+140KV) · [AliExpress](https://fr.aliexpress.com/w/wholesale-2805-140kv-brushless-gimbal-motor.html) |
| Kit moteur gimbal 2804 + AS5600 | Ø34,5 × 15, aimant déjà monté | 1 | Pince | [Amazon](https://www.amazon.fr/s?k=2804+gimbal+motor+AS5600+SimpleFOC) · [AliExpress](https://fr.aliexpress.com/w/wholesale-2804-outer-rotor-BLDC-motor-kit-with-AS5600.html) |

**Électronique**

| Pièce | Référence / cotes | Qté | Où | Liens |
|---|---|---|---|---|
| Carte Renesas FPB-RA6T3 | RTK7FPA6T3S00001BE | 1 | Commande | [DigiKey](https://www.digikey.be/en/products/detail/renesas-electronics-corporation/RTK7FPA6T3S00001BE/26848567) |
| Shield CNC V3 | Format Arduino UNO, 4 emplacements StepStick | 1 | Sur la FPB | [Amazon](https://www.amazon.fr/s?k=CNC+Shield+V3) · [AliExpress](https://fr.aliexpress.com/w/wholesale-cnc-shield-v3.html) |
| Driver TMC2209 | BIGTREETECH V1.3, format StepStick, avec dissipateur | 3 | J1, J2, J3 | [Amazon](https://www.amazon.fr/s?k=BIGTREETECH+TMC2209+V1.3) · [AliExpress](https://fr.aliexpress.com/w/wholesale-bigtreetech-tmc2209-v1.3.html) |
| SimpleFOC Mini v2 | DRV8316, 24 × 25 mm | 3 | Pince, J5, J4 | [Amazon](https://www.amazon.fr/s?k=SimpleFOC+Mini+DRV8316) · [AliExpress](https://fr.aliexpress.com/w/wholesale-simplefoc-mini-v2-drv8316.html) · [Doc](https://docs.simplefoc.com/simplefocmini) |
| Capteur magnétique AS5048A | Carte ronde, sortie PWM | 3 | Pince, J4, J5 | [Amazon](https://www.amazon.fr/s?k=AS5048A+encodeur+magn%C3%A9tique) · [AliExpress](https://www.aliexpress.com/i/32963790982.html) ✔ |
| Aimant diamétral Ø6 × 4 | Aimantation diamétrale (pas axiale) | 2 | J4, J5 | [Amazon](https://www.amazon.fr/s?k=aimant+diam%C3%A9tral+6x4+mm+encodeur) · [AliExpress](https://fr.aliexpress.com/w/wholesale-diametrically-magnetized-magnet-6x4.html) |
| Capteur tactile DFRobot SEN0705 | Matrice 4 × 8, UART | 2 | Doigts de la pince | [Amazon](https://www.amazon.fr/s?k=DFRobot+SEN0705) · [AliExpress](https://fr.aliexpress.com/w/wholesale-DFRobot-SEN0705.html) · [DFRobot](https://www.dfrobot.com/product-3117.html) |
| Ventilateur 30 × 30 × 10 | 12 V (ou 5 V) | 3 | Carters J1, J2, J3 | [Amazon](https://www.amazon.fr/s?k=ventilateur+30x30x10+12V) · [AliExpress](https://fr.aliexpress.com/w/wholesale-fan-30x30x10-12v.html) |
| Alimentation 12 V | 10 à 20 A, de préférence une alimentation de serveur d'occasion | 1 | Moteurs | [Amazon](https://www.amazon.fr/s?k=alimentation+serveur+12V) · [AliExpress](https://fr.aliexpress.com/w/wholesale-server-power-supply-12v.html) |
| Carte d'adaptation pour alimentation de serveur | Sorties 12 V | 1 | Sur l'alimentation de serveur | [AliExpress](https://fr.aliexpress.com/item/1005006882827967.html) ✔ |

**Câblage**

| Pièce | Référence / cotes | Qté | Où | Liens |
|---|---|---|---|---|
| Gaine fendue Alex Tech (split sleeving) | Tressée, auto-refermable, noire, 7,7 m | 1 | Tous les faisceaux | [Amazon](https://www.amazon.fr/Gaine-Blackred-Alex-Tech-8inblack25ft/dp/B07FWFB9H6) ✔ · [AliExpress](https://fr.aliexpress.com/w/wholesale-split-braided-cable-sleeve-self-closing.html) |
| Colliers de serrage 2,5 mm | Largeur 2,5 mm | 20 | Pontets | [Amazon](https://www.amazon.fr/s?k=colliers+de+serrage+2%2C5+mm) · [AliExpress](https://fr.aliexpress.com/w/wholesale-cable-ties-2.5mm.html) |
| Fil silicone 18 AWG | Rouge + noir, longueur selon l'installation | 1 | 12 V et GND | [Amazon](https://www.amazon.fr/s?k=fil+silicone+18+AWG+rouge+noir) · [AliExpress](https://fr.aliexpress.com/w/wholesale-18-awg-silicone-wire.html) |
| Fil silicone 24–26 AWG | Assortiment de couleurs | 1 | Signaux, capteurs | [Amazon](https://www.amazon.fr/s?k=fil+silicone+26+AWG+assortiment) · [AliExpress](https://fr.aliexpress.com/w/wholesale-26-awg-silicone-wire-kit.html) |
| Fils Dupont femelle | Assortiment | 1 | Shield, Pmod, Mini | [Amazon](https://www.amazon.fr/s?k=fils+dupont+femelle+femelle) · [AliExpress](https://fr.aliexpress.com/w/wholesale-dupont-wire-female.html) |
| Barrette de broches 2,54 mm | À souder sur J3-9 et J3-10 | 1 | FPB-RA6T3 | [Amazon](https://www.amazon.fr/s?k=barrette+broches+2%2C54+mm) · [AliExpress](https://fr.aliexpress.com/w/wholesale-2.54mm-pin-header.html) |
| Gaine thermorétractable | Assortiment | 1 | Soudures | [Amazon](https://www.amazon.fr/s?k=gaine+thermor%C3%A9tractable+assortiment) · [AliExpress](https://fr.aliexpress.com/w/wholesale-heat-shrink-tube-kit.html) |
| Câble micro-USB (données) | USB-A vers micro-USB | 1 | FPB vers PC | [Amazon](https://www.amazon.fr/s?k=c%C3%A2ble+micro+USB+donn%C3%A9es) · [AliExpress](https://fr.aliexpress.com/w/wholesale-micro-usb-data-cable.html) |
| Isolateur USB | USB-A, avec assez de courant en 5 V pour la FPB | 1 | Entre le PC et la FPB | [Amazon](https://www.amazon.fr/s?k=isolateur+USB) · [AliExpress](https://fr.aliexpress.com/w/wholesale-usb-isolator.html) |

**Roulements**

| Pièce | Référence / cotes | Qté | Où | Liens |
|---|---|---|---|---|
| Roulement 623ZZ | 3 × 10 × 4 | 48 | 2 par satellite (24 satellites) | [Amazon](https://www.amazon.fr/s?k=roulement+623ZZ+3x10x4) · [AliExpress](https://fr.aliexpress.com/w/wholesale-623zz-bearing.html) |
| Roulement 6806-2RS | 30 × 42 × 7 | 3 | Sortie J1, J2, J3 | [Amazon](https://www.amazon.fr/BAFAFA-roulements-6806-2RS-%C3%A9tanch%C3%A9it%C3%A9-inf%C3%A9rieur/dp/B0D92RF9CL) ✔ · [AliExpress](https://fr.aliexpress.com/w/wholesale-6806-2rs-bearing.html) |
| Roulement 6805-2RS | 25 × 37 × 7 | 2 | Sortie J4, J5 | [Amazon](https://www.amazon.fr/6806-2RS-Bearings-RUAJOGYNVM-6805-2RS-25x37x7mm/dp/B0DN9G2ML4) ✔ · [AliExpress](https://fr.aliexpress.com/w/wholesale-6805-2rs-bearing.html) |

**Visserie**

| Pièce | Référence / cotes | Qté | Où | Liens |
|---|---|---|---|---|
| Insert M3 à chaud | Longueur 4, Ø ext. 5 | 84 | Carters, flasques, brides, pince | [Amazon](https://www.amazon.fr/s?k=insert+filet%C3%A9+M3+x4+x5+laiton) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m3-x4-x5-heat-set-insert.html) |
| Vis M3×16 fraisée | Axes des satellites | 24 | 8 étages × 3 | [Amazon](https://www.amazon.fr/s?k=vis+M3x16+t%C3%AAte+frais%C3%A9e) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m3x16-countersunk-screw.html) |
| Vis M3×10 fraisée |  | 4 | Plaque de pince sur J5 | [Amazon](https://www.amazon.fr/s?k=vis+M3x10+t%C3%AAte+frais%C3%A9e) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m3x10-countersunk-screw.html) |
| Vis M3×8 CHC |  | 16 | Moteurs NEMA (12), socle de pince (4) | [Amazon](https://www.amazon.fr/s?k=vis+M3x8+CHC) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m3x8-socket-head-screw.html) |
| Vis M3×10 CHC |  | 60 | Brides (20), structure (36), fourche (4) | [Amazon](https://www.amazon.fr/s?k=vis+M3x10+CHC) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m3x10-socket-head-screw.html) |
| Vis M3×12 CHC |  | 6 | Flasque sur carter, J1 à J3 | [Amazon](https://www.amazon.fr/s?k=vis+M3x12+CHC) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m3x12-socket-head-screw.html) |
| Vis M3×30 CHC | Tirants, 1 étage | 12 | J1, J5 | [Amazon](https://www.amazon.fr/s?k=vis+M3x30+CHC) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m3x30-socket-head-screw.html) |
| Vis M3×45 CHC | Tirants, 2 étages | 18 | J2, J3, J4 | [Amazon](https://www.amazon.fr/s?k=vis+M3x45+CHC) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m3x45-socket-head-screw.html) |
| Vis sans tête M3×6 | Clé de 1,5 | 3 | Solaires NEMA | [Amazon](https://www.amazon.fr/s?k=vis+sans+t%C3%AAte+M3x6) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m3x6-set-screw.html) |
| Vis M3×35 | Tête en bas, sert de vis de translation | 1 | Mécanisme de la pince | [Amazon](https://www.amazon.fr/s?k=vis+M3x35+CHC) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m3x35-socket-head-screw.html) |
| Écrou M3 |  | 2 | Adaptateur et chariot de la pince | [Amazon](https://www.amazon.fr/s?k=%C3%A9crou+M3) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m3-hex-nut.html) |
| Vis M2,5×8 fraisée |  | 12 | Stators : 2 × 2805, 1 × 2804 | [Amazon](https://www.amazon.fr/s?k=vis+M2.5x8+t%C3%AAte+frais%C3%A9e) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m2.5x8-countersunk-screw.html) |
| Vis M2,5×5 |  | 4 | Rotor du 2804 | [Amazon](https://www.amazon.fr/s?k=vis+M2.5x5) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m2.5x5-screw.html) |
| Vis M2×5 |  | 8 | Rotors des 2805 | [Amazon](https://www.amazon.fr/s?k=vis+M2x5) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m2x5-screw.html) |
| Vis M2×8 |  | 4 | Patins des doigts | [Amazon](https://www.amazon.fr/s?k=vis+M2x8) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m2x8-screw.html) |
| Vis M2×10 autotaraudeuse |  | 6 | Supports des 3 AS5048A | [Amazon](https://www.amazon.fr/s?k=vis+M2x10+autotaraudeuse) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m2x10-self-tapping-screw.html) |
| Vis M2×6 autotaraudeuse |  | 12 | 3 SimpleFOC Mini | [Amazon](https://www.amazon.fr/s?k=vis+M2x6+autotaraudeuse) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m2x6-self-tapping-screw.html) |
| Vis M3×10 autotaraudeuse |  | 4 | Plaque électronique sur le socle | [Amazon](https://www.amazon.fr/s?k=vis+M3x10+autotaraudeuse) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m3x10-self-tapping-screw.html) |
| Vis autotaraudeuse pour ventilateur | Ø3 × 14 environ (avant-trou Ø2,6) | 12 | 3 ventilateurs | [Amazon](https://www.amazon.fr/s?k=vis+autotaraudeuse+3x14) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m3x14-self-tapping-screw.html) |
| Rondelle M2, épaisseur 0,5 |  | 6 | Réglage de l'entrefer AS5048A | [Amazon](https://www.amazon.fr/s?k=rondelle+M2) · [AliExpress](https://fr.aliexpress.com/w/wholesale-m2-washer.html) |
| Goupille cylindrique acier 3 × 8 |  | 12 | Pivots de la pince | [Amazon](https://www.amazon.fr/s?k=goupille+cylindrique+3x8+acier) · [AliExpress](https://fr.aliexpress.com/w/wholesale-dowel-pin-3x8.html) |

**Consommables**

| Pièce | Référence / cotes | Qté | Où | Liens |
|---|---|---|---|---|
| Filament PETG | Bobine 1 kg | 1 | Pièces imprimées | [Amazon](https://www.amazon.fr/s?k=filament+PETG+1.75+1kg) · [AliExpress](https://fr.aliexpress.com/w/wholesale-petg-filament-1.75-1kg.html) |
| Filament TPU 95A | Environ 5 g utilisés | 1 | 2 patins de la pince | [Amazon](https://www.amazon.fr/s?k=filament+TPU+95A) · [AliExpress](https://fr.aliexpress.com/w/wholesale-tpu-95a-filament.html) |
| Patins adhésifs Ø20 | Logements Ø21 du socle | 7 | Socle 240 × 240 | [Amazon](https://www.amazon.fr/s?k=patins+adh%C3%A9sifs+caoutchouc+20+mm) · [AliExpress](https://fr.aliexpress.com/w/wholesale-rubber-feet-20mm-adhesive.html) |
| Graisse PTFE ou lithium |  | 1 | Engrenages, tige, goupilles | [Amazon](https://www.amazon.fr/s?k=graisse+PTFE) · [AliExpress](https://fr.aliexpress.com/w/wholesale-ptfe-grease.html) |
| Frein-filet |  | 1 | Vis de translation de la pince | [Amazon](https://www.amazon.fr/s?k=frein+filet+fort) · [AliExpress](https://fr.aliexpress.com/w/wholesale-threadlocker.html) |
| Colle cyanoacrylate ou époxy |  | 1 | Aimants | [Amazon](https://www.amazon.fr/s?k=colle+epoxy+5+minutes) · [AliExpress](https://fr.aliexpress.com/w/wholesale-epoxy-glue-5-minutes.html) |

<!-- BOM:fin -->

Pour modifier la BOM : `docs/scripts/generer_bom.py`, qui régénère le fichier Excel et ces tableaux.

## Firmware

Réglages dans `firmware_core/arm_config.h` (paires de pôles, rapports, tensions et gains par axe, butées,
géométrie). Console série 115200 bauds :

```
cal            calibre le sens et le zéro électrique de chaque moteur
home           la pose actuelle devient le zéro (bras tendu à la verticale)
en / dis       active / désactive la puissance
j a b c        consigne articulaire en degrés (j a b c d e avec le poignet)
xyz x y z      consigne cartésienne en mm
pos / st       position / état
ulim n volts   tension max de l'axe n (0 = J1)
```

Avec `WITH_WRIST=1` : `gh` (zéro de la pince), `g mm`, `go`, `gf seuil` (serrage à force), `t` / `tz` (capteurs).

Simulation sur PC (sans matériel) :

```
cd test && make sim && make sim6 && make pince
```

## Capteurs tactiles + interface Processing

1. `firmware_arduino/capteurs_tactiles_dfrobot` : Arduino Mega (doigt A sur Serial1, doigt B sur Serial2),
   capteurs en 5 V, RX/TX croisés. Liaison PC à 500000 bauds.
2. `processing/interface_tactile` : ouvre COM5 (ou propose la liste des ports), affiche les deux cartes 4×8, le
   centre de pression, les forces et l'historique. Touches : T (tare), P (pause), E (export CSV)…

## Régénérer la CAO

```
pip install cadquery
cd cad && python3 build.py              # exporte tout dans cad/out
python3 check_interferences.py          # contrôle des collisions
```

# Tutoriel de montage


On monte d'abord les trois actionneurs (motorisation + réducteur planétaire), puis on assemble le bras. Deux sections de motorisation : **1A moteurs NEMA 17 (pas à pas)**, version actuelle du bras, et **1B moteurs BLDC** (gimbal 2206 / 2805 / 2804 et FlyCat 5010). Le poignet et la pince restent en BLDC 2804. Sur chaque image, la pièce à poser est en **orange** et le trait pointillé indique dans quel sens elle s'emboîte ; ce qui est déjà monté est en gris. 

### 0 · Préparation

Ayez tout sous la main avant de commencer. Le chiffre entre parenthèses est le nombre total pour les trois actionneurs.

#### Outillage

* Fer à souder avec panne pour inserts (ou panne conique propre), à ~220 °C pour du PLA, ~250 °C pour du PETG
* Tournevis/clés Allen 1,5 · 2 · 2,5 mm
* Colle cyanoacrylate ou époxy 5 min (aimants)
* Pied à coulisse, graisse PTFE ou lithium légère
* Un petit étau ou une presse pour les roulements
* Frein-filet fort (tige M4 de la pince)

#### Quincaillerie

| Élément | Qté |
| --- | --- |
| Roulement 623ZZ (3×10×4) | 30 |
| Roulement 6806-2RS (30×42×7) | 3 |
| Inserts M3 à chaud, Ø ext. 4 mm | 42 |
| M3×16 tête fraisée (axes satellites) | 15 |
| M3×30 CHC ou bouton (tirants, base J1) | 6 |
| M3×45 CHC ou bouton (tirants, épaule + coude) | 12 |
| **NEMA :** M3×8 (moteur → flasque) / M3×12 (flasque → carter) / vis sans tête M3×6 (solaire) | 12 / 6 / 3 |
| **NEMA :** ventilateur 30×30×10 + 4 vis autotaraudeuses | 3 |
| **NEMA :** driver TMC2209 (BTT) + CNC Shield V3 / carte de commande | 3 |
| M3×10 CHC (brides, bras) | ~36 |
| *Gimbal uniquement :* vis du stator, tête fraisée (diamètre selon moteur) | 6–12 |
| *Gimbal uniquement :* M2×5 (rotor → adaptateur) | 12 |
| *Gimbal uniquement :* M2×10 auto-taraudeuse (support encodeur) | 6 |
| Aimant diamétral 6×4 mm (sur porte-aimant imprimé) + carte AS5048A ronde 15×17 | 6 + 6 |
| **Poignet + pince :** kit moteur 2804 (aimant déjà monté ; la carte AS5600 du kit ne sert pas) + carte AS5048A | 3 + 3 |
| Vis M2,5×8 tête fraisée (stator 2804) / M2,5×6 (rotor 2804) / rondelles M2 0,5 mm | 12 / 12 / 6 |
| Roulement 6805-2RS (25×37×7) / 623ZZ en plus | 2 / 18 |
| Tige filetée M4 × 30 + écrous M4 | 1 + 2 |
| Goupilles cylindriques acier 3 × 8 mm (pince) | 12 |
| Capteur tactile DFRobot SEN0705 (4×8) | 2 |
| Drivers 3PWM SimpleFOC Mini (fournis avec les kits 2804) | 3 |
| Filament TPU 95A (patins) | ~5 g |

**Avant d'imprimer les carters :** mesurez vos moteurs (diamètre, hauteur, entraxes des trous du stator et du rotor) et corrigez `M2206` / `M2805` dans `params.py` si besoin. Faites aussi un essai avec 1 satellite, 1 solaire et 1 couronne pour valider le jeu des engrenages.

#### Les roulements : où ils vont et comment les poser

| Roulement | Cotes (int. × ext. × ép.) | Qté | Où | Pressé dans | Tient |
| --- | --- | --- | --- | --- | --- |
| **623ZZ** | 3 × 10 × 4 mm | 48 | 2 par satellite : 15 satellites du bras (30) + 9 du poignet (18) | l'alésage Ø10 du satellite, un par face | la vis M3×16 fraisée qui sert d'axe |
| **6806-2RS** | 30 × 42 × 7 mm | 3 | sortie de J1, J2, J3 | le **couvercle**, par le dessous | le moyeu du porte-satellites de sortie |
| **6805-2RS** | 25 × 37 × 7 mm | 2 | sortie de J4, J5 (poignet) | le **couvercle** du poignet, par le dessous | le moyeu du porte-satellites de sortie |

Les moteurs ont leurs propres roulements : on n'y touche pas. Prévoyez 4 ou 5 × 623ZZ de rechange, ils s'abîment vite si on les frappe.

![Un satellite et ses deux 623ZZ](docs/img/r01_satellite_623.webp) ![Coupe d'un étage : satellite sur 2 x 623ZZ, vis-axe M3x16, bossages sur la bague intérieure](docs/img/r02_coupe_etage.webp)

![Couvercle vu de dessous et 6806 à presser par le dessous](docs/img/r03_couvercle_6806.webp) ![Coupe de la sortie : 6806 entre couvercle et moyeu, bride sur la bague intérieure](docs/img/r04_coupe_sortie.webp)

1. **Ébavurez d'abord le logement** : un coup de cutter sur l'arête et une passe de papier de verre 400 enlèvent la première couche écrasée (patte d'éléphant), qui fait forcer le roulement de travers.
2. **Essai à la main** : présentez le roulement bien à plat. Il doit entrer à la main sur ~1 mm puis demander un effort régulier. S'il ne rentre pas du tout, poncez le logement en tournant (papier de verre roulé autour d'un crayon pour un 623). S'il tombe tout seul, mettez une goutte de cyanoacrylate sur sa bague extérieure.
3. **Pressez à l'étau, jamais au marteau**, entre deux cales plates (bois ou douille). Appuyez **sur la bague que vous enfoncez** : la bague **extérieure** quand le roulement entre dans un satellite ou dans le couvercle. Appuyer sur l'autre bague fait passer l'effort par les billes et les marque : le roulement « gratte » ensuite.
4. **Satellites** : un 623 par face, chacun jusqu'à ce qu'il affleure la face du satellite. Les deux se touchent au milieu (8 mm = 2 × 4 mm).
5. **Couvercle** : retournez-le et pressez le 6806 (ou le 6805) **par le dessous** jusqu'à ce qu'il soit à fond, bien à plat. Une douille de 41 mm (36 mm pour le 6805), ou un disque de bois, répartit l'effort sur la bague extérieure.
6. **Contrôle** : chaque roulement tourne d'un doigt, sans point dur ni bruit de grain. Un roulement qui gratte se remplace, il ne se rode pas.

### 1 · Monter un actionneur — à faire 3 fois

Un actionneur, c'est **une motorisation** (moteur, carter, éventuellement encodeur) surmontée du **réducteur planétaire**, qui est le même pour toutes les versions. Le projet a connu trois motorisations :

| Section | Motorisation | Statut |
| --- | --- | --- |
| **[1A · Moteurs NEMA 17](#1a--moteurs-nema-17-pas-à-pas--version-actuelle)** | Moteurs pas à pas. J1 et J3 : pancake 42×23 ; J2 : 42 Ncm 42×39 ; drivers TMC2209 | ✅ **version actuelle** du bras |
| **[1B · Moteurs BLDC](#1b--moteurs-bldc-gimbal-et-flycat-5010)** | Moteurs brushless en FOC avec encodeur AS5048A : gimbal MiToot 2206 / 2805 (version d'origine du bras), 2804 (**poignet**), FlyCat 5010 (archivé) | poignet, ou bras d'origine |

Faites la section de **votre** motorisation, puis continuez avec **[1C · Réducteur](#1c--réducteur-commun-aux-deux)**, qui est commune aux deux.

| Actionneur | Couronne | Étages | Rapport | Tirants M3, tête noyée dans le couvercle |
| --- | --- | --- | --- | --- |
| **Base** (J1) | `couronne_1etage` | 1 (sauter l'étape 9) | 5:1 | 6 × **M3×30** |
| **Épaule** (J2) | `couronne_2etages` | 2 | 25:1 | 6 × **M3×45** |
| **Coude** (J3) | `couronne_2etages` | 2 | 25:1 | 6 × **M3×45** |

Ces longueurs de tirants valent pour les carters NEMA et gimbal, dont les inserts sont en haut. Le 5010 utilise des tirants traversants : voir sa variante en 1B. Collez une étiquette J1 / J2 / J3 sur chaque carter dès le début : une fois fermés, les trois se ressemblent beaucoup.

**Toutes les vis sont en M3.** Les têtes se logent dans des lamages de Ø6,4 × 3,3 mm et ne dépassent nulle part. On visse dans le plastique avec des inserts M3 à chaud (trous de Ø4,0).

---

### 1A · Moteurs NEMA 17 (pas à pas) — version actuelle

| Axe | Moteur | Carter / flasque / solaire | Driver TMC2209 : Vref |
| --- | --- | --- | --- |
| J1 base | iMetrx pancake 42×23 (13 Ncm, 1 A) | `*_nema17_42x23` | ~1,1 V |
| J2 épaule | STEPPERONLINE 42 Ncm, 1,5 A, 42×42×39 | `*_nema17_42x40` | ~1,4 V |
| J3 coude | iMetrx pancake 42×23 | `*_nema17_42x23` | ~1,1 V |

*Quincaillerie par actionneur :*
- 4 × M3×8 (moteur → flasque) ;
- 2 × M3×12 (flasque → carter) ;
- 1 vis sans tête M3×6 (solaire) ;
- 12 inserts M3 : 6 en haut de la flasque, 2 en haut du carter et 4 sous le carter ;
- 1 ventilateur 30×30×10 et ses 4 vis autotaraudeuses.

**Où va la flasque ?** La `flasque_nema17` est le **couvercle du carter**, entre le moteur et le réducteur : le moteur se visse **dessous**, le carter s'emboîte dessous, et le réducteur se pose **dessus**. Il ne faut pas la confondre avec les `flasque_porte_sat`, qui sont les petits disques des satellites, dans le réducteur. Choisissez **une seule** variante de flasque, selon vos vis : `_vis_chc`, `_vis_bombee`, `_vis_hex` ou `_vis_fraisee`.

Vue d'ensemble : [planche de montage complète](docs/img/montage_actionneur_pas_a_pas.png).

![Moteur vissé sous la flasque](docs/img/n01_moteur_flasque.webp)

#### Étape N1 — Inserts, puis moteur sous la flasque

1. Posez les inserts : **6 en haut de la flasque** (pour les tirants), **2 en haut du carter** et **4 sous le carter** (pour la fixation à la structure).
2. Posez le moteur sous la flasque : son **centrage Ø22** entre dans le lamage de la flasque.
3. Vissez **4 × M3×8** par le dessus. Les têtes se logent dans leurs poches. Le filetage du moteur ne fait que 3 à 4 mm : n'utilisez pas de vis plus longues.

![Moteur et flasque descendus dans le carter, connecteur dans la rainure](docs/img/n02_dans_carter.webp)

#### Étape N2 — Moteur et flasque dans le carter

1. Repérez la **rainure verticale côté −X** du carter : elle aboutit à la fenêtre des fils.
2. Tournez le moteur pour que son **connecteur 6 broches**, ou le **bloc plastique du câble déjà soudé**, soit en face de cette rainure.
3. Descendez l'ensemble dans le carter. Le connecteur glisse dans la rainure jusqu'à la fenêtre, et le carré du moteur s'emboîte dans le carter.
4. Branchez le câble. Il sort par la fenêtre −X.

![Flasque vissée sur le carter](docs/img/n03_flasque_carter.webp)

#### Étape N3 — Flasque → carter

Vissez **2 × M3×12** à travers la flasque, à 90° et à 270°, dans les inserts du carter. Les têtes sont noyées : le dessus de la flasque reste plat, pour poser la couronne.

![Solaire sur l'arbre en D et vis sans tête](docs/img/n04_solaire.webp)

#### Étape N4 — Solaire sur l'arbre en D

1. Enfoncez le `solaire_nema17_*` à fond sur l'arbre Ø5 en D.
2. Tournez l'arbre jusqu'à voir, par le **trou latéral de la flasque** (à 30°), la vis sans tête M3×6 du moyeu. Serrez-la sur le **méplat** avec une clé de 1,5.

![Ventilateur 30x30 côté +X](docs/img/n07_ventilo.webp) ![L'air ressort par la fenêtre -X](docs/img/n07b_sortie_air.webp)

#### Étape N5 — Ventilateur

1. Vissez le ventilateur 30×30×10 sur le **plat côté +X**, avec 4 vis autotaraudeuses dans les avant-trous.
2. Montez-le en **soufflant vers le moteur**, étiquette côté carter. L'air ressort par la fenêtre −X.

#### Étape N6 (option, moteur double arbre uniquement) — Encodeur AS5048A

Les moteurs actuels sont à simple arbre : **sautez cette étape**. Le homing se fait par StallGuard. La place est prévue dans le carter : avec un moteur double arbre, faites cette étape **avant N2**.

![Clip encodeur éclaté](docs/img/n08_clip_eclate.webp) ![Clip encodeur monté](docs/img/n08b_clip_monte.webp)

1. Collez l'aimant Ø6×4 dans le `futur_porte_aimant_arbre_arriere_O5`, puis enfoncez celui-ci à fond sur l'arbre **arrière**.
2. Posez la carte sur les 2 picots du `futur_support_encodeur_clip_*`, **puce vers le moteur**. Écrasez les picots au fer.
3. Clipsez le support à l'arrière du moteur, **côté ouvert vers le connecteur**. Il pose à plat : chaque tête de vis du moteur a sa poche.

→ Continuez avec **[1C · Réducteur](#1c--réducteur-commun-aux-deux)**, en posant la couronne **sur la flasque NEMA**.

**Câblage des drivers (CNC Shield V3) :**
- broche **EN** du TMC2209 dans le coin « EN » du support ;
- cavaliers **M0 et M1** posés, **pas de cavalier sur M2**, ce qui donne le 1/16 ;
- cavalier **EN/GND** si EN n'est pas piloté ;
- branchez d'abord l'USB, puis l'alimentation moteur ;
- ne branchez et ne débranchez **jamais** un driver ou un moteur sous tension.

Les programmes de test sont dans [`firmware_tests_pas_a_pas/`](firmware_tests_pas_a_pas/).

---

### 1B · Moteurs BLDC (gimbal et FlyCat 5010)

Moteurs brushless pilotés en FOC, avec un encodeur magnétique AS5048A sous le carter. Le montage est **le même pour tous les BLDC** : étapes G1 à G6 ci-dessous, puis le réducteur (1C). Seuls le carter, l'adaptateur de rotor et le porte-aimant changent :

| Moteur | Où | Carter / adaptateur | Porte-aimant | Statut |
| --- | --- | --- | --- | --- |
| MiToot 2206 | J1, J3 (bras d'origine) | `carter_moteur_2206`, `adaptateur_rotor_2206` | `porte_aimant_alesage_3.4` | version d'origine |
| MiToot 2805 | J2 (bras d'origine) | `carter_moteur_2805`, `adaptateur_rotor_2805` | `porte_aimant_alesage_5.4` | version d'origine |
| 2804 (kit) | **J4, J5 (poignet) et pince** | `carter_moteur_2804_poignet`, `adaptateur_rotor_2804_poignet` | aimant déjà sur l'arbre | ✅ **actuel** |
| FlyCat 5010 750 KV | J1, J2 | `carter_moteur_5010`, `adaptateur_rotor_5010` | `porte_aimant_arbre_4mm_5010` | ⚠️ archivé (voir plus bas) |

#### Moteurs de gimbal 2206 / 2805 / 2804

Version FOC d'origine : J1 et J3 en MiToot 2206, J2 en 2805, avec un encodeur AS5048A sous le carter. **Le poignet (2804) se monte toujours de cette façon** (voir la partie 3). L'exemple illustré est le **coude** (2206, 2 étages).

| Actionneur | Moteur | Carter / adaptateur |
| --- | --- | --- |
| Base (J1) | 2206 | `_2206` |
| Épaule (J2) | 2805 | `_2805` |
| Coude (J3) | 2206 | `_2206` |

![Vue éclatée de l'actionneur 2 étages, roulements et vis compris](docs/img/a00_eclate.webp) ![Coupe de l'actionneur monté : roulements, vis, aimant](docs/img/a14_coupe_actionneur.webp)

#### Vue d'ensemble de l'actionneur

De bas en haut : support et carte encodeur, carter moteur, moteur, adaptateur de rotor, solaire d'entrée, couronne, puis pour chaque étage un flasque, trois satellites sur roulements et un porte-satellites, et enfin le roulement 6806, le couvercle et la bride de sortie (en rouge).

Le mouvement passe du rotor à l'adaptateur, puis au solaire par un doigt hexagonal. Les satellites roulent dans la couronne fixe et entraînent le porte-satellites : ×5 par étage.

![Carter vu de dessus](docs/img/a01_carter.webp) ![Carter vu de dessous](docs/img/a01b_carter_dessous.webp)

#### Étape G1 — Poser les inserts du carter moteur

*Il faut :* `carter_moteur_2206` · 10 inserts M3

1. **Dessus (image de gauche)** : 6 inserts dans les trous du bord, ce sont les écrous des tirants. Enfoncez-les bien droit, affleurants.
2. **Dessous (image de droite)** : 4 inserts dans les trous en diagonale, qui servent à fixer l'actionneur au bras.
3. Laissez refroidir, puis vérifiez avec une vis M3 que chaque insert visse sans forcer.

Ne posez **aucun** insert dans les 4 trous fraisés du plancher central : ils servent aux vis du stator.

![Moteur descendu dans le carter](docs/img/a02_moteur.webp) ![4 vis fraisées du stator, par le dessous du plancher](docs/img/a02b_vis_stator.webp)

#### Étape G2 — Fixer le moteur dans le carter

*Il faut :* `moteur 2206` · vis fraisées de stator

1. Descendez le moteur **stator en bas, cloche du rotor vers le haut**.
2. Faites sortir les 3 fils par l'encoche latérale haute du carter.
3. Par le dessous, vissez le stator à travers le plancher avec des vis à tête fraisée. Le plancher a 4 trous fraisés (2 sur Ø16, 2 sur Ø19) : utilisez ceux qui tombent sur les taraudages de votre moteur, en tournant le moteur si besoin. Choisissez une longueur qui laisse au moins 1 mm de marge avant le bobinage.
4. Faites tourner la cloche à la main : elle ne doit frotter nulle part.

![Aimant collé en bout d'arbre, vu de dessous](docs/img/a03_aimant.webp) ![Porte-aimants 3,4 et 5,4 mm et leurs aimants](docs/img/x_porte_aimant.webp)

#### Étape G3 — Coller l'aimant sur son porte-aimant, en bout d'arbre

*Il faut :* `aimant diamétral 6×4` · `porte_aimant_alesage_3.4 (2206) / 5.4 (2805)` · `gabarit_aimant`

1. Les moteurs MiToot ont un **arbre creux** (alésage 3,4 mm pour le 2206, 5,4 mm pour le 2805) qui arrive au ras du roulement. Emmanchez le téton du porte-aimant dans l'arbre, avec une petite goutte de colle sur le téton seulement, jusqu'à ce que le disque touche le bout de l'arbre.
2. Retournez le carter : le disque apparaît dans le trou Ø8 du plancher. Enfoncez le `gabarit_aimant` dans ce trou.
3. Une goutte de colle sur le disque, puis glissez l'aimant dans le gabarit jusqu'au disque. Laissez prendre, retirez le gabarit (voile de vaseline à l'intérieur pour qu'il ne colle pas).
4. Vérifiez à la main que le moteur tourne librement : rien ne doit frotter sur le plancher ni sur la bague extérieure du roulement.

Le porte-aimant fait descendre l'aimant de 0,8 mm : utilisez le `support_encodeur_bras_v2`, dont les colonnettes sont allongées d'autant. Vérifiez l'alésage de votre arbre avec un foret de 3,4 ou 5,4 mm avant d'imprimer.

![Carte posée sur les deux picots du support](docs/img/a04b_support_carte.webp) ![Support vissé sous le carter](docs/img/a04_encodeur.webp)

#### Étape G4 — Monter la carte encodeur AS5048A

*Il faut :* `support_encodeur_bras_v2` · 2 × M2×10 auto-taraudeuses · 7 fils souples

1. **Câblage SPI** : le câble 3 fils fourni ne sort que la sortie PWM et ne sert pas. Soudez 7 fils souples de 20 à 30 cm sur la rangée de 7 pastilles : 3V3, 5V, GND, CSn, CLK, MISO, MOSI. Lisez les noms sur la sérigraphie de votre carte. Pour une alimentation en 3,3 V, reliez 3V3 et 5V ensemble.
2. **Pose sur le support** : enfilez la carte **puce vers le haut** sur les deux picots (image du haut). Les picots passent dans ses deux trous de 12 mm d'entraxe, ce qui centre la puce exactement sur l'axe du moteur. La rangée de pastilles se place côté encoche, pour la sortie des fils.
3. **Blocage** : écrasez le bout de chaque picot avec la panne du fer, comme un rivet. Une goutte de colle chaude sur chaque picot convient aussi, mais il ne faut pas en mettre sur la puce.
4. **Fixation sous le carter** : présentez le support sous le carter, encoche alignée sur la petite fente basse, et vissez les 2 vis M2 à travers les colonnettes dans le plancher (image du bas).

**Contrôle :** par la lumière centrale du support, vérifiez que la puce est bien en face de l'aimant. L'entrefer prévu est de 1 mm, pour un aimant 6 × 4 collé au ras du dessous du plancher. Si votre aimant dépasse sous le plancher, mesurez de combien, reportez cette valeur dans `mag_drop` (`params.py`) et réimprimez le support.

![Adaptateur de rotor posé sur la cloche](docs/img/a05_adaptateur.webp) ![4 vis du rotor dans les lamages de l'adaptateur](docs/img/a05b_vis_rotor.webp)

#### Étape G5 — Visser l'adaptateur sur le rotor

*Il faut :* `adaptateur_rotor_2206` · 4 × M2×5

1. Remettez le carter à l'endroit. Posez l'adaptateur sur la cloche, doigt hexagonal vers le haut, trous alignés avec les taraudages du rotor.
2. Vissez les 4 vis M2. Vérifiez que leur longueur ne touche pas le bobinage : une vis trop longue bloque ou court-circuite le moteur.
3. Faites tourner : l'hexagone doit tourner rond, sans faux-rond visible.

![Solaire d'entrée enfilé sur l'hexagone](docs/img/a06_solaire.webp)

#### Étape G6 — Enfiler le solaire d'entrée

*Il faut :* `solaire_entree`

1. Enfilez le solaire (12 dents) sur le doigt hexagonal. Il doit glisser librement : **il flotte volontairement** pour se centrer entre les satellites.
2. S'il force, ébavurez l'hexagone au cutter. Pas de colle.

#### Variante FlyCat 5010 (archivé)

> ⚠️ **Version abandonnée.** Le 17/12, l'ESC du 5010 a grillé (voir [le rapport d'incident](docs/incident_2026-12-17_esc_5010.md)). Les pièces et les instructions sont gardées pour mémoire. Si vous reprenez cette version, utilisez le firmware `ESC_5010_AS5048A_PWM_v5_safe.ino` (temps mort de 0,94 µs, pas de boost), une alimentation limitée en courant et un condensateur de bus de 50 V low-ESR.

Le montage suit les étapes G1 à G6 ci-dessus, avec ces différences :

> **J1 et J2 en FlyCat 5010 750 KV** : différences avec les étapes G1 à G6.
>
> | | J1 base | J2 épaule |
> |---|---|---|
> | Moteur | FlyCat 5010 750 KV | FlyCat 5010 750 KV |
> | Carter / adaptateur / support encodeur | `carter_moteur_5010`, `adaptateur_rotor_5010`, `support_encodeur_5010` | idem |
> | Aimant | capuchon `porte_aimant_arbre_4mm_5010` emmanché sur le bout d'arbre Ø4 | idem |
> | Tirants | **5 × M3×50** + 5 écrous M3 | **5 × M3×65** (ou tige filetée M3) + 5 écrous M3 |
> | Inserts M3 | 8 (4 fixation + 4 bride) | 8 |
>
> - **Hauteur du FlyCat** : il est plus haut que la cote du plan générique. Posez tout à sec (moteur + adaptateur +
>   solaire + couronne) et mesurez l'espace entre le carter et la couronne : imprimez l'**entretoise** de l'épaisseur
>   juste au-dessus (6, 7, 8, 10 ou 12 mm), ou le **carter allongé** `carter_moteur_5010_plusXmm` correspondant.
>   Les tirants s'allongent d'autant (ex. 10 mm : M3×60 pour J1, M3×75 ou tige filetée pour J2), et la hauteur
>   d'épaule `ARM_H` du firmware augmente aussi d'autant (J1) : corrigez `arm_config.h`.
> - **Vis du stator** : vis **CHC M3×6** (tête cylindrique), la tête se loge dans un lamage de 1 mm sous le plancher.
> - **Adaptateur long + solaire v2** : à remplacer ensemble. L'adaptateur long ne va pas dans l'ancien solaire.
> - **Étape G1** : pas d'inserts en haut du carter 5010. Glissez un **écrou M3** dans chacune des 5 fentes latérales
>   du plancher (pas de tirant à 180°, c'est la sortie des fils) et tenez-les avec un bout de scotch.
> - **Étape G2** : le moteur entre par le haut (alésage Ø52). Stator : 4 × M3×6 CHC (croix 16 × 19).
> - **Étape G3** : l'arbre du 5010 est plein. Mettez une goutte de colle dans le capuchon, enfoncez-le sur le bout
>   d'arbre qui dépasse sous la base **jusqu'en butée**, puis collez l'aimant 6×4 dans sa poche.
> - **Étape G5** : le support hélice fileté 6 mm fourni n'est **pas** utilisé. L'adaptateur se visse à sa place sur
>   les 2 trous T-Mount (12 mm d'entraxe), avec les vis du support hélice ou des M3×6 (≤ 3 mm sous l'adaptateur).
> - **Étape 12** : serrez les tirants en croix dans les écrous du plancher.
> - **Firmware** : J1/J2 démarrent à `U_LIMIT` = 1 V (voir « Électronique » plus haut).

→ Continuez avec **[1C · Réducteur](#1c--réducteur-commun-aux-deux)**.

---

### 1C · Réducteur (commun aux deux)

Diamètre extérieur : 67 mm, 57,5 mm au poignet. Les images montrent un carter gimbal, mais tout se pose de la même façon sur une flasque NEMA : vue d'ensemble dans [cette image](docs/img/n05_reducteur.webp).

![Couronne posée sur le carter](docs/img/a07_couronne.webp)

#### Étape 7 — Poser la couronne

*Il faut :* `couronne_2etages` (J1 : `couronne_1etage`)

1. Posez la couronne sur le carter (gimbal, 5010) ou sur la **flasque NEMA**, en alignant ses 6 trous avec les inserts. Elle n'est pas encore vissée : le couvercle la serrera.
2. Graissez légèrement la denture intérieure.

![Sous-ensemble porte-satellites éclaté](docs/img/a08_etage1_eclate.webp)

#### Étape 8 — Pré-monter le 1er étage (sur l'établi)

*Il faut :* `flasque_porte_sat` · `3 × satellite` · `porte_sat_inter` · 6 × 623ZZ · 3 × M3×16 fraisée

1. Pressez **2 roulements 623** dans chaque satellite, un par face, à l'étau entre deux cales plates, en appuyant sur la bague extérieure (voir « Les roulements » dans la préparation). Chacun affleure sa face.
2. Posez le flasque, **petits bossages vers le haut**. Posez les 3 satellites sur les bossages.
3. Posez le porte-satellites intermédiaire par-dessus, **son pignon vers le haut**.
4. Par le dessous, passez une vis M3×16 fraisée dans chaque trou : flasque → roulements → porte-satellites, où elle se taraude dans le plastique. Serrez juste au contact.

**Contrôle :** chaque satellite doit tourner librement d'un doigt. S'il freine, desserrez d'un quart de tour : les bossages doivent appuyer seulement sur la bague intérieure des roulements.

Base (J1, 1 étage) : utilisez directement le `porte_sat_sortie` à la place du porte-satellites intermédiaire, puis passez à l'étape 10.

![Pose du 1er étage dans la couronne](docs/img/a09_etage1_pose.webp) ![Pose du 2e étage](docs/img/a09_etage2_pose.webp)

#### Étape 9 — Descendre les étages dans la couronne

*Il faut :* `étage 1` · `étage 2 (porte_sat_sortie)`

1. Descendez l'étage 1 dans la couronne (image de gauche). Faites tourner légèrement le porte-satellites pour que les satellites trouvent à la fois le solaire et la couronne : il tombe tout seul quand c'est en phase.
2. Pré-montez l'étage 2 exactement comme à l'étape 8, mais avec le **porte\_sat\_sortie** (moyeu vers le haut).
3. Descendez-le sur le pignon du premier étage (image de droite).

**Contrôle :** en tournant le moyeu de sortie à la main, le moteur doit tourner 25 fois plus vite, sans point dur.

![Roulement 6806 pressé dans le couvercle, vu de dessous](docs/img/a10_couvercle_roulement.webp) ![Couvercle posé](docs/img/a11_couvercle_pose.webp)

![6 tirants M3 à travers couvercle et couronne, dans les inserts du carter](docs/img/a11b_tirants.webp)

#### Étape 10 — Couvercle, roulement de sortie et tirants

*Il faut :* `couvercle` · 6806-2RS · 6 × **M3×45** (base J1 : **M3×30**), tête CHC ou bouton

1. Pressez le roulement 6806 dans le couvercle **par le dessous** (image de gauche), jusqu'à la butée, en appuyant sur sa bague extérieure. Il est ensuite tenu par le couvercle à l'extérieur, et à l'intérieur par le moyeu du porte-satellites et la bride (coupe dans « Les roulements »).
2. Enfilez le couvercle sur le moyeu de sortie (image de droite). Le moyeu entre dans la bague intérieure, et la bague repose sur l'épaulement du porte-satellites.
3. Passez les 6 tirants par le couvercle et la couronne, jusque dans les inserts du carter ou de la flasque NEMA. **Les têtes descendent dans les lamages du couvercle** et ne dépassent pas. Serrez en étoile, progressivement.

Si le réducteur durcit au serrage, c'est qu'un élément est trop haut : desserrez, vérifiez que les étages sont bien descendus et qu'aucun roulement ne dépasse.

![Bride de sortie posée](docs/img/a12_bride.webp) ![Actionneur terminé](docs/img/a13_actionneur_fini.webp)

#### Étape 11 — Bride de sortie, et l'actionneur est fini

*Il faut :* `bride_sortie` · 4 inserts M3 · 4 × M3×10

1. Posez d'abord les 4 inserts M3 dans les trous en diagonale de la face supérieure de la bride : le bras s'y fixera.
2. Posez la bride sur le moyeu. Sa jupe vient serrer la bague intérieure du 6806.
3. Vissez les 4 vis M3×10 dans les lamages centraux : elles se taraudent dans le moyeu.
4. Tournez la bride à la main : rotation douce, aucun jeu axial perceptible.

Répétez la section de votre motorisation, puis les étapes 7 à 11, pour les deux autres actionneurs.

### 2 · Assembler le bras

Toutes les fixations sont des M3×10 dans des inserts, **têtes noyées dans les lamages** des pièces de structure. Les actionneurs se vissent **par le fond du carter** (4 inserts du dessous), et les pièces de structure **sur les brides** (4 inserts de la bride).

**Câbles, à faire au fur et à mesure :**
- tout passe **côté −X**, du même côté que les fenêtres des carters ;
- attachez-les avec des colliers de 2,5 mm sur les **pontets** : 2 sur la base, 2 sur l'équerre, 2 sur le bras et 2 sur l'avant-bras ;
- descendez-les par l'**encoche de la base** ;
- laissez une boucle souple au niveau de J1, qui tourne.

Voir [l'image du bras](docs/img/bras_cables_vis_noyees.png).

![Actionneur J1 sur la base](docs/img/b01_base_J1.webp)

#### Étape 12 — Base + actionneur J1

*Il faut :* `actionneur J1 (2206, 5:1)` · 4 × M3×10 CHC

1. Posez J1 debout sur la base, bride vers le haut.
2. Par le dessous de la base, vissez 4 vis dans les inserts du fond du carter. Les têtes se logent dans les lamages de la base.
3. Les câbles moteur et encodeur de J1 descendent par le grand trou central de la base.
4. Fixez la base sur la table par ses 4 trous d'angle (Ø4,5), car le bras fait levier.

![Équerre d'épaule sur la bride de J1](docs/img/b02_equerre.webp)

#### Étape 13 — Équerre d'épaule sur J1

*Il faut :* `equerre_epaule` · 4 × M3×10

1. Posez l'équerre sur la bride de J1 en alignant ses 4 trous sur les inserts de la bride.
2. Vissez les 4 vis par le dessus de la semelle.

![Actionneur J2 contre la platine de l'équerre](docs/img/b03_J2.webp)

#### Étape 14 — Actionneur J2 (épaule) sur l'équerre

*Il faut :* `actionneur J2 (2805, 25:1)` · 4 × M3×10

1. Plaquez le fond du carter J2 contre la platine verticale, en faisant passer ses câbles par le trou central.
2. Par l'arrière de la platine, vissez les 4 vis dans les inserts du fond du carter.

![Bras sur la bride de J2](docs/img/b04_bras.webp)

#### Étape 15 — Bras sur la bride de J2

*Il faut :* `bras` · 4 × M3×10

1. Le petit bout du bras (4 petits trous) se visse sur la bride de J2, le grand bout (avec le trou Ø20) en haut.
2. Orientez le bras **vertical** avant de serrer. Ce n'est pas critique (le zéro se règle en logiciel), mais ça simplifie la suite.

![Actionneur J3 sur le haut du bras](docs/img/b05_J3.webp)

#### Étape 16 — Actionneur J3 (coude) sur le bras

*Il faut :* `actionneur J3 (2206, 25:1)` · 4 × M3×10

1. J3 se monte **du même côté que J2**, fond du carter contre le haut du bras, câbles par le trou Ø20.
2. Vissez les 4 vis depuis l'autre face du bras dans les inserts du fond du carter.

![Avant-bras sur la bride de J3](docs/img/b06_avant_bras.webp) ![Bras terminé](docs/img/b07_bras_fini.webp)

#### Étape 17 — Avant-bras sur J3

*Il faut :* `avant_bras` · 4 × M3×10

1. Vissez le petit bout de l'avant-bras sur la bride de J3, orienté vers le haut dans le prolongement du bras.
2. Le bout rond du haut (Ø57,5, trou Ø18) recevra le carter du poignet J4 à l'étape 20. Si vous aviez imprimé l'ancien avant-bras (petite platine carrée), réimprimez-le.
3. Regroupez les câbles des 3 actionneurs le long du bras avec des colliers, en laissant une boucle à chaque articulation pour qu'ils ne tirent pas en bout de course.

#### Étape 17b — Câbles (cable management)

*Il faut :* colliers de serrage de 2,5 mm (une vingtaine) · gaine fendue **Alex Tech « split sleeving »** ([Amazon](https://www.amazon.fr/Gaine-Blackred-Alex-Tech-8inblack25ft/dp/B07FWFB9H6), diamètre à choisir selon le faisceau)

![Vue d'ensemble du passage des câbles : tout descend côté -X](docs/img/e01_cables_global.webp) ![Bras : J3 et le poignet sur les pontets du bras](docs/img/e02_cables_bras.webp)

![Base : boucle de J1, pontets et encoche](docs/img/e03_cables_base.webp)

Tous les câbles passent **côté −X**, du même côté que les fenêtres des carters. Sur les images :
- **orange** : J3 ;
- **bleu** : J2 ;
- **violet** : J1 ;
- **gris foncé** : le poignet et la pince.

1. **Poignet et pince** : les câbles descendent l'avant-bras par ses **2 pontets**, placés loin du poignet pour qu'ils ne le gênent pas jusqu'à ±100°. Ils rejoignent la fenêtre de J3.
2. **J3** : de sa fenêtre, le faisceau descend le bras par ses **2 pontets**, jusqu'à J2. Laissez une **boucle de 3 à 4 cm** au niveau du coude : J3 tourne.
3. **J2** : son câble rejoint le faisceau sur les **2 pontets du chant −X de l'équerre**. Laissez une boucle au niveau de l'épaule.
4. **J1** : le faisceau descend le long de J1 en formant une **boucle libre d'environ 6 cm**, car toute l'équerre tourne avec J1. Il passe sur les **2 pontets de la base**, où le câble de J1 le rejoint, puis par l'**encoche au bord de la base** vers l'électronique.
5. **Contrôle** : faites tourner chaque axe à la main sur toute sa course. Aucun câble ne doit se tendre, frotter sur un engrenage ou se coincer entre deux pièces. Serrez les colliers à la fin, pas avant.
6. **Gaine** : regroupez les fils de chaque tronçon dans la gaine fendue. Elle s'ouvre sur toute sa longueur et se referme seule, donc elle se pose sans rien débrancher. Coupez-la à chaque articulation pour garder les boucles souples.

Le ventilateur de chaque carter est côté +X : faites passer son câble par-dessus le carter, jusqu'à la fenêtre −X, et ajoutez-le au faisceau.

### 3 · Poignet 2 axes

Deux actionneurs compacts (Ø57,5, engrenages module 0,8) à moteur gimbal **2804** : J4 fait basculer la pince (tangage, 2 étages, 25:1), J5 la fait tourner (1 étage, 5:1). Une console en C ramène l'axe de J5 dans l'axe de l'avant-bras, comme un poignet humain. Le tangage est libre sur ±105° (butées logicielles à ±100°).

![Actionneur compact du poignet](docs/img/c01_actionneur_poignet.webp) ![Coupe de l'actionneur du poignet : 6805, 623ZZ, tirants](docs/img/c01b_coupe_poignet.webp)

#### Étape 18 — Monter les deux actionneurs du poignet

*Il faut :* `pièces *_poignet` · 6805-2RS ×2 · 623ZZ ×18 · 20 inserts M3

1. Même procédure que la **version gimbal** : étapes G1 à G6, puis 7 à 11. Prenez les pièces suffixées `_poignet`, le carter `carter_moteur_2804_poignet`, l'adaptateur `adaptateur_rotor_2804_poignet`, le support `support_encodeur_2804` et le roulement de sortie **6805-2RS** (25×37×7) à la place du 6806 : il se presse lui aussi **dans le couvercle** du poignet, par le dessous. Les 9 satellites du poignet reçoivent chacun 2 × 623ZZ, comme ceux du bras.
2. **J4 (tangage)** : couronne 2 étages, tirants **M3×45**. **J5 (rotation)** : couronne 1 étage, tirants **M3×30**. Dans les deux cas, les têtes sont noyées dans le couvercle.
3. **Moteur 2804** : le bossage d'arbre (Ø12) passe dans le trou du plancher. Stator : 4 vis **M2,5×8 fraisées** par le dessous (4 mm de vissage maxi dans le moteur). Rotor : 4 vis **M2,5×6** (3 mm maxi, sinon elles touchent le bobinage).
4. **Encodeur** : pas d'aimant à coller, celui du 2804 est déjà au bout de l'arbre. Retirez la carte AS5600 du kit et montez notre carte AS5048A sur `support_encodeur_2804`, avec **2 rondelles M2 de 0,5 mm** sous chaque colonnette. Visez 0,5 à 2 mm entre l'aimant et la puce : ajoutez ou retirez des rondelles selon la mesure.

Les engrenages du poignet sont plus fins (module 0,8) : imprimez-les en couche de 0,12 mm, et faites d'abord l'essai solaire + satellite + couronne pour régler `backlash`.

![J4 sur le haut de l'avant-bras](docs/img/c02_J4.webp)

#### Étape 19 — J4 (tangage) sur l'avant-bras

*Il faut :* `actionneur J4` · 4 × M3×10

1. Plaquez le fond du carter de J4 contre le haut de l'avant-bras, **côté bras** (la même face que J3), câbles par le trou Ø18.
2. Vissez les 4 vis depuis l'autre face de l'avant-bras dans les inserts du fond du carter.

![Console du poignet sur la bride de J4](docs/img/c03_console.webp)

#### Étape 20 — Console du poignet sur J4

*Il faut :* `console_poignet` · 4 × M3×10

1. Placez la console avec sa platine contre la bride de J4 et sa tablette **au-dessus** de J4, revenant vers l'avant-bras.
2. Orientez-la pour que la tablette soit horizontale quand l'avant-bras est vertical (ce sera le zéro du tangage), puis vissez les 4 vis dans les inserts de la bride.

À imprimer couchée sur la platine, goussets vers le haut : la tablette travaille alors dans le sens des couches.

![J5 posé sur la console](docs/img/c04_J5.webp)

#### Étape 21 — J5 (rotation) sur la console

*Il faut :* `actionneur J5` · 4 × M3×10

1. Posez J5 debout sur la tablette, bride vers le haut, la fente du câble encodeur vers l'extérieur.
2. Vissez par-dessous les 4 vis dans les inserts du fond du carter : leurs têtes se logent dans les lamages, pour ne pas toucher l'avant-bras quand le poignet bascule.
3. Attachez les câbles de J4 et J5 aux pontets de la console avec des colliers, en laissant une boucle autour de l'axe de J4.

### 4 · Pince à biellettes tactile

Le 2804 tourne une tige M4 verticale. L'écrou du chariot fait monter ou descendre le chariot (8,9 mm de course), qui ouvre les doigts par deux bielles. Chaque doigt est porté par deux biellettes parallèles : il reste vertical, et les patins restent face à face de **1 à 60 mm** d'ouverture. Les bouts recourbés sont décalés pour se croiser à la fermeture. Tous les pivots sont des **goupilles acier 3 × 8 mm** (12), repérées **A à F** sur les images (en rouge) : serrées dans une pièce, libres dans l'autre.

| Pièce | Qté | Impression |
| --- | --- | --- |
| `pince_plaque`, `pince_socle`, `pince_fourche`, `pince_chariot`, `pince_adaptateur_tige_2804` | 1 | PLA/PETG |
| `pince_biellette_basse_x2`, `pince_biellette_haute_x2`, `pince_bielle_x2` | 2 | à plat, 100 % de remplissage |
| `pince_doigt_x2` | 2 | couché sur le côté ; les deux doigts sont la même pièce ; la carte du capteur se clipse debout au dos, la nappe traverse le doigt |
| `pince_patin_TPU_x2` | 2 | **TPU 95A**, debout sur son petit côté du bas (fente verticale, ouverte en haut), avec une bordure (brim) |

![Toutes les pièces imprimées de la pince, nommées](docs/img/d09_pieces_pince.webp)

![Doigt, patin TPU et film glissé dans la fente par le haut](docs/img/d01_doigt_patin.webp) ![Patin vu de dos : fente du film ouverte en haut, sortie de la queue en bas](docs/img/d01b_patin_poche.webp)

#### Étape 22 — Capteurs tactiles dans les doigts

*Il faut :* `pince_patin_TPU_x2` · 4 × M2×8 · 4 inserts M2 (3 mm de long, Ø3,2)

1. **Glissez le film dans la fente du patin** par le haut, face sensible vers la face avant du patin et queue en premier. Il n'est pas collé : laissez le film protecteur de l'adhésif. Il reste 1 mm de TPU devant le film.
2. Arrivée en bas, faites ressortir la queue par la fente au dos du patin.
3. Présentez le patin sur le doigt et passez la queue par la fente du doigt vers le dos. Posez d'abord à chaud les 2 inserts M2 dans chaque doigt, côté patin (trous Ø3,1), à fleur. Vissez le patin avec 2 vis M2×8 par la face avant, dans les inserts, juste au contact (le TPU s'écrase sinon) : la vis du haut ferme l'entrée de la fente, le film ne peut plus sortir.
4. La queue remonte le long du dos du doigt : branchez-la par le bas dans le connecteur de la carte adaptatrice (virages arrondis, pas de pli à angle vif).
5. Carte debout, puce et connecteur tournés vers le doigt : engagez le bas sous les 2 lèvres du cadre, poussez le haut jusqu'au clic des 2 clips. Le câble sort par l'encoche en haut du cadre.

**Cotes du film :** celles de DFRobot (50 mm de long, partie large 12 mm, carte 20 × 12). Trajet de la nappe dans le doigt : 42,2 mm, il reste ~4 mm pour le connecteur et ~4 mm de mou. Si le film flotte dans la fente, réduisez `pad_gap` (0,8 mm) dans `params.py` ; s'il force, augmentez-le. Épaisseur de carte prévue 1,6 mm (`CARTE_EP` dans `cad/gripper.py`).

![Plaque, support encodeur, socle, moteur, adaptateur et tige](docs/img/d02_socle_moteur.webp)

#### Étape 23 — Plaque, socle et motorisation

*Il faut :* `pince_plaque` · `pince_socle` · `pince_adaptateur_tige_2804` · tige M4 × 30 · 4 × M3×10 fraisées + 4 × M3×8

1. Posez 4 inserts M3 dans la plaque (cercle extérieur), puis vissez-la sur la bride de J5 avec 4 vis fraisées M3×10, qui affleurent.
2. Dans le socle, retourné : vissez le stator du 2804 par le dessous du plancher (4 × M2,5×8 fraisées), puis vissez le support `support_encodeur_2804` et sa carte (2 × M2, avec les rondelles de réglage) comme à l'étape 18. Posez les 4 inserts M3 du haut du socle.
3. Vissez le socle sur la plaque : 4 vis M3×8 par le dessus de sa collerette.
4. **Tige** : mettez un écrou M4 dans l'adaptateur, puis vissez la tige M4 × 30 dans cet écrou avec du frein-filet fort, et laissez sécher. Vissez ensuite l'ensemble sur le rotor (4 × M2,5×6) : la tige se dresse au centre.

**Plaque modifiée :** `pince_plaque` a maintenant 2 lamages sous les têtes des vis M2 du support d'encodeur. Si vous l'avez imprimée avant le 7 décembre, réimprimez-la : sinon la plaque ne se pose pas à plat.

![La fourche et ses deux flasques](docs/img/d10_fourche_flasques.webp)

#### Étape 24a — Repérer les deux flasques de la fourche

*Il faut :*

1. La fourche a deux flasques verticales. Une a **2 fentes verticales** en bas : c'est la **flasque à fentes**. L'autre a des **pontets** pour attacher les câbles : c'est la **flasque à pontets**.
2. Côté **flasque à fentes** se montent : les biellettes basses, les bielles et les goupilles **A, C, E, F**.
3. Côté **flasque à pontets** se montent : les biellettes hautes et les goupilles **B, D**.
4. Écrivez « F » et « P » au feutre sur les flasques : c'est le meilleur moyen de ne pas se tromper de côté.

**Règle des goupilles :** chaque goupille 3 × 8 est **serrée** dans une pièce (trou de 2,9 mm) et **libre** dans l'autre (trou de 3,2 mm). Enfoncez-la à l'étau, ou à petits coups de marteau sur une cale, jusqu'à ce qu'elle affleure. Avant de commencer, passez un foret de 3,2 mm à la main dans les trous des pièces mobiles (biellettes, bielles), sans toucher aux trous serrés.

![Biellettes basses et goupilles A](docs/img/d11_biellettes_basses_A.webp)

#### Étape 24b — Biellettes basses : goupilles A

*Il faut :* `pince_biellette_basse_x2` · 2 goupilles 3 × 8

1. Prenez une biellette basse : c'est celle qui a un **coude** (la manivelle) à un bout.
2. Placez-la **contre l'intérieur de la flasque à fentes**, coude **en bas** et tourné vers le centre de la fourche. Le trou du coude doit tomber en face du trou rond de la flasque, au-dessus des fentes.
3. Enfoncez la goupille **A** depuis l'**extérieur** de la flasque, à travers la flasque puis la biellette : elle est serrée dans la flasque et libre dans la biellette.
4. Faites pareil de l'autre côté avec la deuxième biellette basse : elles sont symétriques, coudes vers le centre.
5. **Vérifiez** : chaque biellette doit basculer librement, sans point dur.

![Biellettes hautes et goupilles B](docs/img/d12_biellettes_hautes_B.webp)

#### Étape 24c — Biellettes hautes : goupilles B

*Il faut :* `pince_biellette_haute_x2` · 2 goupilles 3 × 8

1. Retournez la fourche pour voir la **flasque à pontets**.
2. Placez une biellette haute (la droite, sans coude) contre l'intérieur de la flasque à pontets, en face du trou du haut.
3. Enfoncez la goupille **B** depuis l'**extérieur** de la flasque à pontets.
4. Pareil de l'autre côté. Les biellettes hautes et basses de chaque côté doivent être **parallèles**.

![Doigts et goupilles C et D](docs/img/d13_doigts_C_D.webp)

#### Étape 24d — Doigts : goupilles C et D

*Il faut :* `pince_doigt_x2` · 4 goupilles 3 × 8

1. Le patin et le capteur sont déjà sur le doigt (étape 22). Les deux doigts sont la même pièce : présentez chacun patin **vers l'intérieur** (vers l'autre doigt), bouts recourbés en haut.
2. Glissez le bas du doigt entre la biellette basse et la biellette haute de son côté. Les 2 trous du bas du doigt viennent en face des trous libres des biellettes.
3. Enfoncez la goupille **C** (trou du bas) depuis la **biellette basse**, côté flasque à fentes : elle est serrée dans le doigt.
4. Enfoncez la goupille **D** (trou au-dessus) depuis la **biellette haute**, côté flasque à pontets : serrée dans le doigt aussi.
5. Astuce : tenez le doigt bien vertical pendant que vous enfoncez la goupille, sinon les trous ne s'alignent pas.

**Contrôle :** poussez un doigt vers l'extérieur : il doit s'écarter en restant **vertical** (les deux biellettes forment un parallélogramme). S'il force, c'est un trou de biellette trop serré : ressortez la goupille et repassez le foret de 3,2.

![Bielles et goupilles F (avec zoom)](docs/img/d14_bielles_F.webp)

#### Étape 24e — Bielles : goupilles F

*Il faut :* `pince_bielle_x2` · 2 goupilles 3 × 8

1. La bielle est la petite pièce à 2 trous. Présentez-la contre le **coude** de la biellette basse, côté intérieur, et qu'elle pende vers le bas et le centre.
2. Enfoncez la goupille **F** à travers la bielle et le bout du coude, depuis le côté flasque à fentes : serrée dans le coude, libre dans la bielle.
3. Pareil de l'autre côté. L'autre bout des bielles reste libre pour l'instant : il sera relié au chariot à l'étape 25d.

![Chariot et écrou M4 sur la tige](docs/img/d15_chariot_tige.webp)

#### Étape 25a — Chariot sur la tige

*Il faut :* `pince_chariot` · écrou M4

1. Glissez l'écrou M4 dans la fente latérale du chariot jusqu'à ce qu'il soit centré sous le trou.
2. Vissez le chariot sur la tige M4 (étape 23), tenons (les 2 oreilles percées) vers la droite et la gauche, jusqu'à mi-hauteur de la tige.
3. Tournez la tige à la main : le chariot doit monter et descendre sans tourner (il sera guidé par les flasques).

![Pose de la fourche sur le socle](docs/img/d04_pose_mecanisme.webp)

#### Étape 25b — Poser la fourche sur le socle

*Il faut :* 4 × M3×10

1. Descendez la fourche, avec tout le mécanisme, sur le socle : le chariot passe entre les flasques et la tige entre dans la bague du pont supérieur.
2. Tournez la fourche pour que ses 4 trous tombent sur les 4 inserts du socle, puis vissez 4 M3×10 par le haut, entre les flasques.

![Goupilles E à travers les fentes (avec zoom)](docs/img/d16_goupilles_E.webp)

#### Étape 25c — Relier les bielles au chariot : goupilles E

*Il faut :* 2 goupilles 3 × 8 · chasse-goupille ou clou de 2,5 mm

1. Tournez la tige à la main jusqu'à voir, à travers une des **fentes** de la flasque, le trou du tenon du chariot.
2. Amenez le bout libre de la bielle contre le tenon, trous alignés (bougez le doigt pour l'aider).
3. Passez la goupille **E** par la fente et enfoncez-la avec un chasse-goupille : serrée dans le tenon du chariot, libre dans la bielle. Elle ne doit plus dépasser dans la fente : elle y coulissera quand le chariot monte et descend.
4. Pareil par l'autre fente pour l'autre bielle.

**Contrôle final :** en tournant la tige à la main par le haut, le chariot monte et descend et les deux doigts s'ouvrent et se ferment **ensemble**, patins parallèles. Graissez la tige et les goupilles.

![Pince fermée](docs/img/d05_pince_fermee.webp) ![Pince ouverte à 60 mm](docs/img/d06_pince_ouverte.webp)

#### Étape 26 — Câbles et vérification de la course

1. Les doigts se déplacent de 30 mm chacun : laissez une boucle de 6 cm à chaque câble de capteur avant de l'attacher aux pontets de la flasque.
2. Faites passer moteur, encodeur et capteurs le long de la console et de l'avant-bras, avec un tour de câble autour de J5 (rotation limitée à ±170°).
3. Fermée (image de gauche), il reste 1 mm entre les patins et les bouts se croisent sans se toucher. Ouverte (image de droite), 60 mm entre les patins, qui restent parallèles.

![Bras complet à 5 axes avec la pince](docs/img/c10_bras_complet.webp)

#### Le bras complet

Trois axes de bras, deux axes de poignet et la pince à biellettes. Le centre des patins se trouve à 240 mm de l'axe de tangage du poignet.

Bras tendu à l'horizontale, l'épaule doit fournir environ 1,1 à 1,2 N·m. Avec le 5010 et un driver costaud, la marge est confortable (estimation).

### 5 · Câblage et première mise en route

#### Étape 27 — Câblage et premiers essais (version pas à pas)

**Bras (J1 à J3), moteurs pas à pas.** Pour l'instant, ils se pilotent avec un **Arduino UNO, un CNC Shield V3 et 3 drivers TMC2209** (axes X, Y, Z) :

1. **Drivers** : la broche **EN** du TMC2209 va dans le coin « EN » du support. Posez les cavaliers **M0 et M1**, **pas M2** : ça donne le 1/16. Réglez le Vref à environ **1,1 V** pour les pancakes (J1, J3) et environ **1,4 V** pour J2, mesuré entre la vis du potentiomètre et GND. Collez les dissipateurs.
2. **Moteurs** : une bobine sur A1-A2, l'autre sur B1-B2. Mesurez au multimètre les paires de fils : environ 4 Ω pour le pancake.
3. **Ordre d'allumage** : branchez **d'abord l'USB** et téléversez, **puis** l'alimentation moteur (12 à 24 V). Si la broche EN reste à 5 V, posez le cavalier **EN/GND** du shield.
4. **Ventilateurs** des carters : en 5 V ou en 12 V, selon le modèle.
5. **Tests** : [`firmware_tests_pas_a_pas/`](firmware_tests_pas_a_pas/). `test_auto_pas_a_pas.ino` fait des allers-retours de 5 tours sur X, Y et Z. `test_vitesse_max_v3.ino` monte la vitesse par paliers, pour trouver la vitesse maximale de chaque axe.

**Poignet et pince (moteurs 2804, FOC).** Ils restent sur le firmware `firmware_core`, avec une carte qui a assez de sorties PWM (`WITH_WRIST=1`, voir `firmware_ra6t3/FSP_CONFIG.md`). Les commandes de la pince :
- `gh` pour le zéro ;
- `go` pour ouvrir ;
- `tz` pour la tare ;
- `g 25` pour régler l'ouverture ;
- `gf 400` pour saisir avec un seuil de 400.

**À faire :** le firmware STEP/DIR des axes J1 à J3 sur la carte principale (rampes, homing par StallGuard, sans UART).

**Sécurité :**
- ne branchez et ne débranchez **jamais** un driver ou un moteur sous tension ;
- sous tension, les moteurs pas à pas tiennent leur position (couple de maintien) ;
- **hors tension, le bras retombe** : tenez-le avant de couper.

### 6 · Le bras en fonctionnement (simulation)

Prise et dépose d'un objet de 25 mm, aller puis retour. À droite, la simulation des deux capteurs tactiles : la pince se referme jusqu'à ce que les deux doigts dépassent le seuil (400), puis tient l'objet ; la force retombe à l'ouverture. La vidéo se lit seule, en boucle : rien n'est réglable, c'est une démonstration.

![Animation](docs/img/anim_bras.gif)

[Vidéo MP4](docs/img/anim_bras.mp4)

Les mouvements sont calculés avec la vraie géométrie du bras (cinématique inverse, butées du poignet respectées) ; les valeurs des capteurs sont simulées.

Guide généré à partir de la CAO paramétrique (`cad/build.py`). Les cotes des moteurs sont des valeurs typiques : si vous modifiez `params.py`, les pièces changent mais ces images non.



## Mise à jour du 27/12 : électronique complète et appli 3D

**Cartes** : FPB-RA6T3 + shield CNC V3 (3 × TMC2209 sur X, Y, Z ; A vide) + 3 × SimpleFOC Mini v2 (pince, J5, J4).

- **Firmware** `firmware_bras_complet/` : J1 sur Z, J2 sur X, J3 sur Y (tableau `EMPL`), 9 phases PWM pour 6 timers GPT
  (une seule instance de timer par canal : le core ne sait pas partager un canal entre deux `PwmOut`), voyants LED1/LED2,
  commande `DIAG` (tensions fixes sur les IN des Mini, touche D dans l'appli), état des PWM renvoyé à chaque connexion.
- **Test de la pince seule** : `firmware_tests_pince/test_pwm_pince/`.
- **Shield** : broche 5V pliée et reliée au 3,3 V (la logique des TMC2209 en 3,3 V comme la FPB).
- **Port série** : la micro-USB (J-Link) fait alimentation, programmation et port série de l'appli.
- **Appli Processing** : modèle 3D fait des vraies pièces de la CAO (`data/`, généré par `cad/export_modele_appli.py`),
  robot à l'endroit, orbite à la souris, ombre, trajet de la pince, fantôme de consigne.

| Document | Contenu |
|---|---|
| `docs/cablage_2D.png` | schéma complet broche par broche |
| `docs/cablage_3d_interactif/` | tutoriel 3D interactif, étape par étape (ouvrir `index.html` via un petit serveur web) |
| `docs/shield_branchements.png` | où brancher sur les connecteurs libres du shield |
| `docs/mini3_branchements.png` | câblage du Mini 3 (J4), alimentation prise sur l'emplacement A |
| `docs/plaque_3mini.png` | plaque électronique v2 : FPB + 3 Mini |
| `docs/img/appli_processing_3D.png` | capture de l'appli |
| `docs/img/appli_animation.gif`, `docs/img/tutoriel_3d.gif` | animations de l'appli et du tutoriel |
| `docs/GUIDE.md` | guide : installation, câblage, firmware, appli, tests, dépannage |

**Pièces** : `cad/out/stl/support_electronique_plaque_FPB_3xMini.stl` (plaque v2, remplace celle à 2 Mini),
`entretoises_mini3_sur_mini2_x4.stl` (variante « en étage », inutile avec la plaque v2).

![Câblage](docs/cablage_2D.png)
![Plaque v2](docs/plaque_3mini.png)

## Premiers essais sur le vrai bras (29/12)

![Essai du bras en boucle ouverte](docs/img/essai_bras_boucle_ouverte.gif)

**Nouveau (30/12) : la pince tient un étui par sa dragonne et le bras le porte, sans aide de la main.**

| La pince se referme | Le bras porte l'étui | Le bras bouge avec l'étui |
|---|---|---|
| ![](docs/img/pince_se_ferme.gif) | ![](docs/img/bras_porte_etui.gif) | ![](docs/img/bras_leve_etui.gif) |

Vidéos (coupées aux moments utiles, sans le son) :
- [`demo_pince_porte_etui.mp4`](docs/videos/demo_pince_porte_etui.mp4) : la pince et le bras avec l'étui, 34 secondes ;
- [`essai_bras_complet_boucle_ouverte.mp4`](docs/videos/essai_bras_complet_boucle_ouverte.mp4) : le bras complet commandé depuis l'appli, puis vu de près ;
- [`essai_actionneur_reducteur.mp4`](docs/videos/essai_actionneur_reducteur.mp4) : un actionneur avec son réducteur planétaire, tenu à la main pour sentir le couple ;
- [`mise_sous_tension_electronique.mp4`](docs/videos/mise_sous_tension_electronique.mp4) : mise sous tension de la plaque électronique (FPB-RA6T3, shield CNC, 3 SimpleFOC Mini).

Résultat : les 3 pas-à-pas et les 3 BLDC (pince, J4, J5) bougent depuis l'appli. Le Mini 2 vibrait sans tourner
au début : deux phases étaient inversées dans le câblage, corrigé.

**À savoir pour lire ces vidéos :**
- **Tout tournait en boucle ouverte** : les capteurs magnétiques AS5048A n'étaient pas encore raccordés. Sans retour
  de position, le moteur ne « sait » pas s'il suit : pour qu'il ne décroche pas, il a fallu monter la tension
  appliquée aux BLDC au maximum (`TENSION_BLDC` = 12 V, l'alimentation des Mini) et réduire l'accélération
  (`ACC_BLDC`). Avec les capteurs, la boucle fermée n'envoie que le couple nécessaire : cette surtension
  n'aurait pas été utile, et les moteurs chaufferaient moins.
- **Certains actionneurs sont mal fixés et tanguent** : faute d'équipement (pas encore de panne de fer à souder
  spéciale inserts filetés), les inserts ne sont pas tous posés et les vis ne serrent pas comme prévu. Le jeu qui en
  résulte fait balancer la charge, ce qui demande plus de couple aux moteurs. Une fois les inserts posés, les
  actionneurs seront rigides et le couple demandé baissera.

Prochaines étapes : poser les inserts, raccorder les 3 AS5048A (`test_as5048a_pwm`) puis passer en `MODE C`,
et redescendre `TENSION_BLDC` (commande `U`).

## Dernière mise à jour : essai de prise d'objet, les câbles gênent (31/12)

Vidéo : [essai de prise d'un objet](docs/videos/essai_prise_objet_cables.mp4).

Vidéo : [le bras piloté depuis l'appli pour prendre une pièce](docs/videos/bras_prise_de_piece.mp4)
(vidéo montée, coupée aux moments où j'interviens à la main).

Le problème, ce sont les câbles : ils gênent certains mouvements, et pour l'instant je ne peux pas faire mieux. Prendre un
objet est donc compliqué : il faut tenir le socle du bras d'une main et manœuvrer le robot avec l'appli de l'autre.

Piste pour la suite : une carte dans le poignet qui pilote les 3 moteurs brushless et lit les encodeurs et les capteurs
tactiles, reliée au reste par un bus CAN à 4 fils (12 V, GND, CAN H, CAN L) au lieu d'une vingtaine de fils.

## Pince v2 montée sur le bras, capteurs en place (31/12)

![Bras avec la pince v2, piloté par l'appli](docs/img/bras_pince_v2.jpg)

- La pince v2 (crémaillères, réducteur à chevrons) est montée sur le poignet et pilotée par l'appli Processing.
- **Tous les capteurs de la boucle fermée fonctionnent** : les 3 AS5048A (pince, J4, J5) renvoient leur angle.
- **Les 2 capteurs tactiles fonctionnent** : les cartes de pression des deux doigts s'affichent dans l'appli.
- Les **nouveaux patins en TPU** de la pince v2 n'ont pas pu être imprimés, faute de temps : les films des capteurs sont
  montés, les patins viendront ensuite.
- Le câblage vers le poignet reste lourd (une vingtaine de fils) : piste suivante, une carte dans le poignet reliée par
  un bus CAN à 4 fils.

Vidéos :
- [le bras et la pince v2 pilotés depuis l'appli](docs/videos/bras_pince_v2_pilote_par_appli.mp4) ;
- [capteurs tactiles et encodeurs dans l'appli](docs/videos/capteurs_tactiles_et_encodeurs_appli.mp4) ;
- [montage du film du capteur tactile dans le doigt](docs/videos/pince_v2_montage_capteur_tactile.mp4).

## Pince v2 à crémaillères : premier montage (30/12)

Pince parallèle à crémaillères, réducteur planétaire et pignon à chevrons, capteurs tactiles clipsés dans les doigts.
Imprimée et en cours de montage : photos, vidéo, retour d'expérience et tutoriel 3D dans
[`experimental/amelioration_1/`](experimental/amelioration_1/README.md).

![Réducteur à chevrons monté sur le poignet](experimental/amelioration_1/photos/pince_v2_reducteur_graisse.jpg)

## Timelapses d'impression 3D des pièces

Pièces imprimées en PETG. L'arrière-plan est flouté sur certaines vidéos.

| Pièce | Vidéo |
|---|---|
| Base du bras (2e partie) | [`base_PETG_3h26m_2ieme_partie.mp4`](docs/videos/impression_3d/base_PETG_3h26m_2ieme_partie.mp4) |
| Bras (début de l'impression) | [`bras_PETG_3h19m.mp4`](docs/videos/impression_3d/bras_PETG_3h19m.mp4) |
| Couronne 2 étages (3e partie) | [`couronne_2etages_PETG_3h28m-3iem_partie.mp4`](docs/videos/impression_3d/couronne_2etages_PETG_3h28m-3iem_partie.mp4) |
| Solaire d'entrée du poignet (plateau 1) | [`solaire_entree_poignet_plate01_PETG_0.24_7h1m.mp4`](docs/videos/impression_3d/solaire_entree_poignet_plate01_PETG_0.24_7h1m.mp4) |
| Entretoise du carter 5010, 7 mm | [`entretoise_carter_5010_7mm_PETG_4h52m.mp4`](docs/videos/impression_3d/entretoise_carter_5010_7mm_PETG_4h52m.mp4) |
| Adaptateur rotor 2805, rehausse 8,8 mm | [`adaptateur_rotor_2805_rehausse_8.8mm_PETG_4h59m.mp4`](docs/videos/impression_3d/adaptateur_rotor_2805_rehausse_8.8mm_PETG_4h59m.mp4) |
| Support encodeur 2804 | [`support_encodeur_2804_PETG_2h7m.mp4`](docs/videos/impression_3d/support_encodeur_2804_PETG_2h7m.mp4) |
| Platine électronique (plateau 1) | [`platine_electronique_plate01_PETG_0.24_1h30m.mp4`](docs/videos/impression_3d/platine_electronique_plate01_PETG_0.24_1h30m.mp4) |
| AC2, corps | [`AC2_corps_PETG_2h34m.mp4`](docs/videos/impression_3d/AC2_corps_PETG_2h34m.mp4) |

## FlyCat 5010, ESC PULPY G40A et banc de test boucle fermée

**Les FlyCat 5010 ne sont plus utilisés** : il ne reste plus de moteur 5010 ni d'ESC assez puissant pour les piloter,
ils ont tous grillé (voir [le rapport d'incident du 17/12](docs/incident_2026-12-17_esc_5010.md)). Les axes J1–J3
sont donc en NEMA 17 + TMC2209, et le poignet et la pince en BLDC 2804 / 2805 sur SimpleFOC Mini.

### L'ESC utilisé : PULPY G40A (AM32)

| Dessus | Dessous |
|---|---|
| ![ESC PULPY G40A, dessus](docs/img/esc_pulpy_g40a_dessus.jpg) | ![ESC PULPY G40A, dessous](docs/img/esc_pulpy_g40a_dessous.jpg) |

Cet ESC vient d'un projet précédent de drone, entièrement conçu maison à l'exception du châssis et des moteurs :
contrôleur de vol, ESC, firmware. Les deux projets sont en open source sur OSHWLab :
- **ESC PULPY G40A** : [oshwlab.com/nkhouatra4/am32_esc_v2](https://oshwlab.com/nkhouatra4/am32_esc_v2)
  (STM32G071, driver DRV8300, demi-ponts CSD88584Q5DC 40 A continus / 50 A crête, 12–30 V, buck 12 V + 3,3 V,
  LED adressable, télémétrie tension / courant / température, firmware AM32 adapté) ;
- **contrôleur de vol PULPY F4PRO** : [oshwlab.com/nkhouatra4/pulpy_drone](https://oshwlab.com/nkhouatra4/pulpy_drone)
  (STM32F405, ICM-42688-P, BMP581, 6 couches, Betaflight / INAV).

### Banc de test ESC + boucle fermée

Un banc de test a servi à valider l'ESC et la commande en boucle fermée avant de monter les actionneurs :
- [`banc_test_esc_g40a_5010.mp4`](docs/videos/banc_test_esc_g40a_5010.mp4) : le 5010 sur son support, l'ESC G40A,
  l'adaptateur de programmation et le code ;
- [`banc_test_support_moteur_aimant.mp4`](docs/videos/banc_test_support_moteur_aimant.mp4) : le support imprimé du
  moteur, avec l'aimant au centre pour le capteur.

**Deux façons de faire la boucle fermée** avec cet ESC :
1. **en I²C** : le capteur magnétique est lu sur le bus I²C de l'ESC ;
2. **en PWM** : la sortie PWM du capteur (AS5048A) arrive sur **l'entrée PWM de l'ESC** (le pad `PWM`, normalement
   utilisé pour la consigne de gaz), qui sert alors d'entrée codeur. C'est la méthode des firmwares de
   [`firmware_esc_5010/`](firmware_esc_5010/README.md).

### Aimants : les prendre assez longs

![Aimants empilés](docs/img/aimants_empiles_closed_loop.jpg)

Pour la boucle fermée, il vaut mieux des **aimants assez longs** (ou deux aimants empilés, comme sur la photo) :
le champ vu par le capteur est plus fort et plus régulier, et la lecture reste fiable même si la distance
aimant–capteur n'est pas parfaite. Avec un aimant trop court, le capteur lit mal ou décroche.

**Sur le poignet (2805)**, la hauteur totale ne doit pas dépasser **4 mm** : au-delà, l'aimant touche la puce avec le
`support_encodeur_2805_poignet`. Le porte-aimant à utiliser est `porte_aimant_2805_plat_L8_teton_5.10` (face plate, téton
de 8 mm, imprimé disque sur le plateau), essayé sur le vrai moteur.

## Alimentation conseillée

**12 V, 10 à 20 A.** Le plus pratique est une **alimentation de serveur** d'occasion, avec une
[carte d'adaptation (AliExpress)](https://fr.aliexpress.com/item/1005006882827967.html) qui sort le 12 V sur de vrais connecteurs.
Vérifiez que le connecteur de la carte correspond à votre alimentation avant d'acheter.

> ⚠️ Une alimentation de serveur peut débiter bien plus que ce que les fils du bras supportent. Mettez un **fusible** sur la sortie
> 12 V, adapté à la section des fils. Pour les premiers essais, utilisez plutôt une alimentation de labo limitée en courant.

## Protéger le port USB du PC

**Un isolateur USB est recommandé** entre le PC et la carte FPB pendant le montage et les essais. Le GND du 12 V est relié à celui
de la FPB, donc à celui du PC : une erreur de câblage ou un court-circuit peut abîmer le port USB, voire le PC. L'isolateur coupe ce lien.
Prenez un modèle qui fournit assez de courant en 5 V, car la FPB s'alimente par ce câble.

## Améliorations prévues

**Priorité : le câblage.** Aujourd'hui les câbles passent à l'extérieur du bras. La gaine fendue rend l'ensemble plus propre,
mais le but est un câblage **invisible** :

1. **Slip rings à l'intérieur des réducteurs** : les fils passeraient dans les articulations, sans boucle à l'extérieur et
   sans torsion quand un axe tourne. Il faut pour cela redessiner les réducteurs, car leur centre est occupé par
   l'arbre du moteur, les solaires et les porte-satellites. Il faut aussi choisir des slip rings avec assez de voies,
   et un courant suffisant pour les moteurs.
2. **PCB dédiée** : une seule carte à la place de l'empilage FPB + shield CNC + 3 SimpleFOC Mini et de ses fils volants, avec de
   vrais connecteurs. Le [shield PULPY v1.0](hardware/pulpy_arm_shield/README.md) est un point de départ ; il ne porte pas
   encore les drivers des BLDC.

**Première étape, expérimentale : [amélioration 1](experimental/amelioration_1/README.md)** : base J1 creuse avec slip ring, changeur
d'outil pour remplacer la pince par une autre main, pince v2 à crémaillères. Dessinée et simulée, pas encore imprimée.

**Prioritaire, expérimentale : [amélioration 3, une carte par moteur pas à pas](experimental/amelioration_3_cartes_moteur/README.md)**.
STM32 + TMC2209 + CAN derrière chaque NEMA 17 : 4 fils d'une carte à l'autre. PCB dessiné et contrôlé, pas encore fabriqué.

**Expérimentale : [amélioration 2, habillage](experimental/amelioration_2_habillage/README.md)**. Capot de socle et coques qui cachent les cartes,
les moteurs J1 à J3 et leurs câbles, sans changer les pièces du bras. Pas encore imprimé.

![Bras actuel et bras habillé](experimental/amelioration_2_habillage/img/habillage_avant_apres.png)

### Engrenages à chevrons (herringbone)

Les réducteurs actuels ont des **dents droites**. La prochaine version passera aux **chevrons**, le plus intéressant des trois types
les plus connus pour un réducteur imprimé :

| Type | Avantages | Inconvénients |
|---|---|---|
| Droit (actuel) | simple à imprimer et à monter | plus bruyant, les dents prennent la charge d'un coup |
| Hélicoïdal | plus doux et plus silencieux | pousse les pignons sur le côté (effort axial) |
| **Chevrons** | doux et silencieux, sans effort axial, les pignons se centrent seuls | montage plus difficile |

Point à résoudre : avec des chevrons, les satellites ne peuvent plus glisser dans la couronne. Il faudra une couronne en deux moitiés ou
un nouvel ordre de montage. Pas encore dessiné.

### But final : un système modulable qui parle à tout

À terme, le bras doit devenir un **système modulable** : outils interchangeables, une carte par moteur, et plusieurs façons de
communiquer avec lui selon l'installation :

- **USB-C** pour un PC ;
- **RS-232** et **RS-485**, avec le protocole **Modbus** ;
- **IO-Link** pour les automates et capteurs industriels ;
- **Ethernet** (dont Modbus TCP) ;
- **Single Pair Ethernet**, l'Ethernet sur une seule paire de fils.

Aujourd'hui, le bras communique uniquement par le port série USB de la FPB. Ces interfaces sont un objectif, rien n'est encore conçu.

Tout cela demande du temps : nouvelle CAO, nouvelles impressions, conception, fabrication et essais de la carte. Ces
améliorations sont donc prévues pour une prochaine version.

## Ce qui est vérifié, ce qui ne l'est pas

Vérifié :
- aucune collision dans les 5 actionneurs, le poignet sur ±105° et la pince de 1 à 60 mm (`check_interferences.py`) ;
- le firmware en simulation PC : calibration, suivi, cinématique, butées, défaut de suivi, pince et capteurs simulés.

Vérifié sur le vrai bras (29/12, boucle ouverte) : le firmware Arduino complet, l'appli Processing, les 3 pas-à-pas et les 3 BLDC.

Vérifié sur le vrai bras (31/12, pince v2 montée) : les **3 encodeurs AS5048A de la boucle fermée** (pince, J4, J5) et les
**2 capteurs tactiles** (doigt 1 sur Serial1, doigt 2 sur l'UART logicielle) remontent leurs mesures dans l'appli.

Pas vérifié :
- la boucle fermée avec les AS5048A, le 2e capteur tactile (UART logicielle) et la version FSP ;
- **cotes du FlyCat 5010 à mesurer** : la fiche donne la base (M3, 19 × 16) et le T-Mount (2 vis à 12 mm), mais
  pas la hauteur du corps (prise à 12,25 mm) ni le dépassement de l'arbre sous la base (pris à 7,75 mm) ;
- couples et gains : estimations et points de départ. Avec un driver de 10 A, l'épaule en 5010 + 25:1 devrait
  donner ~2,5 N·m (estimé) pour ~1,2 N·m demandés bras tendu ;
- pas de frein : à `dis` ou sur défaut, le bras retombe. Tenez-le ou posez-le avant.

## Licence

Code, fichiers CAO (STL/STEP, scripts CadQuery) et documentation : licence **MIT** (voir `LICENSE`).
Vous pouvez les utiliser, modifier et redistribuer, y compris commercialement, en gardant la mention de
copyright. Projet fourni sans garantie : un bras motorisé peut pincer et chuter, testez avec une alimentation limitée.
