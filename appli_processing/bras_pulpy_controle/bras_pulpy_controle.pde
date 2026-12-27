/*
  PULPY - Controle du bras articule (Processing 4)
  github.com/Nacros115/bras-articule-bldc

  - Attend la connexion du bras : scanne les ports serie et attend la reponse "PULPY_ARM" (ou clique un port).
  - Pilotage en direct : J1..J5 + pince, vitesse, STOP, ZERO.
  - Mode BOUCLE OUVERTE ou BOUCLE FERMEE (l'un OU l'autre).
  - Modele 3D du bras : bouge avec les curseurs (consigne, transparent) et avec la position renvoyee (plein).
    Clic-glisse dans la vue = tourner, molette = zoom, double-clic = vue par defaut.
  - Capteur tactile de la pince (DFRobot SEN0705, 4 x 8) en carte de chaleur.
  Aucune bibliotheque externe : seulement processing.serial (incluse).
*/
import processing.serial.*;

// ------------------------------------------------------------------ geometrie (mm) - voir firmware_core/arm_config.h
final float ARM_H = 147.8, L1 = 100, L2 = 100, L_POIGNET = 45, L_PINCE = 70;

// ------------------------------------------------------------------ theme fonce
final color FOND = #121417, PANNEAU = #1B1F24, BORD = #2A3038, TEXTE = #E6E9EE, GRIS = #8A93A0;
final color ACCENT = #4FA3FF, VERT = #3DDC84, ROUGE = #FF5C5C, ORANGE = #FFB020;

Serial port = null;
String portNom = "";
boolean connecte = false;
String[] ports = new String[0];
int scanIdx = 0; int scanT = 0; Serial essai = null; String essaiNom = "";
String tampon = "";
ArrayList<String> journal = new ArrayList<String>();

// consignes (curseurs) et mesures (retour du bras)
String[] NOMS = { "J1 base", "J2 epaule", "J3 coude", "J4 poignet", "J5 rotation", "Pince %" };
float[] MINI = { -170, -110, -135, -100, -170, 0 };
float[] MAXI = {  170,  110,  135,  100,  170, 100 };
float[] consigne = { 0, 0, 0, 0, 0, 100 };
float[] mesure = { 0, 0, 0, 0, 0, 100 };
float vitesse = 50;
char modeDemande = 'O', modeBras = '?';
boolean bouge = false, clPince = false;
int[] tactile = new int[32]; int tactileT = -9999;
int dernierEnvoi = 0; boolean[] aEnvoyer = new boolean[6]; boolean vitesseAEnvoyer = false;

// vue 3D
float rotX = -0.55, rotZ = 0.7, zoom = 1.0;
int VX0, VW;   // zone de la vue 3D

Curseur[] curseurs = new Curseur[6];
Curseur cVitesse;
Bouton bOuvert, bFerme, bStop, bZero, bOrigine, bPince0, bPince100;

void settings() { size(1360, 800, P3D); smooth(8); }

void setup() {
  surface.setTitle("PULPY - Controle du bras");
  textFont(createFont("SansSerif", 13));
  for (int i = 0; i < 6; i++) curseurs[i] = new Curseur(NOMS[i], MINI[i], MAXI[i], consigne[i], 24, 150 + i * 62, 300);
  cVitesse = new Curseur("Vitesse %", 10, 100, vitesse, 24, 150 + 6 * 62 + 10, 300);
  bOuvert = new Bouton("BOUCLE OUVERTE", 24, 92, 146, 34);
  bFerme  = new Bouton("BOUCLE FERMEE", 178, 92, 146, 34);
  bStop   = new Bouton("STOP", 24, 650, 300, 50);
  bZero   = new Bouton("ZERO (pose actuelle = 0)", 24, 710, 146, 34);
  bOrigine = new Bouton("Tout a 0", 178, 710, 146, 34);
  bPince0 = new Bouton("Fermer", 24, 610 - 10, 146, 30);
  bPince100 = new Bouton("Ouvrir", 178, 610 - 10, 146, 30);
  VX0 = 350; VW = width - VX0 - 330;
  ports = Serial.list();
}

// ================================================================== boucle
void draw() {
  background(FOND);
  gererSerie();
  if (!connecte) { ecranAttente(); return; }
  envoyerConsignes();
  dessiner3D();
  hint(DISABLE_DEPTH_TEST); camera(); perspective(); noLights();
  panneauGauche();
  panneauDroit();
  hint(ENABLE_DEPTH_TEST);
}

// ================================================================== connexion
void gererSerie() {
  if (!connecte) {                                    // scan automatique : un port toutes les 1,5 s
    if (essai == null && millis() - scanT > 300) {
      ports = Serial.list();
      if (ports.length > 0) {
        scanIdx = scanIdx % ports.length; essaiNom = ports[scanIdx]; scanIdx++;
        try { essai = new Serial(this, essaiNom, 115200); scanT = millis(); tampon = ""; }
        catch (Exception e) { essai = null; scanT = millis(); }
      }
    } else if (essai != null) {
      if (millis() - scanT > 400 && millis() - scanT < 450) essai.write("?\n");
      lireDepuis(essai);
      if (!connecte && millis() - scanT > 1500) { essai.stop(); essai = null; scanT = millis(); }
    }
  } else lireDepuis(port);
}

void lireDepuis(Serial s) {
  if (s == null) return;
  while (s.available() > 0) {
    char c = (char) s.read();
    if (c == '\n') { traiterLigne(tampon.trim(), s); tampon = ""; }
    else if (c != '\r' && tampon.length() < 400) tampon += c;
  }
}

void traiterLigne(String l, Serial s) {
  if (l.length() == 0) return;
  if (l.startsWith("PULPY_ARM")) {
    if (!connecte) { port = s; portNom = essaiNom; essai = null; connecte = true; log("Bras connecte sur " + portNom);
      port.write("V " + int(vitesse) + "\n"); }
    return;
  }
  if (l.startsWith("S,")) {
    String[] p = split(l, ',');
    if (p.length >= 11) {
      modeBras = p[1].charAt(0);
      for (int i = 0; i < 5; i++) mesure[i] = float(p[2 + i]);
      mesure[5] = float(p[7]); bouge = p[8].equals("1"); clPince = p[9].equals("1");
    }
  } else if (l.startsWith("T,")) {
    String[] p = split(l, ',');
    if (p.length >= 33) { for (int i = 0; i < 32; i++) tactile[i] = int(p[1 + i]); tactileT = millis(); }
  } else if (l.startsWith("M,")) log(l.substring(2));
}

void ecrire(String cmd) { if (port != null) { port.write(cmd + "\n"); } }
void log(String m) { journal.add(nf(hour(), 2) + ":" + nf(minute(), 2) + ":" + nf(second(), 2) + "  " + m); while (journal.size() > 9) journal.remove(0); }

void ecranAttente() {
  fill(TEXTE); textAlign(CENTER, CENTER); textSize(28);
  text("PULPY - bras articule", width / 2, height / 2 - 120);
  textSize(16); fill(GRIS);
  float a = millis() / 300.0;
  text("En attente du bras" + ".".repeat(1 + int(a) % 3) + "   (essai : " + (essaiNom.equals("") ? "-" : essaiNom) + ")", width / 2, height / 2 - 75);
  text("Branche la FPB-RA6T3 en USB. Le port est detecte tout seul, ou clique-le :", width / 2, height / 2 - 40);
  for (int i = 0; i < ports.length; i++) {
    int x = width / 2 - 150, y = height / 2 - 10 + i * 40;
    boolean sur = mouseX > x && mouseX < x + 300 && mouseY > y && mouseY < y + 32;
    fill(sur ? BORD : PANNEAU); stroke(BORD); rect(x, y, 300, 32, 6);
    fill(TEXTE); text(ports[i], width / 2, y + 16);
  }
  if (ports.length == 0) { fill(ORANGE); text("Aucun port serie trouve", width / 2, height / 2 + 10); }
  textAlign(LEFT, BASELINE);
}

// ================================================================== envoi des consignes (20 Hz max)
void envoyerConsignes() {
  if (millis() - dernierEnvoi < 50) return;
  dernierEnvoi = millis();
  for (int i = 0; i < 6; i++) if (aEnvoyer[i]) {
    aEnvoyer[i] = false;
    if (i < 5) ecrire("J" + (i + 1) + " " + nf(consigne[i], 0, 1));
    else ecrire("G " + nf(consigne[5], 0, 0));
  }
  if (vitesseAEnvoyer) { vitesseAEnvoyer = false; ecrire("V " + int(vitesse)); }
}

// ================================================================== panneaux
void panneauGauche() {
  noStroke(); fill(PANNEAU); rect(0, 0, 340, height);
  fill(TEXTE); textSize(20); text("PULPY", 24, 40);
  textSize(12); fill(VERT); text("connecte : " + portNom, 100, 38);
  fill(GRIS); text("Mode de commande (l'un OU l'autre)", 24, 82);
  bOuvert.actif = modeDemande == 'O'; bFerme.actif = modeDemande == 'C';
  bOuvert.dessiner(); bFerme.dessiner();
  fill(GRIS); text("Articulations : consigne (curseur)  /  mesure", 24, 140);
  for (int i = 0; i < 6; i++) { curseurs[i].mesure = mesure[i]; curseurs[i].dessiner(); }
  cVitesse.dessiner();
  bPince0.dessiner(); bPince100.dessiner();
  bStop.couleur = ROUGE; bStop.dessiner();
  bZero.dessiner(); bOrigine.dessiner();
  fill(GRIS); textSize(11);
  text("J1-J3 : shield CNC  |  J4, J5, pince : 3 SimpleFOC Mini v2", 24, 768);
}

void panneauDroit() {
  int x0 = width - 330;
  noStroke(); fill(PANNEAU); rect(x0, 0, 330, height);
  fill(TEXTE); textSize(16); text("Etat du bras", x0 + 20, 40);
  textSize(12);
  fill(GRIS); text("Mode actif", x0 + 20, 68); fill(modeBras == 'C' ? ACCENT : ORANGE);
  text(modeBras == 'C' ? "BOUCLE FERMEE" : (modeBras == 'O' ? "BOUCLE OUVERTE" : "-"), x0 + 140, 68);
  fill(GRIS); text("Mouvement", x0 + 20, 88); fill(bouge ? ORANGE : VERT); text(bouge ? "en cours" : "a l'arret", x0 + 140, 88);
  fill(GRIS); text("Capteur pince", x0 + 20, 108); fill(clPince ? VERT : GRIS); text(clPince ? "AS5600 actif" : "non utilise", x0 + 140, 108);

  // tactile 4 x 8
  fill(TEXTE); textSize(16); text("Capteur tactile pince", x0 + 20, 150);
  int cw = 34, ch = 34, gx = x0 + 22, gy = 166;
  int maxv = 1; for (int v : tactile) maxv = max(maxv, v);
  long somme = 0;
  for (int y = 0; y < 4; y++) for (int x = 0; x < 8; x++) {
    int v = tactile[y * 8 + x]; somme += v;
    float t = constrain(v / 4095.0, 0, 1);
    fill(lerpColor(lerpColor(#1E2A38, ACCENT, min(1, t * 2)), ROUGE, max(0, t * 2 - 1)));
    stroke(BORD); rect(gx + x * cw, gy + y * ch, cw - 3, ch - 3, 4);
    fill(t > 0.5 ? #000000 : TEXTE); textSize(9); textAlign(CENTER, CENTER);
    text(v, gx + x * cw + cw / 2 - 1, gy + y * ch + ch / 2 - 1); textAlign(LEFT, BASELINE);
  }
  textSize(12); fill(GRIS);
  boolean frais = millis() - tactileT < 1500;
  text(frais ? "Somme : " + somme + "   max : " + maxv : "pas de donnees (le capteur est lu quand rien ne bouge)", x0 + 20, gy + 4 * ch + 20);
  // barre "prise"
  float prise = constrain(somme / 20000.0, 0, 1);
  fill(BORD); noStroke(); rect(x0 + 20, gy + 4 * ch + 30, 290, 10, 5);
  fill(prise > 0.6 ? ROUGE : VERT); rect(x0 + 20, gy + 4 * ch + 30, 290 * prise, 10, 5);

  // positions
  fill(TEXTE); textSize(16); text("Positions mesurees", x0 + 20, 380);
  textSize(12);
  for (int i = 0; i < 6; i++) {
    fill(GRIS); text(NOMS[i], x0 + 20, 405 + i * 20);
    fill(TEXTE); text(nf(mesure[i], 0, 1) + (i < 5 ? " deg" : " %"), x0 + 160, 405 + i * 20);
  }
  // journal
  fill(TEXTE); textSize(16); text("Messages du bras", x0 + 20, 545);
  textSize(11); fill(GRIS);
  for (int i = 0; i < journal.size(); i++) text(journal.get(i), x0 + 20, 568 + i * 18);
}

// ================================================================== 3D
void dessiner3D() {
  pushMatrix();
  float cx = VX0 + VW / 2.0;
  perspective(PI / 3.2, (float) width / height, 1, 5000);
  camera(cx, height / 2.0, (height / 2.0) / tan(PI / 6.4), cx, height / 2.0, 0, 0, 1, 0);
  translate(cx, height * 0.72, 0);
  scale(1.45 * zoom);
  rotateX(rotX); rotateZ(rotZ);
  scale(1, -1, 1);                         // z vers le haut, repere direct
  lights(); ambientLight(60, 60, 70); directionalLight(200, 200, 210, -0.4, 0.6, -1);
  // sol + grille
  noStroke(); fill(#1A1D22); box(260, 260, 1);
  stroke(#262B33); for (int i = -120; i <= 120; i += 20) { line(i, -120, 1, i, 120, 1); line(-120, i, 1, 120, i, 1); }
  noStroke();
  bras(mesure, 255, true);                 // bras reel (position renvoyee)
  bras(consigne, 60, false);               // fantome de la consigne
  popMatrix();
}

void bras(float[] q, int alpha, boolean plein) {
  color cA = color(red(ACCENT), green(ACCENT), blue(ACCENT), alpha);
  color cG = color(150, 156, 166, alpha), cS = color(60, 66, 76, alpha), cO = color(255, 176, 32, alpha);
  pushMatrix();
  fill(cS); box(120, 120, 10);                                         // socle
  translate(0, 0, 5);
  fill(cG); cylindre(33.5, 94);                                         // J1
  rotateZ(radians(q[0]));
  translate(0, 0, ARM_H - 5);
  // equerre + J2 (axe Y)
  fill(cS); pushMatrix(); translate(0, 0, -30); box(60, 30, 60); popMatrix();
  pushMatrix(); rotateX(HALF_PI); fill(cG); translate(0, 0, -45); cylindre(33.5, 90); popMatrix();
  rotateY(radians(q[1]));
  fill(cA); pushMatrix(); translate(0, 0, L1 / 2); box(14, 50, L1); popMatrix();   // bras
  translate(0, 0, L1);
  pushMatrix(); rotateX(HALF_PI); fill(cG); translate(0, 0, -40); cylindre(30, 80); popMatrix();  // J3
  rotateY(radians(q[2]));
  fill(cA); pushMatrix(); translate(0, 0, L2 / 2); box(12, 44, L2); popMatrix();   // avant-bras
  translate(0, 0, L2);
  pushMatrix(); rotateX(HALF_PI); fill(cG); translate(0, 0, -30); cylindre(28.75, 60); popMatrix(); // J4
  rotateY(radians(q[3]));
  fill(cS); pushMatrix(); translate(0, 0, 12); box(40, 50, 24); popMatrix();       // console
  translate(0, 0, 24);
  fill(cG); cylindre(28.75, L_POIGNET - 24);                                        // J5
  translate(0, 0, L_POIGNET - 24);
  rotateZ(radians(q[4]));
  fill(cS); cylindre(34, 6);                                                         // plaque de pince
  translate(0, 0, 6);
  fill(cG); cylindre(20, 28);                                                        // socle pince
  float ouv = map(q[5], 0, 100, 4, 32);                                              // demi-ouverture (mm)
  fill(cO);
  for (int s = -1; s <= 1; s += 2) { pushMatrix(); translate(s * ouv, 0, 28 + L_PINCE / 2.0 - 10); box(6, 20, L_PINCE - 20); popMatrix(); }
  popMatrix();
}

void cylindre(float r, float h) {
  int n = 28;
  beginShape(QUAD_STRIP);
  for (int i = 0; i <= n; i++) { float a = TWO_PI * i / n; vertex(r * cos(a), r * sin(a), 0); vertex(r * cos(a), r * sin(a), h); }
  endShape();
  for (int k = 0; k < 2; k++) { beginShape(TRIANGLE_FAN); vertex(0, 0, k * h);
    for (int i = 0; i <= n; i++) { float a = TWO_PI * i / n; vertex(r * cos(a), r * sin(a), k * h); } endShape(); }
}

// ================================================================== souris
boolean glisseVue = false;
void mousePressed() {
  if (!connecte) {
    for (int i = 0; i < ports.length; i++) {
      int x = width / 2 - 150, y = height / 2 - 10 + i * 40;
      if (mouseX > x && mouseX < x + 300 && mouseY > y && mouseY < y + 32) {
        if (essai != null) { essai.stop(); essai = null; }
        try { essai = new Serial(this, ports[i], 115200); essaiNom = ports[i]; scanT = millis(); tampon = ""; }
        catch (Exception e) { log("Port occupe : " + ports[i]); }
      }
    }
    return;
  }
  if (mouseEvent.getCount() == 2 && mouseX > VX0 && mouseX < VX0 + VW) { rotX = -0.55; rotZ = 0.7; zoom = 1; return; }
  for (int i = 0; i < 6; i++) if (curseurs[i].presse()) return;
  if (cVitesse.presse()) return;
  if (bOuvert.dedans()) { modeDemande = 'O'; ecrire("MODE O"); return; }
  if (bFerme.dedans())  { modeDemande = 'C'; ecrire("MODE C"); log("Calibration de la pince (2 s)..."); return; }
  if (bStop.dedans())   { ecrire("STOP"); for (int i = 0; i < 6; i++) { consigne[i] = mesure[i]; curseurs[i].val = mesure[i]; } return; }
  if (bZero.dedans())   { ecrire("ZERO"); for (int i = 0; i < 5; i++) { consigne[i] = 0; curseurs[i].val = 0; } return; }
  if (bOrigine.dedans()) { for (int i = 0; i < 5; i++) { consigne[i] = 0; curseurs[i].val = 0; aEnvoyer[i] = true; } return; }
  if (bPince0.dedans())   { consigne[5] = 0;   curseurs[5].val = 0;   aEnvoyer[5] = true; return; }
  if (bPince100.dedans()) { consigne[5] = 100; curseurs[5].val = 100; aEnvoyer[5] = true; return; }
  glisseVue = mouseX > VX0 && mouseX < VX0 + VW;
}
void mouseDragged() {
  for (int i = 0; i < 6; i++) if (curseurs[i].glisse) { curseurs[i].suivre(); consigne[i] = curseurs[i].val; aEnvoyer[i] = true; return; }
  if (cVitesse.glisse) { cVitesse.suivre(); vitesse = cVitesse.val; vitesseAEnvoyer = true; return; }
  if (glisseVue) { rotZ += (mouseX - pmouseX) * 0.01; rotX = constrain(rotX + (mouseY - pmouseY) * 0.01, -1.5, 0.3); }
}
void mouseReleased() { for (Curseur c : curseurs) c.glisse = false; cVitesse.glisse = false; glisseVue = false; }
void mouseWheel(MouseEvent e) { if (mouseX > VX0 && mouseX < VX0 + VW) zoom = constrain(zoom * (1 - e.getCount() * 0.08), 0.4, 3); }
void keyPressed() { if (key == ' ' && connecte) { ecrire("STOP"); } }   // espace = STOP

// ================================================================== widgets
class Curseur {
  String nom; float mn, mx, val, mesure = Float.NaN; int x, y, w; boolean glisse = false;
  Curseur(String n, float a, float b, float v, int x, int y, int w) { nom = n; mn = a; mx = b; val = v; this.x = x; this.y = y; this.w = w; }
  void dessiner() {
    fill(TEXTE); textSize(13); text(nom, x, y);
    fill(ACCENT); textAlign(RIGHT); text(nf(val, 0, 1), x + w - 70, y);
    if (!Float.isNaN(mesure)) { fill(GRIS); text(nf(mesure, 0, 1), x + w, y); }
    textAlign(LEFT);
    noStroke(); fill(BORD); rect(x, y + 12, w, 8, 4);
    float px = map(val, mn, mx, x, x + w);
    float p0 = map(constrain(0, mn, mx), mn, mx, x, x + w);
    fill(ACCENT); rect(min(p0, px), y + 12, abs(px - p0), 8, 4);
    if (!Float.isNaN(mesure)) { float pm = map(constrain(mesure, mn, mx), mn, mx, x, x + w); fill(VERT); rect(pm - 1.5, y + 8, 3, 16); }
    fill(glisse ? TEXTE : #C9D2DE); ellipse(px, y + 16, 18, 18);
  }
  boolean presse() { if (mouseX > x - 10 && mouseX < x + w + 10 && mouseY > y + 4 && mouseY < y + 28) { glisse = true; suivre(); consigneDepuis(); return true; } return false; }
  void suivre() { val = constrain(map(mouseX, x, x + w, mn, mx), mn, mx); }
  void consigneDepuis() {
    for (int i = 0; i < 6; i++) if (curseurs[i] == this) { consigne[i] = val; aEnvoyer[i] = true; }
    if (this == cVitesse) { vitesse = val; vitesseAEnvoyer = true; }
  }
}

class Bouton {
  String txt; int x, y, w, h; boolean actif = false; color couleur = ACCENT;
  Bouton(String t, int x, int y, int w, int h) { txt = t; this.x = x; this.y = y; this.w = w; this.h = h; }
  boolean dedans() { return mouseX > x && mouseX < x + w && mouseY > y && mouseY < y + h; }
  void dessiner() {
    stroke(actif ? couleur : BORD); strokeWeight(actif ? 2 : 1);
    fill(actif ? color(red(couleur), green(couleur), blue(couleur), 60) : (dedans() ? BORD : #222830));
    if (couleur == ROUGE) fill(dedans() ? #B83A3A : #8E2B2B);
    rect(x, y, w, h, 7); strokeWeight(1);
    fill(TEXTE); textAlign(CENTER, CENTER); textSize(couleur == ROUGE ? 18 : 12); text(txt, x + w / 2, y + h / 2 - 1); textAlign(LEFT, BASELINE); textSize(13);
  }
}
