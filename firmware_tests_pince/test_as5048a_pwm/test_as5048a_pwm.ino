/*
  PULPY - test des 3 AS5048A (pince, J5, J4), lus par leur sortie PWM (un fil chacun), sans moteur.
  Branchement (12 V coupe, inutile pour ce test : la carte s'alimente par la micro-USB) :
    AS5048A pince : PWM -> A1 = "Hold" du shield
    AS5048A J5    : PWM -> A2 = "Resume"
    AS5048A J4    : PWM -> A3 = "CoolEn"
    Sur chaque carte AS5048A : broches 3V3 ET 5V -> 3,3 V, GND -> GND, rien sur CSn / CLK / MOSI / MISO.
  Moniteur serie 115200 : tourne chaque arbre a la main, son angle doit suivre en continu de 0 a 360.
    pour chaque capteur : angle (deg) | frequence de la trame (~1 kHz attendu) - ou "absent"
*/
const int PIN_ENC[3] = { A1, A2, A3 };
const char *NOM[3] = { "pince", "J5", "J4" };

struct Enc { bsp_io_port_pin_t bp; volatile uint32_t t_mont, haut, per, n; };
static Enc enc[3];

static inline void front(Enc &e) {
  uint32_t t = DWT->CYCCNT;
  if (R_BSP_PinRead(e.bp)) { e.per = t - e.t_mont; e.t_mont = t; }
  else { e.haut = t - e.t_mont; e.n = e.n + 1; }
}
static void isr0() { front(enc[0]); }
static void isr1() { front(enc[1]); }
static void isr2() { front(enc[2]); }

void setup() {
  Serial.begin(115200);
  pinMode(LED1, OUTPUT); pinMode(LED2, OUTPUT);
  delay(1500);
  *(volatile uint32_t *)0xE000EDFC |= (1u << 24);   // active le compteur de cycles (DWT)
  DWT->CYCCNT = 0; DWT->CTRL |= 1u;
  void (*isr[3])() = { isr0, isr1, isr2 };
  for (int i = 0; i < 3; i++) {
    enc[i].bp = g_pin_cfg[PIN_ENC[i]].pin;
    pinMode(PIN_ENC[i], INPUT);
    attachInterrupt(digitalPinToInterrupt(PIN_ENC[i]), isr[i], CHANGE);
  }
  Serial.println("Test des 3 AS5048A (PWM sur A1 Hold, A2 Resume, A3 CoolEn). Tourne les arbres a la main.");
}

void loop() {
  static uint32_t n_prec[3] = { 0, 0, 0 };
  delay(200);
  bool tous = true;
  for (int i = 0; i < 3; i++) {
    noInterrupts(); uint32_t h = enc[i].haut, per = enc[i].per, n = enc[i].n; interrupts();
    Serial.print(NOM[i]); Serial.print(" : ");
    if (n == n_prec[i] || per == 0) { Serial.print("absent          "); tous = false; }
    else {
      float f = SystemCoreClock / (float)per;
      float brut = constrain((float)h * 4119.0f / (float)per - 16.0f, 0.0f, 4095.0f);
      Serial.print(brut * 360.0f / 4096.0f, 1); Serial.print(" deg  "); Serial.print(f, 0); Serial.print(" Hz   ");
    }
    n_prec[i] = n;
  }
  Serial.println();
  digitalWrite(LED2, tous ? LOW : HIGH);          // LED2 allumee = au moins un capteur muet
  digitalWrite(LED1, !digitalRead(LED1));
}
