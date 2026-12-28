/*
  PULPY - a faire UNE SEULE FOIS : passe le capteur tactile du doigt 2 (DFRobot SEN0705) a 9600 bauds.
  Le firmware complet le lit ensuite par une UART logicielle sur le Pmod1, qui ne sait pas aller a 115200.

  1. Debranche le capteur du doigt 1. Branche le capteur du doigt 2 A SA PLACE, sur le port materiel :
       TX D11 ("Z+" du shield) -> RX du capteur     RX D12 ("SpnEn") <- TX du capteur     5 V, GND
  2. Televerse ce programme, ouvre le moniteur serie a 115200 et attends "TERMINE".
  3. Coupe l'alimentation du capteur quelques secondes, puis branche-le sur le Pmod1 :
       Pmod1-7 -> RX du capteur     Pmod1-8 <- TX du capteur     5 V, GND
     et remets le capteur du doigt 1 sur D11 / D12.
  Bibliotheques : DFRobot_TactileSensor + DFRobot_RTU.
*/
#include "DFRobot_TactileSensor.h"

DFRobot_TactileSensor capteur(1, &Serial1);

static bool essai(uint32_t baud) {
  Serial1.end(); Serial1.begin(baud); delay(100);
  bool ok = capteur.begin(32) != -1;
  if (ok) { sAdcDatas_t d = capteur.getDatas(); ok = d.result == 0; }
  return ok;
}

void setup() {
  Serial.begin(115200);
  pinMode(LED1, OUTPUT); pinMode(LED2, OUTPUT);
  delay(1500);
  Serial.println("Configuration du capteur tactile du doigt 2 -> 9600 bauds");
  if (essai(9600)) { Serial.println("Le capteur repond deja a 9600 bauds : rien a faire. TERMINE"); digitalWrite(LED1, HIGH); return; }
  if (!essai(115200)) {
    Serial.println("Aucune reponse a 115200 ni a 9600 : verifie D11 -> RX, D12 <- TX, 5 V et GND.");
    digitalWrite(LED2, HIGH); return;
  }
  Serial.println("Capteur trouve a 115200. Passage a 9600...");
  capteur.setBaudrate(eBaudrate9600);
  delay(200);
  if (essai(9600)) {
    Serial.println("OK : le capteur repond a 9600 bauds. TERMINE");
    digitalWrite(LED1, HIGH);
  } else {
    Serial.println("Commande envoyee. Coupe l'alimentation du capteur 5 s, rebranche-le et appuie sur RESET :");
    Serial.println("au redemarrage, ce programme doit afficher \"Le capteur repond deja a 9600 bauds\".");
  }
}

void loop() {}
