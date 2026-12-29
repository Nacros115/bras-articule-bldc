/*
  PULPY - Controle du bras articule (Processing 4)
  github.com/Nacros115/bras-articule-bldc

  - Attend la connexion du bras : scanne les ports serie et attend la reponse "PULPY_ARM" (ou clique un port).
  - Pilotage en direct : J1..J5 + pince, vitesse, STOP, ZERO.
  - Mode BOUCLE OUVERTE ou BOUCLE FERMEE (l'un OU l'autre).
  - Modele 3D = les vraies pieces de la CAO (dossier data/, genere par cad/export_modele_appli.py).
    Plein = position renvoyee par le bras ; bleu transparent = consigne en cours ; trait bleu = trajet de la pince.
    Clic-glisse dans la vue = tourner (le bras suit la souris), molette = zoom, double-clic = vue par defaut.
    Clic droit sur le nom d'un curseur J1..J5 = inverser le sens de cet axe dans la vue (memorise).
  - Les 2 capteurs tactiles de la pince (DFRobot SEN0705, 4 x 8, un par doigt) en cartes de chaleur.
  - Onglet AXES : si des fils sont croises, chaque sortie bouge lentement, tu cliques sur l'axe qui a bouge, et l'appli
    reassigne sorties et capteurs (memorise dans data/affectation.txt, renvoye au bras a chaque connexion).
  Aucune bibliotheque externe : seulement processing.serial (incluse).
*/
import processing.serial.*;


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
float[] MINI = { -170, -110, -135, -120, -170, 0 };
float[] MAXI = {  170,  110,  135,  120,  170, 100 };
float[] consigne = { 0, 0, 0, 0, 0, 100 };
float[] mesure = { 0, 0, 0, 0, 0, 100 };
float vitesse = 50;
char modeDemande = 'O', modeBras = '?';
boolean bouge = false, clPince = false, clJ5 = false, clJ4 = false;
int[][] tactile = new int[2][32]; int[] tactileT = { -9999, -9999 };   // doigt 1, doigt 2
int dernierEnvoi = 0; boolean[] aEnvoyer = new boolean[6]; boolean vitesseAEnvoyer = false;

// vue 3D
int VX0, VW;   // zone de la vue 3D

Curseur[] curseurs = new Curseur[6];
Curseur cVitesse;
Bouton bOngletPilote, bOngletAxes;
Bouton bOuvert, bFerme, bStop, bZero, bOrigine, bPince0, bPince100;

void settings() { size(1360, 800, P3D); smooth(8); }

void setup() {
  surface.setTitle("PULPY - Controle du bras");
  textFont(createFont("SansSerif", 13));
  for (int i = 0; i < 6; i++) curseurs[i] = new Curseur(NOMS[i], MINI[i], MAXI[i], consigne[i], 24, 160 + i * 62, 300);
  cVitesse = new Curseur("Vitesse %", 10, 100, vitesse, 24, 160 + 6 * 62 + 4, 300);
  bOuvert = new Bouton("BOUCLE OUVERTE", 24, 92, 146, 34);
  bFerme  = new Bouton("BOUCLE FERMEE", 178, 92, 146, 34);
  bStop   = new Bouton("STOP", 24, 650, 300, 50);
  bZero   = new Bouton("ZERO (pose actuelle = 0)", 24, 710, 146, 34);
  bOrigine = new Bouton("Tout a 0", 178, 710, 146, 34);
  bPince0 = new Bouton("Fermer", 24, 610 - 10, 146, 30);
  bPince100 = new Bouton("Ouvrir", 178, 610 - 10, 146, 30);
  VX0 = 350; VW = width - VX0 - 330;
  bOngletPilote = new Bouton("PILOTAGE", VX0 + 10, 10, 120, 30);
  bOngletAxes   = new Bouton("AXES", VX0 + 138, 10, 120, 30);
  preparerAxes();
  ports = Serial.list();
}

// ================================================================== boucle
void draw() {
  background(FOND);
  if (!modeleOk && maillages.size() == 0 && frameCount == 2) chargerModele();
  gererSerie();
  if (!connecte) {                                   // en attendant : le bras tourne doucement en fond
    float t = millis() / 1000.0;
    float[] demo = demoPose(t);
    arrayCopy(demo, mesure); arrayCopy(demo, consigne);
    dessiner3D(0, width, 0);
    hint(DISABLE_DEPTH_TEST); fill(13, 15, 18, 170); noStroke(); rect(width / 2 - 360, height / 2 - 160, 720, 230 + ports.length * 40, 14);
    ecranAttente(); hint(ENABLE_DEPTH_TEST);
    return;
  }
  envoyerConsignes();
  if (onglet == 0) dessiner3D(VX0, VW, 1);
  hint(DISABLE_DEPTH_TEST);
  if (onglet == 1) panneauAxes();
  bOngletPilote.actif = onglet == 0; bOngletAxes.actif = onglet == 1;
  bOngletPilote.dessiner(); bOngletAxes.dessiner();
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
    if (connecte) { log("Le bras a redemarre"); modeDemande = 'O'; remettreConsignes(); envoyerMapMemorisee(); return; }
    if (!connecte) { port = s; portNom = essaiNom; essai = null; connecte = true; trace.clear(); log("Bras connecte sur " + portNom);
      for (int i = 0; i < 6; i++) { mesure[i] = consigne[i] = curseurs[i].val = (i < 5 ? 0 : 100); }
      port.write("V " + int(vitesse) + "\n"); envoyerMapMemorisee(); }
    return;
  }
  if (l.startsWith("S,")) {
    String[] p = split(l, ',');
    if (p.length >= 11) {
      modeBras = p[1].charAt(0);
      for (int i = 0; i < 5; i++) mesure[i] = float(p[2 + i]);
      mesure[5] = float(p[7]); bouge = p[8].equals("1"); clPince = p[9].equals("1");
      clJ5 = p[10].equals("1"); clJ4 = p.length >= 12 && p[11].equals("1");
    }
  } else if (l.startsWith("T,") || l.startsWith("T2,")) {
    int d = l.startsWith("T2,") ? 1 : 0;
    String[] p = split(l, ',');
    if (p.length >= 33) { for (int i = 0; i < 32; i++) tactile[d][i] = int(p[1 + i]); tactileT[d] = millis(); }
  } else if (l.startsWith("A,")) recevoirMap(l);
  else if (l.startsWith("F,")) finEssai(l);
  else if (l.startsWith("M,")) log(l.substring(2));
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
  fill(GRIS); text("Capteurs AS5048A", x0 + 20, 108);
  String[] nomsCl = { "pince", "J4", "J5" }; boolean[] etatsCl = { clPince, clJ4, clJ5 };
  for (int k = 0; k < 3; k++) { fill(etatsCl[k] ? VERT : GRIS); text(nomsCl[k] + (etatsCl[k] ? " ON" : " -"), x0 + 140 + k * 58, 108); }

  // 2 capteurs tactiles 4 x 8 (un par doigt)
  fill(TEXTE); textSize(16); text("Capteurs tactiles", x0 + 20, 140);
  int cw = 34, ch = 20, gx = x0 + 22;
  long[] somme = { 0, 0 };
  for (int d = 0; d < 2; d++) {
    int gy = 162 + d * 112;
    boolean frais = millis() - tactileT[d] < 1500;
    int maxv = 1; for (int v : tactile[d]) maxv = max(maxv, v);
    for (int v : tactile[d]) somme[d] += v;
    textSize(11); fill(GRIS);
    text("Doigt " + (d + 1) + (frais ? "   somme " + somme[d] + "   max " + maxv : "   pas de donnees"), x0 + 20, gy - 4);
    for (int y = 0; y < 4; y++) for (int x = 0; x < 8; x++) {
      int v = tactile[d][y * 8 + x];
      float t = constrain(v / 4095.0, 0, 1);
      fill(lerpColor(lerpColor(#1E2A38, ACCENT, min(1, t * 2)), ROUGE, max(0, t * 2 - 1)));
      stroke(BORD); rect(gx + x * cw, gy + y * ch, cw - 3, ch - 3, 3);
      fill(t > 0.5 ? #000000 : TEXTE); textSize(8); textAlign(CENTER, CENTER);
      text(v, gx + x * cw + cw / 2 - 1, gy + y * ch + ch / 2 - 1); textAlign(LEFT, BASELINE);
    }
  }
  // barre "prise" : il faut que les 2 doigts appuient
  float prise = constrain(min(somme[0], somme[1]) / 10000.0, 0, 1);
  textSize(11); fill(GRIS); text("Prise (doigt le moins charge)", x0 + 20, 386);
  fill(BORD); noStroke(); rect(x0 + 20, 392, 290, 10, 5);
  fill(prise > 0.6 ? ROUGE : VERT); rect(x0 + 20, 392, 290 * prise, 10, 5);

  // positions
  fill(TEXTE); textSize(16); text("Positions mesurees", x0 + 20, 428);
  textSize(12);
  for (int i = 0; i < 6; i++) {
    fill(GRIS); text(NOMS[i], x0 + 20, 448 + i * 15);
    fill(TEXTE); text(nf(mesure[i], 0, 1) + (i < 5 ? " deg" : " %"), x0 + 160, 448 + i * 15);
  }
  // journal
  fill(TEXTE); textSize(16); text("Messages du bras", x0 + 20, 545);
  textSize(11); fill(GRIS);
  for (int i = 0; i < journal.size(); i++) text(journal.get(i), x0 + 20, 568 + i * 18);
}

// ================================================================== 3D
// Le modele vient de la CAO (cad/export_modele_appli.py) : vraies pieces, en pose de reference (bras tendu
// vertical). Repere CAO : z vers le haut, origine = centre de J1 sur le dessus du socle (mm).
class Maillage { String seg, mat; PShape plein, fantome, ombre; }
ArrayList<Maillage> maillages = new ArrayList<Maillage>();
PVector[] axeO = new PVector[5], axeD = new PVector[5];
float[] pinceEcarts = { 1, 60 };
PVector outil = new PVector(0, 0, 590);
boolean modeleOk = false;
float[] SENS_VUE = { 1, 1, 1, 1, 1 };           // clic droit sur un curseur J1..J5 = inverser l'axe dans la vue
ArrayList<PVector> trace = new ArrayList<PVector>();

color couleurMatiere(String m) {
  if (m.equals("socle"))     return #262A31;
  if (m.equals("structure")) return #D9DEE6;
  if (m.equals("carter"))    return #2C3138;
  if (m.equals("couronne"))  return #434A55;
  if (m.equals("bride"))     return #FF8A1F;
  if (m.equals("moteur"))    return #121417;
  if (m.equals("pcb"))       return #1B6B55;
  if (m.equals("pince"))     return #FFC531;
  if (m.equals("patin"))     return #1A1C20;
  if (m.equals("metal"))     return #A9B1BC;
  return #888888;
}

// lecture des OBJ exportes (v / vn / f a//a) -> une seule forme par fichier (loadShape cree un objet par triangle)
float[] objPos, objNrm; int[] objTri;
void lireObj(String f) {
  String[] l = loadStrings(f);
  FloatList v = new FloatList(), n = new FloatList(); IntList t = new IntList();
  for (String ligne : l) {
    if (ligne.startsWith("v ")) { String[] q = splitTokens(ligne); v.append(float(q[1])); v.append(float(q[2])); v.append(float(q[3])); }
    else if (ligne.startsWith("vn ")) { String[] q = splitTokens(ligne); n.append(float(q[1])); n.append(float(q[2])); n.append(float(q[3])); }
    else if (ligne.startsWith("f ")) { String[] q = splitTokens(ligne); for (int k = 1; k <= 3; k++) t.append(int(split(q[k], '/')[0]) - 1); }
  }
  objPos = v.array(); objNrm = n.array(); objTri = t.array();
}
PShape forme(color c, boolean brillant, boolean normales) {
  PShape s = createShape();
  s.beginShape(TRIANGLES); s.noStroke(); s.fill(c);
  if (brillant) { s.specular(110); s.shininess(30); } else { s.specular(25); s.shininess(8); }
  for (int i : objTri) {
    if (normales) s.normal(objNrm[3 * i], objNrm[3 * i + 1], objNrm[3 * i + 2]);
    s.vertex(objPos[3 * i], objPos[3 * i + 1], objPos[3 * i + 2]);
  }
  s.endShape();
  return s;
}

void chargerModele() {
  String[] l = loadStrings("modele.txt");
  if (l == null) { log("data/modele.txt introuvable : modele 3D absent"); return; }
  for (String ligne : l) {
    String[] t = splitTokens(ligne);
    if (t.length == 0) continue;
    if (t[0].equals("maillage")) {
      Maillage m = new Maillage(); m.seg = t[1]; m.mat = t[2];
      color c = couleurMatiere(m.mat);
      boolean brillant = m.mat.equals("bride") || m.mat.equals("metal") || m.mat.equals("pince") || m.mat.equals("structure");
      lireObj(t[3]);
      m.plein = forme(c, brillant, true);
      m.fantome = forme(color(79, 163, 255, 55), false, true);
      m.ombre = forme(#07080A, false, false);
      maillages.add(m);
    } else if (t[0].equals("axe")) {
      int j = int(t[1]) - 1;
      axeO[j] = new PVector(float(t[2]), float(t[3]), float(t[4]));
      axeD[j] = new PVector(float(t[5]), float(t[6]), float(t[7]));
    } else if (t[0].equals("pince_ecarts")) {
      pinceEcarts = new float[t.length - 1];
      for (int i = 1; i < t.length; i++) pinceEcarts[i - 1] = float(t[i]);
    } else if (t[0].equals("outil")) outil = new PVector(float(t[1]), float(t[2]), float(t[3]));
  }
  String[] sv = loadStrings("sens_vue.txt");
  if (sv != null && sv.length > 0) { String[] t = splitTokens(sv[0]); for (int i = 0; i < min(5, t.length); i++) SENS_VUE[i] = float(t[i]) < 0 ? -1 : 1; }
  modeleOk = axeO[4] != null;
  if (modeleOk) preparerDemo();
}

// vue : orbite autour du bras. Glisser = tourner (le bras suit la souris), molette = zoom, double-clic = vue par defaut
final float AZ0 = -2.35, EL0 = 0.32;
float az = AZ0, el = EL0, zoom = 1.0;

void dessiner3D(int x0, int w, float alphaUi) {
  float cx = x0 + w / 2.0;
  // fond : degrade
  hint(DISABLE_DEPTH_TEST); noStroke();
  beginShape(QUADS); fill(#1A1F27); vertex(x0, 0); vertex(x0 + w, 0); fill(#0D0F12); vertex(x0 + w, height); vertex(x0, height); endShape();
  hint(ENABLE_DEPTH_TEST);
  if (!modeleOk) { fill(ORANGE); textAlign(CENTER); text("Modele 3D absent (dossier data/)", cx, height / 2); textAlign(LEFT); return; }

  pushMatrix();
  perspective(PI / 4.2, (float) width / height, 5, 20000);
  camera(cx, height / 2.0, (height / 2.0) / tan(PI / 8.4), cx, height / 2.0, 0, 0, 1, 0);
  translate(cx, height * 0.50, 0);
  scale(0.72 * zoom);
  rotateX(-el);                                                           // el > 0 : vue plongeante
  applyMatrix(1, 0, 0, 0,   0, 0, -1, 0,   0, -1, 0, 0,   0, 0, 0, 1);   // repere CAO (z en haut) -> ecran
  rotateZ(az);
  translate(0, 0, -200);                                                  // centre de l'orbite : mi-hauteur du bras

  // eclairage (directions dans le repere CAO)
  lightFalloff(1, 0, 0); ambientLight(46, 50, 58);
  lightSpecular(230, 225, 215); directionalLight(225, 220, 210, 0.45, 0.55, -0.7);   // lumiere principale
  lightSpecular(0, 0, 0);       directionalLight(55, 75, 110, -0.6, -0.4, -0.2);     // contre-jour bleute
  directionalLight(70, 52, 30, 0.1, -0.8, 0.6);                                       // liseré chaud par dessous

  sol();
  // ombre portee (projection sur la table, z = -10)
  float z0 = -10.0, lx = 0.45 / -0.7, ly = 0.55 / -0.7;
  hint(DISABLE_DEPTH_MASK);
  pushMatrix(); applyMatrix(1, 0, -lx, lx * z0,   0, 1, -ly, ly * z0,   0, 0, 0, z0 + 0.2,   0, 0, 0, 1);
  bras(mesure, 2); if (demoActive()) cube(true); popMatrix();
  hint(ENABLE_DEPTH_MASK);

  bras(mesure, 0);                                    // le bras tel qu'il est (position renvoyee)
  if (demoActive()) cube(false);
  boolean ecart = false;
  for (int i = 0; i < 6; i++) ecart |= abs(consigne[i] - mesure[i]) > (i < 5 ? 0.5 : 2);
  if (ecart && alphaUi > 0.5) { hint(DISABLE_DEPTH_MASK); bras(consigne, 1); hint(ENABLE_DEPTH_MASK); }   // fantome de la consigne

  // trace de l'outil
  PVector bout = pointOutil(mesure);
  if (trace.size() > 0 && PVector.dist(trace.get(trace.size() - 1), bout) > 60) trace.clear();   // saut : on repart
  if (trace.size() == 0 || PVector.dist(trace.get(trace.size() - 1), bout) > 1.5) { trace.add(bout); if (trace.size() > 160) trace.remove(0); }
  noLights(); noFill(); strokeWeight(2.2);
  beginShape();
  for (int i = 0; i < trace.size(); i++) { PVector p = trace.get(i); stroke(79, 163, 255, 230.0 * i / trace.size()); vertex(p.x, p.y, p.z); }
  endShape();
  strokeWeight(1); noStroke();
  pushMatrix(); translate(bout.x, bout.y, bout.z); fill(79, 163, 255, 70); sphere(7); fill(#BFE0FF); sphere(2.6); popMatrix();
  popMatrix();
  perspective(); camera(); noLights();
}

void sol() {
  noLights(); noStroke();
  float z = -10.3, R = 900;
  beginShape(TRIANGLE_FAN); fill(#23272E); vertex(0, 0, z);
  for (int i = 0; i <= 72; i++) { float a = TWO_PI * i / 72; fill(#0D0F12); vertex(R * cos(a), R * sin(a), z); }
  endShape();
  noFill(); strokeWeight(1);
  for (int r = 100; r <= 600; r += 100) {
    stroke(79, 163, 255, map(r, 100, 600, 60, 10));
    beginShape(); for (int i = 0; i <= 96; i++) { float a = TWO_PI * i / 96; vertex(r * cos(a), r * sin(a), z + 0.1); } endShape();
  }
  stroke(255, 92, 92, 70); line(0, 0, z + 0.2, 200, 0, z + 0.2);       // +X
  stroke(61, 220, 132, 70); line(0, 0, z + 0.2, 0, 200, z + 0.2);      // +Y
  noStroke();
  lights2();
}
void lights2() {   // retablit l'eclairage apres le sol (noLights l'a coupe)
  lightFalloff(1, 0, 0); ambientLight(46, 50, 58);
  lightSpecular(230, 225, 215); directionalLight(225, 220, 210, 0.45, 0.55, -0.7);
  lightSpecular(0, 0, 0);       directionalLight(55, 75, 110, -0.6, -0.4, -0.2);
  directionalLight(70, 52, 30, 0.1, -0.8, 0.6);
}

void tournerAutour(int j, float deg) {
  PVector o = axeO[j], d = axeD[j];
  translate(o.x, o.y, o.z); rotate(radians(SENS_VUE[j] * deg), d.x, d.y, d.z); translate(-o.x, -o.y, -o.z);
}

int imagePince(float pct) {   // image cle de la pince la plus proche de l'ouverture (0 % = fermee)
  float gap = map(constrain(pct, 0, 100), 0, 100, pinceEcarts[0], pinceEcarts[pinceEcarts.length - 1]);
  int best = 0;
  for (int i = 1; i < pinceEcarts.length; i++) if (abs(pinceEcarts[i] - gap) < abs(pinceEcarts[best] - gap)) best = i;
  return best;
}

// type : 0 = plein, 1 = fantome (consigne), 2 = ombre
void bras(float[] q, int type) {
  if (type == 2) noLights();
  String kPince = "pince" + imagePince(q[5]);
  pushMatrix();
  for (int s = 0; s <= 5; s++) {
    if (s > 0) tournerAutour(s - 1, q[s - 1]);
    String seg = str(s);
    for (Maillage m : maillages) {
      if (!(m.seg.equals(seg) || (s == 5 && m.seg.equals(kPince)))) continue;
      if (type == 1 && s == 0) continue;                    // pas de fantome pour le socle
      if (type == 2 && s == 0 && m.mat.equals("socle")) continue;
      shape(type == 0 ? m.plein : (type == 1 ? m.fantome : m.ombre));
    }
  }
  popMatrix();
  if (type == 2) lights2();
}

// ================================================================== demo : le bras prend un cube et le pose ailleurs
// (ecran d'attente). Angles calcules par cinematique inverse : pince verticale, cube de 30 mm sur la table.
final float CUBE = 30, Z_TABLE = -10, R_PRISE = 150, AZ_A = 110, AZ_B = -110, ROT_B = 90, PINCE_FERMEE = 50;   // tout reste dans les butees des curseurs
float[][] demoK; float[] demoDur, demoPause;
float demoT = -1;                       // >= 0 : temps impose (enregistrement d'une animation)
float demoTotal = 0, tFerme, tOuvre;
PVector cubeA, cubeB;

boolean demoActive() { return !connecte || demoT >= 0; }

float[] ikVertical(float r, float zt) {         // pince verticale, bout de pince a (r, zt) dans le plan du bras
  float L1 = axeO[2].z - axeO[1].z, L2 = axeO[3].z - axeO[2].z;
  float dz = zt + (outil.z - axeO[3].z) - axeO[1].z, d = sqrt(r * r + dz * dz);
  float q3 = degrees(acos(constrain((d * d - L1 * L1 - L2 * L2) / (2 * L1 * L2), -1, 1)));
  float q2 = degrees(atan2(r, dz)) - degrees(atan2(L2 * sin(radians(q3)), L1 + L2 * cos(radians(q3))));
  return new float[] { q2, q3, 180 - q2 - q3 };
}
float[] pose(float az, float[] b, float j5, float pince) { return new float[] { az, b[0], b[1], b[2], j5, pince }; }

void preparerDemo() {
  float zc = Z_TABLE + CUBE / 2;
  float[] haut = ikVertical(R_PRISE, zc + 28), bas = ikVertical(R_PRISE, zc), port = { 18, 40, 75 };
  float[] home = { 0, 0, 0, 0, 0, 100 };
  demoK = new float[][] {
    home,
    pose(AZ_A, haut, 0, 100),            // au-dessus du cube
    pose(AZ_A, bas, 0, 100),             // descend
    pose(AZ_A, bas, 0, PINCE_FERMEE),    // ferme
    pose(AZ_A, port, 0, PINCE_FERMEE),   // souleve
    pose(AZ_B, port, ROT_B, PINCE_FERMEE),  // transporte en tournant le poignet
    pose(AZ_B, haut, ROT_B, PINCE_FERMEE),
    pose(AZ_B, bas, ROT_B, PINCE_FERMEE),   // pose
    pose(AZ_B, bas, ROT_B, 100),         // ouvre
    pose(AZ_B, haut, ROT_B, 100),
    home };
  demoDur   = new float[] { 0,   1.6, 0.9, 0.8, 1.0, 1.8, 0.9, 0.9, 0.8, 0.9, 1.8 };
  demoPause = new float[] { 0.8, 0.2, 0.2, 0.3, 0.1, 0.2, 0.1, 0.2, 0.3, 0.1, 0.6 };
  demoTotal = 0; for (int i = 0; i < demoK.length; i++) { demoTotal += demoDur[i] + demoPause[i]; if (i == 3) tFerme = demoTotal; if (i == 7) tOuvre = demoTotal; }
  cubeA = pointOutil(demoK[2]); cubeB = pointOutil(demoK[7]);
}

float[] demoPose(float t) {
  if (demoK == null) return new float[] { 0, 0, 0, 0, 0, 100 };
  t = t % demoTotal;
  float acc = 0;
  for (int i = 0; i < demoK.length; i++) {
    float d = demoDur[i];
    if (i > 0 && t < acc + d) {                          // mouvement adouci entre deux poses
      float u = (t - acc) / d, e = 0.5 - 0.5 * cos(PI * u);
      float[] q = new float[6];
      for (int j = 0; j < 6; j++) q[j] = lerp(demoK[i - 1][j], demoK[i][j], e);
      return q;
    }
    acc += d;
    if (t < acc + demoPause[i]) return demoK[i].clone();
    acc += demoPause[i];
  }
  return demoK[0].clone();
}

float tempsDemo() { return demoT >= 0 ? demoT : millis() / 1000.0; }

void cube(boolean ombre) {
  if (demoK == null) return;
  float t = tempsDemo() % demoTotal;
  if (!ombre) { lights2(); fill(#FF8A1F); noStroke(); }
  pushMatrix();
  if (t >= tFerme && t < tOuvre) {                       // dans la pince : suit le bout de la pince
    for (int j = 0; j < 5; j++) tournerAutour(j, mesure[j]);
    translate(outil.x, outil.y, outil.z);
  } else {
    PVector c = t < tFerme ? cubeA : cubeB;
    float yaw = t < tFerme ? AZ_A : AZ_B + ROT_B;
    translate(c.x, c.y, Z_TABLE + CUBE / 2); rotateZ(radians(yaw));
  }
  if (ombre) { noLights(); fill(#07080A); }
  box(CUBE);
  popMatrix();
  if (ombre) lights2();
}

PVector pointOutil(float[] q) {
  PMatrix3D m = new PMatrix3D();
  for (int j = 0; j < 5; j++) {
    PVector o = axeO[j], d = axeD[j];
    m.translate(o.x, o.y, o.z); m.rotate(radians(SENS_VUE[j] * q[j]), d.x, d.y, d.z); m.translate(-o.x, -o.y, -o.z);
  }
  return m.mult(outil, null);
}

// ================================================================== onglet AXES (reassigner, comme les moteurs de Betaflight)
// 9 lignes : 0-2 = emplacements X Y Z du shield, 3-5 = Mini 1 2 3, 6-8 = capteurs Hold Resume CoolEn.
// choix[ligne] = axe relie (0 = J1 ... 4 = J5, 5 = pince). Dans un groupe de 3, choisir un axe deja pris echange les deux.
int onglet = 0;
String[] LIGNES = { "Shield X", "Shield Y", "Shield Z", "Mini 1", "Mini 2", "Mini 3", "Hold (A1)", "Resume (A2)", "CoolEn (A3)" };
String[] AXES = { "J1", "J2", "J3", "J4", "J5", "Pince" };
int[] USINE = { 1, 2, 0, 5, 4, 3, 5, 4, 3 };      // cablage de la doc
int[] choix = USINE.clone(), actuel = USINE.clone();
boolean[] confirme = new boolean[6];              // sortie essayee puis axe clique
int[] capteurVu = { -1, -1, -1 };                 // capteur (0-2) qui a tourne pendant l'essai de chaque Mini
int essaiN = 0, essaiT = 0;                       // sortie en cours d'essai (1-6), 0 = aucune
int enAttente = -1;                               // ligne dont on attend le clic
boolean assistant = false, mapRecue = false;
Bouton[] bTest = new Bouton[6]; Bouton[][] bChoix = new Bouton[9][3];
Bouton bAssistant, bAppliquer, bAnnuler, bUsine;

void preparerAxes() {
  for (int i = 0; i < 9; i++) {
    int y = yLigne(i);
    if (i < 6) bTest[i] = new Bouton("Tester", VX0 + 125, y, 80, 30);
    for (int k = 0; k < 3; k++) bChoix[i][k] = new Bouton(AXES[(i < 3 ? 0 : 3) + k], VX0 + 225 + k * 82, y, 76, 30);
  }
  bAssistant = new Bouton("TOUT TESTER", VX0 + 20, 688, 150, 40);
  bAppliquer = new Bouton("APPLIQUER", VX0 + 182, 688, 150, 40);
  bAnnuler   = new Bouton("Annuler", VX0 + 344, 688, 130, 40);
  bUsine     = new Bouton("Cablage d'origine", VX0 + 486, 688, 160, 40);
}
int yLigne(int i) { return 168 + i * 46 + (i / 3) * 32; }

void ouvrirAxes() {
  ecrire("STOP"); remettreCurseurs(); onglet = 1; arrayCopy(actuel, choix);
  essaiN = 0; enAttente = -1; assistant = false;
  java.util.Arrays.fill(confirme, false); java.util.Arrays.fill(capteurVu, -1);
  ecrire("MAP?");
}
void quitterAxes() { if (onglet == 1) { if (essaiN > 0) ecrire("STOP"); essaiN = 0; assistant = false; enAttente = -1; onglet = 0; remettreCurseurs(); } }
void remettreCurseurs() { for (int i = 0; i < 6; i++) { consigne[i] = curseurs[i].val = mesure[i]; aEnvoyer[i] = false; } }
void remettreConsignes() { for (int i = 0; i < 6; i++) { mesure[i] = consigne[i] = curseurs[i].val = (i < 5 ? 0 : 100); aEnvoyer[i] = false; } trace.clear(); }

// MAP : emplacement de J1 J2 J3, puis Mini de pince J5 J4, puis capteur de pince J5 J4 (1 a 3)
String mapTexte(int[] c) {
  int[] v = new int[9];
  for (int i = 0; i < 3; i++) { v[c[i]] = i + 1; v[3 + 5 - c[3 + i]] = i + 1; v[6 + 5 - c[6 + i]] = i + 1; }
  return "MAP " + join(nf(v, 0), " ");
}
boolean mapValide(int[] c) {
  for (int g = 0; g < 3; g++) { int vus = 0; for (int i = 0; i < 3; i++) { int a = c[g * 3 + i] - (g == 0 ? 0 : 3); if (a < 0 || a > 2) return false; vus |= 1 << a; } if (vus != 7) return false; }
  return true;
}
void envoyerMapMemorisee() {
  String[] l = loadStrings(dataPath("affectation.txt"));
  if (l != null && l.length > 0) {
    int[] c = int(splitTokens(l[0]));
    if (c.length == 9 && mapValide(c)) { ecrire(mapTexte(c)); return; }
  }
  ecrire("MAP?");
}
void recevoirMap(String l) {
  int[] v = int(split(l, ','));                       // A, puis 9 valeurs, puis 1 si l'affectation a change
  if (v.length < 11) return;
  int[] c = new int[9];
  for (int i = 0; i < 9; i++) if (v[1 + i] < 1 || v[1 + i] > 3) return;
  for (int i = 0; i < 3; i++) { c[v[1 + i] - 1] = i; c[3 + v[4 + i] - 1] = 5 - i; c[6 + v[7 + i] - 1] = 5 - i; }
  if (!mapValide(c)) return;
  arrayCopy(c, actuel); mapRecue = true;
  if (v[10] == 1) { modeDemande = 'O'; remettreConsignes(); }
  boolean touche = enAttente >= 0; for (boolean b : confirme) touche |= b;
  if (v[10] == 1 || !touche) arrayCopy(actuel, choix);
}

void tester(int i) { essaiN = i + 1; essaiT = millis(); enAttente = i; confirme[i] = false; if (i >= 3) capteurVu[i - 3] = -1; ecrire("TEST " + (i + 1)); }
void suivant() { int i = 0; while (i < 6 && confirme[i]) i++; if (i < 6) tester(i); else { assistant = false; enAttente = -1; log("Test fini : clique APPLIQUER"); } }
void finEssai(String l) {
  int[] v = int(split(l, ','));
  if (v.length < 5) { essaiN = 0; assistant = false; enAttente = -1; return; }     // F,0 : interrompu (STOP)
  int i = v[1] - 1; if (i + 1 != essaiN) return;
  essaiN = 0;
  if (i >= 3) {                                                                     // quel capteur a tourne avec ce moteur ?
    int best = 0; for (int k = 1; k < 3; k++) if (v[2 + k] > v[2 + best]) best = k;
    if (v[2 + best] >= 40) { capteurVu[i - 3] = best; if (confirme[i]) choisir(6 + best, choix[i]); }
  }
  if (assistant && confirme[i]) suivant();
}
void choisir(int ligne, int axe) {                    // echange dans le groupe de 3 : chaque axe reste utilise une seule fois
  int g = ligne / 3 * 3;
  for (int k = g; k < g + 3; k++) if (k != ligne && choix[k] == axe) {
    if (g < 6 && confirme[k]) { log(AXES[axe] + " deja choisi pour " + LIGNES[k] + " : reteste " + LIGNES[k]); confirme[k] = false; }
    choix[k] = choix[ligne];
  }
  choix[ligne] = axe;
}

void clicAxes() {
  for (int i = 0; i < 6; i++) if (bTest[i].dedans()) { if (essaiN == 0) { assistant = false; tester(i); } return; }
  for (int i = 0; i < 9; i++) for (int k = 0; k < 3; k++) if (bChoix[i][k].dedans()) {
    choisir(i, (i < 3 ? 0 : 3) + k);
    if (i < 6 && i == enAttente) {
      confirme[i] = true; enAttente = -1;
      if (i >= 3 && capteurVu[i - 3] >= 0) choisir(6 + capteurVu[i - 3], choix[i]);
      if (assistant && essaiN == 0) suivant();
    }
    return;
  }
  if (essaiN > 0) return;                              // le reste attend la fin de l'essai
  if (bAssistant.dedans()) { java.util.Arrays.fill(confirme, false); java.util.Arrays.fill(capteurVu, -1); assistant = true; suivant(); return; }
  if (bAnnuler.dedans()) { arrayCopy(actuel, choix); java.util.Arrays.fill(confirme, false); enAttente = -1; assistant = false; return; }
  if (bUsine.dedans()) { arrayCopy(USINE, choix); java.util.Arrays.fill(confirme, false); enAttente = -1; assistant = false; return; }
  if (bAppliquer.dedans() && !java.util.Arrays.equals(choix, actuel)) {
    saveStrings(dataPath("affectation.txt"), new String[] { join(nf(choix, 0), " ") });
    ecrire(mapTexte(choix)); assistant = false; enAttente = -1; java.util.Arrays.fill(confirme, false);
  }
}

void panneauAxes() {
  if (essaiN > 0 && millis() - essaiT > 20000) { essaiN = 0; assistant = false; enAttente = -1; log("Pas de reponse au test : televerse le nouveau firmware"); }
  int x = VX0 + 20;
  noStroke(); fill(FOND); rect(VX0 - 10, 0, VW + 20, height);
  fill(TEXTE); textSize(18); text("Reassigner les axes", x, 72);
  textSize(12);
  if (!mapRecue) { fill(ORANGE); text("Le bras ne repond pas a MAP : televerse le nouveau firmware_bras_complet.", x, 96); }
  else if (enAttente >= 0) { fill(ORANGE); text(LIGNES[enAttente] + (essaiN > 0 ? " bouge lentement puis revient" : " a fini de bouger") + " : clique sur l'axe qui a bouge.", x, 96); }
  else { fill(GRIS); text("Chaque sortie bouge lentement, tu cliques sur l'axe qui a bouge. ESPACE = STOP.", x, 96); }
  fill(GRIS); text("Avant : degage autour du bras et ouvre la pince a moitie.", x, 114);
  String[] titres = { "Moteurs pas a pas", "Moteurs BLDC", "Capteurs magnetiques (reconnus pendant le test des Mini)" };
  for (int i = 0; i < 9; i++) {
    int y = yLigne(i);
    if (i % 3 == 0) { fill(ACCENT); textSize(12); text(titres[i / 3], x, y - 12); }
    if (i == enAttente) { noStroke(); fill(PANNEAU); rect(x - 8, y - 6, VW - 24, 42, 8); }
    fill(TEXTE); textSize(13); text(LIGNES[i], x, y + 20);
    if (i < 6) { bTest[i].actif = essaiN == i + 1; bTest[i].txt = essaiN == i + 1 ? "..." : "Tester"; bTest[i].dessiner(); }
    for (int k = 0; k < 3; k++) { bChoix[i][k].actif = choix[i] == (i < 3 ? 0 : 3) + k; bChoix[i][k].dessiner(); }
    textSize(12);
    String etat = ""; color c = GRIS;
    if (choix[i] != actuel[i]) { etat = "avant : " + AXES[actuel[i]]; c = ORANGE; }
    else if (i < 6 && confirme[i]) { etat = "verifie"; c = VERT; }
    if (i >= 3 && i < 6 && capteurVu[i - 3] >= 0) etat += (etat.equals("") ? "" : ", ") + "capteur " + split(LIGNES[6 + capteurVu[i - 3]], ' ')[0];
    else if (i >= 3 && i < 6 && confirme[i] && essaiN == 0) etat += ", sans capteur";
    fill(c); text(etat, VX0 + 482, y + 20);
  }
  bAssistant.actif = assistant; bAppliquer.actif = !java.util.Arrays.equals(choix, actuel);
  bAssistant.dessiner(); bAppliquer.dessiner(); bAnnuler.dessiner(); bUsine.dessiner();
  fill(ORANGE); textSize(12);
  text("Avant APPLIQUER : bras droit (pose zero) et pince ouverte a fond. Cette pose devient le 0.", x, 758);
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
  if (bOngletPilote.dedans()) { quitterAxes(); return; }
  if (bOngletAxes.dedans()) { if (onglet == 0) ouvrirAxes(); return; }
  if (onglet == 1) {                                          // pendant la reassignation, les curseurs sont bloques
    if (bStop.dedans()) ecrire("STOP"); else clicAxes();
    return;
  }
  if (mouseEvent.getCount() == 2 && mouseX > VX0 && mouseX < VX0 + VW) { az = AZ0; el = EL0; zoom = 1; return; }
  if (mouseButton == RIGHT) {                                 // clic droit sur un curseur J1..J5 : inverser l'axe dans la vue
    for (int i = 0; i < 5; i++) if (curseurs[i].survol()) {
      SENS_VUE[i] = -SENS_VUE[i];
      saveStrings(dataPath("sens_vue.txt"), new String[] { join(nfs(SENS_VUE, 0, 0), " ") });
      log("Vue : sens de J" + (i + 1) + (SENS_VUE[i] > 0 ? " normal" : " inverse")); return;
    }
    return;
  }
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
  if (glisseVue) { az += (mouseX - pmouseX) * 0.008; el = constrain(el + (mouseY - pmouseY) * 0.006, -0.15, 1.45); }
}
void mouseReleased() { for (Curseur c : curseurs) c.glisse = false; cVitesse.glisse = false; glisseVue = false; }
void mouseWheel(MouseEvent e) { if (onglet == 0 && mouseX > VX0 && mouseX < VX0 + VW) zoom = constrain(zoom * (1 - e.getCount() * 0.08), 0.4, 3); }
void keyPressed() {
  if (!connecte) return;
  if (key == ' ') ecrire("STOP");                                   // espace = STOP
  if (onglet == 0 && (key == 'd' || key == 'D')) { ecrire("DIAG"); log("Test cablage : mesure les IN des Mini au multimetre (espace = fin)"); }
}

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
  boolean survol() { return mouseX > x - 10 && mouseX < x + w + 10 && mouseY > y - 14 && mouseY < y + 28; }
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
