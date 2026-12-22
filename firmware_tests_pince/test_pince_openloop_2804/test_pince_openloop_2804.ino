/*
  Test pince - moteur 2804 en BOUCLE OUVERTE (SimpleFOC) - Renesas FPB-RA6T3 (core Arduino Renesas)
  PULPY - github.com/Nacros115/bras-articule-bldc

  - Demarre tout seul des la mise sous tension : aucune commande, aucune attente du port serie.
  - Aucun appel bloquant dans loop() : machine a etats basee sur millis(), motor.move() appele en continu.
  - Cycle sans fin :
      LENT   : fermeture -> pause -> ouverture -> pause
      RAPIDE : fermeture -> pause -> ouverture -> pause
  - Le couple vient de la tension appliquee (TENSION_LENT / TENSION_RAPIDE) : en boucle ouverte il n'y a
    pas de mesure, c'est la tension qui fixe le courant (I ~ U / R_phase).

  Mecanique : vis M4 (pas 0,7 mm), course du chariot ~8,9 mm -> ~12,7 tours moteur de bout en bout.
  Le test ne fait que TOURS_COURSE tours (< course totale) : demarrer avec la pince A MI-OUVERTURE.

  Bibliotheque : Simple FOC (Arduino Library Manager), version >= 2.3.4 (support Renesas RA / GPT).
*/
#include <SimpleFOC.h>

// ---------------- Brochage (connecteur Arduino de la FPB-RA6T3) ----------------
// 3 sorties PWM materielles (timers GPT) + EN du driver (DRV8313 / SimpleFOC Mini...).
// Si ton core FPB-RA6T3 mappe autrement les GPT, change seulement ces 4 lignes.
#define PIN_PWM_A   9
#define PIN_PWM_B   10
#define PIN_PWM_C   11
#define PIN_EN      8

// ---------------- Moteur 2804 (12N14P) ----------------
#define POLE_PAIRS        7
#define V_ALIM            12.0f    // tension d'alimentation du driver (V)

// ---------------- Reglages du test ----------------
#define TOURS_COURSE      10.0f    // tours moteur par fermeture / ouverture (course max ~12,7)
#define VITESSE_LENT      12.0f    // rad/s  (~1,9 tr/s -> ~5 s pour la course)
#define VITESSE_RAPIDE    30.0f    // rad/s  (~4,8 tr/s -> ~2 s pour la course)
#define TENSION_LENT      4.0f     // V appliques en lent   (couple)
#define TENSION_RAPIDE    5.0f     // V appliques en rapide (un peu plus : le couple chute avec la vitesse)
#define ACCEL             60.0f    // rad/s^2 : rampe de vitesse (evite le decrochage au demarrage)
#define PAUSE_MS          800      // pause entre deux mouvements (moteur maintenu)
#define DEBUG_SERIE       0        // 1 = affiche l'etat toutes les 500 ms (jamais bloquant)

BLDCMotor motor = BLDCMotor(POLE_PAIRS);
BLDCDriver3PWM driver = BLDCDriver3PWM(PIN_PWM_A, PIN_PWM_B, PIN_PWM_C, PIN_EN);

enum Etape { FERME, PAUSE1, OUVRE, PAUSE2 };
Etape etape = FERME;
bool rapide = false;                 // false = cycle lent, true = cycle rapide
float angle_depart = 0.0f;           // angle (rad) au debut du mouvement en cours
float consigne = 0.0f;               // vitesse rampee envoyee au moteur
unsigned long t_pause = 0, t_rampe = 0, t_debug = 0;

static float vitesse_cible() {
  float v = rapide ? VITESSE_RAPIDE : VITESSE_LENT;
  if (etape == FERME) return  v;     // sens fermeture (inverser le signe si la pince s'ouvre)
  if (etape == OUVRE) return -v;
  return 0.0f;
}

static void appliquer_tension() {
  motor.voltage_limit = rapide ? TENSION_RAPIDE : TENSION_LENT;
}

void setup() {
#if DEBUG_SERIE
  Serial.begin(115200);              // pas de while(!Serial) : on n'attend jamais le PC
#endif
  driver.voltage_power_supply = V_ALIM;
  driver.voltage_limit = V_ALIM;
  driver.pwm_frequency = 25000;
  driver.init();
  motor.linkDriver(&driver);

  motor.controller = MotionControlType::velocity_openloop;
  motor.voltage_limit = TENSION_LENT;
  motor.velocity_limit = 50.0f;
  motor.init();                      // pas d'initFOC() : pas de capteur en boucle ouverte

  angle_depart = motor.shaft_angle;
  t_rampe = millis();
}

void loop() {
  unsigned long now = millis();

  // ---- rampe de vitesse (non bloquante) ----
  float dt = (now - t_rampe) * 1e-3f;
  t_rampe = now;
  float cible = vitesse_cible();
  float pas = ACCEL * dt;
  if (consigne < cible) consigne = min(consigne + pas, cible);
  else if (consigne > cible) consigne = max(consigne - pas, cible);

  // ---- machine a etats ----
  float parcouru = fabs(motor.shaft_angle - angle_depart) / _2PI;   // tours effectues
  switch (etape) {
    case FERME:
    case OUVRE:
      // on commence a freiner avant la fin : distance de freinage = v^2 / (2a)
      if (parcouru * _2PI >= TOURS_COURSE * _2PI - (consigne * consigne) / (2.0f * ACCEL)) {
        // passe a la pause ; la rampe ramene la vitesse a zero
        etape = (etape == FERME) ? PAUSE1 : PAUSE2;
        t_pause = now;
      }
      break;
    case PAUSE1:
    case PAUSE2:
      if (fabs(consigne) < 0.01f && now - t_pause >= PAUSE_MS) {
        if (etape == PAUSE1) {
          etape = OUVRE;
        } else {
          etape = FERME;
          rapide = !rapide;          // alterne cycle lent / cycle rapide
          appliquer_tension();
        }
        angle_depart = motor.shaft_angle;
      }
      break;
  }

  // ---- commande moteur : appelee a chaque tour de loop ----
  motor.move(consigne);

#if DEBUG_SERIE
  if (now - t_debug >= 500) {
    t_debug = now;
    if (Serial) {                    // n'ecrit que si un terminal est ouvert
      Serial.print(rapide ? "RAPIDE " : "LENT   ");
      Serial.print(etape == FERME ? "ferme " : etape == OUVRE ? "ouvre " : "pause ");
      Serial.print("v="); Serial.print(consigne, 1);
      Serial.print(" tours="); Serial.println(parcouru, 2);
    }
  }
#endif
}
