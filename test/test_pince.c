/* Tests sur PC de la logique de la pince (firmware_core/gripper.c).   cd test && make pince */
#include "gripper.h"
#include <stdio.h>
#include <math.h>

static int fails = 0;
#define CHECK(c, m) do { if (!(c)) { printf("ECHEC: %s\n", m); fails++; } else printf("ok: %s\n", m); } while (0)

int main(void) {
  // 1. trame de requete : comparee a la sortie de l'algorithme DFRobot (calcul independant en Python)
  uint8_t req[8];
  tac_build_read(req, 1, TAC_REG_DATA, TAC_N);
  printf("requete :"); for (int i = 0; i < 8; i++) printf(" %02X", req[i]); printf("\n");
  CHECK(req[0] == 1 && req[1] == 4 && req[2] == 0 && req[3] == 7 && req[4] == 0 && req[5] == 32, "en-tete de requete");
  // exemple de reference Modbus bien connu : 01 03 00 00 00 0A -> CRC C5 CD
  uint8_t ref[] = {0x01, 0x03, 0x00, 0x00, 0x00, 0x0A};
  uint16_t c = tac_crc16(ref, 6);
  CHECK((c & 0xFF) == 0xC5 && (c >> 8) == 0xCD, "CRC Modbus de reference");

  // 2. reponse synthetique -> analyse
  uint8_t rsp[5 + 64];
  rsp[0] = 1; rsp[1] = 4; rsp[2] = 64;
  for (int k = 0; k < 32; k++) { uint16_t v = 100 * k + 7; rsp[3 + 2 * k] = v >> 8; rsp[4 + 2 * k] = v & 0xFF; }
  uint16_t cc = tac_crc16(rsp, 3 + 64); rsp[67] = cc & 0xFF; rsp[68] = cc >> 8;
  uint16_t m[4][8];
  CHECK(tac_parse_read(rsp, sizeof rsp, 1, m), "reponse valide acceptee");
  CHECK(m[0][0] == 100 * 24 + 7 && m[3][7] == 100 * 7 + 7, "ordre lignes/colonnes identique a la librairie DFRobot");
  rsp[10] ^= 0x40;
  CHECK(!tac_parse_read(rsp, sizeof rsp, 1, m), "reponse corrompue rejetee");

  // 3. tare et force
  static tac_pad_t pad;
  for (int i = 0; i < 4; i++) for (int j = 0; j < 8; j++) pad.raw[i][j] = 200;
  tac_tare(&pad);
  CHECK(tac_force(&pad, 30) == 0, "force nulle apres tare");
  pad.raw[1][2] = 700;
  CHECK(tac_force(&pad, 30) == 470, "force = somme au-dessus du bruit");

  // 4. serrage : objet de 25 mm, decale de 3 mm vers le patin A
  grip_ctrl_t gc; grip_init(&gc); grip_set_opening(&gc, 40); float gap = 40;
  grip_grasp(&gc, 400);
  const float obj = 25, off = 3;
  float dt = 0.01f; int t = 0;
  for (; t < 2000 && gc.mode == GRIP_SERRER; t++) {
    gap += (gc.target - gap) * 0.3f;                          // suivi de position du moteur
    float pen_a = (obj / 2 - off) - gap / 2, pen_b = (obj / 2 + off) - gap / 2;   // pas de recentrage : pire cas
    uint32_t fa = pen_a > 0 ? (uint32_t)(pen_a * 2000) : 0, fb = pen_b > 0 ? (uint32_t)(pen_b * 2000) : 0;
    grip_update(&gc, gap, fa, fb, true, dt);
  }
  printf("serrage : mode %s, ouverture %.2f mm apres %.2f s\n", grip_mode_name(&gc), gap, t * dt);
  CHECK(gc.mode == GRIP_TENU && gap < obj && gap > obj - 7, "objet saisi, deux patins en contact");

  // 5. rien a saisir -> echec propre (pas de serrage infini)
  grip_ctrl_t g2; grip_init(&g2); grip_set_opening(&g2, 40); gap = 40; grip_grasp(&g2, 400);
  for (t = 0; t < 4000 && g2.mode == GRIP_SERRER; t++) { gap += (g2.target - gap) * 0.3f; grip_update(&g2, gap, 0, 0, true, dt); }
  CHECK(g2.mode == GRIP_ECHEC, "aucun objet : echec signale");
  // 6. capteur muet -> arret immediat
  grip_ctrl_t g3; grip_init(&g3); grip_grasp(&g3, 400); grip_update(&g3, 30, 0, 0, false, dt);
  CHECK(g3.mode == GRIP_ECHEC, "capteur muet : pas de serrage a l'aveugle");

  // 7. cinematique de la pince : valeurs de reference calculees par la CAO (cad/gripper.py)
  struct { float gap, s; } kref[] = { {0.0f, 9.415f}, {1.0f, 9.546f}, {10.0f, 10.774f}, {30.0f, 13.739f}, {60.0f, 18.306f} };
  float worst = 0;
  for (int i = 0; i < 5; i++) {
    worst = fmaxf(worst, fabsf(grip_s_of_gap(kref[i].gap) - kref[i].s));
    worst = fmaxf(worst, fabsf(grip_gap_of_s(kref[i].s) - kref[i].gap) * 0.1f);
  }
  printf("cinematique : ecart max avec la CAO %.4f mm\n", worst);
  CHECK(worst < 0.01f, "chariot <-> ouverture identiques a la CAO");
  bool mono = true; float prev = -1;
  for (float gp = 0; gp <= 60; gp += 0.5f) { float sv = grip_s_of_gap(gp); if (sv <= prev) mono = false; prev = sv; }
  CHECK(mono, "course du chariot monotone de 0 a 60 mm (pas de point mort)");

  printf(fails ? "\n%d ECHEC(S)\n" : "\nTOUS LES TESTS PASSENT\n", fails);
  return fails;
}
