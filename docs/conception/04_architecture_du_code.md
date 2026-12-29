# 4 · Architecture du code, et pourquoi SimpleFOC n'a pas suffi

[← Sommaire de la conception](README.md)

## 4.1 Les programmes

| Programme | Rôle |
|---|---|
| [`firmware_bras_complet/`](../../firmware_bras_complet/) | **firmware du bras** (FPB-RA6T3, Arduino) : 3 pas-à-pas, 3 BLDC, 3 AS5048A, 2 capteurs tactiles, protocole série |
| [`appli_processing/bras_pulpy_controle/`](../../appli_processing/bras_pulpy_controle/) | **appli de pilotage** (Processing) : curseurs, vue 3D des vraies pièces, cartes tactiles, démo prise / dépose |
| [`firmware_tests_pince/`](../../firmware_tests_pince/) | programmes de test : PWM d'un Mini, des 3 Mini, AS5048A, pince en boucle ouverte |
| [`firmware_tests_pas_a_pas/`](../../firmware_tests_pas_a_pas/) | tests des TMC2209 / NEMA 17 |
| [`firmware_esc_5010/`](../../firmware_esc_5010/) | archive de l'ESC du 5010 (incident du 17/12) |

## 4.2 Le firmware : démarrage et boucle principale

```mermaid
flowchart TD
  subgraph SETUP["setup()"]
    S1["Serial 115200 (J-Link USB)"] --> S2["table de sinus 1024 pts"]
    S2 --> S3["3 × AccelStepper<br/>(slots X/Y/Z du shield → J2/J3/J1)"]
    S3 --> S4["3 × BLDC : init_voie() ×9<br/>1 FspTimer par GPT, sorties A/B"]
    S4 --> S5["3 × AS5048A : DWT + interruptions<br/>sur A1, A2, A3 (fronts montants/descendants)"]
    S5 --> S6["tactile 1 : Serial1 (D11/D12)<br/>tactile 2 : UART logicielle (Pmod1-7/8)"]
    S6 --> S7["messages d'état : PWM OK,<br/>AS5048A OK, tactiles OK"]
  end
  SETUP --> LOOP
  subgraph LOOP["loop() — jamais bloquante en mouvement"]
    L1["lire_serie() → traiter(ligne)"] --> L2["st[i].run() ×3<br/>(génère les pas)"]
    L2 --> L3{"50 µs écoulées ?"}
    L3 -- oui --> L4["pour chaque BLDC :<br/>boucle fermée si MODE C et calibré,<br/>sinon boucle ouverte"]
    L3 -- non --> L5
    L4 --> L5{"50 ms ?"}
    L5 -- oui --> L6["envoyer_etat() : S,…"]
    L5 -- non --> L7
    L6 --> L7{"tout à l'arrêt<br/>et 100 ms ?"}
    L7 -- oui --> L8["lire un doigt (alterné)<br/>→ T,… ou T2,…"]
    L7 -- non --> L1
    L8 --> L1
  end
  ISR1["ISR AS5048A ×3<br/>(date chaque front)"] -.-> L4
```

### Les modules du fichier, dans l'ordre

```mermaid
flowchart LR
  A["réglages<br/>broches, rapports,<br/>TENSION_BLDC, ACC_BLDC"] --> B["structures<br/>VoiePwm, Bldc, Enc, UartLog"]
  B --> C["PWM partagé<br/>init_voie(), ecrire()"]
  C --> D["BLDC<br/>tension_elec(), bldc_ouvert()"]
  D --> E["AS5048A<br/>enc_init(), enc_brut(), lire_enc()"]
  E --> F["boucle fermée<br/>calibrer(), bldc_ferme()"]
  F --> G["tactiles<br/>Serial1 + UART logicielle"]
  G --> H["pas-à-pas<br/>AccelStepper ×3"]
  H --> I["consignes<br/>pince, poignet, STOP, ZERO, MODE"]
  I --> J["protocole série<br/>traiter(), envoyer_etat()"]
  J --> K["setup() / loop()"]
```

## 4.3 Le protocole série (appli ↔ bras)

```mermaid
sequenceDiagram
  participant App as Appli Processing
  participant FW as Firmware FPB-RA6T3
  App->>FW: ?
  FW-->>App: PULPY_ARM v1 + état des PWM
  App->>FW: MODE C
  FW-->>App: M,Pince calibre : boucle fermee active (…J5, J4)
  App->>FW: J2 30 / J4 -20 / G 50 / V 60
  loop toutes les 50 ms
    FW-->>App: S,mode,j1,j2,j3,j4,j5,pince%,bouge,cl_pince,cl_j5,cl_j4
  end
  loop à l'arrêt, toutes les 100 ms (doigts alternés)
    FW-->>App: T,32 valeurs (doigt 1)  /  T2,32 valeurs (doigt 2)
  end
  App->>FW: STOP
```

Commandes : `J1`…`J5 <deg>`, `G <%>`, `V <%>`, `MODE O|C`, `STOP`, `ZERO`, `U <V>`, `DIAG`, `?`. La liste complète
est dans le [guide](../GUIDE.md).

## 4.4 L'appli Processing

```mermaid
flowchart LR
  UI["curseurs J1…J5, pince,<br/>vitesse, boutons"] -- "commande à chaque changement" --> SER["port série"]
  SER -- "S / T / T2 / M" --> PARSE["lireDepuis() → traiterLigne()<br/>analyse des lignes"]
  PARSE --> MES["positions mesurées,<br/>état boucle fermée"]
  PARSE --> TAC["2 cartes de chaleur 4 × 8"]
  MES --> V3D["vue 3D : vraies pièces de la CAO<br/>(data/seg*.obj) + fantôme de consigne"]
  DEMO["démo prise / dépose<br/>(cinématique inverse verticale)"] --> UI
  PARSE --> LOG["journal des messages M,"]
```

## 4.5 Pourquoi SimpleFOC n'a pas suffi

SimpleFOC est une excellente bibliothèque, et c'était le plan de départ (idée n°1). Elle a été utilisée pour les premiers tests
de la pince (`firmware_tests_pince/test_pince_openloop_2804`), puis remplacée par du code maison. Les raisons
viennent toutes de **la configuration matérielle de ce bras**, pas d'un défaut de la bibliothèque :

1. **9 phases pour 6 timers.** Trois moteurs BLDC demandent 9 sorties PWM. La FPB-RA6T3 n'a que 6 timers GPT, avec
   chacun deux sorties (A et B). Certaines phases de deux moteurs différents doivent donc **partager un même timer**.
   SimpleFOC configure un jeu de timers par driver et n'est pas prévue pour qu'un timer soit à moitié utilisé par un
   autre moteur. Même le `PwmOut` du core Arduino plantait sur la 2e sortie d'un timer partagé (pointeur nul dans
   `__get_timer_for_channel`). Il a fallu piloter les `FspTimer` directement : un timer par canal GPT, sortie B
   ajoutée à la main (`init_voie()`).
2. **Une carte que SimpleFOC ne connaît pas.** Le support Renesas de SimpleFOC a été écrit pour l'Arduino UNO R4
   (RA4M1). La FPB-RA6T3 tourne sur un port maison du core Arduino, avec un autre brochage et d'autres timers.
3. **Le shield CNC prend les broches faciles.** Les PWM des Mini ont dû être placées sur des broches GPT libres et
   dispersées : endstops du shield, SDA/SCL, connecteur J3, Pmod2. Les broches I²C étant prises par du PWM, et le SPI
   impossible à souder sous le shield, **les AS5048A ne peuvent être lus que par leur sortie PWM**.
4. **La lecture PWM des capteurs.** Une trame AS5048A dure ~1 ms pour 4119 tops de ~0,24 µs. Mesurée avec `micros()`
   (1 µs), comme le fait la lecture PWM générique de SimpleFOC, on perd environ 2 bits. Le code maison date chaque front
   avec le compteur de cycles DWT (5 ns) et garde les 12 bits.
5. **Pas de mesure de courant sur les SimpleFOC Mini.** SimpleFOC aurait donc tourné en commande en tension, ce que fait
   aussi le code maison : le contrôle de courant, principal intérêt de la FOC complète, n'était de toute façon pas
   disponible.
6. **Tout maîtriser après l'incident du 17/12.** Le firmware qui a grillé l'ESC du 5010 utilisait SimpleFOC, avec des
   réglages trop agressifs : alignement jusqu'à 2 V, boost de courant, temps mort trop court. La cause, c'étaient ces
   **réglages**, pas la bibliothèque (voir le [rapport](../incident_2026-12-17_esc_5010.md)). Mais après ça, on a voulu un code où chaque volt
   appliqué est écrit noir sur blanc : une table de sinus, un centrage, un PD. Quelques centaines de lignes pour les 3 moteurs.

**Ce qu'on a gardé de l'esprit SimpleFOC :** la modulation sinus centrée (équivalent SVPWM), l'alignement du zéro
électrique à la calibration, la commande en tension en quadrature (u<sub>q</sub>) avec un PD de position. Les SimpleFOC Mini restent les drivers.
