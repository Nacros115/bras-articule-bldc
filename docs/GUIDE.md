# Guide PULPY : installer, câbler, utiliser

Ce guide rassemble tout ce qu'il faut pour faire marcher le bras : les logiciels à installer, le câblage, le firmware,
l'appli de pilotage, les programmes de test et le dépannage.

![Appli de pilotage](img/appli_animation.gif)

---

## 1. Matériel

| Élément | Rôle |
|---|---|
| Renesas **FPB-RA6T3** | carte de commande (Cortex-M33, 200 MHz), alimentée et programmée par sa micro-USB |
| **Shield CNC V3** + 3 × **TMC2209** | pas-à-pas J1 (emplacement Z), J2 (X), J3 (Y) ; emplacement A vide |
| 3 × **SimpleFOC Mini v2** (DRV8316) | Mini 1 = pince (2804), Mini 2 = J5 (2805), Mini 3 = J4 (2805) |
| 3 × **AS5048A** | capteurs d'angle de la pince, de J4 et de J5 (boucle fermée), lus par leur sortie PWM |
| 2 × **DFRobot SEN0705** | capteurs tactiles 4 × 8, un par doigt de la pince |
| Alimentation **12 V, 10 à 20 A** (conseillé : alimentation de serveur + [carte d'adaptation](https://fr.aliexpress.com/item/1005006882827967.html)) | moteurs ; la FPB, elle, s'alimente par la micro-USB. Mettre un fusible sur le 12 V |
| **Isolateur USB** (recommandé) | entre le PC et la FPB, protège le port USB du PC pendant le montage et les essais |

Plaque électronique : `cad/out/stl/support_electronique_plaque_FPB_3xMini.stl` (FPB + 3 Mini).

![Plaque v2](plaque_3mini.png)

---

## 2. Installer les logiciels

### 2.1 Arduino IDE + core FPB-RA6T3

1. Installer l'**Arduino IDE 2** : <https://www.arduino.cc/en/software>.
2. Dans le **gestionnaire de cartes**, installer **Arduino UNO R4 Boards** (il apporte le compilateur utilisé par le core).
3. Télécharger le core de la carte : <https://github.com/Nacros115/ArduinoCore-renesas-Renesas-FPB-RA6T3>
   (le ZIP de la release), et le copier pour obtenir :
   ```
   Documents/Arduino/hardware/arduino-git/renesas/boards.txt
   ```
   Ce n'est pas une bibliothèque : ne pas passer par *Ajouter une bibliothèque .ZIP*.
4. Installer le **J-Link Software and Documentation Pack** de SEGGER : <https://www.segger.com/downloads/jlink/>
   (le téléversement passe par le J-Link intégré à la carte).
5. Redémarrer l'IDE et choisir **Outils → Type de carte → Arduino Renesas + FPB-RA6T3 → Renesas FPB-RA6T3 (R7FA6T3BB, J-Link)**.

### 2.2 Bibliothèques Arduino

Dans le **gestionnaire de bibliothèques** :

| Bibliothèque | Pour |
|---|---|
| **AccelStepper** (Mike McCauley) | les 3 pas-à-pas |
| **DFRobot_TactileSensor** + **DFRobot_RTU** | le capteur tactile (sinon mettre `AVEC_TACTILE` à 0 dans le firmware) |

Pas de SimpleFOC : la commande des BLDC est écrite dans le firmware.

### 2.3 Processing (appli de pilotage)

1. Installer **Processing 4** : <https://processing.org/download>.
2. Ouvrir `appli_processing/bras_pulpy_controle/bras_pulpy_controle.pde`.
   Le dossier `data/` à côté contient le modèle 3D du bras : il doit rester à côté du `.pde`.
3. Aucune bibliothèque à ajouter (seulement `processing.serial`, fournie).

---

## 3. Câbler

| Document | Contenu |
|---|---|
| [Tutoriel 3D interactif](cablage_3d_interactif/) | 15 étapes, broches allumées, tableau « de → vers » |
| [`cablage_2D.png`](cablage_2D.png) | schéma complet |
| [`shield_branchements.png`](shield_branchements.png) | connecteurs libres du shield (End stops, connecteur bleu) |
| [`mini3_branchements.png`](mini3_branchements.png) | Mini 3 (J4), alimenté par l'emplacement A |

![Tutoriel 3D](img/tutoriel_3d.gif)

Vidéo : [`img/tutoriel_3d.mp4`](img/tutoriel_3d.mp4).

**Résumé des broches** (firmware `firmware_bras_complet.ino`) :

| | IN1 | IN2 | IN3 | EN |
|---|---|---|---|---|
| Mini 1 (pince) | D9 = **X+** du shield | D10 = **Y+** | **Pmod2-1** (P103) | 3V3 du connecteur bleu |
| Mini 2 (J5) | **SDA** (connecteur bleu) | **SCL** | **J3-9** (trou « P213 ») | Pmod2-12 |
| Mini 3 (J4) | **Pmod2-4** (P102) | **J3-10** (trou « P212 ») | **Pmod2-7** (P205) | VDD de l'emplacement A |

| Autre | Broches |
|---|---|
| Pas-à-pas | J1 → **Z**, J2 → **X**, J3 → **Y** (tableau `EMPL` dans le firmware) ; cavaliers M0 + M1 = 1/16 |
| AS5048A pince | **PWM → Hold** (A1) |
| AS5048A J5 | **PWM → Resume** (A2) |
| AS5048A J4 | **PWM → CoolEn** (A3) |
| les 3 AS5048A | broches **3V3 et 5V** de chaque carte → 3,3 V ; GND. Rien sur CSn / CLK / MOSI / MISO |
| Tactile doigt 1 | **Z+** (D11) → RX du capteur, **SpnEn** (D12) ← TX du capteur (ou Pmod1-2 / Pmod1-3) ; 115200 bauds |
| Tactile doigt 2 | **Pmod1-7** → RX du capteur, **Pmod1-8** ← TX du capteur ; UART logicielle à 115200 bauds (réglage d'usine, rien à configurer) |
| Port série | rien à câbler : la micro-USB (J-Link) fait aussi port série |

**Points importants**
- Plier la **broche 5V du shield** et la relier au **3,3 V** (Pmod2-6) : la logique des TMC2209 passe en 3,3 V comme la FPB.
- Connecteur **Pmod2 vu de face** : rangée du haut `6 5 4 3 2 1`, rangée du bas `12 11 10 9 8 7` (broche 1 en haut à droite).
- **J3** : rangée de trous non équipée, chaque trou porte le nom de son port (« P212 », « P213 ») ; y souder 2 broches.
- Toujours **couper le 12 V** avant de brancher ou débrancher un driver ou un moteur.
- Capteurs tactiles : avant de brancher, mesurer leur **TX au repos** : il doit être à ~3,3 V. S'il est à 5 V, mettre un pont diviseur (1 kΩ série + 2 kΩ vers GND) : les broches de la FPB ne supportent pas toutes le 5 V.

---

## 4. Firmware du bras

1. Ouvrir `firmware_bras_complet/firmware_bras_complet.ino`, brancher la micro-USB, **Téléverser**.
2. Voyants : **LED1 clignote** = le programme tourne ; **LED2 allumée** = une sortie PWM refusée.
3. Au démarrage, aucun moteur ne bouge : le firmware attend les ordres.

**Réglages en haut du fichier**

| Constante | Rôle |
|---|---|
| `EMPL` | emplacement du shield de chaque pas-à-pas (J1, J2, J3) |
| `SENS_STEP`, `SENS_POIGNET` | sens de rotation (mettre −1 si un axe part à l'envers) |
| `RAPPORT_STEP`, `RAPPORT_POIGNET` | rapports de réduction |
| `MINI1_PINS` … `MINI3_PINS` | broches PWM des 3 Mini |
| `V_ALIM` (12 V), `TENSION_BLDC` (12 V), `PP_PINCE`, `PP_2805` | alimentation des Mini, tension appliquée aux BLDC, paires de pôles |
| `AVEC_TACTILE` | 0 pour compiler sans les capteurs tactiles |
| `ENC_PINCE`, `ENC_J5`, `ENC_J4` | broches PWM des 3 AS5048A |
| `TAC2_TX`, `TAC2_RX`, `TAC2_BAUD` | UART logicielle du capteur tactile du doigt 2 |

**Commandes série** (115200 bauds, une par ligne, utilisées par l'appli) :

| Commande | Effet |
|---|---|
| `?` | répond `PULPY_ARM v1` + état des sorties PWM |
| `J1 30` … `J5 -45` | consigne d'un axe en degrés |
| `G 50` | pince à 50 % (0 = fermée, 100 = ouverte) |
| `V 60` | vitesse en % |
| `MODE O` / `MODE C` | boucle ouverte / boucle fermée (pince, J4 et J5 avec leur AS5048A ; chaque axe se calibre en faisant un petit mouvement) |
| `STOP`, `ZERO` | arrêt / pose actuelle = 0 |
| `U 12` | tension des BLDC en volts (12 V par défaut = maximum, égale à l'alimentation des Mini) |
| `DIAG` | tensions fixes sur les IN des 3 Mini (IN1 0,66 V, IN2 1,65 V, IN3 2,64 V) |

---

## 5. Appli de pilotage

Tant que la carte n'est pas connectée, l'appli joue une **démo** : le bras prend un cube sur la table, le transporte
en tournant le poignet et le pose de l'autre côté (angles calculés par cinématique inverse, tout dans les butées).
Vidéo : [`img/appli_demo.mp4`](img/appli_demo.mp4).

1. Brancher la carte (micro-USB), lancer le sketch Processing (▶).
2. L'appli cherche le port toute seule (ou cliquer sur le port). Une fois connectée, « Messages du bras » affiche
   l'état des 3 Mini (« PWM OK »).
3. Choisir **BOUCLE OUVERTE** ou **BOUCLE FERMÉE** (l'un ou l'autre).

| Action | Comment |
|---|---|
| Bouger un axe | curseurs J1 à J5 ; Pince % ; Vitesse % |
| Ouvrir / fermer la pince | boutons **Ouvrir** / **Fermer** |
| Arrêt | bouton **STOP** ou **barre d'espace** |
| Pose actuelle = 0 | **ZERO** ; tout ramener à 0 : **Tout à 0** |
| Test du câblage | touche **D** (commande `DIAG`), espace pour finir |
| Tourner la vue 3D | glisser à la souris (le bras suit la souris) ; molette = zoom ; double-clic = vue par défaut |
| Inverser un axe dans la vue | **clic droit** sur le nom du curseur (mémorisé) |

Dans la vue 3D : le bras plein = position renvoyée par la carte, le bras bleu transparent = consigne en cours,
le trait bleu = trajet du bout de la pince. Le modèle est fait des vraies pièces de la CAO ; après une modification
de la CAO, le régénérer avec `python3 cad/export_modele_appli.py`.

---

### Réassigner les axes (onglet AXES)

Si des fils sont croisés (par exemple la pince et J5), pas besoin de recâbler :

1. Dégager autour du bras, ouvrir la pince à moitié, mettre le 12 V.
2. Onglet **AXES**, puis **TOUT TESTER** : chaque sortie fait un aller-retour lent. Cliquer à chaque fois sur l'axe qui a bougé.
   Les AS5048A branchés sont reconnus pendant le test des Mini.
3. Mettre le bras droit et la pince ouverte à fond, puis **APPLIQUER** : cette pose devient le zéro.

L'appli garde le réglage dans `data/affectation.txt` et le renvoie au bras à chaque connexion. Sans l'appli, le firmware
démarre avec `EMPL`, `MINI_DE` et `CAPT_DE`. Commandes série : `TEST 1` à `TEST 6` (X, Y, Z, Mini 1 à 3), `MAP?` et `MAP` suivi de
9 chiffres (emplacement de J1 J2 J3, Mini de pince J5 J4, capteur de pince J5 J4).

---

## 6. Programmes de test (`firmware_tests_pince/`)

| Programme | Ce qu'il teste |
|---|---|
| `test_pwm_pince` | Mini 1 seul (pince) |
| `test_pwm_mini3` | Mini 3 seul (J4) |
| `test_pwm_3mini` | les 3 Mini en même temps (même partage des timers que le firmware complet) |
| `test_as5048a_pwm` | les 3 AS5048A (A1, A2, A3), sans moteur : chaque angle doit suivre l'arbre tourné à la main, trame ≈ 1 kHz |

Moniteur série à 115200. Au démarrage, 5 s de **tensions fixes** à mesurer sur les IN (0,66 / 1,65 / 2,64 V),
puis les moteurs tournent lentement. Touches : `f` = tensions fixes, `t` = rotation, `1` `2` `3` = un seul Mini
(test des 3 Mini).

---

## 7. Dépannage

| Symptôme | Cause probable |
|---|---|
| Rien ne bouge du tout | FPB non alimentée (micro-USB), ou firmware non téléversé (LED1 ne clignote pas) |
| Un pas-à-pas libre à la main, carte allumée | driver mort, mal enfoncé, à l'envers, ou Vref à 0 |
| Le mauvais axe bouge | moteur sur un autre emplacement : corriger `EMPL` |
| Un BLDC ne vibre même pas | EN du Mini pas à 3,3 V |
| Un BLDC force sans tourner | une phase manque : `DIAG` (touche D) et mesurer les 3 IN, celle qui est fausse est le fil en cause |
| IN à ~0,5 V fixe | le fil n'est pas sur la bonne broche (rangée GND des End stops, mauvaise broche Pmod) |
| LED2 allumée | une sortie PWM refusée : voir les messages dans l'appli |
| « AS5048A … absent » | pas de PWM sur sa broche (A1 / A2 / A3) : fil, 3V3 / 5V de la carte AS5048A, GND ; vérifier avec `test_as5048a_pwm` |
| « Tactile doigt 2 absent » | TX / RX inversés sur Pmod1-7 / Pmod1-8, GND non commun, ou capteur pas alimenté |
| Angle de la pince qui saute | aimant trop loin ou trop près (viser 0,5–2 mm), ou aimant décentré |

---

## 8. Images et scripts

Toutes les images de `docs/` se régénèrent avec les scripts de `docs/scripts/` et `docs/schema_cablage.py`,
`docs/vue_cablage_3d.py` (CadQuery, VTK, matplotlib).
