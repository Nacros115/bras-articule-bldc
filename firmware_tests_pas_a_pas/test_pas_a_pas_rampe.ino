/*
 * test_pas_a_pas_rampe.ino  -  Arduino UNO + CNC Shield V3 (A4988 / DRV8825 / TMC2209 en STEP/DIR)
 * Teste UN axe a la fois, AVEC RAMPE d'acceleration (un pas a pas qui demarre d'un coup decroche).
 *
 * Bibliotheque : AccelStepper (Mike McCauley) -> Gestionnaire de bibliotheques.
 *
 * Commandes serie (115200, "Nouvelle ligne") :
 *   v<tr/s>   vitesse max cote MOTEUR en tours/s      ex : v1   v0.5   v3
 *   a<tr/s2>  acceleration en tours/s^2                ex : a2
 *   g<tours>  aller de N tours moteur (signe = sens)   ex : g10   g-10
 *   x / y / z choisir l'axe     s  stop      e / d  active / coupe le driver
 */
#include <AccelStepper.h>

// --- CNC Shield V3 ---
const int stepPin[3] = {2, 3, 4};    // X, Y, Z
const int dirPin[3]  = {5, 6, 7};
const int enPin = 8;                 // LOW = drivers actifs

// --- MICRO-PAS regle par les cavaliers MS1/MS2/MS3 sous le driver ---
//   aucun cavalier = 1 (pas entier) ; A4988 : 3 cavaliers = 16 ; DRV8825 : 3 cavaliers = 32
const float MICROSTEP = 16;
const float STEPS_PER_REV = 200.0 * MICROSTEP;      // moteur 1,8 deg

AccelStepper m[3] = {
  AccelStepper(AccelStepper::DRIVER, 2, 5),
  AccelStepper(AccelStepper::DRIVER, 3, 6),
  AccelStepper(AccelStepper::DRIVER, 4, 7)};

int ax = 0;                 // axe courant (0 = X)
float vmax = 1.0;           // tr/s moteur (1 tr/s = 60 tr/min ; sortie 25:1 -> 2,4 tr/min)
float acc  = 2.0;           // tr/s^2

void apply() {
  for (int i = 0; i < 3; i++) {
    m[i].setMaxSpeed(vmax * STEPS_PER_REV);
    m[i].setAcceleration(acc * STEPS_PER_REV);
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(enPin, OUTPUT);
  digitalWrite(enPin, LOW);
  for (int i = 0; i < 3; i++) m[i].setMinPulseWidth(3);   // DRV8825 : >= 1,9 us
  apply();
  Serial.println(F("Test pas a pas avec rampe. Commandes : v a g x y z s e d"));
  Serial.println(F("Exemple : x  v1  a2  g10"));
}

void loop() {
  for (int i = 0; i < 3; i++) m[i].run();

  if (Serial.available()) {
    char c = Serial.read();
    float val = Serial.parseFloat();
    switch (c) {
      case 'v': vmax = val; apply(); Serial.print(F("vmax = ")); Serial.print(vmax); Serial.println(F(" tr/s")); break;
      case 'a': acc = val;  apply(); Serial.print(F("acc = "));  Serial.print(acc);  Serial.println(F(" tr/s2")); break;
      case 'g': m[ax].move((long)(val * STEPS_PER_REV));
                Serial.print(F("axe ")); Serial.print("XYZ"[ax]); Serial.print(F(" : ")); Serial.print(val); Serial.println(F(" tours")); break;
      case 'x': ax = 0; Serial.println(F("axe X")); break;
      case 'y': ax = 1; Serial.println(F("axe Y")); break;
      case 'z': ax = 2; Serial.println(F("axe Z")); break;
      case 's': m[ax].stop(); Serial.println(F("stop (avec rampe)")); break;
      case 'e': digitalWrite(enPin, LOW);  Serial.println(F("drivers ON")); break;
      case 'd': digitalWrite(enPin, HIGH); Serial.println(F("drivers OFF")); break;
    }
  }
}
