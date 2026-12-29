# Amélioration 2 (expérimentale) : habillage

> ⚠️ **Rien n'a été imprimé ni monté.** Contrôlé en CAO : aucune collision, chaque coque se glisse jusqu'à sa place, débattements mesurés.

But : ne plus voir ni les cartes, ni les moteurs J1 à J3, ni leurs câbles. **Les pièces actuelles du bras ne changent pas.**

![Avant / après](img/habillage_avant_apres.png)
![Éclaté](img/habillage_eclate.png)

| Pièce (`stl/`) | Rôle | Fixation | Masse* |
|---|---|---|---|
| `capot_socle` | cloche ventilée, enferme la FPB, les drivers et J1 | 4 × M3×25 par dessous (trous de table du socle 240) | 213 g |
| `capot_socle_j1_creuse` | variante plus haute pour la [base J1 creuse](../amelioration_1/README.md) | idem | 233 g |
| `capot_epaule` | cape glissée par l'arrière sur J2 | 2 vis de J2 → M3×20 | 54 g |
| `manchon_coude` | tube autour de J3 | 3 × M2×5 autotaraudeuses dans la coque du bras | 42 g |
| `coque_bras` | couvercle du bras | 2 vis de J2 + 2 vis de J3 → M3×20 | 39 g |
| `coque_avant_bras` | couvercle de l'avant-bras | 2 vis de J3 + 2 vis de J4 → M3×20 | 29 g |

\* PETG, matière pleine. Avant de serrer une vis rallongée, vérifier qu'elle ne touche pas le fond.

## Passage des câbles

Les câbles longent J2 et J3 dans l'espace de 7,5 mm entre le carter et son manchon. Quand l'articulation tourne, ils se vrillent
sur toute la longueur au lieu de se tendre : prévoir environ 15 mm de mou par articulation, et rien d'attaché au milieu.
À J1, ils passent par le jeu de 10 mm autour du carter, avec une boucle de mou dans le socle.
Avec les [cartes moteur](../amelioration_3_cartes_moteur/README.md), il y a beaucoup moins de fils à y loger.

## Montage

1. Glisser le manchon du coude par l'avant de J3, **avant** de remonter l'avant-bras.
2. Passer les câbles, poser la coque du bras, visser les 3 M2 du manchon.
3. Poser la coque de l'avant-bras, puis glisser la cape de l'épaule par l'arrière.
4. Pour le capot du socle, l'équerre d'épaule doit être démontée : il descend par-dessus J1.

## Ce que ça coûte

| Débattement (CAO, pas de 5°) | Sans | Avec |
|---|---|---|
| J2 | ± 110° | **± 105°** |
| J3 | ± 135° | **+135° / −130°** |
| J4 | ± 105° | **± 100°** |

Réduire les limites du firmware avant d'essayer. J4 y est à ± 120°, donc **déjà au-delà de la CAO sans habillage**.

Charge utile : environ 4 g de moins à J3, l'axe qui limite aujourd'hui, et 0,11 N·m de plus à porter pour J2. J2 est déjà un peu au-dessus
de sa limite prudente bras tendu : éviter de rester longtemps à l'horizontale.

## Ce qui reste visible

Le poignet (J4, J5) et la pince. La console du poignet balaie à 30 mm de l'axe de J4 : il n'y a pas la place d'une coque sans
redessiner la console.

## Impression

PETG, buse 0,4, paroi de 3 périmètres. Les STL sont déjà orientés. Le capot du socle mesure **244 × 244 mm** : vérifier la place sur le plateau.
Surveiller les moteurs au premier essai : les coques gênent un peu l'air, malgré les grilles devant les ventilateurs.
Si un carter devient trop chaud pour y garder la main, arrêter.

CAO : `cad/habillage.py` (contrôles : 15 min ; `python3 habillage.py export` pour les fichiers seuls).
