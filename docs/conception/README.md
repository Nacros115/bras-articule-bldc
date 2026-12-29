# Conception du bras PULPY

Dossier de conception : d'où vient le bras, pourquoi il est fait comme ça, et les calculs derrière.

| | Contenu |
|---|---|
| [1 · Historique, premières idées et prototypes](01_historique_et_prototypes.md) | croquis des premières idées, premiers prototypes CAO du 15/12, frise de la motorisation (matériel déjà possédé → pannes → rachats), forme du bras |
| [2 · Réducteurs et charge utile](02_reducteurs_et_charge_utile.md) | réducteur planétaire 5:1 / 25:1, couple par axe, résistance des dents (Lewis), couple de gravité, **charge maximale**, vitesses |
| [3 · Asservissement des moteurs](03_asservissement_moteurs.md) | schémas des boucles (pas-à-pas, BLDC en boucle ouverte, FOC en tension + AS5048A), calculs (sinus centré, tension maxi, décodage PWM, PD) |
| [4 · Architecture du code](04_architecture_du_code.md) | diagrammes du firmware et de l'appli, protocole série, **pourquoi SimpleFOC n'a pas suffi** |
| [Plans 2D cotés](../plans/) | mises en plan A3 (49 pièces : cartouche, projection européenne, 3 vues à l'échelle, vue isométrique, cotation) + DXF pour Fusion 360 |

Scripts qui génèrent les figures et les chiffres :
- [`cad/calcul_charge.py`](../../cad/calcul_charge.py) → `charge_utile.json`, `img/charge_utile.png` ;
- [`docs/conception/scripts/croquis.py`](scripts/croquis.py) → croquis et frise ;
- [`cad/plans_cad.py`](../../cad/plans_cad.py) → plans 2D.
