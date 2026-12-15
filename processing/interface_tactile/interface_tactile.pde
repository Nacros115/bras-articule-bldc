/*
 * Interface des capteurs tactiles de la pince (DFRobot SEN0705, 4 x 8) - Processing 4.
 * A utiliser avec le sketch Arduino firmware_arduino/capteurs_tactiles_dfrobot.
 *
 * Port : COM5 a 500000 bauds (modifiable ci-dessous). S'il n'est pas trouve, la liste des ports
 * s'affiche : appuyer sur le chiffre du bon port.
 *
 * Clavier : T tare | P pause | F 20/50 Hz | +/- seuil du capteur | B/N bruit (calcul de la force)
 *           E enregistrement CSV | C reconnexion | M miroir gauche/droite
 */
import processing.serial.*;

String PORT = "COM5";
int BAUD = 500000;

final int ROWS = 4, COLS = 8, N = ROWS * COLS;
Serial port;
String etat = "non connecte";
String dernierMessage = "";

int[][] brut = new int[2][N];
int[][] tare = new int[2][N];
boolean[] valide = {false, false};
boolean[] vu = {false, false};             // au moins une trame recue pour ce doigt
String[] info = {"", ""};
int[] trames = {0, 0};
float[] hz = {0, 0};
int tHz = 0;

int seuil = 50;          // seuil interne du capteur (commande S)
int bruit = 30;          // valeurs sous la tare + bruit ignorees pour la force
boolean freq50 = false, enPause = false, miroir = false;

final int HIST = 300;    // ~15 s a 20 Hz
float[][] hist = new float[2][HIST];
int histPos = 0;

PrintWriter csv = null;
String csvNom = "";

String[] ports = new String[0];
boolean choixPort = false;

// boutons : x, y, w, h, libelle, touche
String[][] boutons = {
  {"Tare (T)", "T"}, {"Pause (P)", "P"}, {"20/50 Hz (F)", "F"}, {"Seuil - (-)", "-"},
  {"Seuil + (+)", "+"}, {"Bruit - (B)", "B"}, {"Bruit + (N)", "N"}, {"CSV (E)", "E"},
  {"Miroir (M)", "M"}, {"Reconnecter (C)", "C"}
};

void setup() {
  size(1180, 760);
  surface.setTitle("Pince - capteurs tactiles");
  textFont(createFont("SansSerif", 14));
  connecter();
}

void connecter() {
  if (port != null) { port.stop(); port = null; }
  ports = Serial.list();
  String trouve = null;
  for (String p : ports) if (p.equalsIgnoreCase(PORT)) trouve = p;
  if (trouve == null) {
    etat = PORT + " introuvable";
    choixPort = true;
    return;
  }
  ouvrir(trouve);
}

void ouvrir(String nom) {
  try {
    port = new Serial(this, nom, BAUD);
    port.clear();
    port.bufferUntil('\n');
    PORT = nom;
    etat = "connecte a " + nom + " (" + BAUD + " bauds)";
    choixPort = false;
    valide[0] = valide[1] = false;
    vu[0] = vu[1] = false;
  } catch (Exception e) {
    etat = "impossible d'ouvrir " + nom + " (deja utilise par le moniteur serie ?)";
    port = null;
    choixPort = true;
  }
}

void envoyer(String cmd) {
  if (port != null) port.write(cmd + "\n");
}

void serialEvent(Serial p) {
  String l = p.readStringUntil('\n');
  if (l == null) return;
  l = trim(l);
  if (l.length() < 2) return;
  String[] f = split(l, ',');
  try {
    if (f[0].equals("D") && f.length >= 3) {
      int k = int(f[1]);
      if (k < 0 || k > 1) return;
      vu[k] = true;
      boolean ok = f[2].equals("1") && f.length >= 3 + N;
      valide[k] = ok;
      if (ok) {
        for (int i = 0; i < N; i++) brut[k][i] = int(f[3 + i]);
        trames[k]++;
        if (csv != null) {
          StringBuilder sb = new StringBuilder();
          sb.append(millis()).append(',').append(k);
          for (int i = 0; i < N; i++) sb.append(',').append(brut[k][i] - tare[k][i]);
          csv.println(sb.toString());
        }
      }
    } else if (f[0].equals("I") && f.length >= 5) {
      int k = int(f[1]);
      if (k >= 0 && k <= 1) info[k] = "VID " + f[2] + "  PID " + f[3] + "  v" + f[4];
    } else if (f[0].equals("M")) {
      dernierMessage = l.substring(2);
    }
  } catch (Exception e) {
    // trame tronquee : ignoree
  }
}

int force(int k) {
  int s = 0;
  for (int i = 0; i < N; i++) {
    int d = brut[k][i] - tare[k][i];
    if (d > bruit) s += d - bruit;
  }
  return s;
}

int maxi(int k) {
  int m = 0;
  for (int i = 0; i < N; i++) m = max(m, brut[k][i] - tare[k][i]);
  return m;
}

// centre de pression (colonne, ligne), ou null si rien ne touche
float[] centre(int k) {
  float sx = 0, sy = 0, sw = 0;
  for (int r = 0; r < ROWS; r++)
    for (int c = 0; c < COLS; c++) {
      float d = brut[k][r * COLS + c] - tare[k][r * COLS + c] - bruit;
      if (d > 0) { sx += d * c; sy += d * r; sw += d; }
    }
  if (sw <= 0) return null;
  return new float[] {sx / sw, sy / sw};
}

color couleur(float v) {          // 0..1 -> bleu, cyan, vert, jaune, rouge
  v = constrain(v, 0, 1);
  color[] c = {color(20, 30, 90), color(0, 150, 220), color(40, 190, 80), color(250, 210, 30), color(230, 40, 30)};
  float x = v * (c.length - 1);
  int i = min(int(x), c.length - 2);
  return lerpColor(c[i], c[i + 1], x - i);
}

void draw() {
  background(245);
  // frequence mesuree
  if (millis() - tHz >= 1000) {
    for (int k = 0; k < 2; k++) { hz[k] = trames[k] * 1000.0 / max(1, millis() - tHz); trames[k] = 0; }
    tHz = millis();
  }
  // historique des forces
  if (frameCount % 3 == 0 && !enPause) {
    for (int k = 0; k < 2; k++) hist[k][histPos] = valide[k] ? force(k) : 0;
    histPos = (histPos + 1) % HIST;
  }

  fill(30); textSize(20); textAlign(LEFT, TOP);
  text("Capteurs tactiles de la pince", 20, 14);
  textSize(13);
  fill(port != null ? color(20, 130, 40) : color(190, 30, 30));
  text(etat, 20, 42);
  fill(90);
  text("seuil capteur " + seuil + "   bruit " + bruit + "   " + (freq50 ? "50" : "20") + " Hz" +
       (enPause ? "   EN PAUSE" : "") + (csv != null ? "   ENREGISTREMENT " + csvNom : ""), 330, 42);
  if (dernierMessage.length() > 0) { fill(120, 80, 0); text("carte : " + dernierMessage, 20, 62); }

  int[] ordre = miroir ? new int[] {1, 0} : new int[] {0, 1};
  for (int p = 0; p < 2; p++) dessinerDoigt(ordre[p], 20 + p * 580, 90);
  dessinerHistorique(20, 470, 1140, 170);
  dessinerBoutons(20, 660);
  if (choixPort) dessinerChoixPort();
}

void dessinerDoigt(int k, int x0, int y0) {
  int cw = 64, ch = 64;
  fill(30); textSize(17); textAlign(LEFT, TOP);
  text("Doigt " + (k == 0 ? "A" : "B"), x0, y0);
  textSize(12); fill(110);
  String st = !vu[k] ? "aucune donnee" : (valide[k] ? String.format("%.0f Hz", hz[k]) : "CAPTEUR MUET");
  text(info[k] + "   " + st, x0 + 90, y0 + 4);

  int gy = y0 + 28;
  int m = max(400, maxi(0), maxi(1));        // meme echelle pour les deux doigts
  for (int r = 0; r < ROWS; r++)
    for (int c = 0; c < COLS; c++) {
      int cc = miroir ? COLS - 1 - c : c;
      int d = brut[k][r * COLS + cc] - tare[k][r * COLS + cc];
      float v = valide[k] ? max(0, d) / float(m) : 0;
      fill(valide[k] ? couleur(v) : color(200));
      stroke(255); strokeWeight(2);
      rect(x0 + c * cw, gy + r * ch, cw, ch, 6);
      fill(v > 0.55 ? 0 : 255); textAlign(CENTER, CENTER); textSize(13);
      if (valide[k]) text(d, x0 + c * cw + cw / 2, gy + r * ch + ch / 2);
    }
  noStroke();
  // centre de pression
  float[] cp = valide[k] ? centre(k) : null;
  if (cp != null) {
    float cx = miroir ? COLS - 1 - cp[0] : cp[0];
    float px = x0 + cx * cw + cw / 2, py = gy + cp[1] * ch + ch / 2;
    stroke(255); strokeWeight(3); noFill(); ellipse(px, py, 26, 26);
    stroke(0); strokeWeight(1.5); line(px - 9, py, px + 9, py); line(px, py - 9, px, py + 9);
    noStroke();
  }
  // force totale
  int f = valide[k] ? force(k) : 0;
  int by = gy + ROWS * ch + 14;
  fill(225); rect(x0, by, COLS * cw, 22, 5);
  fill(f > 0 ? color(230, 90, 30) : color(180));
  rect(x0, by, constrain(f / 4000.0, 0, 1) * COLS * cw, 22, 5);
  fill(20); textAlign(LEFT, CENTER); textSize(13);
  text("force " + f + "   max " + (valide[k] ? maxi(k) : 0) + (f > 0 ? "   CONTACT" : ""), x0 + 8, by + 11);
}

void dessinerHistorique(int x0, int y0, int w, int h) {
  fill(255); stroke(210); rect(x0, y0, w, h, 6); noStroke();
  float m = 500;
  for (int k = 0; k < 2; k++) for (int i = 0; i < HIST; i++) m = max(m, hist[k][i]);
  color[] col = {color(30, 110, 220), color(230, 90, 30)};
  for (int k = 0; k < 2; k++) {
    stroke(col[k]); strokeWeight(2); noFill();
    beginShape();
    for (int i = 0; i < HIST; i++) {
      float v = hist[k][(histPos + i) % HIST];
      vertex(x0 + i * w / float(HIST - 1), y0 + h - 8 - v / m * (h - 24));
    }
    endShape();
    noStroke(); fill(col[k]); textAlign(LEFT, TOP); textSize(12);
    text("doigt " + (k == 0 ? "A" : "B"), x0 + 10 + k * 70, y0 + 6);
  }
  fill(120); textAlign(RIGHT, TOP);
  text("force totale, ~15 s  (max " + int(m) + ")", x0 + w - 10, y0 + 6);
}

void dessinerBoutons(int x0, int y0) {
  textAlign(CENTER, CENTER); textSize(13);
  for (int i = 0; i < boutons.length; i++) {
    int bx = x0 + (i % 5) * 228, byy = y0 + (i / 5) * 46;
    boolean sur = mouseX > bx && mouseX < bx + 218 && mouseY > byy && mouseY < byy + 38;
    fill(sur ? color(60, 120, 200) : color(80, 90, 105));
    rect(bx, byy, 218, 38, 6);
    fill(255); text(boutons[i][0], bx + 109, byy + 19);
  }
}

void dessinerChoixPort() {
  fill(0, 160); rect(0, 0, width, height);
  fill(255); rect(width / 2 - 260, 150, 520, 120 + 28 * max(1, ports.length), 10);
  fill(20); textAlign(LEFT, TOP); textSize(16);
  text(PORT + " n'est pas disponible. Choisis le port :", width / 2 - 240, 170);
  textSize(14);
  if (ports.length == 0) text("aucun port serie : branche la carte puis appuie sur C", width / 2 - 240, 210);
  for (int i = 0; i < ports.length && i < 9; i++) text((i + 1) + "  ->  " + ports[i], width / 2 - 240, 210 + i * 28);
  fill(120); text("C : rafraichir la liste", width / 2 - 240, 230 + 28 * max(1, ports.length));
}

void mousePressed() {
  for (int i = 0; i < boutons.length; i++) {
    int bx = 20 + (i % 5) * 228, byy = 660 + (i / 5) * 46;
    if (mouseX > bx && mouseX < bx + 218 && mouseY > byy && mouseY < byy + 38) action(boutons[i][1].charAt(0));
  }
}

void keyPressed() {
  if (choixPort && key >= '1' && key <= '9') {
    int i = key - '1';
    if (i < ports.length) ouvrir(ports[i]);
    return;
  }
  action(Character.toUpperCase(key));
}

void action(char c) {
  switch (c) {
  case 'T':
    for (int k = 0; k < 2; k++) arrayCopy(brut[k], tare[k]);
    dernierMessage = "tare faite (ne rien toucher pendant la tare)";
    break;
  case 'P':
    enPause = !enPause; envoyer("P"); break;
  case 'F':
    freq50 = !freq50; envoyer(freq50 ? "R50" : "R20"); break;
  case '+': case '=':
    seuil = min(4095, seuil + 10); envoyer("S" + seuil); break;
  case '-':
    seuil = max(0, seuil - 10); envoyer("S" + seuil); break;
  case 'N':
    bruit = min(1000, bruit + 5); break;
  case 'B':
    bruit = max(0, bruit - 5); break;
  case 'M':
    miroir = !miroir; break;
  case 'C':
    connecter(); break;
  case 'E':
    if (csv == null) {
      csvNom = "tactile_" + nf(year(), 4) + nf(month(), 2) + nf(day(), 2) + "_" + nf(hour(), 2) + nf(minute(), 2) + nf(second(), 2) + ".csv";
      csv = createWriter(csvNom);
      StringBuilder h = new StringBuilder("ms,doigt");
      for (int r = 0; r < ROWS; r++) for (int cc = 0; cc < COLS; cc++) h.append(",L").append(r).append("C").append(cc);
      csv.println(h.toString());
    } else {
      csv.flush(); csv.close(); csv = null;
      dernierMessage = "enregistre dans le dossier du sketch : " + csvNom;
    }
    break;
  }
}

void exit() {
  if (csv != null) { csv.flush(); csv.close(); }
  if (port != null) port.stop();
  super.exit();
}
