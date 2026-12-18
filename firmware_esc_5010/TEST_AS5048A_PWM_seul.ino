/*
 * TEST_AS5048A_PWM_seul.ino
 * Test du capteur AS5048A en sortie PWM, SANS moteur ni driver.
 * STM32G071, signal PWM du capteur sur PB8.
 *
 * Moniteur serie 115200. Tourne l'aimant (ou la cloche) a la main.
 *
 * Attendu avec un AS5048A qui marche :
 *   fronts/100ms ~ 200   (PWM ~1 kHz -> 2 fronts par periode)
 *   periode ~ 1000 us
 *   haut entre ~4 et ~1000 us selon l'angle, angle 0..360 deg qui suit la rotation
 */

#define PIN_PWM     PB8
#define DebugSerial Serial     // adapte si ton port de debug est un autre

void setup() {
  DebugSerial.begin(115200);
  delay(1500);
  pinMode(PIN_PWM, INPUT);   // essaie INPUT_PULLDOWN si "niveau" flotte
  DebugSerial.println(F("\n=== TEST AS5048A PWM SEUL (PB8) ==="));
}

void loop() {
  // 1) nombre de fronts en 100 ms
  uint32_t edges = 0;
  int last = digitalRead(PIN_PWM);
  uint32_t t0 = micros();
  while (micros() - t0 < 100000) {
    int v = digitalRead(PIN_PWM);
    if (v != last) { edges++; last = v; }
  }

  // 2) durees haut / bas (timeout 5 ms -> 0 si pas de signal)
  uint32_t hi = pulseIn(PIN_PWM, HIGH, 5000);
  uint32_t lo = pulseIn(PIN_PWM, LOW,  5000);
  uint32_t per = hi + lo;

  DebugSerial.print(F("niveau "));        DebugSerial.print(last);
  DebugSerial.print(F("  fronts/100ms ")); DebugSerial.print(edges);
  DebugSerial.print(F("  haut "));        DebugSerial.print(hi);
  DebugSerial.print(F(" us  bas "));      DebugSerial.print(lo);
  DebugSerial.print(F(" us  periode "));  DebugSerial.print(per);
  DebugSerial.print(F(" us"));

  // 3) angle calcule selon la datasheet AS5048A :
  //    periode = 4119 horloges : 12 entete + 4096 donnees + 11 fin
  if (hi && lo) {
    float clk   = (float)per / 4119.0f;               // duree d'une horloge
    float count = (float)hi / clk - 12.0f;             // 0..4095
    if (count < 0) count = 0;
    if (count > 4095) count = 4095;
    DebugSerial.print(F("  angle "));
    DebugSerial.print(count * 360.0f / 4096.0f, 1);
    DebugSerial.print(F(" deg"));
  } else {
    DebugSerial.print(F("  -> PAS DE SIGNAL"));
  }
  DebugSerial.println();
  delay(150);
}
