/*
  PULPY - bras articule 5 axes + pince - FIRMWARE COMPLET (EXPERIMENTAL, amelioration 1) pour Renesas FPB-RA6T3
  github.com/Nacros115/bras-articule-bldc

  Materiel (alimentation 12 V pour tout) :
    - J1, J2, J3 : NEMA 17 + TMC2209 (STEP/DIR, 1/16) - reducteurs 5:1 / 25:1 / 25:1
    - Pince      : 2804 sur SimpleFOC Mini v2 n°1 (DRV8316) + AS5048A
    - J4         : 2805 sur SimpleFOC Mini v2 n°3 (DRV8316) + AS5048A - reducteur 2 etages 25:1
    - J5         : 2805 sur SimpleFOC Mini v2 n°2 (DRV8316) + AS5048A - reducteur 1 etage 5:1
      (les 3 AS5048A sont lus par leur sortie PWM : boucle fermee possible sur les 3 BLDC)
    - 2 capteurs tactiles DFRobot SEN0705 (4x8, UART Modbus), un par doigt : Serial1 + UART logicielle
  Pilote par l'application Processing "bras_pulpy_controle" (ou a la main au moniteur serie 115200).

  BIBLIOTHEQUES : AccelStepper (Mike McCauley) ; DFRobot_TactileSensor + DFRobot_RTU (si AVEC_TACTILE = 1).
  PAS de SimpleFOC : la commande des BLDC est faite ici (sinus centre + PWM GPT PwmOut), c'est la version
  qui tourne bien sur ta carte. Boucle fermee = FOC en tension maison avec les AS5048A.

  VOYANTS : LED1 clignote = le programme tourne ; LED2 allumee = une sortie PWM refusee (voir le moniteur serie).
  ALIMENTATION : la FPB s'alimente par sa micro-USB (le 12 V du shield ne va qu'aux moteurs).
  Le moniteur serie / l'appli passent par la micro-USB (port COM du J-Link, relie a D0/D1) : rien a brancher sur D0/D1.
  Shield CNC : plier sa broche 5V et la relier au 3V3 de la FPB (logique des TMC2209 en 3,3 V).

  ------------------------------------------------------------------ CABLAGE (a verifier avant tension)
    Shield CNC V3 rouge enfiche sur la FPB (connecteur Arduino), TMC2209 en STEP/DIR, 1/16 :
      X = J2 : STEP D2  DIR D5      Y = J3 : STEP D3  DIR D6      Z = J1 : STEP D4  DIR D7      EN D8 (BAS = actifs)
      (ordre modifiable dans EMPL ; le 4e emplacement A n'est pas utilise)
    Sorties PWM (table GPT de ton core FPB_RA6T3). 9 phases pour 6 timers : le core sait mettre
    deux sorties sur les voies A et B d'un meme timer (meme frequence 25 kHz pour tous). ATTENTION : le core ne sait PAS
    partager un timer entre deux PwmOut crees a la main (il cherche le premier dans la table d'analogWrite et lit
    n'importe quoi) : ici un seul PwmOut par timer, la 2e voie est activee directement (voir init_voie).
      Mini n°1 (pince) : IN1 D9 (P403, GPT3A)          IN2 D10 (P301, GPT4B)          IN3 Pmod2 broche 1 (P103, GPT2A)
      Mini n°2 (J5)    : IN1 SDA (P101, GPT5A)         IN2 SCL (P100, GPT5B)          IN3 J3 broche 9 (P213, GPT0A)
      Mini n°3 (J4)    : IN1 Pmod2 broche 4 (P102, GPT2B)  IN2 J3 broche 10 (P212, GPT0B)  IN3 Pmod2 broche 7 (P205, GPT4A)
      (J3 = rangee de trous "breakout" de la FPB, a equiper de broches ; pas de quartz monte : P212/P213 libres)
      EN des 3 Mini -> 3V3 (D8 est pris par le shield)        GND commun, 12 V sur VIN des 3 Mini
    AS5048A (x3)     : sortie PWM seulement (rien sur CSn / CLK / MOSI / MISO) ; broches 3V3 ET 5V de chaque carte -> 3,3 V ; GND
                       pince -> A1 (P001, "Hold")   J5 -> A2 (P002, "Resume")   J4 -> A3 (P004, "CoolEn")
    Tactile doigt 1  : Serial1 = SCI9, 115200 : TX D11 (P109, "Z+") -> RX capteur, RX D12 (P110, "SpnEn") <- TX capteur, 5 V, GND
    Tactile doigt 2  : UART logicielle 115200 : Pmod1-7 (P402) -> RX capteur, Pmod1-8 (P005) <- TX capteur, 5 V, GND
                       (reglage d'usine du capteur, rien a configurer)
                       TX des capteurs : verifier au multimetre qu'il est a 3,3 V au repos (pas 5 V) avant de brancher
    Le shield occupe D2..D8 : la phase 3 de la pince quitte D6 pour P103 (Pmod2-1).

  ------------------------------------------------------------------ PROTOCOLE SERIE (lignes ASCII, 115200)
    Hote -> bras :  ?            -> "PULPY_ARM v1"            MODE O | MODE C  (boucle ouverte / fermee)
                    J1 deg ... J5 deg  (consigne absolue, sortie reducteur)    G pct (pince 0 = fermee, 100 = ouverte)
                    V pct (vitesse 10..100)   STOP   ZERO (position actuelle = 0)   U volts (tension BLDC)
                    TEST n  essai lent d'une sortie, aller-retour (1 2 3 = emplacements X Y Z, 4 5 6 = Mini 1 2 3)
                    MAP x9  reassigne les axes : emplacement (1 X, 2 Y, 3 Z) de J1 J2 J3, puis n° de Mini de pince J5 J4,
                            puis capteur (1 Hold, 2 Resume, 3 CoolEn) de pince J5 J4.  MAP? = affectation actuelle
    Bras -> hote :  A,<9 valeurs de MAP>,<1 si change : positions remises a 0>
                    F,<n>,<d1>,<d2>,<d3>   fin de TEST n + rotation vue par chaque capteur (deg, -1 = absent) ; F,0 = interrompu
                    S,<mode>,<j1>,<j2>,<j3>,<j4>,<j5>,<pince%>,<bouge>,<cl_pince>,<cl_j5>,<cl_j4>   (20 Hz)
                    T,<32 valeurs> (doigt 1)   T2,<32 valeurs> (doigt 2)   (a tour de role, quand rien ne bouge)
                    M,<message>
*/
#include "pwm.h"
#include <AccelStepper.h>

#define AVEC_TACTILE 1     // 2 capteurs tactiles SEN0705 (un par doigt)
#if AVEC_TACTILE
#include "DFRobot_TactileSensor.h"
#endif

// ============================================================== reglages
#define V_ALIM           12.0f   // alimentation des 3 SimpleFOC Mini (V)
#define TENSION_BLDC     12.0f   // tension appliquee aux BLDC (V), au maximum = V_ALIM : au-dessus de V_ALIM/1,73 le sinus
                                 // est ecrete (quasi 6 pas), couple maxi. Reglable sans reflasher avec la commande U
#define ACC_BLDC         60.0f   // acceleration des BLDC en boucle ouverte (rad/s^2 cote moteur) : plus bas = moins de
                                 // couple perdu a accelerer la charge, le moteur decroche moins (etait 150)
#define PWM_FREQ_HZ      25000.0f
#define MICROSTEP        16.0f
const float RAPPORT_STEP[3] = { 5.0f, 25.0f, 25.0f };     // J1 J2 J3
#define J1_CREUX 0        // 1 = base J1 creuse a slip ring (engrenage 16/80 : meme rapport 5:1, sens inverse)
const float SENS_STEP[3]    = { J1_CREUX ? -1.0f : 1.0f, 1.0f, -1.0f };
const float VMAX_STEP_DEG[3] = { 90.0f, 45.0f, 45.0f };   // deg/s en sortie a 100 %
const float AMAX_STEP_DEG[3] = { 180.0f, 90.0f, 90.0f };  // deg/s2
// Emplacements du shield CNC : X = STEP D2 / DIR D5, Y = D3 / D6, Z = D4 / D7 (l'emplacement A n'est relie a rien sans cavaliers).
// Ton cablage : J1 (base) sur Z, J2 (epaule) sur X, J3 (coude) sur Y. Si tu rebranches autrement : onglet AXES de l'appli
// (commande MAP, l'appli la renvoie a chaque connexion), ou change les valeurs de depart EMPL / MINI_DE / CAPT_DE.
enum { EMPL_X = 0, EMPL_Y = 1, EMPL_Z = 2 };
const int   EMPL[3] = { EMPL_Z, EMPL_X, EMPL_Y };                  // J1, J2, J3
const int   STEP_EMPL[3] = { 2, 3, 4 }, DIR_EMPL[3] = { 5, 6, 7 };
#define EN_STEP_PIN      8

const int MINI1_PINS[3] = { 9, 10, 31 };    // pince (2804) : D9 GPT3A, D10 GPT4B, P103 (n°31) GPT2A
const int MINI2_PINS[3] = { 20, 21, 43 };   // J5 (2805)    : P101 SDA (n°20) GPT5A, P100 SCL (n°21) GPT5B, P213 J3-9 (n°43) GPT0A
const int MINI3_PINS[3] = { 32, 42, 33 };   // J4 (2805)    : P102 Pmod2-4 (n°32) GPT2B, P212 J3-10 (n°42) GPT0B, P205 Pmod2-7 (n°33) GPT4A
#define PP_PINCE         11                 // 2804 : beaucoup de kits sont des 12N14P = 7 ! La calibration (MODE C) le mesure et le
                                            // corrige toute seule ; elle affiche la valeur a mettre ici pour la boucle ouverte
#define PP_2805          7                  // 2805 12N14P
// poignet : indice 0 = J4, 1 = J5
const float RAPPORT_POIGNET[2] = { 25.0f, 5.0f };   // J4 2 etages, J5 1 etage
const float SENS_POIGNET[2]    = { 1.0f, 1.0f };    // mets -1 si l'axe tourne a l'envers
const float LIM_POIGNET[2]     = { 120.0f, 170.0f };
#define PINCE_V2 0                          // 0 = pince a vis et biellettes, 1 = pince v2 a cremailleres (cad/gripper_v2.py de ce dossier)
#if PINCE_V2
#define COURSE_PINCE_RAD 18.44f             // 29,5 mm par doigt / pignon de rayon 8 mm x reducteur 5:1
#define VMAX_PINCE 20.0f                    // rad/s moteur a 100 %
#else
#define COURSE_PINCE_RAD (16.5f * TWO_PI)   // vis M3 pas 0,5 : course utile 16,5 tours
#define VMAX_PINCE 60.0f
#endif
#define TENSION_TENUE 1.3f                  // V : pince bloquee sur un objet (ou v2 a l'arret) ; plus haut = serre plus fort, chauffe plus
#define SENS_FERME       1.0f               // -1 si G 0 ouvre au lieu de fermer

// 3 AS5048A lus par leur sortie PWM (1 fil chacun), sur les broches A1..A3 du shield (IRQ 7, 8, 9)
#define ENC_PINCE A1       // Hold    : pince (2804)
#define ENC_J5    A2       // Resume  : J5 (2805)
#define ENC_J4    A3       // CoolEn  : J4 (2805)
// 2e capteur tactile : UART logicielle 115200 bauds sur le Pmod1 (le seul UART materiel libre sert au 1er capteur)
#define TAC2_TX   27       // Pmod1 broche 7 (P402) -> RX du capteur n°2
#define TAC2_RX   28       // Pmod1 broche 8 (P005) <- TX du capteur n°2
#define TAC2_BAUD 115200

// affectation de depart, dans l'ordre pince, J5, J4 : n° du Mini (0 = Mini 1) et du capteur (0 = Hold, 1 = Resume, 2 = CoolEn)
const int MINI_DE[3] = { 0, 1, 2 };
const int CAPT_DE[3] = { 0, 1, 2 };
#define TENSION_TEST  5.0f     // commande TEST : tension du Mini essaye (V)
#define TOURS_TEST    4.0f     // amplitude, en tours electriques (J5 ~41 deg, J4 ~8 deg, pince ~1/3 de tour de vis)
#define DUREE_TEST    10.0f    // duree de l'aller-retour (s)
#define PAS_TEST      1111     // pas a pas : 125 deg moteur (25 deg en 5:1, 5 deg en 25:1)
#define VPAS_TEST     250.0f   // pas/s

char  mode = 'O';                 // 'O' boucle ouverte, 'C' boucle fermee

// ============================================================== BLDC maison
#define N_SIN 1024
static float tsin[N_SIN];

// ---- structures d'abord : l'IDE Arduino insere les prototypes avant la 1re fonction du fichier
struct VoiePwm { FspTimer *t; TimerPWMChannel_t ab; uint32_t per; };
struct Bldc {
  VoiePwm pa, pb, pc;
  int pp; float u, vmax, acc;
  float ang, cible, v;            // boucle ouverte : angle moteur commande (rad)
  bool actif, pwm_ok;
  // boucle fermee
  bool cl_ok; int dir_s; float zero_e, mes, mes_prec, vit, cible_cl, offset_cl;
  float u_tenue; bool tient; uint32_t t_bouge; float cible_prec;   // pince : tension reduite quand elle est bloquee
  int enc; uint32_t t_mes;       // n° de l'AS5048A (0 pince, 1 J5, 2 J4), date de la derniere trame (us)
};
// AS5048A en PWM : une trame ~1 kHz, fronts dates par le compteur de cycles (5 ns)
struct Enc {
  int pin; bsp_io_port_pin_t bp;
  volatile uint32_t t_mont, haut, per, n;
  uint32_t n_lu, t_lu; bool neuf; float tour, prec;
};
// UART logicielle 115200 (2e capteur tactile), cadencee par le compteur de cycles (DWT, 5 ns).
// TX : chaque front est place a une date absolue -> une interruption ne decale qu'un front, sans cumul.
// RX : la reponse Modbus (une seule trame) est lue d'un bloc pendant que la bibliotheque l'attend
//      (getDatas() est de toute facon bloquante, ~6 ms, et n'est appelee qu'a l'arret).
struct UartLog : public Stream {
  using Print::write;
  int ptx = -1; bsp_io_port_pin_t prx; uint32_t bit = 0; bool attente = false;
  uint8_t rxb[256]; uint16_t rx_t = 0, rx_q = 0;
  void begin(int rx, int tx, uint32_t baud) {
    ptx = tx; prx = g_pin_cfg[rx].pin; bit = SystemCoreClock / baud;
    pinMode(tx, OUTPUT); digitalWrite(tx, HIGH); pinMode(rx, INPUT_PULLUP);
  }
  static inline void attendre(uint32_t t) { while ((int32_t)(DWT->CYCCNT - t) < 0) {} }
  size_t write(uint8_t b) override {
    uint16_t f = ((uint16_t)b << 1) | 0x200;                 // start 0, 8 donnees LSB d'abord, stop 1
    uint32_t t = DWT->CYCCNT;
    for (int k = 0; k < 10; k++) { attendre(t + k * bit); digitalWrite(ptx, (f >> k) & 1); }
    attendre(t + 10 * bit);
    attente = true; rx_t = rx_q = 0;                          // une reponse est attendue
    return 1;
  }
  void flush() override {}
  void recevoir() {                                           // guette un start pendant 1 ms, puis lit toute la trame
    if (!attente) return;
    uint32_t t0 = DWT->CYCCNT, fen = SystemCoreClock / 1000;
    while (R_BSP_PinRead(prx)) if (DWT->CYCCNT - t0 > fen) return;
    for (;;) {
      uint32_t ts = DWT->CYCCNT; uint8_t b = 0;
      for (int i = 0; i < 8; i++) { attendre(ts + bit * (3 + 2 * i) / 2); if (R_BSP_PinRead(prx)) b |= 1 << i; }
      attendre(ts + bit * 19 / 2);
      if (R_BSP_PinRead(prx)) { if (rx_t < sizeof(rxb)) rxb[rx_t++] = b; }
      else { uint32_t tw = DWT->CYCCNT; while (!R_BSP_PinRead(prx)) if (DWT->CYCCNT - tw > bit * 30) { attente = false; return; } }
      uint32_t tw = DWT->CYCCNT;                              // octet suivant, ou fin de trame (3 caracteres de silence)
      while (R_BSP_PinRead(prx)) if (DWT->CYCCNT - tw > bit * 30) { attente = false; return; }
    }
  }
  int available() override { if (rx_t == rx_q) recevoir(); return rx_t - rx_q; }
  int read() override { if (rx_t == rx_q && !available()) return -1; return rxb[rx_q++]; }
  int peek() override { return available() ? rxb[rx_q] : -1; }
};
struct Affect { int empl[3], mini[3], capt[3]; };   // empl : J1 J2 J3 ; mini et capt : pince, J5, J4
static Affect aff = { { EMPL[0], EMPL[1], EMPL[2] }, { MINI_DE[0], MINI_DE[1], MINI_DE[2] }, { CAPT_DE[0], CAPT_DE[1], CAPT_DE[2] } };
struct Essai { int n, retour; float t, ae0, ae; bool vu[3]; float a0[3], dmax[3]; };   // n = 0 : pas d'essai en cours
static Essai essai = {};
static VoiePwm sorties[3][3]; static bool sortie_ok[3];   // les 9 phases, rangees par Mini
Bldc pince, poignet[2];          // poignet[0] = J4 (Mini 3), poignet[1] = J5 (Mini 2)

// ---- sorties PWM : un seul FspTimer par canal GPT, 2e voie (A/B) activee a la main
static FspTimer *timer_gpt[8] = { nullptr };
static bool init_voie(VoiePwm &v, int pin) {
  auto c = getPinCfgs(pin, PIN_CFG_REQ_PWM);
  if (c[0] == 0 || IS_PIN_AGT_PWM(c[0])) return false;
  int ch = GET_CHANNEL(c[0]);
  v.ab = IS_PWM_ON_A(c[0]) ? CHANNEL_A : CHANNEL_B;
  if (ch >= 8) return false;
  if (timer_gpt[ch] == nullptr) {                                   // 1re voie de ce timer : PwmOut normal
    PwmOut *p = new PwmOut(pin);
    if (!p->begin(PWM_FREQ_HZ, 0.0f)) return false;
    timer_gpt[ch] = p->get_timer();
  } else {                                                          // 2e voie : meme timer, on ajoute la sortie
    FspTimer *t = timer_gpt[ch];
    R_IOPORT_PinCfg(&g_ioport_ctrl, g_pin_cfg[pin].pin, (uint32_t)(IOPORT_CFG_PERIPHERAL_PIN | IOPORT_PERIPHERAL_GPT1));
    t->stop(); t->close();
    t->enable_pwm_channel(v.ab);
    if (!t->open() || !t->start()) return false;
  }
  v.t = timer_gpt[ch]; v.per = v.t->get_period_raw();
  v.t->set_duty_cycle(0, v.ab);
  return v.per > 0;
}
static inline void voie_rc(VoiePwm &v, float d) { v.t->set_duty_cycle((uint32_t)(d * v.per), v.ab); }


static void ecrire(Bldc &m, float da, float db, float dc) {
  voie_rc(m.pa, da); voie_rc(m.pb, db); voie_rc(m.pc, dc);
}
static void zero_phases(Bldc &m) { ecrire(m, 0, 0, 0); }
// tension d'amplitude u (signe = sens du couple) a l'angle electrique ae (rad)
static void tension_elec(Bldc &m, float ae, float u) {
  long i = (long)(ae * (N_SIN / TWO_PI)); i %= N_SIN; if (i < 0) i += N_SIN;
  float a = u * tsin[i], b = u * tsin[(i + N_SIN - N_SIN / 3) % N_SIN], c = u * tsin[(i + N_SIN / 3) % N_SIN];
  float mx = max(a, max(b, c)), mn = min(a, min(b, c));
  float ce = V_ALIM / 2.0f - (mx + mn) / 2.0f, k = 1.0f / V_ALIM;
  ecrire(m, constrain((a + ce) * k, 0.0f, 1.0f), constrain((b + ce) * k, 0.0f, 1.0f), constrain((c + ce) * k, 0.0f, 1.0f));
}
static bool init_bldc(Bldc &m, const int *pins, int pp) {
  bool ok = true;
  VoiePwm *v[3] = { &m.pa, &m.pb, &m.pc };
  for (int i = 0; i < 3; i++) if (!init_voie(*v[i], pins[i])) { Serial.print("M,PWM refuse broche n°"); Serial.println(pins[i]); ok = false; }
  m.pp = pp; m.u = TENSION_BLDC; m.vmax = 40.0f; m.acc = ACC_BLDC; m.ang = m.cible = m.v = 0;
  m.actif = false; m.pwm_ok = ok; m.cl_ok = false; m.dir_s = 1;
  if (ok) zero_phases(m);
  return ok;
}
// ---- boucle ouverte : rampe trapezoidale (meme logique que pince_2804_openloop_maison) ----
static void bldc_ouvert(Bldc &m, float dt) {
  if (!m.actif || !m.pwm_ok) return;
  float reste = m.cible - m.ang, sens = reste >= 0 ? 1.0f : -1.0f;
  float vf = sqrtf(2.0f * m.acc * fabsf(reste));
  float vv = sens * min(m.vmax, max(vf, 3.0f));
  if (m.v * sens < 0) m.v = 0;
  if (fabsf(m.v) < 3.0f) m.v = sens * 3.0f;
  if (m.v < vv) m.v = min(m.v + m.acc * dt, vv); else m.v = max(m.v - m.acc * dt, vv);
  float pas = m.v * dt;
  if (fabsf(pas) >= fabsf(reste)) { m.ang = m.cible; m.actif = false; m.v = 0; if (m.tient) tension_elec(m, m.ang * m.pp, m.u_tenue); else zero_phases(m); return; }
  m.ang += pas;
  tension_elec(m, m.ang * m.pp, m.u);
}

// ============================================================== 3 x AS5048A lus par leur sortie PWM (1 fil chacun)
// Trame PWM ~1 kHz de 4119 tops : 12 tops d'init + 4 d'erreur (hauts), 4095 tops d'angle, 8 de fin (bas).
// angle (0..4095) = t_haut * 4119 / periode - 16. Les fronts sont dates avec le compteur de cycles du Cortex-M33
// (DWT, 200 MHz -> 5 ns) : la resolution 12 bits est gardee, ce que micros() (1 us) ne permet pas.
static Enc enc[3] = { { ENC_PINCE }, { ENC_J5 }, { ENC_J4 } };
static const char *NOM_ENC[3] = { "sur Hold (A1)", "sur Resume (A2)", "sur CoolEn (A3)" };
static inline void enc_front(Enc &e) {
  uint32_t t = DWT->CYCCNT;
  if (R_BSP_PinRead(e.bp)) { e.per = t - e.t_mont; e.t_mont = t; }   // front montant : debut de trame
  else { e.haut = t - e.t_mont; e.n = e.n + 1; }                     // front descendant : fin de l'impulsion
}
static void isr_enc0() { enc_front(enc[0]); }
static void isr_enc1() { enc_front(enc[1]); }
static void isr_enc2() { enc_front(enc[2]); }
static void enc_init() {
  *(volatile uint32_t *)0xE000EDFC |= (1u << 24);   // DEMCR.TRCENA : active le DWT
  DWT->CYCCNT = 0; DWT->CTRL |= 1u;                  // CYCCNTENA
  void (*isr[3])() = { isr_enc0, isr_enc1, isr_enc2 };
  for (int i = 0; i < 3; i++) {
    enc[i].bp = g_pin_cfg[enc[i].pin].pin;
    pinMode(enc[i].pin, INPUT);
    attachInterrupt(digitalPinToInterrupt(enc[i].pin), isr[i], CHANGE);
  }
}
static bool enc_brut(Enc &e, float &rad) {          // angle brut 0..2pi
  noInterrupts(); uint32_t h = e.haut, per = e.per, n = e.n; interrupts();
  e.neuf = (n != e.n_lu);
  if (e.neuf) { e.n_lu = n; e.t_lu = millis(); }
  else if (millis() - e.t_lu > 10) return false;    // plus de trame depuis 10 ms : capteur absent / debranche
  if (per == 0 || h >= per) return false;
  float f = SystemCoreClock / (float)per;            // frequence de la trame (Hz)
  if (f < 500.0f || f > 2000.0f) return false;
  float c = (float)h * 4119.0f / (float)per - 16.0f;
  rad = constrain(c, 0.0f, 4095.0f) * (TWO_PI / 4096.0f); return true;
}
// angle moteur multi-tours (deroule) du capteur du moteur m
static bool lire_capteur(int i, float &ang_moteur) {
  Enc &e = enc[i]; float a; if (!enc_brut(e, a)) return false;
  float d = a - e.prec; if (d > PI) e.tour -= TWO_PI; else if (d < -PI) e.tour += TWO_PI;
  e.prec = a; ang_moteur = e.tour + a; return true;
}

static bool lire_enc(Bldc &m, float &ang_moteur) { return lire_capteur(m.enc, ang_moteur); }

// ---- boucle fermee : calibration (alignement + sens) puis FOC en tension + PD de position (pince, J4, J5) ----
static bool calibrer(Bldc &m, const char *nom) {
  float a0, a1;
  if (!m.pwm_ok || !lire_enc(m, a0)) { Serial.print("M,AS5048A "); Serial.print(nom); Serial.println(" introuvable : cet axe reste en boucle ouverte"); return false; }
  for (int k = 0; k <= 200; k++) { tension_elec(m, 0, 3.0f); delay(2); lire_enc(m, a0); }        // aligne sur 0 electrique
  for (int k = 0; k <= 400; k++) { tension_elec(m, k * (TWO_PI / 200.0f), 3.0f); delay(4); lire_enc(m, a1); }  // 2 tours electriques
  float d = a1 - a0, ppm = fabsf(d) > 0.05f ? 2.0f * TWO_PI / fabsf(d) : 0;      // paires de poles mesurees
  for (int k = 400; k >= 0; k--) { float x; tension_elec(m, k * (TWO_PI / 200.0f), 3.0f); delay(2); lire_enc(m, x); }     // retour
  int pp = lroundf(ppm);
  if (pp < 4 || pp > 15) { zero_phases(m); Serial.print("M,"); Serial.print(nom); Serial.println(" : moteur bloque pendant la calibration (mecanique, phase ou aimant)"); return false; }
  Serial.print("M,"); Serial.print(nom); Serial.print(" : paires de poles mesurees "); Serial.println(ppm, 1);
  if (pp != m.pp) {
    if (fabsf(ppm - pp) > 0.25f) { zero_phases(m); Serial.println("M,  mesure pas nette (ca frotte ?) : axe laisse en boucle ouverte"); return false; }
    Serial.print("M,  reglage corrige : "); Serial.print(m.pp); Serial.print(" -> "); Serial.print(pp); Serial.println(" (a reporter dans le firmware)");
    m.pp = pp;
  }
  m.dir_s = d > 0 ? 1 : -1;
  for (int k = 0; k <= 150; k++) { tension_elec(m, 0, 3.0f); delay(2); lire_enc(m, a0); }
  m.zero_e = a0; zero_phases(m);
  m.mes = m.mes_prec = a0; m.vit = 0; m.t_mes = 0;
  m.offset_cl = a0 - m.ang;          // la position boucle ouverte connue devient la reference
  m.cible_cl = a0; m.cl_ok = true;
  Serial.print("M,"); Serial.print(nom); Serial.println(" calibre : boucle fermee active");
  return true;
}
static void bldc_ferme(Bldc &m, float dt) {
  float a; if (!lire_enc(m, a)) { zero_phases(m); return; }      // capteur perdu : plus de tension
  uint32_t t = micros();
  if (enc[m.enc].neuf) {                           // une trame par ms : vitesse calculee entre deux trames
    float dtt = m.t_mes ? (t - m.t_mes) * 1e-6f : dt; m.t_mes = t;
    float vi = (a - m.mes_prec) / dtt; m.mes_prec = a; m.vit += (vi - m.vit) * 0.2f;
  }
  m.mes = a + m.vit * (t - m.t_mes) * 1e-6f;       // compense l'age de la mesure (<= 1 ms)
  float err = m.cible_cl - m.mes;
  if (fabsf(err) < 0.08f && fabsf(m.vit) < 1.0f) { zero_phases(m); return; }      // arrive : 0 A
  float umax = m.u;
  if (m.u_tenue > 0) {                             // pince arretee par un objet depuis 0,4 s : tension reduite, sinon elle chauffe
    if (m.cible_cl != m.cible_prec || fabsf(m.vit) > 2.0f) { m.t_bouge = millis(); m.cible_prec = m.cible_cl; }
    if (millis() - m.t_bouge > 400) umax = min(umax, m.u_tenue);
  }
  float uq = constrain(1.5f * err - 0.03f * m.vit, -umax, umax);
  float ae = m.dir_s * (m.mes - m.zero_e) * m.pp;
  tension_elec(m, ae + (uq >= 0 ? HALF_PI : -HALF_PI), fabsf(uq));
  m.ang = m.mes - m.offset_cl;      // garde la position estimee a jour (pour revenir en boucle ouverte)
}
static bool en_ferme(Bldc &m) { return mode == 'C' && m.cl_ok; }
static bool arrive(Bldc &m) { return en_ferme(m) ? fabsf(m.cible_cl - m.mes) < 0.08f : !m.actif; }

// ============================================================== 2 capteurs tactiles
static UartLog uart2;
#if AVEC_TACTILE
DFRobot_TactileSensor tactile(1, &Serial1);   // doigt 1 : UART materiel (D11 / D12), 115200
DFRobot_TactileSensor tactile2(1, &uart2);    // doigt 2 : UART logicielle (Pmod1-7 / Pmod1-8), 115200
bool tactile_ok = false, tactile2_ok = false;
#endif

// ============================================================== pas a pas (J1 J2 J3)
AccelStepper st_empl[3] = { AccelStepper(AccelStepper::DRIVER, STEP_EMPL[0], DIR_EMPL[0]),      // X, Y, Z
                            AccelStepper(AccelStepper::DRIVER, STEP_EMPL[1], DIR_EMPL[1]),
                            AccelStepper(AccelStepper::DRIVER, STEP_EMPL[2], DIR_EMPL[2]) };
static AccelStepper &axe_pas(int i) { return st_empl[aff.empl[i]]; }     // i = 0..2 : J1, J2, J3
static float pas_par_deg(int i) { return 200.0f * MICROSTEP * RAPPORT_STEP[i] / 360.0f; }

// ============================================================== etat / consignes
float vitesse_pct = 50;
float pince_pct = 100;            // au demarrage : pince OUVERTE A FOND (a faire a la main avant la mise sous tension)
float poignet_deg[2] = { 0, 0 };

static void appliquer_vitesse() {
  for (int i = 0; i < 3; i++) {
    axe_pas(i).setMaxSpeed(VMAX_STEP_DEG[i] * vitesse_pct / 100.0f * pas_par_deg(i));
    axe_pas(i).setAcceleration(AMAX_STEP_DEG[i] * pas_par_deg(i));
  }
  pince.vmax = max(5.0f, VMAX_PINCE * vitesse_pct / 100.0f);
  for (int k = 0; k < 2; k++) poignet[k].vmax = max(5.0f, 60.0f * vitesse_pct / 100.0f);
}
// angle moteur de la pince pour une ouverture pct (100 % = ouverte = 0 rad ; 0 % = fermee)
static float ang_pince(float pct) { return SENS_FERME * (100.0f - pct) / 100.0f * COURSE_PINCE_RAD; }
static float pct_pince(float ang) { return 100.0f - (ang * SENS_FERME) / COURSE_PINCE_RAD * 100.0f; }

static void consigne_pince(float pct) {
  pince_pct = constrain(pct, 0.0f, 100.0f);
  if (en_ferme(pince)) pince.cible_cl = pince.offset_cl + ang_pince(pince_pct);
  else { pince.cible = ang_pince(pince_pct); pince.actif = true; }
}
static void consigne_poignet(int k, float deg) {              // k = 0 (J4) ou 1 (J5)
  poignet_deg[k] = constrain(deg, -LIM_POIGNET[k], LIM_POIGNET[k]);
  float c = SENS_POIGNET[k] * poignet_deg[k] * RAPPORT_POIGNET[k] * DEG_TO_RAD;
  if (en_ferme(poignet[k])) poignet[k].cible_cl = poignet[k].offset_cl + c;
  else { poignet[k].cible = c; poignet[k].actif = true; }
}
static float deg_poignet(int k) { return poignet[k].ang / (SENS_POIGNET[k] * RAPPORT_POIGNET[k] * DEG_TO_RAD); }
static void consigne_joint(int j, float deg) {                // j = 1..5
  if (j >= 1 && j <= 3) {
    const float lim[3] = { 170, 110, 135 };
    deg = constrain(deg, -lim[j - 1], lim[j - 1]);
    axe_pas(j - 1).moveTo(lround(SENS_STEP[j - 1] * deg * pas_par_deg(j - 1)));
  } else if (j == 4 || j == 5) consigne_poignet(j - 4, deg);
}
static Bldc *bldc_n(int k) { return k == 0 ? &pince : (k == 1 ? &poignet[1] : &poignet[0]); }   // pince, J5, J4
static int axe_du_mini(int mini) { for (int k = 0; k < 3; k++) if (aff.mini[k] == mini) return k; return 0; }
static void arreter_essai() {                // coupe un TEST en cours ; la position reste connue
  if (!essai.n) return;
  if (essai.n >= 4) { Bldc *m = bldc_n(axe_du_mini(essai.n - 4)); m->ang += (essai.ae - essai.ae0) / m->pp; if (m->pwm_ok) zero_phases(*m); }
  essai.n = 0; appliquer_vitesse();
}
static void stop_tout() {
  if (essai.n) { arreter_essai(); Serial.println("F,0"); }
  for (int i = 0; i < 3; i++) { axe_pas(i).setCurrentPosition(axe_pas(i).currentPosition()); }
  pince.actif = false; pince.v = 0;
  if (pince.cl_ok) pince.cible_cl = pince.mes;
  if (pince.pwm_ok) zero_phases(pince);
  for (int k = 0; k < 2; k++) {
    poignet[k].actif = false; poignet[k].v = 0; poignet[k].cible = poignet[k].ang;
    if (poignet[k].cl_ok) poignet[k].cible_cl = poignet[k].mes;
    if (poignet[k].pwm_ok) zero_phases(poignet[k]);
  }
  Serial.println("M,STOP");
}
static void changer_mode(char m) {
  stop_tout();
  Bldc *b[3] = { &pince, &poignet[1], &poignet[0] };           // meme ordre que enc[] : pince, J5, J4
  const char *nom[3] = { "Pince", "J5", "J4" };
  if (m == 'C') { mode = 'C'; for (int k = 0; k < 3; k++) calibrer(*b[k], nom[k]); }
  else { mode = 'O'; for (int k = 0; k < 3; k++) { b[k]->cl_ok = false; b[k]->cible = b[k]->ang; } }
  Serial.print("M,Mode "); Serial.println(mode == 'C' ? "BOUCLE FERMEE" : "BOUCLE OUVERTE");
  Serial.println("M,J1-J3 (pas a pas) restent en boucle ouverte");
}

static bool ok1 = false, ok2 = false, ok3 = false;
static void etat_pwm() {                    // renvoye aussi a chaque "?" : l'appli l'affiche a la connexion
  Serial.println(ok1 ? "M,Mini 1 : PWM OK (D9 D10 P103)" : "M,Mini 1 : ERREUR PWM");
  Serial.println(ok2 ? "M,Mini 2 : PWM OK (SDA SCL J3-9)" : "M,Mini 2 : ERREUR PWM");
  Serial.println(ok3 ? "M,Mini 3 : PWM OK (Pmod2-4 J3-10 Pmod2-7)" : "M,Mini 3 : ERREUR PWM");
}

// ============================================================== affectation des axes (MAP) et essai des sorties (TEST)
static void brancher_axes() {               // relie chaque axe a sa sortie et a son capteur, selon aff
  for (int k = 0; k < 3; k++) {
    Bldc *m = bldc_n(k); VoiePwm *v = sorties[aff.mini[k]];
    m->pa = v[0]; m->pb = v[1]; m->pc = v[2]; m->pwm_ok = sortie_ok[aff.mini[k]]; m->enc = aff.capt[k];
  }
}
static void envoyer_map(bool change) {
  Serial.print("A");
  for (int i = 0; i < 3; i++) { Serial.print(','); Serial.print(aff.empl[i] + 1); }
  for (int i = 0; i < 3; i++) { Serial.print(','); Serial.print(aff.mini[i] + 1); }
  for (int i = 0; i < 3; i++) { Serial.print(','); Serial.print(aff.capt[i] + 1); }
  Serial.println(change ? ",1" : ",0");
}
static bool permutation(const int *v) {
  int vus = 0; for (int i = 0; i < 3; i++) { if (v[i] < 0 || v[i] > 2) return false; vus |= 1 << v[i]; }
  return vus == 7;
}
static void changer_map(char *p) {
  int v[9]; int n = 0;
  while (n < 9) { while (*p == ' ' || *p == ',') p++; if (*p < '1' || *p > '3') break; v[n++] = *p++ - '1'; }
  if (n < 9 || !permutation(v) || !permutation(v + 3) || !permutation(v + 6)) { Serial.println("M,MAP refuse : 3 x (1, 2 et 3 une seule fois)"); return; }
  bool change = false;
  for (int i = 0; i < 3; i++) change |= v[i] != aff.empl[i] || v[3 + i] != aff.mini[i] || v[6 + i] != aff.capt[i];
  if (change) {
    stop_tout(); mode = 'O';
    for (int i = 0; i < 3; i++) { aff.empl[i] = v[i]; aff.mini[i] = v[3 + i]; aff.capt[i] = v[6 + i]; }
    brancher_axes();
    for (int i = 0; i < 3; i++) axe_pas(i).setCurrentPosition(0);       // les anciennes positions ne veulent plus rien dire
    for (int k = 0; k < 3; k++) { Bldc *m = bldc_n(k); m->cl_ok = false; m->ang = m->cible = m->v = 0; m->actif = false; }
    pince_pct = 100; poignet_deg[0] = poignet_deg[1] = 0;               // pose actuelle = 0, pince supposee ouverte a fond
    appliquer_vitesse();
    Serial.println("M,Axes reassignes : pose actuelle = 0, pince = ouverte");
  }
  envoyer_map(change);
}
static void lancer_essai(int n) {
  if (n < 1 || n > 6) return;
  stop_tout();
  mode = 'O'; for (int k = 0; k < 3; k++) { Bldc *m = bldc_n(k); m->cl_ok = false; m->cible = m->ang; }
  if (n >= 4 && !sortie_ok[n - 4]) { Serial.println("M,TEST impossible : PWM de ce Mini en erreur"); Serial.println("F,0"); return; }
  essai.retour = 0; essai.t = 0;
  for (int i = 0; i < 3; i++) { essai.vu[i] = lire_capteur(i, essai.a0[i]); essai.dmax[i] = 0; }
  if (n <= 3) {
    AccelStepper &a = st_empl[n - 1];
    a.setMaxSpeed(VPAS_TEST); a.setAcceleration(500.0f); a.moveTo(a.currentPosition() + PAS_TEST);
  } else { Bldc *m = bldc_n(axe_du_mini(n - 4)); essai.ae0 = essai.ae = m->ang * m->pp; }   // part de l'angle actuel : pas d'a-coup
  essai.n = n;
}
static void suivre_essai(float dt) {
  if (!essai.n) return;
  for (int i = 0; i < 3; i++) { float a; if (lire_capteur(i, a)) { if (!essai.vu[i]) { essai.vu[i] = true; essai.a0[i] = a; } essai.dmax[i] = max(essai.dmax[i], fabsf(a - essai.a0[i])); } }
  bool fini = false;
  if (essai.n <= 3) {
    AccelStepper &a = st_empl[essai.n - 1];
    if (a.distanceToGo() == 0) { if (!essai.retour) { essai.retour = 1; a.moveTo(a.currentPosition() - PAS_TEST); } else fini = true; }
  } else {
    essai.t += dt;
    Bldc *m = bldc_n(axe_du_mini(essai.n - 4));
    float t = min(essai.t, DUREE_TEST);
    essai.ae = essai.ae0 + TOURS_TEST * TWO_PI * 0.5f * (1.0f - cosf(TWO_PI * t / DUREE_TEST));   // aller-retour adouci
    tension_elec(*m, essai.ae, TENSION_TEST * min(1.0f, t / 0.5f));
    if (essai.t >= DUREE_TEST) { essai.ae = essai.ae0; fini = true; }
  }
  if (!fini) return;
  int n = essai.n; arreter_essai();
  if (n >= 4) {                               // un capteur a suivi : on en deduit le nombre de paires de poles
    float dm = max(essai.dmax[0], max(essai.dmax[1], essai.dmax[2]));
    if (dm > 0.7f) { Serial.print("M,Mini "); Serial.print(n - 3); Serial.print(" : moteur a "); Serial.print(TOURS_TEST * TWO_PI / dm, 1); Serial.println(" paires de poles (mesure)"); }
  }
  Serial.print("F,"); Serial.print(n);
  for (int i = 0; i < 3; i++) { Serial.print(','); Serial.print(essai.vu[i] ? essai.dmax[i] * RAD_TO_DEG : -1.0f, 0); }
  Serial.println();
}

// ============================================================== serie
static char ligne[48]; static uint8_t nl = 0;
static void traiter(char *l) {
  while (*l == ' ') l++;
  if (l[0] == '?') { Serial.println("PULPY_ARM v1"); etat_pwm(); return; }
  if (!strncmp(l, "MODE", 4)) { char *p = l + 4; while (*p == ' ') p++; changer_mode(*p == 'C' || *p == 'c' ? 'C' : 'O'); return; }
  if (!strncmp(l, "STOP", 4)) { stop_tout(); return; }
  if (!strncmp(l, "TEST", 4)) { lancer_essai(atoi(l + 4)); return; }
  if (!strncmp(l, "MAP", 3)) { if (l[3] == '?') envoyer_map(false); else changer_map(l + 3); return; }
  if (!strncmp(l, "DIAG", 4)) {               // tensions fixes sur les 9 entrees : IN1 = 0,66 V, IN2 = 1,65 V, IN3 = 2,64 V
    stop_tout();
    for (int n = 0; n < 3; n++) {
      Bldc *m = bldc_n(axe_du_mini(n));
      Serial.print("M,Mini "); Serial.print(n + 1);
      if (m->pwm_ok) { ecrire(*m, 0.2f, 0.5f, 0.8f); Serial.println(" : IN1 0,66 V  IN2 1,65 V  IN3 2,64 V (au multimetre, par rapport au GND)"); }
      else Serial.println(" : PWM non initialise");
    }
    Serial.println("M,DIAG actif : mesure sur les broches du Mini. STOP pour arreter.");
    return;
  }
  if (!strncmp(l, "ZERO", 4)) {
    if (essai.n) stop_tout();
    for (int i = 0; i < 3; i++) axe_pas(i).setCurrentPosition(0);
    for (int k = 0; k < 2; k++) {
    poignet[k].ang = poignet[k].cible = 0; poignet_deg[k] = 0;
    if (poignet[k].cl_ok) { poignet[k].offset_cl = poignet[k].mes; poignet[k].cible_cl = poignet[k].mes; }
  }
    Serial.println("M,J1 a J5 remis a zero"); return;
  }
  if ((l[0] == 'J' || l[0] == 'j') && l[1] >= '1' && l[1] <= '5') { if (essai.n) stop_tout(); consigne_joint(l[1] - '0', atof(l + 2)); return; }
  if (l[0] == 'G' || l[0] == 'g') { if (essai.n) stop_tout(); consigne_pince(atof(l + 1)); return; }
  if (l[0] == 'V' || l[0] == 'v') { vitesse_pct = constrain(atof(l + 1), 10.0f, 100.0f); if (!essai.n) appliquer_vitesse(); return; }
  if (l[0] == 'U' || l[0] == 'u') { float u = constrain(atof(l + 1), 0.5f, V_ALIM); pince.u = poignet[0].u = poignet[1].u = u; Serial.print("M,Tension BLDC "); Serial.println(u); return; }
}
static void lire_serie() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { if (nl) { ligne[nl] = 0; traiter(ligne); nl = 0; } }
    else if (nl < sizeof(ligne) - 1) ligne[nl++] = c;
  }
}

static void envoyer_etat() {
  bool bouge = essai.n || !arrive(pince) || !arrive(poignet[0]) || !arrive(poignet[1]);
  for (int i = 0; i < 3; i++) bouge |= axe_pas(i).distanceToGo() != 0;
  Serial.print("S,"); Serial.print(mode);
  for (int i = 0; i < 3; i++) { Serial.print(','); Serial.print(SENS_STEP[i] * axe_pas(i).currentPosition() / pas_par_deg(i), 1); }
  Serial.print(','); Serial.print(deg_poignet(0), 1);
  Serial.print(','); Serial.print(deg_poignet(1), 1);
  Serial.print(','); Serial.print(constrain(pct_pince(pince.ang), 0.0f, 100.0f), 0);
  Serial.print(','); Serial.print(bouge ? 1 : 0);
  Serial.print(','); Serial.print(pince.cl_ok ? 1 : 0);
  Serial.print(','); Serial.print(poignet[1].cl_ok ? 1 : 0);
  Serial.print(','); Serial.print(poignet[0].cl_ok ? 1 : 0);
  Serial.println();
}

#if AVEC_TACTILE
static void envoyer_tactile(DFRobot_TactileSensor &c, const char *ent) {
  sAdcDatas_t d = c.getDatas();                // doigt 1 ~6 ms, doigt 2 ~7 ms (115200) : seulement a l'arret
  if (d.result != 0) return;
  Serial.print(ent);
  for (int y = 0; y < 4; y++) for (int x = 0; x < 8; x++) { Serial.print(','); Serial.print(d.adcval[y][x]); }
  Serial.println();
}
#endif

// ============================================================== setup / loop
void setup() {
  pinMode(LED1, OUTPUT); pinMode(LED2, OUTPUT); digitalWrite(LED1, HIGH); digitalWrite(LED2, LOW);
  Serial.begin(115200);
  for (int i = 0; i < N_SIN; i++) tsin[i] = sinf(TWO_PI * i / N_SIN);
  pinMode(EN_STEP_PIN, OUTPUT); digitalWrite(EN_STEP_PIN, LOW);         // TMC2209 actifs
  ok1 = init_bldc(pince, MINI1_PINS, PP_PINCE);
  ok2 = init_bldc(poignet[1], MINI2_PINS, PP_2805);                // J5
  ok3 = init_bldc(poignet[0], MINI3_PINS, PP_2805);                // J4 (voies B des timers deja ouverts)
  for (int n = 0; n < 3; n++) { Bldc *m = bldc_n(n); sorties[n][0] = m->pa; sorties[n][1] = m->pb; sorties[n][2] = m->pc; sortie_ok[n] = m->pwm_ok; }
  brancher_axes();
  pince.u_tenue = TENSION_TENUE; pince.tient = PINCE_V2;                 // la v2 est reversible : il faut la tenir
  pince.ang = ang_pince(pince_pct);                                      // pince supposee ouverte a fond
  appliquer_vitesse();
  enc_init();
#if AVEC_TACTILE
  Serial1.begin(115200);
  tactile_ok = tactile.begin(32) != -1;
  if (tactile_ok) tactile.setSampleRate(eSampleRate20Hz);
  uart2.begin(TAC2_RX, TAC2_TX, TAC2_BAUD);
  tactile2_ok = tactile2.begin(32) != -1;
  if (tactile2_ok) tactile2.setSampleRate(eSampleRate20Hz);
#endif
  Serial.println("PULPY_ARM v1");
  etat_pwm();
  delay(20);
  for (int i = 0; i < 3; i++) { float a; Serial.print("M,AS5048A "); Serial.print(NOM_ENC[i]); Serial.println(enc_brut(enc[i], a) ? " : OK" : " : absent"); }
#if AVEC_TACTILE
  Serial.println(tactile_ok ? "M,Tactile doigt 1 (D11/D12) : OK" : "M,Tactile doigt 1 (D11/D12) : absent");
  Serial.println(tactile2_ok ? "M,Tactile doigt 2 (Pmod1-7/8) : OK" : "M,Tactile doigt 2 (Pmod1-7/8) : absent");
#endif
  digitalWrite(LED2, (ok1 && ok2 && ok3) ? LOW : HIGH);                  // LED2 allumee = une sortie PWM refusee
}

void loop() {
  static unsigned long t_bldc = micros(), t_etat = 0, t_tac = 0;
  lire_serie();
  for (int i = 0; i < 3; i++) axe_pas(i).run();
  digitalWrite(LED1, (millis() / 250) & 1);                               // LED1 clignote = le programme tourne                               // non bloquant

  unsigned long now = micros();
  if (now - t_bldc >= 50) {
    float dt = (now - t_bldc) * 1e-6f; t_bldc = now;
    Bldc *b[3] = { &pince, &poignet[0], &poignet[1] };
    for (int k = 0; k < 3; k++) { if (en_ferme(*b[k])) bldc_ferme(*b[k], dt); else bldc_ouvert(*b[k], dt); }
    suivre_essai(dt);
  }
  unsigned long ms = millis();
  if (ms - t_etat >= 50) { t_etat = ms; envoyer_etat(); }
#if AVEC_TACTILE
  bool calme = !essai.n && arrive(pince) && arrive(poignet[0]) && arrive(poignet[1])
               && axe_pas(0).distanceToGo() == 0 && axe_pas(1).distanceToGo() == 0 && axe_pas(2).distanceToGo() == 0;
  static bool doigt2 = false;                  // les 2 doigts a tour de role, toutes les 100 ms
  if (calme && ms - t_tac >= 100) {
    t_tac = ms; doigt2 = !doigt2;
    if (doigt2 && tactile2_ok) envoyer_tactile(tactile2, "T2");
    else if (tactile_ok) envoyer_tactile(tactile, "T");
  }
#endif
}
