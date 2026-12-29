# 2 · Réducteurs : comment on est arrivé là, et quelle charge le bras peut porter

[← Sommaire de la conception](README.md)

Tous les chiffres de cette page sont **calculés par [`cad/calcul_charge.py`](../../cad/calcul_charge.py)** à partir
de la CAO. Les résultats bruts sont dans [`charge_utile.json`](charge_utile.json). Ce sont des **estimations** : les
hypothèses sont listées en fin de page, et les points marqués *à mesurer* doivent être vérifiés sur le vrai bras.

## 2.1 Le réducteur planétaire retenu

![Coupe d'un actionneur](img/v1_15-12_a14_coupe_actionneur.jpg)

Un étage = un **solaire** (entrée, sur l'arbre moteur), **3 satellites** sur roulements 623ZZ, une **couronne** fixe
(dans le carter) et un **porte-satellites** (sortie).

| Grandeur | Bras (J1–J3) | Poignet (J4–J5) |
|---|---|---|
| Module m | 1,0 mm | 0,8 mm |
| Dents : solaire z<sub>s</sub> / satellite z<sub>p</sub> / couronne z<sub>r</sub> | 12 / 18 / 48 | 12 / 18 / 48 |
| Largeur de denture b | 8 mm (= 2 roulements 623 empilés) | 8 mm |
| Rapport d'un étage | **1 + z<sub>r</sub> / z<sub>s</sub> = 1 + 48 / 12 = 5** | 5 |
| Roulement de sortie | 6806-2RS (30 × 42 × 7) | 6805-2RS (25 × 37 × 7) |
| Carter | Ø 67 | Ø 57,5 |

**Conditions de montage vérifiées :**
- géométrie : z<sub>r</sub> = z<sub>s</sub> + 2·z<sub>p</sub> → 48 = 12 + 2 × 18 ✔ ;
- 3 satellites équirépartis : (z<sub>s</sub> + z<sub>r</sub>) / 3 = 60 / 3 = 20, entier ✔ ;
- entraxe solaire–satellite : m·(z<sub>s</sub> + z<sub>p</sub>) / 2 = 15 mm (bras), 12 mm (poignet).

### Pourquoi 5:1 par étage, 1 ou 2 étages

| Axe | Étages | Rapport | Raison |
|---|---|---|---|
| J1 base | 1 | **5:1** | lacet, pas de couple de gravité : seule l'inertie compte, on garde de la vitesse (90 °/s en sortie) |
| J2 épaule | 2 | **25:1** | porte tout le bras : couple de gravité maximal |
| J3 coude | 2 | **25:1** | porte l'avant-bras, le poignet et la pince |
| J4 tangage poignet | 2 | **25:1** | porte la pince et l'objet, avec un petit moteur gimbal |
| J5 rotation pince | 1 | **5:1** | rotation autour de l'axe de la pince : quasiment pas de gravité |

Ce choix vient de plusieurs contraintes :
- **Des dents imprimables** : avec une buse de 0,4 mm, en dessous du module 0,8 on ne sort plus une denture propre. Un
  solaire de 12 dents est le minimum raisonnable sans taillage en dépouille trop marqué (sous-coupe).
- **Un seul jeu de pièces pour tous les axes** : le même solaire, les mêmes satellites et la même couronne, en 1 ou
  2 étages. Moins de pièces différentes à imprimer et à régler.
- **5 × 5 = 25** reste **réversible** (on peut tourner la sortie à la main) et assez rapide. Avec 3 étages (125:1), le
  jeu et les frottements des engrenages imprimés s'additionnent et le rendement tombe à ~0,6.
- **L'histoire de la motorisation** : le réducteur a été conçu pour des moteurs gimbal (faible couple, rapides). Quand
  les axes J1–J3 sont passés en NEMA 17 (voir [1 · Historique](01_historique_et_prototypes.md)), on a gardé les mêmes
  réducteurs et redessiné seulement le carter, la flasque et le solaire (alésage Ø 5 à méplat).

## 2.2 Couple disponible en sortie

**Pas-à-pas (J1–J3) :** τ<sub>sortie</sub> = τ<sub>maintien</sub> × (I<sub>réglé</sub> / I<sub>nominal</sub>) × k<sub>dyn</sub> × R × η<sup>n</sup>

- I<sub>réglé</sub> ≈ 0,71 × V<sub>ref</sub> (TMC2209, module standard) : V<sub>ref</sub> 1,1 V → 0,78 A (pancakes), 1,4 V → 0,99 A (J2) ;
- k<sub>dyn</sub> = 0,7 : part du couple de maintien disponible en mouvement à basse vitesse ;
- η = 0,85 par étage.

**BLDC gimbal (J4, J5), en boucle ouverte :**

- K<sub>t</sub> ≈ 60 / (2π × KV) = 60 / (2π × 140) = **0,068 N·m/A** ;
- I ≈ U<sub>eff</sub> / R = 7,5 V / 10 Ω = **0,75 A**. U<sub>eff</sub> = 7,5 V, c'est le fondamental maximal avec 12 V d'alimentation (voir [3 · Asservissement](03_asservissement_moteurs.md)). R = 10 Ω est **à mesurer** : la moitié de la résistance entre deux fils du moteur ;
- τ<sub>moteur</sub> = 0,068 × 0,75 = **0,051 N·m**.

| Axe | Moteur | τ moteur | Rapport | Rendement | **τ en sortie** |
|---|---|---|---|---|---|
| J1 | NEMA 17 pancake 42 × 23 (13 N·cm) | 0,071 N·m | 5 | 0,85 | **0,30 N·m** |
| J2 | NEMA 17 42 × 40 (42 N·cm) | 0,194 N·m | 25 | 0,72 | **3,50 N·m** |
| J3 | NEMA 17 pancake 42 × 23 | 0,071 N·m | 25 | 0,72 | **1,28 N·m** |
| J4 | gimbal 2805 140 KV | 0,051 N·m | 25 | 0,72 | **0,92 N·m** |
| J5 | gimbal 2805 140 KV | 0,051 N·m | 5 | 0,85 | **0,22 N·m** |

## 2.3 Ce que supportent les dents imprimées (formule de Lewis)

La dent la plus chargée est celle du **solaire du dernier étage** : c'est le plus petit pignon, et il reçoit le plus
gros couple. Pour une dent :

F<sub>t,adm</sub> = σ<sub>adm</sub> · b · m · Y, avec Y(12 dents) = 0,245 (facteur de forme de Lewis, 20°).

Avec 3 satellites, on compte **2 satellites utiles** (le partage de charge n'est pas parfait sur une pièce imprimée) :

τ<sub>solaire,adm</sub> = F<sub>t,adm</sub> × 2 × (m · z<sub>s</sub> / 2), puis τ<sub>sortie,adm</sub> = τ<sub>solaire,adm</sub> × 5 × η.

| | σ<sub>adm</sub> PETG | F<sub>t,adm</sub> par dent | **τ sortie maxi (bras, m = 1)** | **τ sortie maxi (poignet, m = 0,8)** |
|---|---|---|---|---|
| prudent (fatigue, chocs) | 15 MPa | 29 N (bras) / 24 N (poignet) | **1,50 N·m** | **0,96 N·m** |
| statique (charge tenue) | 30 MPa | 59 N / 47 N | **3,00 N·m** | **1,92 N·m** |

**Point important :** sur **J2**, le moteur pourrait donner 3,5 N·m, mais **les dents imprimées limitent avant le
moteur**. Le réducteur est le maillon faible de l'épaule, pas le NEMA 17.

## 2.4 Couple de gravité et charge utile

**Pire cas** : bras complètement tendu à l'horizontale. La masse de chaque pièce vient de la CAO : volume × PETG
1,27 g/cm³ × 55 % de matière (parois + remplissage). Les moteurs et roulements ont leur masse catalogue. **Masse
portée par l'épaule : ≈ 875 g.**

| Axe | Bras de levier jusqu'au bout de la pince | Couple de gravité du bras seul | τ utilisable (prudent) | **Charge maxi (prudent)** | **Charge maxi (statique)** |
|---|---|---|---|---|---|
| J2 épaule | 446 mm | 1,61 N·m | 1,50 N·m (dents) | **0 g** | **318 g** |
| J3 coude | 346 mm | 0,76 N·m | 1,28 N·m (moteur) | **153 g** | **153 g** |
| J4 poignet | 246 mm | 0,28 N·m | 0,92 N·m (moteur) | **267 g** | **267 g** |

![Charge utile](img/charge_utile.png)

Le calcul de la charge, pour un axe :

m<sub>max</sub> = (τ<sub>utilisable</sub> − τ<sub>gravité,bras</sub>) / (g × L<sub>levier</sub>).

Exemple pour J3 : (1,28 − 0,76) / (9,81 × 0,346) = **0,153 kg**.

### Ce qu'il faut en retenir

- **Charge utile annoncée : ≈ 150 g, bras tendu, limitée par le coude (J3).** Cette limite vient du moteur pancake de 13 N·cm.
- **Il faut éviter de tenir l'épaule bras complètement tendu à l'horizontale longtemps.** Dans cette pose, les dents
  du réducteur de J2 travaillent au-delà de la limite prudente, et une dent PETG chargée en continu peut fluer.
  Dès que le coude est replié, le bras de levier chute et la marge revient. À 45° de l'horizontale, le couple est déjà
  divisé par 1,4.
- **Pour porter plus**, dans l'ordre d'efficacité :
  1. un pancake plus gros au coude (42 × 34, ~28 N·cm) : charge ≈ ×3 sur J3 ;
  2. au moins 4 satellites sur l'épaule, ou un module 1,25 (dents plus grosses) : limite des dents ×1,3 à ×1,6 ;
  3. imprimer les solaires en PA-CF / nylon plutôt qu'en PETG.
- **Le jeu des actionneurs mal fixés compte aussi** : quand un actionneur tangue (inserts pas encore posés, voir les
  [essais du 29/12](../../README.md#premiers-essais-sur-le-vrai-bras-2912)), la charge oscille. Ça ajoute des à-coups
  de couple que ce calcul statique ne voit pas.

## 2.5 Vitesses

| Axe | Vitesse maxi en sortie (firmware, 100 %) | Vitesse moteur | Fréquence de pas (1/16) |
|---|---|---|---|
| J1 | 90 °/s | 450 °/s = 75 tr/min | 200 × 16 × 5 / 360 = 44,4 pas/° → **4 000 pas/s** |
| J2, J3 | 45 °/s | 1 125 °/s = 188 tr/min | 222,2 pas/° → **10 000 pas/s** |
| J4 | 40 / 25 = 1,6 rad/s ≈ **92 °/s** | 40 rad/s (vmax du firmware) | — |
| J5 | 40 / 5 = 8 rad/s ≈ **460 °/s** | 40 rad/s | — |

## Hypothèses (à affiner)

| Hypothèse | Valeur | Comment la vérifier |
|---|---|---|
| Matière des pièces | PETG 1,27 g/cm³, 55 % de matière | peser une pièce imprimée |
| Rendement d'un étage | 0,85 | mesurer le couple d'entrée / de sortie au peson |
| Couple dynamique des pas-à-pas | 70 % du maintien | essai de décrochage avec une charge connue |
| Courant TMC2209 | 0,71 × V<sub>ref</sub> | dépend de la résistance de mesure du module |
| Résistance de phase du 2805 | 10 Ω | multimètre : (résistance entre 2 fils) / 2 |
| Contrainte admissible PETG en pied de dent | 15 MPa (prudent) / 30 MPa (statique) | — |
| Satellites qui portent vraiment | 2 sur 3 | — |
