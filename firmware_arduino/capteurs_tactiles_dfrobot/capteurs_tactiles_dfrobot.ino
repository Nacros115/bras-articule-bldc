/*
 * Capteurs tactiles DFRobot SEN0705 (4 x 8) des deux doigts de la pince -> PC (interface Processing).
 * Base : exemple officiel getTactileData.ino de la librairie DFRobot_TactileSensor (+ DFRobot_RTU).
 *
 * Cartes prises en charge :
 *   - Arduino Mega 2560      : doigt A sur Serial1 (TX1 18 / RX1 19), doigt B sur Serial2 (TX2 16 / RX2 17)
 *   - ESP32 / ESP32-S3       : doigt A sur Serial1, doigt B sur Serial2 (broches reglables ci-dessous)
 *   - Leonardo / Micro / M0  : doigt A seulement, sur Serial1
 *   - UNO / Nano / ESP8266   : doigt A seulement, en SoftwareSerial (RX 4 / TX 5)
 * Cablage d'un capteur : VCC -> 5V, GND -> GND, RX capteur -> TX carte, TX capteur -> RX carte.
 * Les deux capteurs gardent l'adresse 1 : chacun a son propre port serie.
 *
 * Liaison PC (port USB, COM5 chez toi) : 500000 bauds. Une ligne par mesure et par doigt :
 *   D,<doigt>,<ok>,<v0>,...,<v31>     doigt = 0 (A) ou 1 (B) ; ok = 1 lecture valide, 0 echec ; v ligne par ligne (4 x 8)
 *   I,<doigt>,<VID>,<PID>,<version>   informations au demarrage
 *   M,<message>                        message lisible
 * Commandes recues du PC (une par ligne) :
 *   S<n>   seuil interne du capteur (0..4095), ex. S50
 *   R20 / R50   frequence d'echantillonnage du capteur (Hz)
 *   P      pause / reprise de l'envoi
 */
#include "DFRobot_TactileSensor.h"

#define TAC_SIZE 32           // capteurs 4 x 8
#define ADDRESS  1
#define PC_BAUD  500000

// ---- broches ESP32 (a adapter) ----
#define ESP_A_RX 16
#define ESP_A_TX 17
#define ESP_B_RX 18
#define ESP_B_TX 19

#if defined(ARDUINO_AVR_UNO) || defined(ARDUINO_AVR_NANO) || defined(ESP8266)
  #include <SoftwareSerial.h>
  SoftwareSerial portA(/*rx =*/4, /*tx =*/5);
  #define NB_DOIGTS 1
#elif defined(ARDUINO_AVR_MEGA2560) || defined(ESP32)
  #define portA Serial1
  #define portB Serial2
  #define NB_DOIGTS 2
#else
  #define portA Serial1
  #define NB_DOIGTS 1
#endif

DFRobot_TactileSensor tacA(ADDRESS, &portA);
#if NB_DOIGTS == 2
DFRobot_TactileSensor tacB(ADDRESS, &portB);
DFRobot_TactileSensor *tac[2] = { &tacA, &tacB };
#else
DFRobot_TactileSensor *tac[1] = { &tacA };
#endif

bool ok[2] = { false, false };
bool enPause = false;
uint16_t seuil = 50;
eSampleRate_t freq = eSampleRate20Hz;

void ouvrirPorts()
{
#if defined(ESP32)
  portA.begin(115200, SERIAL_8N1, ESP_A_RX, ESP_A_TX);
  portB.begin(115200, SERIAL_8N1, ESP_B_RX, ESP_B_TX);
#else
  portA.begin(115200);
  #if NB_DOIGTS == 2
  portB.begin(115200);
  #endif
#endif
}

void initCapteur(uint8_t k, uint8_t essais = 3)
{
  ok[k] = false;
  for (uint8_t essai = 0; essai < essais && !ok[k]; essai++) {
    ok[k] = (tac[k]->begin(TAC_SIZE) != -1);
  }
  if (!ok[k]) {
    Serial.print(F("M,doigt ")); Serial.print(k ? 'B' : 'A');
    Serial.println(F(" : capteur absent - verifier le cablage (RX/TX croises) et l'alimentation"));
    return;
  }
  sVersionInfo_t v = tac[k]->getDeviceInfo();
  Serial.print(F("I,")); Serial.print(k); Serial.print(',');
  Serial.print(v.VID); Serial.print(','); Serial.print(v.PID); Serial.print(','); Serial.println(v.version, HEX);
  tac[k]->setThld(seuil);
  tac[k]->setSampleRate(freq);
}

void lireCommandes()
{
  static char buf[16];
  static uint8_t n = 0;
  while (Serial.available()) {
    char c = Serial.read();
    if (c == '\r') continue;
    if (c != '\n') { if (n < sizeof(buf) - 1) buf[n++] = c; continue; }
    buf[n] = 0; n = 0;
    if (buf[0] == 'S') {
      long s = atol(buf + 1);
      if (s >= 0 && s <= 4095) {
        seuil = (uint16_t)s;
        for (uint8_t k = 0; k < NB_DOIGTS; k++) if (ok[k]) tac[k]->setThld(seuil);
        Serial.print(F("M,seuil = ")); Serial.println(seuil);
      }
    } else if (buf[0] == 'R') {
      freq = (atoi(buf + 1) >= 50) ? eSampleRate50Hz : eSampleRate20Hz;
      for (uint8_t k = 0; k < NB_DOIGTS; k++) if (ok[k]) tac[k]->setSampleRate(freq);
      Serial.println(freq == eSampleRate50Hz ? F("M,frequence 50 Hz") : F("M,frequence 20 Hz"));
    } else if (buf[0] == 'P') {
      enPause = !enPause;
      Serial.println(enPause ? F("M,pause") : F("M,reprise"));
    } else if (buf[0] == 'I') {                        // relancer la detection des capteurs
      for (uint8_t k = 0; k < NB_DOIGTS; k++) initCapteur(k);
    }
  }
}

void setup()
{
  Serial.begin(PC_BAUD);
  ouvrirPorts();
  delay(200);
  Serial.println(F("M,capteurs tactiles - demarrage"));
  for (uint8_t k = 0; k < NB_DOIGTS; k++) initCapteur(k);
  if (NB_DOIGTS == 1) Serial.println(F("M,cette carte ne lit qu'un doigt (A)"));
}

void loop()
{
  static uint32_t tRetry = 0;
  lireCommandes();
  if (enPause) return;
  for (uint8_t k = 0; k < NB_DOIGTS; k++) {
    if (!ok[k]) {
      Serial.print(F("D,")); Serial.print(k); Serial.println(F(",0"));
      continue;
    }
    sAdcDatas_t d = tac[k]->getDatas();
    Serial.print(F("D,")); Serial.print(k); Serial.print(',');
    Serial.print(d.result == 0 ? 1 : 0);
    if (d.result == 0) {
      for (uint8_t i = 0; i < tactileSensorArrayY; i++)
        for (uint8_t j = 0; j < tactileSensorArrayX; j++) { Serial.print(','); Serial.print(d.adcval[i][j]); }
    }
    Serial.println();
  }
  // un capteur absent est recherche de nouveau toutes les 3 s (branchement a chaud)
  if (millis() - tRetry > 3000) {
    tRetry = millis();
    for (uint8_t k = 0; k < NB_DOIGTS; k++) if (!ok[k]) initCapteur(k, 1);   // 1 essai (~0,5 s) pour ne pas figer l'autre doigt
  }
  delay(freq == eSampleRate50Hz ? 5 : 20);
}
