/*
  Pince 2804 - BOUCLE OUVERTE "maison" (SANS SimpleFOC) - Renesas FPB-RA6T3 + SimpleFOC Mini v2 (DRV8316)
  PULPY - github.com/Nacros115/bras-articule-bldc

  Tout est fait a la main : sinus 3 phases (table precalculee), modulation centree (type SVPWM),
  rampe d'acceleration, PWM materiel GPT via PwmOut (la seule partie "Arduino" utilisee).

  Cablage : IN1 -> D9 (GPT3A)   IN2 -> D10 (GPT4B)   IN3 -> D6 (GPT2A)   EN -> D8 (toujours HAUT)

  Moniteur serie 115200 (reaction immediate, aucune attente) :
    F : FERME la pince en entier (COURSE_TOURS)   O : OUVRE la pince en entier
    H : chariot monte d'un cran (TOURS_PAR_ORDRE)  B : descend d'un cran
    (chariot qui MONTE = la pince se FERME ; si c'est l'inverse : SENS_FERME a -1)
    S : stop                                  R / L : rapide / lent
    + / - : tension +/- 0,25 V               ? : etat
  Au repos : 3 phases a 0 % -> 0 A, EN reste haut (le DRV8316 ne s'endort jamais).
*/
#include "pwm.h"

// ---------------- broches ----------------
#define PIN_IN1 9
#define PIN_IN2 10
#define PIN_IN3 6
#define PIN_EN  8

// ---------------- moteur / alim ----------------
#define POLE_PAIRS      11
#define V_ALIM          12.0f
#define PWM_FREQ_HZ     25000.0f

// ---------------- reglages ----------------
#define TENSION_DEPART  9.0f     // V (amplitude phase) -> couple
#define TENSION_MAX     9.0f
#define VITESSE_RAPIDE  40.0f    // rad/s moteur (~6,4 tr/s)
#define VITESSE_LENTE   10.0f    // rad/s moteur (~1,6 tr/s)
#define V_DEPART        3.0f     // rad/s : vitesse de depart de la rampe
#define ACCEL           150.0f   // rad/s^2
#define TOURS_PAR_ORDRE 4.0f     // vis M3 (pas 0,5) -> 2 mm de chariot
#define COURSE_TOURS    16.5f    // course complete : 8,9 mm / 0,5 = 17,8 tours, on garde 1,3 tour de marge
#define SENS_FERME      1.0f     // -1 si F ouvre au lieu de fermer
#define PERIODE_US      50       // mise a jour des phases toutes les 50 us (20 kHz)

// ---------------- table de sinus (1024 points sur un tour electrique) ----------------
#define N_SIN 1024
static float tsin[N_SIN];

static PwmOut pwmA(PIN_IN1), pwmB(PIN_IN2), pwmC(PIN_IN3);

float tension = TENSION_DEPART;
float v_max = VITESSE_RAPIDE;
float angle = 0.0f;        // angle mecanique courant (rad)
float cible = 0.0f;        // angle mecanique cible (rad)
float v = 0.0f;            // vitesse courante signee (rad/s)
bool  actif = false;
unsigned long t_prec = 0;

// ---- ecrit les 3 rapports cycliques (0..1) ----
static inline void ecrire(float da, float db, float dc) {
  pwmA.pulse_perc(da * 100.0f);
  pwmB.pulse_perc(db * 100.0f);
  pwmC.pulse_perc(dc * 100.0f);
}

static inline void phases_a_zero() { ecrire(0.0f, 0.0f, 0.0f); }

// ---- sinus 3 phases + centrage (equivalent SVPWM : +15 % de tension utile) ----
static void appliquer(float ang_meca, float u) {
  float ae = ang_meca * POLE_PAIRS * (N_SIN / TWO_PI);      // angle electrique en index de table
  long i = (long)ae;
  i %= N_SIN; if (i < 0) i += N_SIN;
  float a = u * tsin[i];
  float b = u * tsin[(i + N_SIN - N_SIN / 3) % N_SIN];       // -120 deg
  float c = u * tsin[(i + N_SIN / 3) % N_SIN];               // +120 deg
  float mx = max(a, max(b, c)), mn = min(a, min(b, c));
  float centre = V_ALIM / 2.0f - (mx + mn) / 2.0f;           // centre les 3 phases autour de Valim/2
  float k = 1.0f / V_ALIM;
  ecrire(constrain((a + centre) * k, 0.0f, 1.0f),
         constrain((b + centre) * k, 0.0f, 1.0f),
         constrain((c + centre) * k, 0.0f, 1.0f));
}

static void etat() {
  Serial.print("tension="); Serial.print(tension, 2);
  Serial.print(" V  vmax="); Serial.print(v_max, 0);
  Serial.print(" rad/s  position="); Serial.print(angle / TWO_PI, 2);
  Serial.println(" tours");
}

static void ordre(float delta) {
  cible = angle + delta;                // repart de la position actuelle
  if (!actif) { v = 0.0f; actif = true; }
}

static void lire_serie() {
  while (Serial.available() > 0) {
    char ch = Serial.read();
    switch (ch) {
      case 'F': case 'f': ordre( SENS_FERME * COURSE_TOURS * TWO_PI); Serial.println("-> FERME (course complete)"); break;
      case 'O': case 'o': ordre(-SENS_FERME * COURSE_TOURS * TWO_PI); Serial.println("-> OUVRE (course complete)"); break;
      case 'H': case 'h': ordre( TOURS_PAR_ORDRE * TWO_PI); Serial.println("-> HAUT"); break;
      case 'B': case 'b': ordre(-TOURS_PAR_ORDRE * TWO_PI); Serial.println("-> BAS");  break;
      case 'S': case 's': actif = false; v = 0; cible = angle; phases_a_zero(); Serial.println("STOP"); break;
      case 'R': case 'r': v_max = VITESSE_RAPIDE; etat(); break;
      case 'L': case 'l': v_max = VITESSE_LENTE;  etat(); break;
      case '+': tension = min(tension + 0.25f, TENSION_MAX); etat(); break;
      case '-': tension = max(tension - 0.25f, 0.5f);        etat(); break;
      case '?': etat(); break;
      default: break;
    }
  }
}

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < N_SIN; i++) tsin[i] = sinf(TWO_PI * i / N_SIN);

  pinMode(PIN_EN, OUTPUT);
  digitalWrite(PIN_EN, HIGH);           // DRV8316 reveille en permanence

  bool ok = pwmA.begin(PWM_FREQ_HZ, 0.0f) & pwmB.begin(PWM_FREQ_HZ, 0.0f) & pwmC.begin(PWM_FREQ_HZ, 0.0f);
  phases_a_zero();
  Serial.println(ok ? "PWM OK (D9 D10 D6)" : "ERREUR : init PWM");
  Serial.println("Pince 2804 maison prete. F/O = fermer/ouvrir tout, H/B = un cran, S = stop, R/L = rapide/lent, +/- = tension, ? = etat");
  etat();
  t_prec = micros();
}

void loop() {
  lire_serie();

  unsigned long now = micros();
  if (now - t_prec < PERIODE_US) return;
  float dt = (now - t_prec) * 1e-6f;
  t_prec = now;
  if (!actif) return;

  // ---- rampe trapezoidale : accelere, vitesse max, freine pile sur la cible ----
  float reste = cible - angle;
  float sens = (reste >= 0.0f) ? 1.0f : -1.0f;
  float v_frein = sqrtf(2.0f * ACCEL * fabsf(reste));        // vitesse max pour pouvoir s'arreter a temps
  float v_voulue = sens * min(v_max, max(v_frein, V_DEPART));
  if (v * sens < 0.0f) v = 0.0f;                              // inversion de sens : on repart de 0
  if (fabsf(v) < V_DEPART) v = sens * V_DEPART;               // demarrage franc
  if (v < v_voulue) v = min(v + ACCEL * dt, v_voulue);
  else              v = max(v - ACCEL * dt, v_voulue);

  float pas = v * dt;
  if (fabsf(pas) >= fabsf(reste)) {                          // arrive
    angle = cible;
    appliquer(angle, tension);
    actif = false; v = 0.0f;
    phases_a_zero();                                          // 0 A au repos
    Serial.print("arrive  "); etat();
    return;
  }
  angle += pas;
  appliquer(angle, tension);
}
