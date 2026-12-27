/*
  PULPY - test PWM des 3 SimpleFOC Mini EN MEME TEMPS (pince, J5, J4), sans les pas-a-pas.
  Brochage identique au firmware complet :
    Mini 1 (pince, 2804) : IN1 D9 (X+ du shield)   IN2 D10 (Y+)      IN3 Pmod2-1 (P103)
    Mini 2 (J5, 2805)    : IN1 SDA (P101)          IN2 SCL (P100)    IN3 J3-9 (P213)
    Mini 3 (J4, 2805)    : IN1 Pmod2-4 (P102)      IN2 J3-10 (P212)  IN3 Pmod2-7 (P205)
  9 phases pour 6 timers GPT : certaines voies partagent un timer. Le core ne sait pas partager un timer entre
  deux PwmOut crees a la main -> ici un seul PwmOut par timer, la 2e voie (A ou B) est activee directement.
  C'est le meme mecanisme que dans firmware_bras_complet : si ce test marche, le firmware complet marche aussi.

  Moniteur serie 115200 (micro-USB).
  Au demarrage : tensions fixes 5 s sur les 3 Mini -> IN1 ~0,66 V  IN2 ~1,65 V  IN3 ~2,64 V (multimetre, GND du Mini)
  Ensuite : les 3 moteurs tournent lentement en meme temps, 2 tours dans un sens puis dans l'autre.
  Commandes : 'f' = tensions fixes   't' = les 3 tournent   '1' '2' '3' = seulement ce Mini tourne
*/
#include "pwm.h"

struct VoiePwm { FspTimer *t; TimerPWMChannel_t ab; uint32_t per; bool ok; };
struct Mini { const char *nom; int pins[3]; float pp; VoiePwm v[3]; float ang, sens; };

Mini minis[3] = {
  { "Mini 1 (pince)", { 9, 10, 31 }, 11, {}, 0, 1 },
  { "Mini 2 (J5)",    { 20, 21, 43 }, 7, {}, 0, 1 },
  { "Mini 3 (J4)",    { 32, 42, 33 }, 7, {}, 0, 1 },
};
const float V_ALIM = 12.0f, TENSION = 4.0f, VITESSE = 6.0f;   // rad/s cote moteur
FspTimer *timer_gpt[8] = { nullptr };
char mode = 'f';
unsigned long t0;

bool init_voie(VoiePwm &v, int pin) {
  auto c = getPinCfgs(pin, PIN_CFG_REQ_PWM);
  if (c[0] == 0 || IS_PIN_AGT_PWM(c[0])) return false;
  int ch = GET_CHANNEL(c[0]);
  v.ab = IS_PWM_ON_A(c[0]) ? CHANNEL_A : CHANNEL_B;
  if (ch >= 8) return false;
  if (timer_gpt[ch] == nullptr) {                                  // 1re voie de ce timer : PwmOut normal
    PwmOut *p = new PwmOut(pin);
    if (!p->begin(25000.0f, 0.0f)) return false;
    timer_gpt[ch] = p->get_timer();
  } else {                                                         // 2e voie : meme timer, on ajoute la sortie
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
void rc(VoiePwm &v, float d) { if (v.ok) v.t->set_duty_cycle((uint32_t)(constrain(d, 0.0f, 1.0f) * v.per), v.ab); }

void fixes() { for (int k = 0; k < 3; k++) { rc(minis[k].v[0], 0.2f); rc(minis[k].v[1], 0.5f); rc(minis[k].v[2], 0.8f); } }
void zero(int k) { for (int i = 0; i < 3; i++) rc(minis[k].v[i], 0); }

void setup() {
  Serial.begin(115200);
  pinMode(LED1, OUTPUT); pinMode(LED2, OUTPUT); digitalWrite(LED2, LOW);
  delay(1500);
  Serial.println("Test PWM des 3 Mini");
  for (int k = 0; k < 3; k++) {
    Serial.print(minis[k].nom); Serial.print(" :");
    for (int i = 0; i < 3; i++) {
      minis[k].v[i].ok = init_voie(minis[k].v[i], minis[k].pins[i]);
      Serial.print("  IN"); Serial.print(i + 1); Serial.print(minis[k].v[i].ok ? " OK" : " REFUSE");
      if (!minis[k].v[i].ok) digitalWrite(LED2, HIGH);
    }
    Serial.println();
  }
  fixes();
  Serial.println("Tensions fixes : IN1 0,66 V  IN2 1,65 V  IN3 2,64 V sur chaque Mini. Rotation dans 5 s.");
  t0 = millis();
}

void loop() {
  digitalWrite(LED1, (millis() / 250) & 1);
  if (Serial.available()) {
    char c = Serial.read();
    if (c == 'f') { mode = 'f'; fixes(); Serial.println("Tensions fixes"); }
    if (c == 't' || c == '1' || c == '2' || c == '3') {
      mode = c; for (int k = 0; k < 3; k++) zero(k);
      Serial.println(c == 't' ? "Les 3 tournent" : (c == '1' ? "Mini 1 seul" : (c == '2' ? "Mini 2 seul" : "Mini 3 seul")));
    }
  }
  if (mode == 'f' && t0 && millis() - t0 > 5000) { mode = 't'; t0 = 0; Serial.println("Les 3 tournent"); }
  if (mode == 'f') return;
  static unsigned long tp = micros();
  unsigned long now = micros(); float dt = (now - tp) * 1e-6f; if (dt < 0.0002f) return; tp = now;
  for (int k = 0; k < 3; k++) {
    if (mode != 't' && mode != '1' + k) continue;
    Mini &m = minis[k];
    m.ang += m.sens * VITESSE * dt;
    if (fabsf(m.ang) > 2 * TWO_PI) m.sens = -m.sens;
    float ae = m.ang * m.pp, a = TENSION * sinf(ae), b = TENSION * sinf(ae - TWO_PI / 3), c = TENSION * sinf(ae + TWO_PI / 3);
    float ce = V_ALIM / 2 - (max(a, max(b, c)) + min(a, min(b, c))) / 2;
    rc(m.v[0], (a + ce) / V_ALIM); rc(m.v[1], (b + ce) / V_ALIM); rc(m.v[2], (c + ce) / V_ALIM);
  }
}
