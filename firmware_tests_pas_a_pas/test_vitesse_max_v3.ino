/*
 * test_vitesse_max_v2.ino - VITESSE MAX par paliers (base : le test automatique qui marche)
 * Arduino UNO + CNC Shield V3 (A4988 ou TMC2209 BTT en STEP/DIR)
 * Allers-retours de 5 tours a 1, 2, 3 ... 12 tr/s sur X, Y puis Z a chaque palier. Note le dernier palier qui tourne.
 * Moniteur serie 115200 pour suivre ce qui se passe.
 *
 * AVANT DE METTRE SOUS TENSION :
 *  - drivers : broche EN du module dans le coin "EN" du shield (verifier 2 fois)
 *  - cavaliers sous l'axe : A4988 = M0+M1+M2 (1/16) ; TMC2209 = M0+M1 seulement (1/16)
 *  - Vref : A4988 (R100) ~0,64 V ; TMC2209 BTT ~1,1 V (pancake) / ~1,4 V (moteur epaule)
 *  - ordre : USB d'abord + televerser, PUIS l'alimentation moteur 12-24 V
 *  - ne JAMAIS brancher/debrancher un driver ou un moteur sous tension
 */

const int stepPin[3] = {2, 3, 4};   // X, Y, Z
const int dirPin[3]  = {5, 6, 7};
const int enPin = 8;                // LOW = drivers actifs
const int ledPin = 13;              // LED de la carte : clignote pendant le mouvement

// ---- REGLAGES ----
const float MICROSTEP = 16;    // 1/16 (voir cavaliers ci-dessus) ; aucun cavalier A4988 = 1, TMC2209 = 8
const float TOURS     = 5;     // tours moteur par mouvement
float       VMAX      = 1.0;   // tr/s moteur : augmente a chaque palier
const float ACC       = 4.0;   // tr/s^2 (rampe)
const float PALIERS[] = {1, 2, 3, 4, 5, 6, 7, 8, 10, 12};
const int   N_PALIERS = sizeof(PALIERS) / sizeof(PALIERS[0]);
// -------------------

const float STEPS_PER_REV = 200.0 * MICROSTEP;

void moveTurns(int axis, float turns) {
  long steps = (long)(fabs(turns) * STEPS_PER_REV);
  digitalWrite(dirPin[axis], turns > 0 ? HIGH : LOW);
  delayMicroseconds(50);

  float vMax = VMAX * STEPS_PER_REV;
  float a    = ACC  * STEPS_PER_REV;
  float vMin = 0.05 * STEPS_PER_REV;
  long accelSteps = (long)((vMax * vMax - vMin * vMin) / (2.0 * a));
  if (accelSteps > steps / 2) accelSteps = steps / 2;

  unsigned long period = (unsigned long)(1000000.0 / vMin);
  for (long i = 0; i < steps; i++) {
    if ((i % 32) == 0) {                 // recalcul tous les 32 pas : l'UNO peut aller plus vite
      long rem = steps - i;
      float v;
      if (i < accelSteps)         v = sqrt(vMin * vMin + 2.0 * a * i);
      else if (rem <= accelSteps) v = sqrt(vMin * vMin + 2.0 * a * rem);
      else                        v = vMax;
      if (v > vMax) v = vMax;
      period = (unsigned long)(1000000.0 / v);
      if (period < 20) period = 20;
    }
    digitalWrite(stepPin[axis], HIGH);
    delayMicroseconds(3);
    digitalWrite(stepPin[axis], LOW);
    delayMicroseconds(period > 3 ? period - 3 : 1);

    if ((i % 400) == 0) digitalWrite(ledPin, !digitalRead(ledPin));
  }
  digitalWrite(ledPin, LOW);
}

void setup() {
  Serial.begin(115200);
  for (int i = 0; i < 3; i++) {
    pinMode(stepPin[i], OUTPUT);
    pinMode(dirPin[i], OUTPUT);
  }
  pinMode(enPin, OUTPUT);
  pinMode(ledPin, OUTPUT);
  digitalWrite(enPin, LOW);          // active les drivers (EN doit mesurer 0 V)
  Serial.println(F("Test vitesse max : paliers 1 a 12 tr/s, axes X, Y, Z"));
  delay(1000);
}

void loop() {
  for (int k = 0; k < N_PALIERS; k++) {
    VMAX = PALIERS[k];
    for (int axis = 0; axis < 3; axis++) {          // X, Y puis Z : marche quel que soit le support utilise
      Serial.print(F("Axe ")); Serial.print("XYZ"[axis]);
      Serial.print(F(" palier ")); Serial.print(VMAX); Serial.print(F(" tr/s moteur -> sortie 25:1 = "));
      Serial.print(VMAX * 60.0 / 25.0); Serial.println(F(" tr/min"));
      moveTurns(axis, TOURS);
      delay(300);
      moveTurns(axis, -TOURS);
      delay(500);
    }
  }
  Serial.println(F("--- fin des paliers, on recommence ---"));
  delay(2000);
}
