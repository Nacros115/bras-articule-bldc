/*
 * ESC_5010_AS5048A_PWM_v5_safe.ino  (reglages PRUDENTS apres le condo grille)
 * STM32G071 + DRV8300 + CSD88599Q5DC + FlyCat 5010 750KV + AS5048A (PWM)  -- SimpleFOC
 *
 * NOUVEAU dans v4 :
 *  - Lecture AS5048A PWM "maison" (rapport cyclique, insensible a la derive
 *    de frequence du capteur) : meme methode que le test qui marche.
 *  - Alignement a puissance CROISSANTE : la tension monte par paliers
 *    jusqu'a ce que le capteur voie le rotor bouger (reducteur monte OK).
 *  - Couple auto ("boost") : si le moteur force sans tourner, la limite de
 *    courant monte par paliers jusqu'a I_MAX, puis redescend quand ca tourne.
 *  - Securite blocage : a I_MAX sans mouvement pendant STALL_MS -> driver OFF.
 *
 * Commandes serie (115200) :
 *   T<rad/s>  consigne vitesse moteur (T20, T-20, T0)
 *   E / D     driver ON / OFF
 *   L<A>      limite de courant nominale     M<A>  limite max du boost
 *   P<v> I<v> gains PI vitesse
 */

#include <SimpleFOC.h>

// ============================== CALIBRATION ==============================
#define CALIB_DONE   0                  // 1 = utilise ZEA_CALIB / DIR_CALIB
#define ZEA_CALIB    0.0000f
#define DIR_CALIB    Direction::CW

// ============================== BROCHES ==================================
#define PIN_AH   PA8      // TIM1_CH1
#define PIN_AL   PA7      // TIM1_CH1N
#define PIN_BH   PA9      // TIM1_CH2
#define PIN_BL   PB0      // TIM1_CH2N
#define PIN_CH   PA10     // TIM1_CH3
#define PIN_CL   PB1      // TIM1_CH3N
#define PIN_EN   NOT_SET
#define PIN_AS5048_PWM  PB8
#define DebugSerial Serial

// ============================== MOTEUR ===================================
#define POLE_PAIRS        7
#define PHASE_RESISTANCE  0.06f
#define KV_RATING         750.0f
#define SUPPLY_VOLTAGE    26.0f
#define VOLTAGE_LIMIT     4.0f 
#define CURRENT_LIMIT     5.0f     // A nominal - on monte seulement quand tout est valide
#define VEL_P             0.10f
#define VEL_I             2.0f
#define VEL_LPF_TF        0.02f
#define VELOCITY_LIMIT    100.0f   // rad/s moteur (capteur PWM = 1 ms de retard -> pas trop vite)
#define PWM_FREQ          20000
#define DEAD_ZONE         0.019f   // = AM32 GEN G071 : DEAD_TIME 60 @64 MHz = 0.94 us (0.94/50 us)

// ---- alignement a puissance croissante ----
#define ALIGN_V_START     0.6f     // V
#define ALIGN_V_STEP      0.2f     // V par essai
#define ALIGN_V_MAX       1.0f     // V  plafond (NE PAS remonter tant que le condo de bus n'est pas refait)

// ---- boost de couple ----
#define I_MAX             5.0f     // = CURRENT_LIMIT -> boost DESACTIVE
#define I_STEP            2.0f     // A par palier
#define BOOST_MS          250      // ms en saturation avant d'augmenter
#define STALL_MS          1500     // ms a I_MAX sans bouger -> coupure
#define MOVE_VEL          1.0f     // rad/s moteur : en dessous = "ne tourne pas"

// ======================= CAPTEUR AS5048A PWM =============================
// Trame AS5048A : 4119 horloges = 12 entete + 4096 donnees + 11 fin
volatile uint32_t pwm_rise = 0, pwm_high = 0, pwm_period = 0, pwm_edges = 0;

void pwmISR() {
  uint32_t t = micros();
  pwm_edges++;
  if (digitalRead(PIN_AS5048_PWM)) {          // front montant
    uint32_t p = t - pwm_rise;
    if (p > 600 && p < 1600) pwm_period = p;  // AS5048A ~1 kHz (+/- tolerance)
    pwm_rise = t;
  } else {                                    // front descendant
    pwm_high = t - pwm_rise;
  }
}

class AS5048A_PWM : public Sensor {
 public:
  void init() override {
    pinMode(PIN_AS5048_PWM, INPUT);
    attachInterrupt(digitalPinToInterrupt(PIN_AS5048_PWM), pwmISR, CHANGE);
    delay(20);
    Sensor::init();
  }
  float getSensorAngle() override {
    noInterrupts();
    uint32_t h = pwm_high, p = pwm_period;
    interrupts();
    if (p == 0 || h == 0 || h >= p) return last;
    float c = (float)h * 4119.0f / (float)p - 12.0f;
    if (c < 0) c = 0;
    if (c > 4095) c = 4095;
    last = c * _2PI / 4096.0f;
    return last;
  }
  bool alive() { return pwm_period != 0; }
  float last = 0;
};

// ============================== OBJETS ===================================
BLDCMotor      motor  = BLDCMotor(POLE_PAIRS, PHASE_RESISTANCE, KV_RATING);
BLDCDriver6PWM driver = BLDCDriver6PWM(PIN_AH, PIN_AL, PIN_BH, PIN_BL, PIN_CH, PIN_CL, PIN_EN);
AS5048A_PWM    sensor;
Commander      command = Commander(DebugSerial);

bool  foc_ok   = false;
float i_nom    = CURRENT_LIMIT;
float i_max    = I_MAX;
float i_now    = CURRENT_LIMIT;

void setCurrentLimit(float i) {
  i_now = i;
  motor.current_limit       = i;
  motor.PID_velocity.limit  = i;
}

// ---------- commandes ----------
void onTarget(char* c) { command.scalar(&motor.target, c); }
void onEnable(char*)   { if (foc_ok) { setCurrentLimit(i_nom); motor.enable(); DebugSerial.println(F("Driver ON")); }
                         else DebugSerial.println(F("FOC non initialise")); }
void onDisable(char*)  { motor.target = 0; motor.disable(); DebugSerial.println(F("Driver OFF")); }
void onLimit(char* c)  { command.scalar(&i_nom, c); setCurrentLimit(i_nom); }
void onMax(char* c)    { command.scalar(&i_max, c); }
void onP(char* c)      { command.scalar(&motor.PID_velocity.P, c); }
void onI(char* c)      { command.scalar(&motor.PID_velocity.I, c); }

// ---------- alignement a puissance croissante ----------
float readAngleAvg(int n) {            // moyenne de n lectures (bruit PWM)
  float s = 0;
  for (int i = 0; i < n; i++) { sensor.update(); s += sensor.getAngle(); delay(3); }
  return s / n;
}

bool alignSweep(float U) {
  // 1) cale le champ a 3pi/2
  motor.setPhaseVoltage(U, 0, _3PI_2);
  delay(400);
  float a0 = readAngleAvg(10);

  // 2) tourne le champ d'un tour electrique en avant
  for (int i = 0; i <= 500; i++) {
    motor.setPhaseVoltage(U, 0, _3PI_2 + _2PI * i / 500.0f);
    delay(2);
  }
  delay(200);
  float a1 = readAngleAvg(10);

  // 3) et retour
  for (int i = 500; i >= 0; i--) {
    motor.setPhaseVoltage(U, 0, _3PI_2 + _2PI * i / 500.0f);
    delay(2);
  }
  delay(200);
  float a2 = readAngleAvg(10);

  float fwd  = a1 - a0;                // mouvement mecanique en avant
  float back = a1 - a2;
  float expect = _2PI / POLE_PAIRS;    // 1 tour electrique = 51.4 deg meca

  DebugSerial.print(F("  U = ")); DebugSerial.print(U, 2);
  DebugSerial.print(F(" V  avant ")); DebugSerial.print(fwd * 57.2958f, 1);
  DebugSerial.print(F(" deg  retour ")); DebugSerial.print(back * 57.2958f, 1);
  DebugSerial.print(F(" deg  (attendu ")); DebugSerial.print(expect * 57.2958f, 1);
  DebugSerial.println(F(")"));

  // il faut avoir suivi au moins 70 % du tour dans les deux sens
  if (fabs(fwd) < 0.7f * expect || fabs(back) < 0.7f * expect) return false;

  motor.sensor_direction = (fwd > 0) ? Direction::CW : Direction::CCW;

  // 4) angle zero : on se cale a 3pi/2 en venant des deux cotes et on moyenne
  float dir = (motor.sensor_direction == Direction::CW) ? 1.0f : -1.0f;
  // (le frottement du reducteur laisse le rotor un peu "en retard" :
  //  en venant des deux cotes, les erreurs s'annulent dans la moyenne)
  float e[2];
  for (int k = 0; k < 2; k++) {
    float off = (k == 0) ? -0.6f : 0.6f;
    for (int i = 0; i <= 50; i++) {
      motor.setPhaseVoltage(U, 0, _3PI_2 + off * (1.0f - i / 50.0f));
      delay(4);
    }
    delay(400);
    for (int j = 0; j < 5; j++) { sensor.update(); delay(3); }
    e[k] = _normalizeAngle(dir * POLE_PAIRS * sensor.getMechanicalAngle());
  }
  float d = _normalizeAngle(e[1] - e[0] + _PI) - _PI;   // ecart signe [-pi, pi]
  motor.zero_electric_angle = _normalizeAngle(e[0] + d / 2.0f);
  DebugSerial.print(F("  zero : ")); DebugSerial.print(e[0], 3);
  DebugSerial.print(F(" / "));       DebugSerial.print(e[1], 3);
  DebugSerial.print(F("  ecart "));  DebugSerial.print(d * 57.2958f, 1);
  DebugSerial.println(F(" deg elec"));
  motor.setPhaseVoltage(0, 0, 0);
  return true;
}

bool alignRamp() {
  DebugSerial.println(F("Alignement a puissance croissante..."));
  for (float U = ALIGN_V_START; U <= ALIGN_V_MAX + 0.001f; U += ALIGN_V_STEP) {
    if (alignSweep(U)) {
      DebugSerial.print(F("ALIGN OK a ")); DebugSerial.print(U, 2); DebugSerial.println(F(" V"));
      return true;
    }
    motor.setPhaseVoltage(0, 0, 0);
    delay(300);                        // laisse refroidir entre deux essais
  }
  motor.setPhaseVoltage(0, 0, 0);
  DebugSerial.println(F("ALIGN ECHEC : rotor ne suit pas meme a ALIGN_V_MAX"));
  return false;
}

// ============================== SETUP ====================================
void setup() {
  DebugSerial.begin(115200);
  delay(1500);
  DebugSerial.println(F("\n=== ESC 5010 SimpleFOC v4 (AS5048A PWM) ==="));
  SimpleFOCDebug::enable(&DebugSerial);

  sensor.init();
  if (!sensor.alive()) DebugSerial.println(F("ATTENTION : aucun signal PWM capteur sur PB8 !"));
  motor.linkSensor(&sensor);

  driver.voltage_power_supply = SUPPLY_VOLTAGE;
  driver.voltage_limit        = VOLTAGE_LIMIT;
  driver.pwm_frequency        = PWM_FREQ;
  driver.dead_zone            = DEAD_ZONE;
  if (!driver.init()) { DebugSerial.println(F("ERREUR driver.init()")); while (1) delay(1000); }
  motor.linkDriver(&driver);

  motor.torque_controller = TorqueControlType::estimated_current;
  motor.controller        = MotionControlType::velocity;
  motor.voltage_limit     = VOLTAGE_LIMIT;
  motor.velocity_limit    = VELOCITY_LIMIT;
  motor.PID_velocity.P    = VEL_P;
  motor.PID_velocity.I    = VEL_I;
  motor.PID_velocity.D    = 0;
  motor.PID_velocity.output_ramp = 1000;
  motor.LPF_velocity.Tf   = VEL_LPF_TF;
  setCurrentLimit(CURRENT_LIMIT);

  motor.init();                         // active le driver

#if CALIB_DONE
  motor.zero_electric_angle = ZEA_CALIB;
  motor.sensor_direction    = DIR_CALIB;
  bool al = true;
#else
  bool al = alignRamp();
#endif

  if (al) foc_ok = motor.initFOC();     // valeurs deja connues -> pas de mouvement

  if (foc_ok) {
    DebugSerial.print(F("FOC OK  zea = ")); DebugSerial.print(motor.zero_electric_angle, 4);
    DebugSerial.print(F("  dir = "));
    DebugSerial.println(motor.sensor_direction == Direction::CW ? "CW" : "CCW");
    DebugSerial.println(F(">> Pour ne plus aligner au boot : recopie zea/dir, CALIB_DONE = 1"));
  } else {
    DebugSerial.println(F("Init FOC fail -> driver OFF"));
    motor.disable();
  }

  motor.target = 0;
  command.add('T', onTarget,  "vitesse rad/s");
  command.add('E', onEnable,  "driver ON");
  command.add('D', onDisable, "driver OFF");
  command.add('L', onLimit,   "I nominal A");
  command.add('M', onMax,     "I max boost A");
  command.add('P', onP,       "vel P");
  command.add('I', onI,       "vel I");
  DebugSerial.println(F("Commandes : T<rad/s> E D L<A> M<A> P I"));
}

// ============================== LOOP =====================================
void boostManager() {
  static uint32_t t_sat = 0, t_stall = 0;
  if (!motor.enabled || fabs(motor.target) < 0.1f) { setCurrentLimit(i_nom); t_sat = t_stall = millis(); return; }

  bool saturated = fabs(motor.current_sp) >= 0.95f * i_now;
  bool moving    = fabs(motor.shaft_velocity) > MOVE_VEL;

  if (saturated && !moving) {
    if (millis() - t_sat > BOOST_MS && i_now < i_max) {
      setCurrentLimit(min(i_now + I_STEP, i_max));
      DebugSerial.print(F("BOOST -> ")); DebugSerial.print(i_now, 1); DebugSerial.println(F(" A"));
      t_sat = millis();
    }
    if (i_now >= i_max && millis() - t_stall > STALL_MS) {
      motor.target = 0; motor.disable();
      DebugSerial.println(F("BLOQUE a I_MAX -> driver OFF (reducteur trop dur ?)"));
    }
  } else {
    t_sat = t_stall = millis();
    if (moving && i_now > i_nom) setCurrentLimit(max(i_nom, i_now - 0.02f));  // redescend doucement
  }
}

void loop() {
  if (foc_ok) { motor.loopFOC(); motor.move(); boostManager(); }
  else sensor.update();
  command.run();

  static uint32_t tlog = 0;
  if (millis() - tlog > 250) {
    tlog = millis();
    DebugSerial.print(motor.enabled ? F("ON ") : F("OFF "));
    DebugSerial.print(F("cible "));  DebugSerial.print(motor.target, 1);
    DebugSerial.print(F("  vel "));  DebugSerial.print(motor.shaft_velocity, 1);
    DebugSerial.print(F("  ang "));  DebugSerial.print(sensor.getAngle(), 2);
    DebugSerial.print(F("  Iq "));   DebugSerial.print(motor.current_sp, 1);
    DebugSerial.print(F("/"));       DebugSerial.print(i_now, 1);
    DebugSerial.print(F("A  Uq "));  DebugSerial.print(motor.voltage.q, 2);
    DebugSerial.print(F("V  pwm ")); DebugSerial.print(pwm_period);
    DebugSerial.println(F("us"));
  }
}
