# 3 · Asservissement des moteurs : schémas et calculs

[← Sommaire de la conception](README.md)

Le bras utilise deux familles de moteurs, pilotées par la même carte FPB-RA6T3
([`firmware_bras_complet.ino`](../../firmware_bras_complet/firmware_bras_complet.ino)) :

| Axes | Moteur | Driver | Commande |
|---|---|---|---|
| J1, J2, J3 | NEMA 17 pas-à-pas | TMC2209 (shield CNC V3) | STEP / DIR, boucle ouverte (profil trapézoïdal) |
| J4, J5, pince | BLDC gimbal 2805 / 2804 | SimpleFOC Mini v2 (DRV8316) | 3 PWM « maison » : boucle ouverte (champ tournant) **ou** boucle fermée (FOC en tension + AS5048A) |

## 3.1 Vue d'ensemble

```mermaid
flowchart LR
  APP["Appli Processing<br/>(curseurs, démo, 3D)"] -- "J2 30 / G 50 / MODE C<br/>USB série 115200" --> PARSE["lecture série<br/>traiter()"]
  PARSE --> CONS["consignes en degrés<br/>par axe"]
  CONS -->|"× pas/°"| STEP["AccelStepper ×3<br/>profil trapézoïdal"]
  STEP -->|"STEP/DIR"| TMC["TMC2209 ×3"] --> NEMA["NEMA 17<br/>J1 J2 J3"]
  CONS -->|"× rapport × π/180"| BLDC["contrôle BLDC ×3<br/>(toutes les 50 µs)"]
  BLDC -->|"3 PWM 25 kHz"| MINI["SimpleFOC Mini ×3"] --> MOT["2805 J4 J5<br/>2804 pince"]
  MOT -. "aimant" .-> ENC["AS5048A ×3<br/>sortie PWM ~1 kHz"]
  ENC -. "fronts datés (DWT)" .-> BLDC
  TAC["2 capteurs tactiles<br/>SEN0705 Modbus"] -.-> STATE
  BLDC --> STATE["état S,… 20 Hz<br/>tactile T,… / T2,…"]
  STEP --> STATE
  STATE -- "USB série" --> APP
```

## 3.2 Pas-à-pas J1–J3 : boucle ouverte

```mermaid
flowchart LR
  C["consigne θ (°)"] --> K["× pas/° = 200 × 16 × R / 360"] --> A["AccelStepper<br/>v ≤ VMAX, a ≤ AMAX"] --> S["impulsions STEP<br/>+ DIR"] --> D["TMC2209<br/>1/16 de pas"] --> M["NEMA 17"] --> R["réducteur R"] --> Q["θ articulation"]
```

| Axe | R | pas/° en sortie | Résolution en sortie | VMAX | AMAX |
|---|---|---|---|---|---|
| J1 | 5 | 200 × 16 × 5 / 360 = **44,4** | 0,0225 ° | 90 °/s | 180 °/s² |
| J2, J3 | 25 | **222,2** | 0,0045 ° | 45 °/s | 90 °/s² |

Il n'y a pas de retour de position : le pas-à-pas suit tant que le couple demandé reste sous son couple disponible
(voir [2 · Charge utile](02_reducteurs_et_charge_utile.md)). Le profil trapézoïdal limite l'accélération pour ne pas
décrocher. `ZERO` déclare la pose actuelle comme origine.

## 3.3 BLDC : comment on fabrique les 3 tensions de phase

Pour un angle électrique θ<sub>e</sub> et une amplitude U :

V<sub>a</sub> = U·sin θ<sub>e</sub>, V<sub>b</sub> = U·sin(θ<sub>e</sub> − 120°), V<sub>c</sub> = U·sin(θ<sub>e</sub> + 120°).

On ajoute ensuite à toutes les phases la même tension de **centrage**, pour que la plus haute et la plus basse soient
symétriques autour de V<sub>alim</sub>/2. C'est l'équivalent de la modulation vectorielle (SVPWM) :

V<sub>c,m</sub> = V<sub>alim</sub>/2 − (max(V<sub>a</sub>,V<sub>b</sub>,V<sub>c</sub>) + min(V<sub>a</sub>,V<sub>b</sub>,V<sub>c</sub>)) / 2, puis rapport cyclique d<sub>x</sub> = (V<sub>x</sub> + V<sub>c,m</sub>) / V<sub>alim</sub>, borné à [0 ; 1].

- **Table de sinus** de 1024 points (0,35° électrique par pas).
- **PWM 25 kHz** sur les timers GPT. On a 9 phases pour 6 timers, donc certaines phases partagent un timer, sur ses
  sorties A et B (voir [4 · Code](04_architecture_du_code.md)).
- Le **moteur ne voit que les différences de tension entre phases**. La tension commune ne change rien au couple :
  elle sert seulement à exploiter toute l'alimentation.

### Tension maximale réellement appliquée (V<sub>alim</sub> = 12 V)

Le fondamental de la tension de phase (ce qui produit le couple) a été calculé numériquement pour plusieurs consignes U
(`TENSION_BLDC`) :

| Consigne U | Fondamental réel | Remarque |
|---|---|---|
| 6,93 V | 6,93 V | = V<sub>alim</sub>/√3 : limite du sinus propre |
| 9 V | 7,38 V | sinus écrêté |
| **12 V (réglage actuel)** | **7,50 V** | quasi-créneau |
| ∞ | 7,64 V | = 2·V<sub>alim</sub>/π : créneau 6 pas, maximum théorique |

Monter U au-delà de 12 V ne rapporte plus que 2 %. Pour plus de couple, il faut une alimentation plus haute ou un
moteur moins résistif.

## 3.4 BLDC en boucle ouverte (sans capteur)

```mermaid
flowchart LR
  C["consigne θ (°)"] --> K["× R × π/180<br/>→ cible moteur (rad)"] --> P["profil de vitesse<br/>v = min(vmax, √(2·a·|reste|))<br/>v ≥ 3 rad/s"]
  P --> I["intégration<br/>θm += v·dt (dt = 50 µs)"] --> E["θe = pp · θm"] --> T["3 sinus centrés<br/>amplitude U"] --> PWM["PWM → Mini → moteur"]
  I -- "arrivé" --> Z["phases à 0 V<br/>(ne chauffe pas)"]
```

On impose un **champ tournant** et on compte sur le rotor pour le suivre, comme un pas-à-pas à très petits pas :

- `vmax` = 40 rad/s côté moteur, `ACC_BLDC` = 60 rad/s², vitesse plancher de 3 rad/s pour décoller ;
- angle électrique θ<sub>e</sub> = **pp × θ<sub>m</sub>**, avec pp = 7 paires de pôles pour le 2805 (12N14P) et 11 pour le 2804 du kit ;
- **limite** : si la charge demande plus de couple que le moteur n'en donne à cette tension, le rotor décroche et
  vibre. C'est pour ça qu'en boucle ouverte il a fallu **mettre la tension au maximum** pendant les essais : sans
  retour, on ne sait pas si le moteur suit, alors on donne de la marge en permanence.

## 3.5 BLDC en boucle fermée (FOC en tension avec AS5048A)

```mermaid
flowchart LR
  C["consigne θ*"] --> SUM(("Σ"))
  SUM -- "erreur e = θ* − θ" --> PD["PD<br/>uq = 1,5·e − 0,03·ω<br/>|uq| ≤ U"]
  PD --> PARK["Park inverse simplifié<br/>tension à θe ± 90°<br/>amplitude |uq|"]
  PARK --> SV["3 sinus centrés"] --> PWM["PWM 25 kHz → Mini"] --> MOT["moteur"]
  MOT -. "aimant diamétral" .-> AS["AS5048A<br/>PWM ~1 kHz"]
  AS -. "t_haut, période (DWT 5 ns)" .-> DEC["décodage<br/>θ = (t_haut·4119/T − 16)·2π/4096<br/>+ déroulage multi-tours"]
  DEC --> EST["vitesse ω (filtre 0,2)<br/>+ compensation de l'âge de la mesure"]
  EST -- "θ" --> SUM
  EST -- "θe = dir·pp·(θ − θ0)" --> PARK
  EST -- "ω" --> PD
```

**1. Décodage de l'AS5048A en PWM (un seul fil).** La trame dure 4119 tops : 12 d'init et 4 d'erreur à l'état haut,
4095 tops pour l'angle, puis 8 de fin à l'état bas.

angle (0…4095) = t<sub>haut</sub> × 4119 / T − 16, puis θ = angle × 2π / 4096.

- La trame dure environ 1 ms, et un top environ 0,24 µs. Avec `micros()` (pas de 1 µs), on perdrait 2 bits. Les fronts sont
  donc datés par le **compteur de cycles DWT** du Cortex-M33 (200 MHz → **5 ns**). Les **12 bits** sont gardés :
  0,088° côté moteur, soit **0,0035° en sortie de J4** (÷ 25).
- Contrôles : fréquence de trame entre 500 et 2000 Hz, sinon le capteur est déclaré absent. Plus de trame depuis 10 ms → les phases de cet axe sont mises à 0 V.
- **Déroulage** : si l'angle saute de plus de π entre deux trames, on ajoute ou retire un tour.

**2. Calibration au passage en `MODE C`** (pour chaque axe) :
1. on impose 3 V à θ<sub>e</sub> = 0 : le rotor s'aligne sur une position électrique connue ;
2. on fait un tour électrique complet. Si le capteur a tourné dans le même sens, dir = +1, sinon −1. S'il n'a presque pas bougé, l'axe reste en boucle ouverte ;
3. on se réaligne à 0 : l'angle lu devient θ<sub>0</sub> (zéro électrique) ;
4. la position connue en boucle ouverte devient la référence, pour ne pas faire de saut.

**3. Commande** (toutes les 50 µs, mesure nouvelle toutes les ~1 ms) :
- vitesse ω calculée **entre deux trames** (filtre passe-bas α = 0,2), sinon elle vaudrait 0 entre deux trames ;
- **compensation de l'âge** : θ ← θ<sub>mesuré</sub> + ω × (temps écoulé depuis la trame), au plus 1 ms ;
- **PD** : u<sub>q</sub> = K<sub>p</sub>·e − K<sub>d</sub>·ω, avec K<sub>p</sub> = 1,5 V/rad et K<sub>d</sub> = 0,03 V·s/rad, saturé à ±U ;
- **Park inverse simplifié** : on n'a pas de capteur de courant, donc on commande en tension. Le champ est placé
  **en quadrature** (θ<sub>e</sub> + 90° si u<sub>q</sub> > 0, θ<sub>e</sub> − 90° sinon) : tout le flux sert au couple ;
- **zone morte** : si |e| < 0,08 rad moteur (0,18° en sortie de J4) et |ω| < 1 rad/s, les phases sont mises à 0 V.

**Pourquoi la boucle fermée demande moins de tension :** le couple suit l'erreur. À l'arrêt il est nul, en mouvement
il est juste suffisant. En boucle ouverte, il faut donner la tension maximale en permanence pour garder une marge.

### Ordre de grandeur des gains

Avec K<sub>p</sub> = 1,5 V/rad, une erreur de 1 rad côté moteur (0,6° en sortie de J4) donne 1,5 V. On a I ≈ 0,15 A et
τ ≈ 0,01 N·m moteur. En sortie : 0,01 × 25 × 0,72 ≈ **0,18 N·m**, de quoi corriger le poids de la pince
(0,28 N·m bras tendu) avec ~1,5 rad d'erreur moteur, soit ~3,4° en sortie de J4. On sature à U pour |e| > 8 rad moteur. Pour réduire cette erreur statique, on peut monter K<sub>p</sub> ou ajouter un terme intégral : à régler sur le vrai bras.

## 3.6 Pince et capteurs tactiles

- Consigne `G` en % (0 = fermée, 100 = ouverte) → angle moteur = (100 − %) / 100 × course. La pince se règle comme les
  autres BLDC (ouverte ou fermée).
- Les 2 capteurs tactiles (4 × 8 cellules, Modbus) ne sont lus **qu'à l'arrêt**, chaque doigt à son tour toutes les 100 ms. La lecture bloque
  ~6–7 ms, et la faire pendant un mouvement ferait des à-coups. La barre « prise » de l'appli prend la somme du **doigt
  le moins appuyé**, pour s'assurer que l'objet est pincé des deux côtés.
