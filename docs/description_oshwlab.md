# Bras articulé 5 axes + pince tactile — PULPY_GEMINI_ELRS

Petit bras robot imprimé en 3D (PETG) : **3 axes NEMA 17 + réducteurs planétaires**, **poignet 2 axes** en moteurs gimbal 2805 et **pince à biellettes** entraînée par un 2804, avec capteurs tactiles DFRobot. Carte de commande : **Renesas FPB-RA6T3** (et banc de test Arduino UNO + CNC Shield V3 + TMC2209).

Code source, CAO paramétrique (CadQuery) et firmware : https://github.com/Nacros115/bras-articule-bldc (licence MIT)

## Caractéristiques
- J1 base : NEMA 17 pancake 42×23, réducteur 5:1 (1 étage)
- J2 épaule : NEMA 17 42×40 (42 N·cm), réducteur 25:1 (2 étages)
- J3 coude : NEMA 17 pancake 42×23, réducteur 25:1 (2 étages)
- J4 / J5 poignet : moteurs gimbal 2805, réducteurs module 0,8 (25:1 et 5:1), encodeurs AS5048A
- Pince : 2804 + vis M4, parallélogramme (doigts toujours parallèles), ouverture 1 à 60 mm
- Réducteurs planétaires module 1 : solaire 12 / satellites 18 / couronne 48 dents, roulement de sortie 6806
- Bras 100 mm + avant-bras 100 mm, axe d'épaule à 147,8 mm
- Toutes les vis en M3 avec inserts laiton M3 × 4 × Ø5, têtes noyées ; câbles côté −X

## Fichiers (bras_articule_STL.zip)
1. structure — base, équerre d'épaule, bras, avant-bras, console du poignet, platine électronique
2. actionneurs NEMA 17 (Ø67) — carters (ventilo 30×30), flasques (4 variantes de têtes de vis), solaires
2b. variante Ø64 — carter J3, flasques, couvercle, couronnes (avec ou sans entretoise intégrée)
3. réducteurs Ø67 — couronnes, satellites, porte-satellites, couvercle, bride, entretoise 1 mm
4. poignet 2805 — carters, adaptateurs, réducteurs, supports d'encodeur, porte-aimants
5. pince 2804 — socle, plaque, fourche, chariot, bielles, biellettes, doigts, patins TPU
6. futur — clip encodeur pour NEMA double arbre

## Impression
PETG, buse 0,4, couches 0,24, 4 parois, 5/4 couches pleines, gyroïde 40 %. Engrenages, solaires, porte-satellites et biellettes à 100 %. Patins en TPU 95A.

## Quincaillerie par actionneur NEMA
4 × M3×8 (moteur), 2 × M3×12 (flasque → carter), 6 tirants M3×30 (1 étage) ou M3×45 (2 étages), 4 × M3 vers la structure, 12 inserts M3 × 4 × Ø5, 1 vis sans tête M3, roulement 6806-2RS, ventilateur 30×30×10.

## Électronique
TMC2209 (STEP/DIR, sans UART, 1/16), alimentation 12–24 V ≥ 3 A, FPB-RA6T3 ; poignet en BLDC (SimpleFOC) + AS5048A.

## Documentation
Plans cotés de la pince (PDF), vues d'assemblage et tutoriel de montage complet dans le dépôt GitHub (README).
