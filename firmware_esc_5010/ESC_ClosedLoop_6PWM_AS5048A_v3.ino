/*
 * ESC_ClosedLoop_6PWM_AS5048A_v3.ino
 * STM32G071 + DRV8300 + FlyCat 5010 750KV + AS5048A (sortie PWM)  -- SimpleFOC
 *
 * PROCEDURE (une seule fois) :
 *   1. CALIB_DONE = 0, reducteur DESACCOUPLE (solaire sorti de l'hexagone).
 *      Ne touche ni au moteur, ni au support capteur, ni a l'aimant.
 *   2. Flashe, ouvre le moniteur serie : il affiche
 *        FOC OK  zea = X.XXXX  dir = CW/CCW
 *   3. Recopie ZEA_CALIB et DIR_CALIB ci-dessous, passe CALIB_DONE a 1.
 *   4. Remonte le reducteur, reflashe : plus de mouvement d'alignement.
 *
 * Mettre SENSOR_TEST a 1 pour verifier le capteur 10 s au demarrage.
 *
 * Commandes serie (115200) :
 *   T<val>   consigne vitesse en rad/s cote moteur   ex : T20   T-20   T0
 *   E        active le driver       D   desactive le driver
 *   L<val>   limite de courant (A)  ex : L7
 *   P<val> / I<val>   gains PI vitesse
 */

#include <SimpleFOC.h>

// ============================== CALIBRATION ==============================
#define CALIB_DONE   0                  // 0 = alignement auto, 1 = valeurs ci-dessous
#define ZEA_CALIB    0.0000f            // zero_electric_angle lu a la calibration
#define DIR_CALIB    Direction::CW      // ou Direction::CCW
#define SENSOR_TEST  1                  // 1 = test capteur 10 s au boot
#define OPEN_LOOP    0                  // 1 = tourne SANS capteur (test moteur/driver/reducteur)
#define OPEN_LOOP_V  1.0f               // tension en boucle ouverte (max 1.5 V !)

// ============================== BROCHES ==================================
// !!! REMETS ICI TES BROCHES si elles different (celles de ton ancien sketch) !!!
#define PIN_AH   PA8      // TIM1_CH1
#define PIN_AL   PA7      // TIM1_CH1N
#define PIN_BH   PA9      // TIM1_CH2
#define PIN_BL   PB0      // TIM1_CH2N
#define PIN_CH   PA10     // TIM1_CH3
#define PIN_CL   PB1      // TIM1_CH3N
#define PIN_EN   NOT_SET  // DRV8300 : pas de broche enable -> NOT_SET
#define PIN_AS5048_PWM  PB8

// Port serie de debug (adapte si besoin : Serial, Serial1, Serial2...)
#define DebugSerial Serial

// ============================== MOTEUR ===================================
#define POLE_PAIRS        7
#define PHASE_RESISTANCE  0.06f    // ohm (phase-phase/2 selon ta mesure)
#define KV_RATING         750.0f
#define SUPPLY_VOLTAGE    26.0f
#define VOLTAGE_LIMIT     10.0f    // V max appliques au moteur
#define CURRENT_LIMIT     10.0f    // A estimes (~0.13 N.m moteur) - surveille la chauffe
#define ALIGN_VOLTAGE     0.8f     // NE PAS depasser 1 V (R = 0.06 ohm !)
#define VEL_P             0.10f
#define VEL_I             2.0f
#define VEL_LPF_TF        0.02f
#define VELOCITY_LIMIT    200.0f   // rad/s cote moteur
#define PWM_FREQ          20000
#define DEAD_ZONE         0.002f

// AS5048A PWM (~1 kHz) : longueur d'impulsion min/max en us
// Valeurs SimpleFOC standard. Le test capteur affiche le min/max reels :
// recopie-les ici si ca differe.
#define AS5048_MIN_US     4
#define AS5048_MAX_US     904

// ============================== OBJETS ===================================
BLDCMotor        motor  = BLDCMotor(POLE_PAIRS, PHASE_RESISTANCE, KV_RATING);
BLDCDriver6PWM   driver = BLDCDriver6PWM(PIN_AH, PIN_AL, PIN_BH, PIN_BL, PIN_CH, PIN_CL, PIN_EN);
MagneticSensorPWM sensor = MagneticSensorPWM(PIN_AS5048_PWM, AS5048_MIN_US, AS5048_MAX_US);
Commander        command = Commander(DebugSerial);

void doPWM() { sensor.handlePWM(); }

bool foc_ok = false;

// ---------- commandes ----------
void onTarget(char* cmd) { command.scalar(&motor.target, cmd); }
void onEnable(char*)     { if (foc_ok) { motor.enable(); DebugSerial.println(F("Driver ON")); }
                           else DebugSerial.println(F("FOC non initialise : driver bloque")); }
void onDisable(char*)    { motor.target = 0; motor.disable(); DebugSerial.println(F("Driver OFF")); }
void onLimit(char* cmd)  { command.scalar(&motor.current_limit, cmd);
                           motor.PID_velocity.limit = motor.current_limit; }
void onP(char* cmd)      { command.scalar(&motor.PID_velocity.P, cmd); }
void onI(char* cmd)      { command.scalar(&motor.PID_velocity.I, cmd); }

// ---------- test capteur ----------
// 1) test BRUT de la broche (sans SimpleFOC) : fronts + pulseIn
// 2) test SimpleFOC (interruption) avec min/max vus
void sensorTest() {
  DebugSerial.println(F("TEST CAPTEUR 10 s : tourne le moteur a la main"));
  pinMode(PIN_AS5048_PWM, INPUT);
  uint32_t t0 = millis();
  uint32_t pmin = 100000, pmax = 0;
  while (millis() - t0 < 10000) {
    // fronts comptes pendant 20 ms (AS5048A ~1 kHz -> ~40 fronts attendus)
    uint16_t edges = 0; int last = digitalRead(PIN_AS5048_PWM);
    uint32_t tt = micros();
    while (micros() - tt < 20000) {
      int v = digitalRead(PIN_AS5048_PWM);
      if (v != last) { edges++; last = v; }
    }
    uint32_t hi = pulseIn(PIN_AS5048_PWM, HIGH, 5000);   // 0 = pas de signal
    if (hi) { if (hi < pmin) pmin = hi; if (hi > pmax) pmax = hi; }
    sensor.update();
    DebugSerial.print(F("niveau "));   DebugSerial.print(last);
    DebugSerial.print(F("  fronts/20ms ")); DebugSerial.print(edges);
    DebugSerial.print(F("  pulseIn ")); DebugSerial.print(hi);
    DebugSerial.print(F(" us  | SFOC pulse ")); DebugSerial.print(sensor.pulse_length_us);
    DebugSerial.print(F(" us  angle ")); DebugSerial.println(sensor.getAngle(), 3);
    delay(60);
  }
  DebugSerial.print(F("Fin test capteur. pulse min = ")); DebugSerial.print(pmin);
  DebugSerial.print(F(" us  max = ")); DebugSerial.println(pmax);
}

void setup() {
  DebugSerial.begin(115200);
  delay(1500);
  DebugSerial.println(F("\n=== ESC 5010 SimpleFOC v2 ==="));

  SimpleFOCDebug::enable(&DebugSerial);
  motor.useMonitoring(DebugSerial);

  // --- capteur ---
  sensor.init();
  sensor.enableInterrupt(doPWM);
  motor.linkSensor(&sensor);
#if SENSOR_TEST
  sensorTest();
#endif

  // --- driver ---
  driver.voltage_power_supply = SUPPLY_VOLTAGE;
  driver.voltage_limit        = VOLTAGE_LIMIT;
  driver.pwm_frequency        = PWM_FREQ;
  driver.dead_zone            = DEAD_ZONE;
  if (!driver.init()) {
    DebugSerial.println(F("ERREUR : driver.init() a echoue"));
    while (1) delay(1000);
  }
  motor.linkDriver(&driver);

  // --- moteur ---
  motor.torque_controller     = TorqueControlType::estimated_current;
  motor.controller            = MotionControlType::velocity;
  motor.voltage_sensor_align  = ALIGN_VOLTAGE;
  motor.voltage_limit         = VOLTAGE_LIMIT;
  motor.current_limit         = CURRENT_LIMIT;
  motor.velocity_limit        = VELOCITY_LIMIT;

  motor.PID_velocity.P            = VEL_P;
  motor.PID_velocity.I            = VEL_I;
  motor.PID_velocity.D            = 0;
  motor.PID_velocity.output_ramp  = 1000;      // A/s
  motor.PID_velocity.limit        = CURRENT_LIMIT;
  motor.LPF_velocity.Tf           = VEL_LPF_TF;

#if OPEN_LOOP
  motor.controller    = MotionControlType::velocity_openloop;
  motor.torque_controller = TorqueControlType::voltage;
  motor.voltage_limit = OPEN_LOOP_V;
  motor.init();
  motor.enable();
  foc_ok = true;
  DebugSerial.println(F("BOUCLE OUVERTE : T5 pour tourner lentement, T0 stop"));
#else
  motor.init();

#if CALIB_DONE
  motor.zero_electric_angle = ZEA_CALIB;
  motor.sensor_direction    = DIR_CALIB;
  DebugSerial.println(F("Calibration fixe utilisee (pas d'alignement)"));
#else
  DebugSerial.println(F("Alignement auto : reducteur DESACCOUPLE !"));
#endif

  foc_ok = motor.initFOC();

  if (foc_ok) {
    DebugSerial.print(F("FOC OK  zea = "));
    DebugSerial.print(motor.zero_electric_angle, 4);
    DebugSerial.print(F("  dir = "));
    DebugSerial.println(motor.sensor_direction == Direction::CW ? "CW" : "CCW");
#if !CALIB_DONE
    DebugSerial.println(F(">> Recopie ces valeurs dans ZEA_CALIB / DIR_CALIB, puis CALIB_DONE = 1"));
#endif
  } else {
    DebugSerial.println(F("Init FOC fail -> driver reste OFF"));
    DebugSerial.println(F("  - moteur bloque par le reducteur ? -> calibre a vide"));
    DebugSerial.println(F("  - capteur muet ? -> mets SENSOR_TEST a 1"));
    motor.disable();
  }
#endif

  motor.target = 0;

  command.add('T', onTarget,  "vitesse rad/s");
  command.add('E', onEnable,  "driver ON");
  command.add('D', onDisable, "driver OFF");
  command.add('L', onLimit,   "limite courant A");
  command.add('P', onP,       "vel P");
  command.add('I', onI,       "vel I");
  DebugSerial.println(F("Commandes : T<rad/s> E D L<A> P<val> I<val>"));
}

void loop() {
  if (foc_ok) {
#if OPEN_LOOP
    sensor.update();
#endif
    motor.loopFOC();
    motor.move();
  } else {
    sensor.update();
  }
  command.run();

  static uint32_t tlog = 0;
  if (millis() - tlog > 250) {
    tlog = millis();
    DebugSerial.print(motor.enabled ? F("ON ") : F("OFF "));
    DebugSerial.print(F("cible ")); DebugSerial.print(motor.target, 1);
    DebugSerial.print(F("  vel "));  DebugSerial.print(motor.shaft_velocity, 1);
    DebugSerial.print(F("  capteur ")); DebugSerial.print(sensor.getAngle(), 3);
    DebugSerial.print(F(" (")); DebugSerial.print(sensor.pulse_length_us); DebugSerial.print(F("us)"));
    DebugSerial.print(F("  Iq "));   DebugSerial.print(motor.current_sp, 2);
    DebugSerial.print(F("A  Uq "));  DebugSerial.println(motor.voltage.q, 2);
  }
}
