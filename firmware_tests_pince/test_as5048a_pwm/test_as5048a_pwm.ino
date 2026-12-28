/*
  PULPY - test de l'AS5048A de la pince, lu par sa sortie PWM (un seul fil), sans moteur.
  Branchement (12 V coupe, inutile pour ce test : la carte s'alimente par la micro-USB) :
    AS5048A PWM  -> A1 = broche "Hold" du shield CNC
    AS5048A 3V3  -> 3V3     AS5048A 5V -> 3V3 aussi (fonctionnement en 3,3 V : les deux broches reliees)
    AS5048A GND  -> GND     CSn / CLK / MOSI / MISO : rien
  Moniteur serie 115200 : tourne l'arbre du 2804 a la main, l'angle doit suivre en continu de 0 a 360.
    angle (deg) | brut 0..4095 | frequence de la trame (~1 kHz attendu) | trames recues
*/
#define AS_PWM A1

static volatile uint32_t as_t_mont = 0, as_haut = 0, as_per = 0, as_n = 0;
static bsp_io_port_pin_t as_broche;

static void as_isr() {
  uint32_t t = DWT->CYCCNT;
  if (R_BSP_PinRead(as_broche)) { as_per = t - as_t_mont; as_t_mont = t; }
  else { as_haut = t - as_t_mont; as_n++; }
}

void setup() {
  Serial.begin(115200);
  pinMode(LED1, OUTPUT); pinMode(LED2, OUTPUT);
  delay(1500);
  *(volatile uint32_t *)0xE000EDFC |= (1u << 24);   // active le compteur de cycles (DWT)
  DWT->CYCCNT = 0; DWT->CTRL |= 1u;
  as_broche = g_pin_cfg[AS_PWM].pin;
  pinMode(AS_PWM, INPUT);
  attachInterrupt(digitalPinToInterrupt(AS_PWM), as_isr, CHANGE);
  Serial.println("Test AS5048A (PWM sur A1 / Hold). Tourne l'arbre a la main.");
}

void loop() {
  static uint32_t n_prec = 0;
  delay(100);
  noInterrupts(); uint32_t h = as_haut, per = as_per, n = as_n; interrupts();
  if (n == n_prec || per == 0) {
    Serial.println("Aucune trame : verifie le fil PWM sur Hold (A1), le 3V3 et le GND");
    digitalWrite(LED2, HIGH); return;
  }
  digitalWrite(LED2, LOW);
  float f = SystemCoreClock / (float)per;
  float brut = constrain((float)h * 4119.0f / (float)per - 16.0f, 0.0f, 4095.0f);
  Serial.print(brut * 360.0f / 4096.0f, 1); Serial.print(" deg   brut "); Serial.print((int)brut);
  Serial.print("   "); Serial.print(f, 0); Serial.print(" Hz   trames "); Serial.println(n - n_prec);
  n_prec = n;
  digitalWrite(LED1, !digitalRead(LED1));
}
