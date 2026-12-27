from PIL import Image
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import FancyBboxPatch, Rectangle, Circle
BG, TXT, GR = '#101215', '#E6E9EE', '#8A93A0'
CM, C12, CG, C33, CMOT = '#C77DFF', '#FF5C5C', '#AEB6C2', '#FFB020', '#D0D4DA'
fig = plt.figure(figsize=(18, 10.5), dpi=110, facecolor=BG)
F = fig.add_axes([0, 0, 1, 1]); F.set_zorder(5); F.patch.set_alpha(0); F.set_xlim(0, 180); F.set_ylim(0, 105); F.axis('off')
F.text(3, 101.5, "Mini 3 (J4, moteur 2805) : sur quoi il est branché", color=TXT, fontsize=21, fontweight='bold', va='center')
F.text(3, 97.5, "Signaux PWM depuis la FPB (Pmod2 et J3) · alimentation prise dans l'emplacement A vide du shield", color=GR, fontsize=12, va='center')
# --- photo du shield, emplacement A
im = Image.open('docs/img/shield_cnc_v3_photo.png').convert('RGB')
ax = fig.add_axes([0.01, 0.06, 0.40, 0.80]); ax.set_zorder(1); ax.imshow(im); ax.axis('off'); ax.set_xlim(-2, 646); ax.set_ylim(501, -2)
F.text(38, 91, "Shield CNC : emplacement A (vide)", color='#FF7B83', fontsize=13, fontweight='bold', ha='center')
ax.add_patch(Rectangle((340, 268), 160, 195, fill=False, ec='#FF7B83', lw=2.5, ls='--'))
# rangee cote moteur (droite), du haut : VMOT GND 2B 2A 1A 1B VDD GND
rows = {'VMOT': 290, 'GND p': 312, 'VDD': 422, 'GND l': 444}
xr = 483
ax.apply_aspect()
pts = {}
for n, y in rows.items():
    col = C12 if n == 'VMOT' else (C33 if n == 'VDD' else CG)
    ax.add_patch(Circle((xr, y), 9, fill=False, ec=col, lw=3))
    pts[n] = fig.transFigure.inverted().transform(ax.transData.transform((xr + 9, y)))
ax.text(470, 262, "EN ▸ en haut à gauche\n(sens des autres drivers)", color=TXT, fontsize=9, ha='right', va='bottom',
        bbox=dict(boxstyle='round,pad=0.25', fc='#15181D', ec='#3A4250'))
# --- Mini 3
mx, my, mw, mh = 78, 34, 30, 44
F.add_patch(FancyBboxPatch((mx, my), mw, mh, boxstyle='round,pad=0.4,rounding_size=1.5', fc='#24163A', ec=CM, lw=2.5))
F.text(mx + mw / 2, my + mh - 3, "SimpleFOC Mini n°3", color=TXT, fontsize=14, fontweight='bold', ha='center')
F.text(mx + mw / 2, my + mh - 6.5, "→ J4 poignet (2805)", color=CM, fontsize=11.5, ha='center')
gauche = [('VIN', 70, C12), ('GND puissance', 66, CG), ('EN', 52, C33), ('GND', 48, CG)]
droite = [('IN1', 70, CM), ('IN2', 64, CM), ('IN3', 58, CM)]
mot = [('M1', 44), ('M2', 41), ('M3', 38)]
for n, y, c in gauche: F.plot(mx, y, 'o', ms=9, color=c); F.text(mx + 1.5, y, n, color=TXT, fontsize=11, va='center')
for n, y, c in droite: F.plot(mx + mw, y, 'o', ms=9, color=c); F.text(mx + mw - 1.5, y, n, color=TXT, fontsize=11, va='center', ha='right')
for n, y in mot: F.plot(mx + mw, y, 'o', ms=8, color=CMOT); F.text(mx + mw - 1.5, y, n, color=TXT, fontsize=10.5, va='center', ha='right')
F.text(mx + mw / 2, my + 1.5, "ordre réel des broches : sérigraphie du Mini", color=GR, fontsize=9, ha='center')
def fil(p0, p1, c, lw=3, ls='-'):
    F.plot([p0[0], p1[0]], [p0[1], p1[1]], color=c, lw=lw, ls=ls, solid_capstyle='round')
X = lambda p: (p[0] * 180, p[1] * 105)
for n, (tgt, c) in {'VMOT': ('VIN', C12), 'GND p': ('GND puissance', CG), 'VDD': ('EN', C33), 'GND l': ('GND', CG)}.items():
    y = dict((g[0], g[1]) for g in gauche)[tgt]; p = X(pts[n]); xm = 70
    fil(p, (xm - (2 if 'GND' in n else 0), p[1]), c); fil((xm - (2 if 'GND' in n else 0), p[1]), (xm - (2 if 'GND' in n else 0), y), c); fil((xm - (2 if 'GND' in n else 0), y), (mx, y), c)
lab = {'VMOT': 'VMOT = 12 V', 'GND p': 'GND', 'VDD': 'VDD = 3,3 V', 'GND l': 'GND'}
# --- Pmod2 (vue de face, figure 11)
px0, py0, pas = 130, 62, 5.2
F.text(px0 + 13, 84, "FPB : connecteur Pmod2", color='#6FB6F0', fontsize=13, fontweight='bold', ha='center')
F.text(px0 + 13, 80.5, "vu de face (ouverture du connecteur)", color=GR, fontsize=9.5, ha='center')
F.add_patch(FancyBboxPatch((px0 - 3, py0 - 3), 6 * pas + 0.6, 2 * pas + 3.5, boxstyle='round,pad=0.3', fc='#15181D', ec='#3A4250', lw=1.5))
pos = {}
for k in range(1, 13):
    col = 5 - ((k - 1) % 6); row = 0 if k <= 6 else 1
    x = px0 + col * pas; y = py0 + (1 - row) * pas + 0.4
    pos[k] = (x, y)
    c = {4: CM, 7: CM, 1: '#4FA3FF', 5: CG, 11: CG, 6: C33, 12: C33}.get(k, '#3A4250')
    F.add_patch(Rectangle((x - 1.6, y - 1.6), 3.2, 3.2, fc=c if k in (4, 7) else '#20252D', ec=c, lw=2))
    F.text(x, y, str(k), color='#000' if k in (4, 7) else TXT, fontsize=10, ha='center', va='center', fontweight='bold')
F.text(px0 + 29, py0 - 6.5, "1 = IN3 du Mini 1 · 5/11 = GND · 6/12 = 3,3 V", color=GR, fontsize=9.5, ha='right')
fil((mx + mw, 70), (124, 70), CM); fil((124, 70), (124, pos[4][1] + 2.5), CM); fil((124, pos[4][1] + 2.5), (pos[4][0], pos[4][1] + 2.5), CM); fil((pos[4][0], pos[4][1] + 2.5), (pos[4][0], pos[4][1] + 1.6), CM)
fil((mx + mw, 58), (126.5, 58), CM); fil((126.5, 58), (126.5, pos[7][1] - 2.5), CM); fil((126.5, pos[7][1] - 2.5), (pos[7][0], pos[7][1] - 2.5), CM); fil((pos[7][0], pos[7][1] - 2.5), (pos[7][0], pos[7][1] - 1.6), CM)
F.text(pos[4][0], pos[4][1] + 4.5, "IN1", color=CM, fontsize=11, ha='center', fontweight='bold')
F.text(pos[7][0] + 3.5, pos[7][1] - 4.2, "IN3", color=CM, fontsize=11, ha='left', fontweight='bold')
# --- J3
jx, jy = 122, 40
F.text(jx + 25, 50, "FPB : rangée J3 (broches soudées)", color='#6FB6F0', fontsize=13, fontweight='bold', ha='center')
for i in range(1, 13):
    x = jx + (i - 1) * 4.3; c = CM if i == 10 else ('#3DDC84' if i == 9 else '#3A4250')
    F.add_patch(Circle((x, jy), 1.3, fc=c if i in (9, 10) else '#20252D', ec=c if i in (9, 10) else '#D4AF37', lw=1.8))
    F.text(x, jy - 3.3, str(i), color=TXT if i in (9, 10) else GR, fontsize=9, ha='center')
F.text(jx + 50, jy, "…32", color=GR, fontsize=9, va='center')
fil((mx + mw, 64), (119, 64), CM); fil((119, 64), (119, jy + 4), CM); fil((119, jy + 4), (jx + 9 * 4.3, jy + 4), CM); fil((jx + 9 * 4.3, jy + 4), (jx + 9 * 4.3, jy + 1.3), CM)
F.text(jx + 9 * 4.3 + 1.5, jy + 6, "IN2 → J3-10", color=CM, fontsize=11, fontweight='bold')
F.text(jx + 8 * 4.3, jy - 6.5, "J3-9 = IN3 du Mini 2", color='#3DDC84', fontsize=9.5, ha='center')
# --- moteur
F.add_patch(Circle((128, 22), 6, fc='#15181D', ec=CMOT, lw=2.5)); F.text(128, 22, "2805\nJ4", color=TXT, ha='center', va='center', fontsize=11, fontweight='bold')
for i, (n, y) in enumerate(mot): fil((mx + mw, y), (112 + i * 1.5, y), CMOT, 2.5); fil((112 + i * 1.5, y), (112 + i * 1.5, 22 + (i - 1) * 2.5), CMOT, 2.5); fil((112 + i * 1.5, 22 + (i - 1) * 2.5), (122, 22 + (i - 1) * 2.5), CMOT, 2.5)
F.text(136, 22, "3 fils, ordre libre\n(sens inversé : croiser 2 fils)", color=GR, fontsize=10, va='center')
# legende des broches du support A
for n, (txt) in lab.items():
    p = X(pts[n]); F.text(p[0] + 1.2, p[1] + 1.8, txt, color={'VMOT': C12, 'VDD': C33}.get(n, CG), fontsize=10, fontweight='bold',
                          bbox=dict(boxstyle='round,pad=0.2', fc='#15181DE6', ec='none'))
F.text(3, 4, "Avant de brancher : sous tension, SANS driver dans l'emplacement A, mesure 12 V sur VMOT et 3,3 V sur VDD. Si VDD = 5 V, la modif de la broche 5V du shield n'est pas faite : ne pas y mettre EN.",
       color=C33, fontsize=11)
fig.savefig('docs/mini3_branchements.png', facecolor=BG)
