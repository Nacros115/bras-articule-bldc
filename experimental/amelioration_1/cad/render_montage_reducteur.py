"""Pince v2 : montage du carter du reducteur (couronne a chevrons en 2 moities + cage des satellites), 4 etapes.
    python3 render_montage_reducteur.py -> ../img/pince_v2_montage_reducteur.png"""
import os, math
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "render_inserts.py")).read()
exec(src[:src.index("ZS, ZG = v.ZS, v.ZG")])

GRIS2, ORANGE2, OR, BLEU, METAL, ROUGE = (.33, .36, .42), (1.0, .6, .15), (.93, .76, .2), (.35, .55, .78), (.7, .7, .72), (.78, .2, .2)
P = {n: s for n, s, c in v.parts(2.0)}
ZG = v.ZG
A = lambda n, col, d=(0, 0, 0): actor(P[n], col, d)
SAT = polar(v.gb.center_dist(v.pw), v.pw.n_planets)
BAS = [("pince_socle", VERT), ("adaptateur", ROUGE), ("embase", ORANGE)]
CAGE = ["flasque", "satellite_0", "satellite_1", "satellite_2", "solaire", "porte_sat_pignon"]
COL = {"flasque": BLEU, "solaire": OR, "porte_sat_pignon": ORANGE2, "satellite_0": OR, "satellite_1": OR, "satellite_2": OR}
for i in range(3):
    COL[f"vis_sat_{i}"] = ROUGE; COL[f"rondelle_{i}"] = METAL; COL[f"rondelle_vis_{i}"] = METAL
az, el = -125, 28
vues = []

ac = [A(n, c) for n, c in BAS] + [A("couronne_bas", GRIS2, (0, 0, 16))]
fl = [((x, y, ZG + 22), (x, y, ZG + 2)) for x, y in v.TIES[:2]]
lb = [("COURONNE BAS (7 mm)\ntrous en face des inserts", (-40, -30, ZG + 30), (.25, .25, .3)),
      ("hexagone de l'adaptateur", (24, 20, ZG + 4), ROUGE)]
vues.append(("1. Poser la moitié basse de la couronne sur l'embase", rendu(ac, fl, lb, "/tmp/r1.png", (0, 0, ZG + 4), 40, az, el),
             "Ses 6 trous en face des trous de l'embase (4 avec insert). Pas de vis pour l'instant :\nce sont les tirants qui serreront tout à la fin."))

# cage : satellites ecartes radialement
d = 10.0
ac = [A("flasque", BLEU)] + [A("solaire", OR)]
ac += [A(f"satellite_{i}", OR, (d * x / 12.0, d * y / 12.0, 0)) for i, (x, y) in enumerate(SAT)]
fl = [((x / 12 * 42, y / 12 * 42, ZG + 7.5), (x / 12 * 31, y / 12 * 31, ZG + 7.5)) for x, y in SAT]
lb = [("solaire au milieu", (6, -10, ZG + 24), OR), ("satellites (2 x 623ZZ chacun)\namenés DE CÔTÉ jusqu'à engrener", (-20, 26, ZG + 34), (.75, .55, .05)),
      ("flasque", (40, -24, ZG - 2), BLEU)]
vues.append(("2. Cage : solaire + 3 satellites amenés de côté", rendu(ac, fl, lb, "/tmp/r2.png", (0, 0, ZG + 6), 40, az, 40),
             "Flasque à plat, solaire au milieu, puis chaque satellite poussé vers le solaire PAR LE CÔTÉ\n"
             "(par le dessus ça ne rentre pas : chevrons). Puis vis M3×16 + rondelle par-dessous,\n"
             "1 rondelle sur chaque satellite, porte-satellites dessus, serrer."))

ac = [A(n, c) for n, c in BAS] + [A("couronne_bas", GRIS2)]
ac += [A(n, COL[n], (0, 0, 22)) for n in CAGE] + [A(f"{k}_{i}", COL[f"{k}_{i}"], (0, 0, 22)) for i in range(3) for k in ("vis_sat", "rondelle", "rondelle_vis")]
fl = [((0, 30, ZG + 40), (0, 30, ZG + 18))]
lb = [("cage complète", (-44, -30, ZG + 44), ORANGE2),
      ("descendre en tournant le pignon :\nles satellites se vissent dans la couronne", (44, 36, ZG + 52), (.25, .25, .3))]
vues.append(("3. Descendre la cage sur l'hexagone", rendu(ac, fl, lb, "/tmp/r3.png", (0, 0, ZG + 18), 44, az, el),
             "Le solaire s'enfile sur l'hexagone de l'adaptateur. Les satellites rencontrent les dents\n"
             "inclinées de la couronne basse : tourner doucement le pignon en appuyant, ils descendent en vissant."))

ac = [A(n, c) for n, c in BAS] + [A("couronne_bas", GRIS2)]
ac += [A(n, COL[n]) for n in CAGE] + [A(f"{k}_{i}", COL[f"{k}_{i}"]) for i in range(3) for k in ("vis_sat", "rondelle", "rondelle_vis")]
ac += [A("couronne_haut", (.45, .48, .55), (0, 0, 24))]
fl = [((x, y, ZG + 46), (x, y, ZG + 19)) for x, y in v.TIES[:1]] + [((30, -10, ZG + 40), (24, 18, ZG + 40))]
lb = [("COURONNE HAUT (10 mm)\nla tourner en descendant", (-46, -30, ZG + 50), (.25, .25, .3)),
      ("6 trous en face de ceux du bas\n(sinon ressortir, décaler d'1 dent)", (44, 34, ZG + 30), (.25, .25, .3))]
vues.append(("4. Visser la moitié haute de la couronne", rendu(ac, fl, lb, "/tmp/r4.png", (0, 0, ZG + 18), 44, az, el),
             "Elle passe par-dessus le porte-satellites et se visse en tournant sur le haut des satellites\n"
             "jusqu'à toucher la moitié basse. Ses trous doivent tomber pile en face : sinon la ressortir\n"
             "et recommencer une dent plus loin. Ensuite : corps, crémaillères, couvercle, tirants."))

fig = plt.figure(figsize=(24, 23), dpi=80)
fig.suptitle("Pince v2 : montage du carter du réducteur (couronne à chevrons en 2 moitiés)", fontsize=24, fontweight="bold", y=0.99)
for i, (t, f, n) in enumerate(vues):
    ax = fig.add_subplot(2, 2, i + 1); ax.imshow(mpimg.imread(f)); ax.set_axis_off()
    ax.set_title(t, fontsize=19, fontweight="bold", loc="left"); ax.text(0.0, -0.01, n, transform=ax.transAxes, fontsize=15, va="top")
plt.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.07, wspace=0.03, hspace=0.18)
out = os.path.join(ICI, "..", "img", "pince_v2_montage_reducteur.png"); fig.savefig(out, dpi=80); print(os.path.abspath(out))
