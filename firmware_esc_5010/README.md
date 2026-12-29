# Firmware de l'ESC du FlyCat 5010 (STM32G071, DRV8300, SimpleFOC) : archive de l'incident du 17/12

⚠️ **Ne pas flasher `ESC_5010_AS5048A_PWM_v4.ino` : c'est la version qui a grillé l'ESC.** Tout est expliqué dans [docs/incident_2026-12-17_esc_5010.md](../docs/incident_2026-12-17_esc_5010.md).

| Fichier | Rôle |
|---|---|
| `ESC_ClosedLoop_6PWM_AS5600_v2.ino` | Première réécriture : calibration fixe et test capteur. Encore réglée pour un AS5600. |
| `ESC_ClosedLoop_6PWM_AS5048A_v3.ino` | Passage à l'AS5048A en PWM, test brut de la broche PB8. |
| `TEST_AS5048A_PWM_seul.ino` | Test du capteur seul, sans moteur. **Il a validé le capteur.** |
| `ESC_5010_AS5048A_PWM_v4.ino` | **VERSION DE L'INCIDENT** : alignement jusqu'à 2 V, boost jusqu'à 25 A, temps mort de 0,1 µs. |
| `ESC_5010_AS5048A_PWM_v5_safe.ino` | Réglages prudents : temps mort AM32 de 0,94 µs, alignement ≤ 1 V, 5 A, sans boost. **Jamais testée.** |

Les axes J1–J3 sont passés en moteurs pas à pas NEMA 17 avec drivers TMC2209 : ce firmware n'est plus utilisé dans le bras.

## Matériel

- ESC **PULPY G40A** (AM32), conçu pour le drone PULPY : [oshwlab.com/nkhouatra4/am32_esc_v2](https://oshwlab.com/nkhouatra4/am32_esc_v2).
- Boucle fermée possible de deux façons : capteur lu en **I²C**, ou sortie **PWM** du capteur branchée sur **l'entrée PWM de l'ESC** (méthode utilisée ici, broche PB8).
- Prendre des **aimants assez longs** (ou deux empilés) pour que le capteur lise bien.
- Plus aucun 5010 ni ESC assez puissant n'est disponible : tout a grillé, d'où l'abandon de cette version.
