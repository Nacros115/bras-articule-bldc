"""Schema de cablage 2D du bras PULPY (FPB-RA6T3 + shield CNC + 3 SimpleFOC Mini v2). Sortie : docs/cablage_2D.png"""
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch

BG, PAN, TXT, GRIS = "#121417", "#1B1F24", "#E6E9EE", "#8A93A0"
C12, CGND, C33, C5 = "#FF5C5C", "#9AA3AF", "#FFB020", "#FF8A1F"
CM = ["#4FA3FF", "#3DDC84", "#C77DFF"]          # Mini 1 / 2 / 3
CSIG = "#F4E04D"

fig = plt.figure(figsize=(22, 13.5), dpi=110, facecolor=BG)
ax = fig.add_axes([0, 0, 1, 1]); ax.set_xlim(0, 220); ax.set_ylim(0, 135); ax.axis("off"); ax.set_facecolor(BG)


def boite(x, y, w, h, titre, sous="", col="#2A3038", tc=TXT):
    ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.4,rounding_size=1.6", fc=PAN, ec=col, lw=2.2))
    ax.text(x + w / 2, y + h - 2.6, titre, ha="center", va="center", color=tc, fontsize=13, fontweight="bold")
    if sous: ax.text(x + w / 2, y + h - 5.6, sous, ha="center", va="center", color=GRIS, fontsize=9.5)


def borne(x, y, nom, cote="d", col=TXT):
    ax.plot(x, y, "o", ms=6.5, color=col, mec=BG, mew=1.2, zorder=5)
    ax.text(x + (1.4 if cote == "d" else -1.4), y, nom, ha="left" if cote == "d" else "right", va="center", color=TXT, fontsize=9.5, zorder=6)


def fil(pts, col, lw=2.4, ls="-"):
    xs, ys = zip(*pts); ax.plot(xs, ys, color=col, lw=lw, ls=ls, solid_capstyle="round", zorder=3)


ax.text(4, 131, "PULPY - câblage électronique du bras", color=TXT, fontsize=21, fontweight="bold", va="center")
ax.text(4, 127, "FPB-RA6T3 + shield CNC V3 (3 × TMC2209)  ·  3 × SimpleFOC Mini v2  ·  alimentation 12 V commune  ·  firmware_bras_complet.ino",
        color=GRIS, fontsize=11, va="center")

# ------------------------------------------------------------------ carte FPB + shield (centre)
FX, FY, FW, FH = 72, 18, 50, 100
boite(FX, FY, FW, FH, "FPB-RA6T3 + shield CNC", "", col="#3A4250")
ax.add_patch(FancyBboxPatch((FX + 3, FY + 52), FW - 6, 33, boxstyle="round,pad=0.3,rounding_size=1", fc="#3A1518", ec="#B23A3A", lw=1.6))
ax.text(FX + FW / 2, FY + 82.5, "shield CNC V3 (rouge) enfiché sur la FPB", color="#FF9A9A", fontsize=10, ha="center", fontweight="bold")

# broches cote gauche (alim, serie, pas-a-pas)
gauche = [("VIN 12 V (bornier shield)", 112, C12), ("GND", 108.5, CGND),
          ("D2 / D5  → X  (J2)", 80, CSIG), ("D3 / D6  → Y  (J3)", 76, CSIG), ("D4 / D7  → Z  (J1)", 72, CSIG), ("D8 → EN (actif bas)", 68, CSIG),
          ("A1 (HOLD) ← PWM AS5048A pince", 62, "#FF7EB6"), ("A2 (RESUME) ← PWM AS5048A J5", 58.5, "#FF7EB6"),
          ("A3 (COOLEN) ← PWM AS5048A J4", 55, "#FF7EB6"),
          ("D0  RX  ← J-Link", 44, CSIG), ("D1  TX  → J-Link", 40.5, CSIG),
          ("D11 TX (Z-limit) → RX tactile 1", 35, "#6EE7F9"), ("D12 RX (SpnEn) ← TX tactile 1", 32, "#6EE7F9"),
          ("Pmod1-7 → RX tactile 2 (9600)", 28.5, "#22D3EE"), ("Pmod1-8 ← TX tactile 2 (9600)", 25.5, "#22D3EE"),
          ("5 V / GND", 22, C5)]
for nom, y, c in gauche: borne(FX, y, nom, "d", c)
# broches cote droit (PWM des Mini)
droite = [("D9  (X-limit)", 112, CM[0]), ("D10 (Y-limit)", 108.5, CM[0]), ("Pmod2 broche 1  (P103)", 105, CM[0]),
          ("SDA  (P101)", 96, CM[1]), ("SCL  (P100)", 92.5, CM[1]), ("J3 broche 9  (P213)", 89, CM[1]),
          ("Pmod2 broche 4  (P102)", 46, CM[2]), ("J3 broche 10  (P212)", 42.5, CM[2]), ("Pmod2 broche 7  (P205)", 39, CM[2]),
          ("3V3", 30, C33), ("GND", 26.5, CGND)]
for nom, y, c in droite: borne(FX + FW, y, nom, "g", c)
ax.text(FX + FW - 2, FY + 47.5, "micro-USB : alimentation + programmation\n+ port série de l'appli (J-Link → D0/D1)\nshield : broche 5V pliée → 3V3 FPB", ha="right", va="center", color=GRIS, fontsize=9.5)
ax.text(FX + FW - 2, FY + 33, "D9 D10 D11 D12 A1 A2 A3 : prendre le\nsignal sur les connecteurs du shield\n(X-, Y-, Z-limit, SpnEn, Hold, Resume, CoolEn)",
        ha="right", va="center", color=GRIS, fontsize=8.8)

# ------------------------------------------------------------------ alim 12 V
boite(3, 104, 30, 18, "Alimentation 12 V", "≥ 5 A conseillé", col=C12)
borne(33, 114, "+12 V", "g", C12); borne(33, 109, "GND", "g", CGND)
fil([(33, 114), (52, 114), (52, 112), (FX, 112)], C12, 3.2)
fil([(33, 109), (55, 109), (55, 108.5), (FX, 108.5)], CGND, 3.2)

# ------------------------------------------------------------------ TMC2209 -> NEMA
boite(3, 62, 34, 36, "3 × TMC2209", "sur le shield : X, Y, Z", col="#B23A3A")
for i, (ax_, j, mot) in enumerate((("X", "J2 épaule", "NEMA17 42×40"), ("Y", "J3 coude", "NEMA17 42×23"), ("Z", "J1 base", "NEMA17 42×23"))):
    y = 88 - i * 8.5
    ax.text(6, y, f"{ax_} → {j}", color=TXT, fontsize=10.5, fontweight="bold", va="center")
    ax.text(6, y - 3, f"{mot} · 4 fils A1 A2 B1 B2", color=GRIS, fontsize=9, va="center")
ax.text(20, 64.5, "cavaliers MS1 + MS2 posés = 1/16\nVref ≈ 1,1 V (42×23) / 1,4 V (42×40)", color=C33, fontsize=8.8, ha="center", va="center")
fil([(37, 80), (FX, 80)], CSIG, 1.4, ":"); fil([(37, 76), (FX, 76)], CSIG, 1.4, ":"); fil([(37, 72), (FX, 72)], CSIG, 1.4, ":")

# ------------------------------------------------------------------ 3 x AS5048A
CA = "#FF7EB6"
boite(3, 45.5, 30, 15, "3 × AS5048A (PWM)", "3V3 + 5V → 3,3 V · GND", col=CA)
for (nom, y, ym, xv) in (("PWM pince", 52, 62, 44), ("PWM J5", 49.5, 58.5, 47), ("PWM J4", 47, 55, 50)):
    borne(33, y, nom, "g", CA); fil([(33, y), (xv, y), (xv, ym), (FX, ym)], CA)

# ------------------------------------------------------------------ J-Link
boite(3, 33, 30, 10.5, "J-Link (micro-USB)", "port série de l'appli, interne", col=CSIG)
borne(33, 39.5, "TX", "g", CSIG); borne(33, 36.5, "RX", "g", CSIG)
fil([(33, 39.5), (56, 39.5), (56, 44), (FX, 44)], CSIG); fil([(33, 36.5), (59, 36.5), (59, 40.5), (FX, 40.5)], CSIG)
ax.text(18, 31, "rien à câbler sur D0/D1 · 115200 bauds", color=GRIS, fontsize=9, ha="center")

# ------------------------------------------------------------------ 2 capteurs tactiles
CT1, CT2 = "#6EE7F9", "#22D3EE"
boite(3, 8, 30, 21, "2 × tactile SEN0705", "un par doigt · UART Modbus", col=CT1)
borne(33, 21.5, "RX doigt 1", "g", CT1); borne(33, 19, "TX doigt 1", "g", CT1)
borne(33, 15.5, "RX doigt 2", "g", CT2); borne(33, 13, "TX doigt 2", "g", CT2); borne(33, 10, "5 V / GND", "g", C5)
fil([(33, 21.5), (48, 21.5), (48, 35), (FX, 35)], CT1); fil([(33, 19), (51, 19), (51, 32), (FX, 32)], CT1)
fil([(33, 15.5), (62, 15.5), (62, 28.5), (FX, 28.5)], CT2); fil([(33, 13), (65, 13), (65, 25.5), (FX, 25.5)], CT2)
fil([(33, 10), (68, 10), (68, 22), (FX, 22)], C5)

# ------------------------------------------------------------------ 3 SimpleFOC Mini v2
minis = [("SimpleFOC Mini n°1 → pince", "moteur 2804 (11 paires de pôles)", 100, [112, 108.5, 105]),
         ("SimpleFOC Mini n°2 → J5 rotation", "moteur 2805 · réducteur 5:1", 72, [96, 92.5, 89]),
         ("SimpleFOC Mini n°3 → J4 poignet", "moteur 2805 · réducteur 25:1", 31, [46, 42.5, 39])]
MX, MW, MH = 150, 40, 21
for k, (t, s, y0, ys) in enumerate(minis):
    boite(MX, y0, MW, MH, t, s, col=CM[k])
    pins = [("IN1", y0 + 12.5), ("IN2", y0 + 9.5), ("IN3", y0 + 6.5), ("EN", y0 + 3.5), ("GND", y0 + 0.8)]
    for nom, y in pins: borne(MX, y, nom, "d", CM[k] if nom.startswith("IN") else (C33 if nom == "EN" else CGND))
    for (nom, y), ys_ in zip(pins[:3], ys):
        xm = 133 + k * 3
        fil([(FX + FW, ys_), (xm, ys_), (xm, y), (MX, y)], CM[k], 2.6)
    # EN -> 3V3, GND
    fil([(MX, pins[3][1]), (MX - 4 - k * 2, pins[3][1]), (MX - 4 - k * 2, 30), (FX + FW, 30)], C33, 1.6, "--")
    fil([(MX, pins[4][1]), (MX - 10 - k * 2, pins[4][1]), (MX - 10 - k * 2, 26.5), (FX + FW, 26.5)], CGND, 1.6, "--")
    # alim + moteur
    borne(MX + MW, y0 + 14, "VIN 12 V", "g", C12); borne(MX + MW, y0 + 10.5, "GND", "g", CGND)
    for i, ph in enumerate(("A", "B", "C")): borne(MX + MW, y0 + 6 - i * 2.6, f"M{i + 1}", "g", "#C9D2DE")
    fil([(MX + MW, y0 + 6), (MX + MW + 8, y0 + 6)], "#C9D2DE", 3); fil([(MX + MW, y0 + 3.4), (MX + MW + 8, y0 + 3.4)], "#C9D2DE", 3)
    fil([(MX + MW, y0 + 0.8), (MX + MW + 8, y0 + 0.8)], "#C9D2DE", 3)
    ax.add_patch(plt.Circle((MX + MW + 13, y0 + 3.4), 5, fc="#121417", ec="#C9D2DE", lw=2))
    ax.text(MX + MW + 13, y0 + 3.4, "M", color=TXT, ha="center", va="center", fontsize=12, fontweight="bold")
    fil([(MX + MW, y0 + 14), (MX + MW + 22, y0 + 14)], C12, 2.4); fil([(MX + MW, y0 + 10.5), (MX + MW + 20, y0 + 10.5)], CGND, 2.4)
# bus 12 V a droite
fil([(MX + MW + 22, 114), (MX + MW + 22, 45)], C12, 2.4); fil([(MX + MW + 20, 110.5), (MX + MW + 20, 41.5)], CGND, 2.4)
fil([(MX + MW + 22, 124), (MX + MW + 22, 114)], C12, 2.4); fil([(52, 124), (MX + MW + 22, 124)], C12, 2.4); fil([(52, 124), (52, 114)], C12, 2.4)
fil([(MX + MW + 20, 121.5), (MX + MW + 20, 110.5)], CGND, 2.4); fil([(55, 121.5), (MX + MW + 20, 121.5)], CGND, 2.4); fil([(55, 121.5), (55, 109)], CGND, 2.4)

# ------------------------------------------------------------------ legende / notes
notes = ["• La FPB s'alimente par sa micro-USB : le 12 V ne va qu'aux moteurs. GND commun à tout.",
         "• EN des 3 Mini → 3V3 de la FPB (D8 est pris par le shield).",
         "• Une phase du moteur par borne M1 / M2 / M3 : l'ordre importe peu (si le sens est inversé, croiser 2 fils ou changer le sens dans le firmware).",
         "• J3 : rangée de trous « breakout » le long de la FPB (non équipée) : souder 2 broches sur J3-9 et J3-10.",
         "• Au démarrage : « PWM OK » pour les 3 Mini, « OK » pour les 3 AS5048A et les 2 tactiles (doigt 2 réglé à 9600 bauds avec config_tactile2_9600)."]
for i, n in enumerate(notes): ax.text(72, 12 - i * 2.6, n, color=GRIS, fontsize=10, va="center")
leg = [(C12, "+12 V"), (CGND, "GND"), (C33, "3V3"), (C5, "5 V"), (CM[0], "PWM Mini 1"), (CM[1], "PWM Mini 2"), (CM[2], "PWM Mini 3"), (CSIG, "signaux")]
for i, (c, t) in enumerate(leg):
    ax.plot([150 + (i % 4) * 17, 154 + (i % 4) * 17], [16 - (i // 4) * 4] * 2, color=c, lw=3); ax.text(155.5 + (i % 4) * 17, 16 - (i // 4) * 4, t, color=TXT, fontsize=9.5, va="center")
fig.savefig("docs/cablage_2D.png", facecolor=BG)
print("ok")
