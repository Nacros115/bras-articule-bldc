// Protocole CAN des cartes moteur PULPY : CAN 2.0A, 500 kbit/s, petit-boutiste.  n = numero de carte (0 a 3)
#pragma once
#include <stdint.h>
#include <string.h>
enum : uint16_t {
  CAN_ARRET   = 0x000,  // vers toutes les cartes, 0 octet : freinage puis maintien en position
  CAN_CIBLE   = 0x100,  // +n : int32 cible (micro-pas), uint16 vitesse max (pas/s), uint16 acceleration (pas/s2 / 10)
  CAN_ACTIVE  = 0x200,  // +n : uint8 1 = moteur alimente, 0 = moteur LIBRE (l'axe peut tomber !)
  CAN_ZERO    = 0x300,  // +n : int32 position courante (a l'arret uniquement)
  CAN_ETAT    = 0x400,  // +n : carte -> maitre, 20 Hz : int32 position, uint16 tension (mV), uint8 drapeaux
};
enum : uint8_t { F_ACTIF = 1, F_MOUVEMENT = 2, F_DEFAUT_TMC = 4, F_LIAISON_PERDUE = 8, F_TENSION = 16, F_TMC_MUET = 32 };
struct Cible { int32_t pos; uint16_t vmax; uint16_t acc10; };
inline bool lireCible(const uint8_t* d, uint8_t n, Cible& c) {
  if (n != 8) return false;
  memcpy(&c.pos, d, 4); memcpy(&c.vmax, d + 4, 2); memcpy(&c.acc10, d + 6, 2);
  return c.vmax > 0 && c.acc10 > 0;
}
inline void ecrireEtat(uint8_t* d, int32_t pos, uint16_t mv, uint8_t f) { memcpy(d, &pos, 4); memcpy(d + 4, &mv, 2); d[6] = f; d[7] = 0; }
