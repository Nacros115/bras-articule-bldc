/*
  PULPY - bras articule 5 axes + pince - FIRMWARE COMPLET pour Renesas FPB-RA6T3
  github.com/Nacros115/bras-articule-bldc

  Materiel (alimentation 12 V pour tout) :
    - J1, J2, J3 : NEMA 17 + TMC2209 (STEP/DIR, 1/16) - reducteurs 5:1 / 25:1 / 25:1
    - Pince      : 2804 sur SimpleFOC Mini v2 n°1 (DRV8316) + AS5048A (sortie PWM) pour la boucle fermee
    - J4         : 2805 sur SimpleFOC Mini v2 n°3 (DRV8316) - reducteur 2 etages 25:1, sans capteur
    - J5         : 2805 sur SimpleFOC Mini v2 n°2 (DRV8316) - reducteur 1 etage 5:1, sans capteur
    - Capteur tactile DFRobot SEN0705 (4x8, UART Modbus) sur Serial1
  Pilote par l'application Processing "bras_pulpy_controle" (ou a la main au moniteur serie 115200).

  BIBLIOTHEQUES : AccelStepper (Mike McCauley) ; DFRobot_TactileSensor + DFRobot_RTU (si AVEC_TACTILE = 1).
  PAS de SimpleFOC : la commande des BLDC est faite ici (sinus centre + PWM GPT PwmOut), c'est la version
  qui tourne bien sur ta carte. Boucle fermee = FOC en tension maison avec l'AS5048A.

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
    AS5048A pince    : PWM -> A1 (P001, broche Hold du shield, IRQ7)  3V3 + 5V de la carte AS5048A -> 3V3  GND\n                       (rien sur CSn/CLK/MOSI/MISO : le SPI n'est pas utilise ; A2 reste libre)
    Tactile SEN0705  : Serial1 = SCI9 : TX D11 (P109) -> RX capteur, RX D12 (P110) <- TX capteur, 5 V, GND
                       (D11/D12 = broches "fin de course" du shield : ne rien y brancher d'autre)
    Le shield occupe D2..D8 : la phase 3 de la pince quitte D6 pour P103 (Pmod2-1).

  ------------------------------------------------------------------ PROTOCOLE SERIE (lignes ASCII, 115200)
    Hote -> bras :  ?            -> "PULPY_ARM v1"            MODE O | MODE C  (boucle ouverte / fermee)
                    J1 deg ... J5 deg  (consigne absolue, sortie reducteur)    G pct (pince 0 = fermee, 100 = ouverte)
                    V pct (vitesse 10..100)   STOP   ZERO (position actuelle = 0)   U volts (tension BLDC)
    Bras -> hote :  S,<mode>,<j1>,<j2>,<j3>,<j4>,<j5>,<pince%>,<bouge>,<cl_pince>,<cl_j5>   (20 Hz)
                    T,<32 valeurs>  (tactile, 10 Hz, quand la pince ne bouge pas)
                    M,<message>
*/
#include "pwm.h"
#include <AccelStepper.h>

#define AVEC_TACTILE 1
#if AVEC_TACTILE
#include "DFRobot_TactileSensor.h"
DFRobot_TactileSensor tactile(1, &Serial1);
bool tactile_ok = false;
#endif

// ============================================================== reglages
#define V_ALIM           12.0f
#define PWM_FREQ_HZ      25000.0f
#define MICROSTEP        16.0f
const float RAPPORT_STEP[3] = { 5.0f, 25.0f, 25.0f };     // J1 J2 J3
const float SENS_STEP[3]    = { 1.0f, 1.0f, -1.0f };
const float VMAX_STEP_DEG[3] = { 90.0f, 45.0f, 45.0f };   // deg/s en sortie a 100 %
const float AMAX_STEP_DEG[3] = { 180.0f, 90.0f, 90.0f };  // deg/s2
// Emplacements du shield CNC : X = STEP D2 / DIR D5, Y = D3 / D6, Z = D4 / D7 (l'emplacement A n'est relie a rien sans cavaliers).
// Ton cablage : J1 (base) sur Z, J2 (epaule) sur X, J3 (coude) sur Y. Si tu rebranches autrement, change seulement EMPL.
enum { EMPL_X = 0, EMPL_Y = 1, EMPL_Z = 2 };
const int   EMPL[3] = { EMPL_Z, EMPL_X, EMPL_Y };                  // J1, J2, J3
const int   STEP_EMPL[3] = { 2, 3, 4 }, DIR_EMPL[3] = { 5, 6, 7 };
const int   STEP_PIN[3] = { STEP_EMPL[EMPL[0]], STEP_EMPL[EMPL[1]], STEP_EMPL[EMPL[2]] };
const int   DIR_PIN[3]  = { DIR_EMPL[EMPL[0]],  DIR_EMPL[EMPL[1]],  DIR_EMPL[EMPL[2]] };
#define EN_STEP_PIN      8

const int MINI1_PINS[3] = { 9, 10, 31 };    // pince (2804) : D9 GPT3A, D10 GPT4B, P103 (n°31) GPT2A
const int MINI2_PINS[3] = { 20, 21, 43 };   // J5 (2805)    : P101 SDA (n°20) GPT5A, P100 SCL (n°21) GPT5B, P213 J3-9 (n°43) GPT0A
const int MINI3_PINS[3] = { 32, 42, 33 };   // J4 (2805)    : P102 Pmod2-4 (n°32) GPT2B, P212 J3-10 (n°42) GPT0B, P205 Pmod2-7 (n°33) GPT4A
#define PP_PINCE         11                 // ton 2804 du kit (valeur qui marche chez toi)
#define PP_2805          7                  // 2805 12N14P
// poignet : indice 0 = J4, 1 = J5
const float RAPPORT_POIGNET[2] = { 25.0f, 5.0f };   // J4 2 etages, J5 1 etage
const float SENS_POIGNET[2]    = { 1.0f, 1.0f };    // mets -1 si l'axe tourne a l'envers
const float LIM_POIGNET[2]     = { 120.0f, 170.0f };
#define COURSE_PINCE_RAD (16.5f * TWO_PI)   // vis M3 pas 0,5 : course utile 16,5 tours
#define SENS_FERME       1.0f               // -1 si G 0 ouvre au lieu de fermer

#define AS_PWM A1          // sortie PWM de l'AS5048A -> broche Hold du shield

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
};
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
  m.pp = pp; m.u = 4.0f; m.vmax = 40.0f; m.acc = 150.0f; m.ang = m.cible = m.v = 0;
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
  if (fabsf(pas) >= fabsf(reste)) { m.ang = m.cible; m.actif = false; m.v = 0; zero_phases(m); return; }
  m.ang += pas;
  tension_elec(m, m.ang * m.pp, m.u);
}

// ============================================================== AS5048A de la pince, lu par sa sortie PWM (1 fil)
// Trame PWM ~1 kHz de 4119 tops : 12 tops d'init + 4 d'erreur (hauts), 4095 tops d'angle, 8 de fin (bas).
// angle (0..4095) = t_haut * 4119 / periode - 16. Les fronts sont dates avec le compteur de cycles du Cortex-M33
// (DWT, 200 MHz -> 5 ns) : la resolution 12 bits est gardee, ce que micros() (1 us) ne permet pas.
static volatile uint32_t as_t_mont = 0, as_haut = 0, as_per = 0, as_n = 0;
static bsp_io_port_pin_t as_broche;
static void as_isr() {
  uint32_t t = DWT->CYCCNT;
  if (R_BSP_PinRead(as_broche)) { as_per = t - as_t_mont; as_t_mont = t; }   // front montant : debut de trame
  else { as_haut = t - as_t_mont; as_n++; }                                    // front descendant : fin de l'impulsion
}
static void as_init() {
  *(volatile uint32_t *)0xE000EDFC |= (1u << 24);   // DEMCR.TRCENA : active le DWT
  DWT->CYCCNT = 0; DWT->CTRL |= 1u;                  // CYCCNTENA
  as_broche = g_pin_cfg[AS_PWM].pin;
  pinMode(AS_PWM, INPUT);
  attachInterrupt(digitalPinToInterrupt(AS_PWM), as_isr, CHANGE);
}
static uint32_t as_n_lu = 0, as_t_lu = 0;
static bool as_neuf = false;        // vrai si lire_pince() vient de recevoir une nouvelle trame
static bool as5048(float &rad) {    // angle brut 0..2pi
  noInterrupts(); uint32_t h = as_haut, per = as_per, n = as_n; interrupts();
  as_neuf = (n != as_n_lu);
  if (as_neuf) { as_n_lu = n; as_t_lu = millis(); }
  else if (millis() - as_t_lu > 10) return false;    // plus de trame depuis 10 ms : capteur absent / debranche
  float f = SystemCoreClock / (float)per;            // frequence de la trame (Hz)
  if (per == 0 || f < 500.0f || f > 2000.0f || h >= per) return false;
  float c = (float)h * 4119.0f / (float)per - 16.0f;
  rad = constrain(c, 0.0f, 4095.0f) * (TWO_PI / 4096.0f); return true;
}
// angle multi-tours (deroule)
static float as_tour = 0, as_prec = 0;
static bool lire_pince(float &ang_moteur) {
  float a; if (!as5048(a)) return false;
  float d = a - as_prec; if (d > PI) as_tour -= TWO_PI; else if (d < -PI) as_tour += TWO_PI;
  as_prec = a; ang_moteur = as_tour + a; return true;
}

// ---- boucle fermee pince : calibration (alignement + sens) puis FOC en tension + PD de position ----
static bool calibrer_pince() {
  Bldc &m = pince; float a0, a1;
  if (!m.pwm_ok || !lire_pince(a0)) { Serial.println("M,AS5048A introuvable (pas de PWM sur A1) : la pince reste en boucle ouverte"); return false; }
  for (int k = 0; k <= 200; k++) { tension_elec(m, 0, 3.0f); delay(2); lire_pince(a0); }        // aligne sur 0 electrique
  for (int k = 0; k <= 200; k++) { tension_elec(m, k * (TWO_PI / 200.0f), 3.0f); delay(4); lire_pince(a1); }  // 1 tour electrique
  float d = a1 - a0;
  if (fabsf(d) < 0.3f * TWO_PI / m.pp) { zero_phases(m); Serial.println("M,Pince : moteur immobile pendant la calibration"); return false; }
  m.dir_s = d > 0 ? 1 : -1;
  for (int k = 0; k <= 150; k++) { tension_elec(m, 0, 3.0f); delay(2); lire_pince(a0); }
  m.zero_e = a0; zero_phases(m);
  m.mes = m.mes_prec = a0; m.vit = 0;
  m.offset_cl = a0 - m.ang;          // la position boucle ouverte connue devient la reference
  m.cible_cl = a0; m.cl_ok = true;
  Serial.println("M,Pince calibree : boucle fermee active");
  return true;
}
static void bldc_ferme(Bldc &m, float dt) {
  static uint32_t t_prec = 0;
  float a; if (!lire_pince(a)) return;
  if (as_neuf) {                                   // une trame par ms : vitesse calculee entre deux trames
    uint32_t t = micros(); float dtt = t_prec ? (t - t_prec) * 1e-6f : dt; t_prec = t;
    float vi = (a - m.mes_prec) / dtt; m.mes_prec = a; m.vit += (vi - m.vit) * 0.2f;
  }
  m.mes = a + m.vit * (micros() - t_prec) * 1e-6f;   // compense l'age de la mesure (<= 1 ms)
  float err = m.cible_cl - m.mes;
  if (fabsf(err) < 0.08f && fabsf(m.vit) < 1.0f) { zero_phases(m); return; }      // arrive : 0 A
  float uq = constrain(1.5f * err - 0.03f * m.vit, -m.u, m.u);
  float ae = m.dir_s * (m.mes - m.zero_e) * m.pp;
  tension_elec(m, ae + (uq >= 0 ? HALF_PI : -HALF_PI), fabsf(uq));
  m.ang = m.mes - m.offset_cl;      // garde la position estimee a jour (pour revenir en boucle ouverte)
}

// ============================================================== pas a pas (J1 J2 J3)
AccelStepper st[3] = { AccelStepper(AccelStepper::DRIVER, STEP_PIN[0], DIR_PIN[0]),
                       AccelStepper(AccelStepper::DRIVER, STEP_PIN[1], DIR_PIN[1]),
                       AccelStepper(AccelStepper::DRIVER, STEP_PIN[2], DIR_PIN[2]) };
static float pas_par_deg(int i) { return 200.0f * MICROSTEP * RAPPORT_STEP[i] / 360.0f; }

// ============================================================== etat / consignes
char  mode = 'O';                 // 'O' boucle ouverte, 'C' boucle fermee
float vitesse_pct = 50;
float pince_pct = 100;            // au demarrage : pince OUVERTE A FOND (a faire a la main avant la mise sous tension)
float poignet_deg[2] = { 0, 0 };

static void appliquer_vitesse() {
  for (int i = 0; i < 3; i++) {
    st[i].setMaxSpeed(VMAX_STEP_DEG[i] * vitesse_pct / 100.0f * pas_par_deg(i));
    st[i].setAcceleration(AMAX_STEP_DEG[i] * pas_par_deg(i));
  }
  pince.vmax = max(5.0f, 60.0f * vitesse_pct / 100.0f);
  for (int k = 0; k < 2; k++) poignet[k].vmax = max(5.0f, 60.0f * vitesse_pct / 100.0f);
}
// angle moteur de la pince pour une ouverture pct (100 % = ouverte = 0 rad ; 0 % = fermee)
static float ang_pince(float pct) { return SENS_FERME * (100.0f - pct) / 100.0f * COURSE_PINCE_RAD; }
static float pct_pince(float ang) { return 100.0f - (ang * SENS_FERME) / COURSE_PINCE_RAD * 100.0f; }

static void consigne_pince(float pct) {
  pince_pct = constrain(pct, 0.0f, 100.0f);
  if (mode == 'C' && pince.cl_ok) pince.cible_cl = pince.offset_cl + ang_pince(pince_pct);
  else { pince.cible = ang_pince(pince_pct); pince.actif = true; }
}
static void consigne_poignet(int k, float deg) {              // k = 0 (J4) ou 1 (J5)
  poignet_deg[k] = constrain(deg, -LIM_POIGNET[k], LIM_POIGNET[k]);
  poignet[k].cible = SENS_POIGNET[k] * poignet_deg[k] * RAPPORT_POIGNET[k] * DEG_TO_RAD; poignet[k].actif = true;
}
static float deg_poignet(int k) { return poignet[k].ang / (SENS_POIGNET[k] * RAPPORT_POIGNET[k] * DEG_TO_RAD); }
static void consigne_joint(int j, float deg) {                // j = 1..5
  if (j >= 1 && j <= 3) {
    const float lim[3] = { 170, 110, 135 };
    deg = constrain(deg, -lim[j - 1], lim[j - 1]);
    st[j - 1].moveTo(lround(SENS_STEP[j - 1] * deg * pas_par_deg(j - 1)));
  } else if (j == 4 || j == 5) consigne_poignet(j - 4, deg);
}
static void stop_tout() {
  for (int i = 0; i < 3; i++) { st[i].setCurrentPosition(st[i].currentPosition()); }
  pince.actif = false; pince.v = 0;
  if (pince.cl_ok) pince.cible_cl = pince.mes;
  if (pince.pwm_ok) zero_phases(pince);
  for (int k = 0; k < 2; k++) {
    poignet[k].actif = false; poignet[k].v = 0; poignet[k].cible = poignet[k].ang;
    if (poignet[k].pwm_ok) zero_phases(poignet[k]);
  }
  Serial.println("M,STOP");
}
static void changer_mode(char m) {
  stop_tout();
  if (m == 'C') { mode = 'C'; if (!calibrer_pince()) Serial.println("M,Boucle fermee indisponible pour la pince"); }
  else { mode = 'O'; pince.cl_ok = false; pince.cible = pince.ang; }
  Serial.print("M,Mode "); Serial.println(mode == 'C' ? "BOUCLE FERMEE" : "BOUCLE OUVERTE");
  Serial.println("M,J1-J3 (pas a pas), J4 et J5 restent sans capteur");
}

static bool ok1 = false, ok2 = false, ok3 = false;
static void etat_pwm() {                    // renvoye aussi a chaque "?" : l'appli l'affiche a la connexion
  Serial.println(ok1 ? "M,Pince : PWM OK (D9 D10 P103)" : "M,Pince : ERREUR PWM");
  Serial.println(ok2 ? "M,Mini 2 (J5) : PWM OK (SDA SCL J3-9)" : "M,Mini 2 (J5) : ERREUR PWM");
  Serial.println(ok3 ? "M,Mini 3 (J4) : PWM OK (Pmod2-4 J3-10 Pmod2-7)" : "M,Mini 3 (J4) : ERREUR PWM");
}

// ============================================================== serie
static char ligne[48]; static uint8_t nl = 0;
static void traiter(char *l) {
  while (*l == ' ') l++;
  if (l[0] == '?') { Serial.println("PULPY_ARM v1"); etat_pwm(); return; }
  if (!strncmp(l, "MODE", 4)) { char *p = l + 4; while (*p == ' ') p++; changer_mode(*p == 'C' || *p == 'c' ? 'C' : 'O'); return; }
  if (!strncmp(l, "STOP", 4)) { stop_tout(); return; }
  if (!strncmp(l, "DIAG", 4)) {               // tensions fixes sur les 9 entrees : IN1 = 0,66 V, IN2 = 1,65 V, IN3 = 2,64 V
    stop_tout();
    Bldc *b[3] = { &pince, &poignet[1], &poignet[0] };
    const char *nom[3] = { "Pince (Mini 1)", "J5 (Mini 2)", "J4 (Mini 3)" };
    for (int k = 0; k < 3; k++) {
      Serial.print("M,"); Serial.print(nom[k]);
      if (b[k]->pwm_ok) { ecrire(*b[k], 0.2f, 0.5f, 0.8f); Serial.println(" : IN1 0,66 V  IN2 1,65 V  IN3 2,64 V (au multimetre, par rapport au GND)"); }
      else Serial.println(" : PWM non initialise");
    }
    Serial.println("M,DIAG actif : mesure sur les broches du Mini. STOP pour arreter.");
    return;
  }
  if (!strncmp(l, "ZERO", 4)) {
    for (int i = 0; i < 3; i++) st[i].setCurrentPosition(0);
    for (int k = 0; k < 2; k++) { poignet[k].ang = poignet[k].cible = 0; poignet_deg[k] = 0; }
    Serial.println("M,J1 a J5 remis a zero"); return;
  }
  if ((l[0] == 'J' || l[0] == 'j') && l[1] >= '1' && l[1] <= '5') { consigne_joint(l[1] - '0', atof(l + 2)); return; }
  if (l[0] == 'G' || l[0] == 'g') { consigne_pince(atof(l + 1)); return; }
  if (l[0] == 'V' || l[0] == 'v') { vitesse_pct = constrain(atof(l + 1), 10.0f, 100.0f); appliquer_vitesse(); return; }
  if (l[0] == 'U' || l[0] == 'u') { float u = constrain(atof(l + 1), 0.5f, 9.0f); pince.u = poignet[0].u = poignet[1].u = u; Serial.print("M,Tension BLDC "); Serial.println(u); return; }
}
static void lire_serie() {
  while (Serial.available() > 0) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { if (nl) { ligne[nl] = 0; traiter(ligne); nl = 0; } }
    else if (nl < sizeof(ligne) - 1) ligne[nl++] = c;
  }
}

static void envoyer_etat() {
  bool bouge = pince.actif || poignet[0].actif || poignet[1].actif;
  for (int i = 0; i < 3; i++) bouge |= st[i].distanceToGo() != 0;
  Serial.print("S,"); Serial.print(mode);
  for (int i = 0; i < 3; i++) { Serial.print(','); Serial.print(SENS_STEP[i] * st[i].currentPosition() / pas_par_deg(i), 1); }
  Serial.print(','); Serial.print(deg_poignet(0), 1);
  Serial.print(','); Serial.print(deg_poignet(1), 1);
  Serial.print(','); Serial.print(constrain(pct_pince(pince.ang), 0.0f, 100.0f), 0);
  Serial.print(','); Serial.print(bouge ? 1 : 0);
  Serial.print(','); Serial.print(pince.cl_ok ? 1 : 0);
  Serial.print(",0");
  Serial.println();
}

#if AVEC_TACTILE
static void envoyer_tactile() {
  sAdcDatas_t d = tactile.getDatas();          // ~5-10 ms (Modbus) : seulement quand rien ne tourne en boucle ouverte
  if (d.result != 0) return;
  Serial.print("T");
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
  pince.ang = ang_pince(pince_pct);                                      // pince supposee ouverte a fond
  appliquer_vitesse();
  as_init();
#if AVEC_TACTILE
  Serial1.begin(115200);
  tactile_ok = tactile.begin(32) != -1;
  if (tactile_ok) tactile.setSampleRate(eSampleRate20Hz);
#endif
  Serial.println("PULPY_ARM v1");
  etat_pwm();
  delay(20); float a_test;
  Serial.println(as5048(a_test) ? "M,AS5048A pince OK" : "M,AS5048A pince absent (PWM sur A1 ?)");
#if AVEC_TACTILE
  Serial.println(tactile_ok ? "M,Capteur tactile OK" : "M,Capteur tactile absent");
#endif
  digitalWrite(LED2, (ok1 && ok2 && ok3) ? LOW : HIGH);                  // LED2 allumee = une sortie PWM refusee
}

void loop() {
  static unsigned long t_bldc = micros(), t_etat = 0, t_tac = 0;
  lire_serie();
  for (int i = 0; i < 3; i++) st[i].run();
  digitalWrite(LED1, (millis() / 250) & 1);                               // LED1 clignote = le programme tourne                               // non bloquant

  unsigned long now = micros();
  if (now - t_bldc >= 50) {
    float dt = (now - t_bldc) * 1e-6f; t_bldc = now;
    if (mode == 'C' && pince.cl_ok) bldc_ferme(pince, dt); else bldc_ouvert(pince, dt);
    bldc_ouvert(poignet[0], dt);
    bldc_ouvert(poignet[1], dt);
  }
  unsigned long ms = millis();
  if (ms - t_etat >= 50) { t_etat = ms; envoyer_etat(); }
#if AVEC_TACTILE
  bool calme = !pince.actif && !poignet[0].actif && !poignet[1].actif && st[0].distanceToGo() == 0 && st[1].distanceToGo() == 0 && st[2].distanceToGo() == 0
               && !(mode == 'C' && pince.cl_ok && fabsf(pince.cible_cl - pince.mes) > 0.08f);   // pince arrivee
  if (tactile_ok && calme && ms - t_tac >= 100) { t_tac = ms; envoyer_tactile(); }
#endif
}
