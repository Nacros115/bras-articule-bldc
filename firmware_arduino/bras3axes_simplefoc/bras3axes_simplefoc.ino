/*
 * Bras 3 axes BLDC - version Arduino avec la bibliotheque SimpleFOC (>= 2.3)
 *
 * La FPB-RA6T3 n'est pas prise en charge par l'IDE Arduino : ce sketch vise une carte compatible
 * SimpleFOC capable de piloter 3 moteurs en 3PWM. Brochage par defaut : ESP32-S3 DevKitC.
 * Meme materiel que la version RA6T3 : J1 et J2 en FlyCat 5010 750 KV (driver PWM 3 phases costaud), J3 en 2206
 * + 3 x driver 3PWM (SimpleFOC Mini / DRV8313) + 3 x AS5048A en SPI (aimant colle en bout d'arbre).
 *
 * Console serie 115200 bauds :  home | en | dis | j a b c (deg) | xyz x y z (mm) | pos
 */
#include <SimpleFOC.h>

// ------------------------------------------------------------------ brochage (a adapter)
const int PIN_PWM[3][3] = { {4, 5, 6}, {7, 15, 16}, {17, 18, 8} };   // U, V, W de chaque moteur
const int PIN_EN        = 9;                                          // EN commun des drivers
const int PIN_CS[3]     = { 10, 14, 21 };                             // CS des AS5048A (SCK 12, MISO 13, MOSI 11)

// ------------------------------------------------------------------ parametres (identiques a arm_config.h)
const float VBUS = 12.0f;
const int   POLE_PAIRS   = 7;      // 5010 et 2206 : 12N14P
const float GEAR[3]      = { 5.0f, 25.0f, 25.0f };
const float JOINT_DIR[3] = { 1.0f, 1.0f, -1.0f };
// 5010 : resistance de phase tres faible -> courant ~ U/R : commencer a 1 V (voir arm_config.h)
const float U_LIMIT[3]   = { 1.0f, 1.0f, 6.5f };
const float U_ALIGN[3]   = { 0.5f, 0.5f, 4.0f };
const float KP_VEL[3]    = { 0.02f, 0.02f, 0.2f };
const float KI_VEL[3]    = { 1.0f, 1.0f, 10.0f };
const float VMAX_DEG[3]  = { 90.0f, 45.0f, 45.0f };
const float QMIN_DEG[3]  = { -170.0f, -110.0f, -135.0f };
const float QMAX_DEG[3]  = {  170.0f,  110.0f,  135.0f };
const float ARM_H = 113.0f, ARM_L1 = 100.0f, ARM_L2 = 100.0f, ARM_D = -21.8f;   // mm

MagneticSensorSPI sensor[3] = { MagneticSensorSPI(AS5048_SPI, PIN_CS[0]),
                                MagneticSensorSPI(AS5048_SPI, PIN_CS[1]),
                                MagneticSensorSPI(AS5048_SPI, PIN_CS[2]) };
BLDCDriver3PWM driver[3] = { BLDCDriver3PWM(PIN_PWM[0][0], PIN_PWM[0][1], PIN_PWM[0][2]),
                             BLDCDriver3PWM(PIN_PWM[1][0], PIN_PWM[1][1], PIN_PWM[1][2]),
                             BLDCDriver3PWM(PIN_PWM[2][0], PIN_PWM[2][1], PIN_PWM[2][2]) };
BLDCMotor motor[3] = { BLDCMotor(POLE_PAIRS), BLDCMotor(POLE_PAIRS), BLDCMotor(POLE_PAIRS) };

float homeAngle[3] = { 0, 0, 0 };   // angle moteur a la pose zero
float target[3]    = { 0, 0, 0 };   // consignes articulaires (rad)
bool  homed = false, active = false;

float jointAngle(int i) { return JOINT_DIR[i] * (motor[i].shaft_angle - homeAngle[i]) / GEAR[i]; }

void forwardKin(const float q[3], float p[3]) {
  float r = ARM_L1 * sinf(q[1]) + ARM_L2 * sinf(q[1] + q[2]);
  p[0] = r * cosf(q[0]) - ARM_D * sinf(q[0]);
  p[1] = r * sinf(q[0]) + ARM_D * cosf(q[0]);
  p[2] = ARM_H + ARM_L1 * cosf(q[1]) + ARM_L2 * cosf(q[1] + q[2]);
}

bool inverseKin(const float p[3], float q[3]) {
  float r2 = p[0] * p[0] + p[1] * p[1] - ARM_D * ARM_D;
  if (r2 < 0) return false;
  float r = sqrtf(r2), zz = p[2] - ARM_H;
  float c3 = (r2 + zz * zz - ARM_L1 * ARM_L1 - ARM_L2 * ARM_L2) / (2 * ARM_L1 * ARM_L2);
  if (c3 > 1 || c3 < -1) return false;
  q[2] = acosf(c3);
  q[1] = atan2f(r, zz) - atan2f(ARM_L2 * sinf(q[2]), ARM_L1 + ARM_L2 * cosf(q[2]));
  q[0] = atan2f(p[1], p[0]) - atan2f(ARM_D, r);
  return true;
}

void setActive(bool on) {
  if (on) for (int i = 0; i < 3; i++) target[i] = jointAngle(i);   // pas d'a-coup a l'activation
  for (int i = 0; i < 3; i++) { if (on) motor[i].enable(); else motor[i].disable(); }
  digitalWrite(PIN_EN, on ? HIGH : LOW);
  active = on;
}

void printPos() {
  float q[3], p[3];
  for (int i = 0; i < 3; i++) q[i] = jointAngle(i);
  forwardKin(q, p);
  Serial.printf("articulations (deg): %.2f %.2f %.2f\n", degrees(q[0]), degrees(q[1]), degrees(q[2]));
  Serial.printf("outil xyz (mm): %.1f %.1f %.1f\n", p[0], p[1], p[2]);
}

void handleLine(String s) {
  s.trim();
  float v[3];
  if (s == "home") {
    if (active) { Serial.println("desactiver d'abord (dis)"); return; }
    for (int i = 0; i < 3; i++) { homeAngle[i] = motor[i].shaft_angle; target[i] = 0; }
    homed = true; Serial.println("zero enregistre");
  } else if (s == "en") {
    if (!homed) { Serial.println("faire 'home' d'abord"); return; }
    setActive(true); Serial.println("actif");
  } else if (s == "dis") {
    setActive(false); Serial.println("inactif");
  } else if (s == "pos") {
    printPos();
  } else if (sscanf(s.c_str(), "j %f %f %f", &v[0], &v[1], &v[2]) == 3) {
    for (int i = 0; i < 3; i++) target[i] = radians(constrain(v[i], QMIN_DEG[i], QMAX_DEG[i]));
  } else if (sscanf(s.c_str(), "xyz %f %f %f", &v[0], &v[1], &v[2]) == 3) {
    float q[3];
    if (!inverseKin(v, q)) { Serial.println("hors d'atteinte"); return; }
    for (int i = 0; i < 3; i++)
      if (degrees(q[i]) < QMIN_DEG[i] || degrees(q[i]) > QMAX_DEG[i]) { Serial.println("hors limites articulaires"); return; }
    for (int i = 0; i < 3; i++) target[i] = q[i];
  } else if (s.length()) {
    Serial.println("commandes : home | en | dis | j a b c | xyz x y z | pos");
  }
}

void setup() {
  Serial.begin(115200);
  pinMode(PIN_EN, OUTPUT);
  digitalWrite(PIN_EN, HIGH);                 // necessaire pendant l'alignement capteur de initFOC()
  SPI.begin();
  for (int i = 0; i < 3; i++) {
    sensor[i].init();
    motor[i].linkSensor(&sensor[i]);
    driver[i].voltage_power_supply = VBUS;
    driver[i].pwm_frequency = 20000;
    driver[i].init();
    motor[i].linkDriver(&driver[i]);

    motor[i].torque_controller = TorqueControlType::voltage;
    motor[i].controller = MotionControlType::angle;
    motor[i].foc_modulation = FOCModulationType::SpaceVectorPWM;
    motor[i].voltage_limit = U_LIMIT[i];
    motor[i].voltage_sensor_align = U_ALIGN[i];
    motor[i].velocity_limit = radians(VMAX_DEG[i]) * GEAR[i];   // rad/s cote moteur
    motor[i].P_angle.P = 20.0f;
    motor[i].PID_velocity.P = KP_VEL[i];
    motor[i].PID_velocity.I = KI_VEL[i];
    motor[i].PID_velocity.D = 0.0f;
    motor[i].LPF_velocity.Tf = 0.01f;

    motor[i].init();
    if (!motor[i].initFOC()) Serial.printf("axe %d : echec de l'alignement capteur\n", i);
  }
  setActive(false);
  Serial.println("Bras 3 axes pret. Placer le bras tendu a la verticale puis : home, en");
}

void loop() {
  static String line;
  for (int i = 0; i < 3; i++) {
    motor[i].loopFOC();
    motor[i].move(homeAngle[i] + JOINT_DIR[i] * GEAR[i] * target[i]);
  }
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\n' || c == '\r') { handleLine(line); line = ""; }
    else if (line.length() < 60) line += c;
  }
}
