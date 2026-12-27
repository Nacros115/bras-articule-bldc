from PIL import Image
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle
im = Image.open('docs/img/shield_cnc_v3_photo.png').convert('RGB')
W, H = im.size
fig = plt.figure(figsize=(16, 9.2), dpi=110, facecolor='#101215')
ax = fig.add_axes([0.25, 0.03, 0.5, 0.86]); ax.imshow(im); ax.axis('off')
ax.set_xlim(-5, W + 5); ax.set_ylim(H + 5, -5)
fig.text(0.02, 0.965, "Shield CNC V3 : où brancher les SimpleFOC Mini et les capteurs", color='#E6E9EE', fontsize=19, fontweight='bold', va='top')
C1, C2, C3, CA, CT, CG, CE = '#4FA3FF', '#3DDC84', '#FFB020', '#FF7EB6', '#6EE7F9', '#C9D2DE', '#FF5C5C'
# (x, y, w, h) des zones sur l'image, couleur, texte, cote (g/d), y du texte (fraction de figure)
zones = [
    ((584, 147, 18, 42), CT, "Z+ / Z−  =  D11\n→ RX du capteur tactile", 'd', 0.90),
    ((584, 194, 18, 42), C1, "Y+ / Y−  =  D10\n→ Mini 1 (pince) IN2", 'd', 0.78),
    ((584, 240, 18, 42), C1, "X+ / X−  =  D9\n→ Mini 1 (pince) IN1", 'd', 0.66),
    ((584, 285, 18, 19), CT, "SpnEn  =  D12\n← TX du capteur tactile", 'd', 0.54),
    ((584, 378, 18, 19), CA, "Hold  =  A1  → SDA AS5600", 'd', 0.43),
    ((584, 401, 18, 19), CA, "Resume  =  A2  → SCL AS5600", 'd', 0.35),
    ((603, 147, 18, 136), CG, "l'une des 2 rangées = GND\n(à repérer au multimètre)\n→ GND des 3 Mini", 'd', 0.20),
    ((566, 54, 18, 19), C2, "SCL  → Mini 2 (J5) IN2", 'g', 0.80),
    ((566, 77, 18, 19), C2, "SDA  → Mini 2 (J5) IN1\n(vérifier : relié au SDA de la FPB, pas à A4)", 'g', 0.71),
    ((536, 124, 18, 19), C3, "3V3  → EN des 3 Mini", 'g', 0.53),
    ((536, 101, 18, 19), CE, "« 5V » : après la modif = 3,3 V\nne pas l'utiliser pour du 5 V", 'g', 0.62),
    ((536, 54, 18, 42), '#F4E04D', "RX / TX = D0 / D1\n→ adaptateur USB-série", 'g', 0.89),
    ((584, 308, 18, 66), '#8A93A0', "SpnDir (D13), CoolEn, Abort :\npas de PWM utilisable pour un Mini", 'd', 0.10),
]
for (x, y, w, h), c, t, cote, ty in zones:
    ax.add_patch(Rectangle((x, y), w, h, fill=False, ec=c, lw=2.6))
    xf, yf = (0.79 if cote == 'd' else 0.21), ty
    # point de l'image -> coordonnees figure
    px, py = fig.transFigure.inverted().transform(ax.transData.transform((x + (w if cote == 'd' else 0), y + h / 2)))
    fig.add_artist(plt.Line2D([px, xf], [py, yf], color=c, lw=1.6, transform=fig.transFigure))
    fig.text(xf + (0.005 if cote == 'd' else -0.005), yf, t, color=c, fontsize=11.5, fontweight='bold', va='center', ha='left' if cote == 'd' else 'right',
             bbox=dict(boxstyle='round,pad=0.35', fc='#15181D', ec=c, lw=1.2))
fig.text(0.02, 0.06, "Restent sur la FPB (pas assez de PWM sur le shield) :\n• Mini 1 IN3 → Pmod2 broche 1\n• Mini 2 IN3 → J3-9\n• Mini 3 : IN1 Pmod2-4, IN2 J3-10, IN3 Pmod2-7",
         color='#E6E9EE', fontsize=11.5, va='bottom', bbox=dict(boxstyle='round,pad=0.5', fc='#1B1F24', ec='#3A4250'))
fig.savefig('docs/shield_branchements.png', facecolor='#101215')
