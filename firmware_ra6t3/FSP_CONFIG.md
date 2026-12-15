# Créer le projet e² studio / FSP pour la FPB-RA6T3

Le code fourni (`firmware_core/` + `firmware_ra6t3/src/`) s'ajoute à un projet généré par e² studio.
Le fichier `configuration.xml` n'est pas fourni : il dépend de votre version du FSP, il faut donc le
générer avec le configurateur en suivant ce guide. **Les noms d'instances et de callbacks doivent être
exactement ceux indiqués**, le code s'y réfère.

## 1. Nouveau projet

File → New → Renesas C/C++ Project → Renesas RA → *Renesas RA C/C++ Project*

| Écran | Choix |
|---|---|
| Board | **FPB-RA6T3** (device R7FA6T3BB3CFM) |
| Toolchain | GNU ARM Embedded |
| Debugger | J-Link ARM |
| Project type | Flat (Non-TrustZone) Project, Executable, **No RTOS** |
| Template | Bare Metal – Minimal |

## 2. Onglet Stacks (New Stack → …)

### 5 × Timers → Timer, General PWM (r_gpt)

| Name | Channel | Sortie A | Sortie B |
|---|---|---|---|
| `g_pwm1` | 1 | activée | activée |
| `g_pwm2` | 2 | activée | activée |
| `g_pwm3` | 3 | activée | activée |
| `g_pwm4` | 4 | activée | activée |
| `g_pwm5` | 5 | activée | désactivée |

Propriétés communes : Mode = **Triangle-Wave Symmetric PWM** · Period = 20 · Period Unit = Kilohertz ·
Duty Cycle Percent = 0 · GTIOCA/GTIOCB Output Enabled = True · Stop Level = Pin Level Low ·
aucun callback, aucune interruption.

### Timers → Timer, Low-Power (r_agt) — tick de commande

Name `g_ctrl_timer` · Channel 0 · Mode Periodic · Period 500 · Period Unit Microseconds (= 2 kHz,
doit correspondre à `CTRL_HZ`) · Callback `ctrl_timer_callback` · Underflow Interrupt Priority 2.

### Connectivity → SPI (r_spi) — encodeurs AS5048A

Name `g_spi0` · Channel 0 · Operating Mode Master · Clock Phase **Data sampling on even edge** ·
Clock Polarity Low when idle · Bit Order MSB First · SPI Mode **Clock Synchronous Operation**
(les CS sont pilotés en GPIO) · Bitrate 1000000 · Callback `spi0_callback` · interruptions
Rx/Tx/TEI/ERI priorité 3.

### Connectivity → UART (r_sci_uart) — console

Name `g_uart0` · Channel 0 · 115200 bauds, 8 bits, sans parité, 1 stop · Callback `uart0_callback` ·
interruptions priorité 4.

## 3. Onglet Pins

| Fonction | Broche MCU | Connecteur carte | Vers |
|---|---|---|---|
| GTIOC1A | P409 | Arduino D5 | Driver 1 (base) IN1 |
| GTIOC1B | P408 | Arduino D3 | Driver 1 IN2 |
| GTIOC2A | P113 | Arduino D6 | Driver 1 IN3 |
| GTIOC2B | P102 | header J3/J4 (aussi Pmod2-4) | Driver 2 (épaule) IN1 |
| GTIOC3A | P403 | Arduino D9 | Driver 2 IN2 |
| GTIOC3B | P112 | header J3/J4 | Driver 2 IN3 |
| GTIOC4A | P302 | header J3/J4 | Driver 3 (coude) IN1 |
| GTIOC4B | P301 | Arduino D10 | Driver 3 IN2 |
| GTIOC5A | P101 | Arduino « SDA » (J1-9) | Driver 3 IN3 |
| RSPCKA | P111 | Arduino D13 | SCK des 3 encodeurs |
| MOSIA | P109 | Arduino D11 | MOSI des 3 encodeurs |
| MISOA | P110 | Arduino D12 | MISO des 3 encodeurs |
| GPIO sortie, niveau initial haut | P008 | Arduino D7 | CS encodeur base |
| GPIO sortie, niveau initial haut | P006 | Arduino D8 | CS encodeur épaule |
| GPIO sortie, niveau initial haut | P500 | Arduino D4 | CS encodeur coude |
| GPIO sortie, niveau initial bas | P105 | Arduino D2 | EN des 3 drivers |
| RXD0 | P410 | Arduino D0 | GPIO 43 (TX) de l'ESP32-S3 du poignet — ou TX d'un adaptateur USB-série 3,3 V si le bras est utilisé seul |
| TXD0 | P411 | Arduino D1 | GPIO 44 (RX) de l'ESP32-S3 — ou RX de l'adaptateur USB-série |
| GPIO sortie | P207, P206 | LED1, LED2 | LED1 = actif, LED2 = défaut |
| GPIO entrée | P304 | bouton S1 | arrêt |

Trois signaux PWM (P102, P112, P302) ne sont pas sur le connecteur Arduino : il faut souder les
barrettes J3/J4 (non montées d'origine). Le configurateur signale tout conflit de broche ; si P304 est
préconfigurée en IRQ9 par le BSP de la carte, la repasser en entrée GPIO.

## 4. Onglet BSP

Main stack size 0x1000 · Heap size 0x1000 (utilisé par `strtof`).
Onglet Clocks : laisser la configuration par défaut de la carte (PCLKD = 100 MHz pour les GPT).

## 5. Ajouter le code

1. *Generate Project Content*.
2. Copier dans `src/` du projet : tout `firmware_core/` (`*.c`, `*.h`) ainsi que `hal_ra6t3.c` et `app_main.c`.
3. Dans le `hal_entry.c` généré, ajouter `extern void app_main(void);` en haut du fichier et
   `app_main();` comme première instruction de `hal_entry()`. Ne pas toucher à `R_BSP_WarmStart`.
4. Si l'édition de liens se plaint de `sinf`/`sqrtf` : Properties → C/C++ Build → Settings →
   Cross ARM C Linker → Libraries → ajouter `m`.
5. Build, puis Debug (J-Link embarqué, câble USB sur le connecteur DEBUG).

## 6. Première mise sous tension (moteurs hors réducteur de préférence)

1. Sans alimentation 12 V : vérifier à l'oscilloscope 20 kHz sur les 9 sorties après la commande `cal`
   (elle échouera, c'est normal). Si le rapport cyclique est inversé, passer `PWM_ACTIVE_HIGH` à 0
   dans `hal_ra6t3.c`.
2. Aimants collés et encodeurs montés, avec le 12 V limité à ~1 A : `cal` → chaque moteur fait un petit aller-retour, puis `st` affiche
   `dir` et `zero_el` (à noter : `set n dir zero` les recharge sans refaire la calibration).
3. Placer le bras tendu à la verticale, `home`, puis `en`, puis `j 10 0 0`.

## 7. Avec le poignet et la pince

Le poignet (J4, J5) et la pince utilisent eux aussi des moteurs BLDC (2804 + AS5048A) avec des drivers 3PWM,
et leur code est déjà dans `firmware_core` : il suffit de compiler avec `WITH_WRIST=1` (testé en simulation :
`cd test && make sim6`). **Mais la FPB-RA6T3 ne peut pas les piloter** : elle n'a que 6 timers PWM (GPT0 à
GPT5) ; le bras en utilise déjà 9 sorties sur GPT1 à GPT5, et les sorties libres restantes (GTIOC0A/B,
GTIOC5B) tombent sur les broches du débogueur, du quartz ou de l'USB. C'est pourquoi `hal_ra6t3.c` refuse
de compiler si `N_AXES > 3`.

Sur la RA6T3, laisser `WITH_WRIST` à 0 : le bras 3 axes fonctionne tel quel, et les coordonnées `xyz`
désignent le **centre du poignet** (axe de J4).

Pour passer plus tard à une carte capable de tout piloter, il lui faut :

| Ressource | Nombre | Usage |
|---|---|---|
| Sorties PWM de timer (même fréquence, mode triangle) | 18 | 6 moteurs × 3 phases |
| Broches CS + 1 bus SPI (mode 1, 16 bits) | 6 | 6 AS5048A sur le même bus |
| UART 115200 8N1 | 2 (+1 console) | capteurs tactiles doigt A / doigt B |
| Sorties EN | 1 ou 2 | EN des drivers |

La nouvelle couche matérielle reprend `hal_ra6t3.c` en étendant les tableaux `s_pwm` et `s_cs` à 6 lignes,
et en ajoutant `hal_sens_write(ch, ...)` / `hal_sens_getc(ch)` (deux SCI en réception par interruption,
comme `uart0_callback`). Compiler avec `WITH_WRIST=1` (symbole du préprocesseur dans les propriétés du
projet e² studio). Rien d'autre ne change.
