/*
  PULPY - test PWM du Mini 3 SEUL (J4, moteur 2805), sans les autres moteurs dans le code.
  Brochage identique au firmware complet : IN1 = Pmod2 broche 4 (P102, n°32), IN2 = J3-10 (P212, n°42), IN3 = Pmod2 broche 7 (P205, n°33).
  EN du Mini sur 3,3 V. Moniteur serie 115200 (micro-USB).

  Au demarrage : tensions fixes 5 s  ->  IN1 ~0,66 V   IN2 ~1,65 V   IN3 ~2,64 V  (multimetre, GND du Mini)
  Ensuite : le moteur tourne lentement, 2 tours dans un sens puis dans l autre (avant reducteur), en boucle.
  Commandes : 'f' = tensions fixes, 't' = rotation.
*/
#include "pwm.h"

const int PINS[3] = { 32, 42, 33 };
const float V_ALIM = 12.0f, TENSION = 4.0f, PP = 7;         // 2805 : 7 paires de poles (12N14P)
PwmOut *ph[3];
bool ok[3];
char mode = 'f';
unsigned long t0;

void duty(int i, float d) { if (ok[i]) ph[i]->pulse_perc(constrain(d, 0.0f, 1.0f) * 100.0f); }

void setup() {
  Serial.begin(115200);
  pinMode(LED1, OUTPUT); pinMode(LED2, OUTPUT); digitalWrite(LED2, LOW);
  delay(1500);
  Serial.println("Test PWM Mini 3 (J4)");
  for (int i = 0; i < 3; i++) {
    ph[i] = new PwmOut(PINS[i]);
    ok[i] = ph[i]->begin(25000.0f, 0.0f);
    Serial.print("Broche n°"); Serial.print(PINS[i]); Serial.println(ok[i] ? " : PWM OK" : " : PWM REFUSE");
    if (!ok[i]) digitalWrite(LED2, HIGH);
  }
  duty(0, 0.2f); duty(1, 0.5f); duty(2, 0.8f);
  Serial.println("Tensions fixes : IN1 0,66 V  IN2 1,65 V  IN3 2,64 V. Rotation dans 5 s.");
  t0 = millis();
}

void loop() {
  digitalWrite(LED1, (millis() / 250) & 1);
  if (Serial.available()) { char c = Serial.read(); if (c == 'f' || c == 't') { mode = c; Serial.println(c == 'f' ? "Tensions fixes" : "Rotation"); duty(0, 0.2f); duty(1, 0.5f); duty(2, 0.8f); } }
  if (mode == 'f' && millis() - t0 > 5000 && t0) { mode = 't'; Serial.println("Rotation"); t0 = 0; }
  if (mode != 't') return;
  static float ang = 0, sens = 1; static unsigned long tp = micros();
  unsigned long now = micros(); float dt = (now - tp) * 1e-6f; if (dt < 0.0002f) return; tp = now;
  ang += sens * 6.0f * dt;                                   // 6 rad/s mecanique
  if (fabsf(ang) > 2 * TWO_PI) sens = -sens;
  float ae = ang * PP, a = TENSION * sinf(ae), b = TENSION * sinf(ae - TWO_PI / 3), c = TENSION * sinf(ae + TWO_PI / 3);
  float ce = V_ALIM / 2 - (max(a, max(b, c)) + min(a, min(b, c))) / 2;
  duty(0, (a + ce) / V_ALIM); duty(1, (b + ce) / V_ALIM); duty(2, (c + ce) / V_ALIM);
}
