"""Pince v2 : montage du carter (corps + cremailleres + couvercle), 4 etapes.
    python3 render_montage_carter.py -> ../img/pince_v2_montage_carter.png"""
import os
src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "render_inserts.py")).read()
exec(src[:src.index("ZS, ZG = v.ZS, v.ZG")])          # memes outils de rendu (actor, fleche, rendu)

GRIS, GRIS2, ORANGE2, METAL = (.88, .88, .9), (.33, .36, .42), (1.0, .6, .15), (.7, .7, .72)
S = 2.0
P = {n: s for n, s, c in v.parts(S)}
ZL, LID = v.ZL, v.LID
BAS = [("pince_socle", VERT), ("embase", ORANGE), ("couronne_bas", GRIS2), ("couronne_haut", GRIS2), ("porte_sat_pignon", ORANGE2)]
A = lambda n, col, d=(0, 0, 0): actor(P[n], col, d)
foc, sc, az, el = (0, 0, ZL - 8), 46, -125, 26
vues = []

ac = [A(n, c) for n, c in BAS] + [A("corps", GRIS, (0, 0, 22))]
fl = [((0, 30, ZL + 12), (0, 30, ZL - 6))]
lb = [("le pignon (orange) dépasse\nde la couronne", (-50, -24, ZL + 4), (.9, .45, .05)),
      ("CORPS : canal ouvert vers le haut,\nle pignon passe dans le trou du fond", (40, 34, ZL + 34), (.3, .3, .3))]
vues.append(("1. Poser le corps sur la couronne", rendu(ac, fl, lb, "/tmp/c1.png", foc, sc, az, el),
             "Le pignon traverse le fond du corps. Les 4 trous des coins tombent en face de ceux de la couronne."))

ac = [A(n, c) for n, c in BAS] + [A("corps", GRIS), A("cremaillere_A", ORANGE2, (-45, 0, 0)), A("cremaillere_B", ORANGE2, (45, 0, 0))]
fl = [((-62, 6, ZL + 4), (-42, 6, ZL + 4)), ((62, -6, ZL + 4), (42, -6, ZL + 4))]
lb = [("crémaillère A\npar le bout gauche", (-70, -20, ZL + 24), (.9, .45, .05)),
      ("crémaillère B\npar le bout droit", (56, 20, ZL + 20), (.9, .45, .05))]
vues.append(("2. Glisser les 2 crémaillères par les bouts du canal", rendu(ac, fl, lb, "/tmp/c2.png", (0, 0, ZL - 4), 60, az, el),
             "Dents vers le pignon, tour en haut. Avec les chevrons elles ne rentrent PAS par le dessus.\n"
             "Pousser A jusqu'au pignon, puis B : le pignon tourne et les deux avancent ensemble.\n"
             "Arrêter quand les 2 tours sont à la même distance du centre (pince fermée)."))

ac = [A(n, c) for n, c in BAS] + [A("corps", GRIS), A("cremaillere_A", ORANGE2), A("cremaillere_B", ORANGE2),
                                    A("couvercle", (.75, .76, .8), (0, 0, 20)), A("roulement_623", METAL, (0, 0, 34)), A("vis_623", (.9, .1, .1), (0, 0, 46))]
fl = [((0, 0, ZL + 44), (0, 0, ZL + 30)), ((30, 0, ZL + 26), (30, 0, ZL + 6))]
lb = [("1 roulement 623ZZ\npressé dans le couvercle", (-16, 20, ZL + 40), (.35, .35, .38)),
      ("M3x16 CHC dans le pignon\n(juste au contact)", (14, -18, ZL + 54), (.9, .1, .1)),
      ("les 2 tours passent\ndans les 2 fentes", (30, 20, ZL + 22), (.3, .3, .3))]
vues.append(("3. Couvercle, roulement et vis du pignon", rendu(ac, fl, lb, "/tmp/c3.png", (0, 0, ZL + 6), 50, az, el),
             "Presser le 623ZZ dans le couvercle par le dessus, poser le couvercle (tours dans les fentes),\n"
             "visser la M3×16 CHC à travers le roulement dans le haut du pignon."))

ac = [A(n, c) for n, c in BAS] + [A("corps", GRIS), A("cremaillere_A", ORANGE2), A("cremaillere_B", ORANGE2),
                                    A("couvercle", (.75, .76, .8)), A("roulement_623", METAL), A("vis_623", (.9, .1, .1))]
ac += [A(f"tirant_{i}", (.1, .35, .95), (0, 0, 22)) for i in range(4)]
fl = [((x, y, ZL + LID + 20), (x, y, ZL + LID + 1)) for x, y in v.TIES[:2]]
lb = [("4x M3x40 tête bombée\njusque dans les inserts de l'embase", (-44, -36, ZL + 46), (.1, .35, .95))]
vues.append(("4. Les 4 tirants serrent tout", rendu(ac, fl, lb, "/tmp/c4.png", (0, 0, ZL + 2), 48, az, el),
             "Couvercle → corps → couronne haut → couronne bas → inserts de l'embase.\n"
             "Serrer en croix, petit à petit, en tournant les doigts à la main : pas de point dur."))

fig = plt.figure(figsize=(24, 23), dpi=80)
fig.suptitle("Pince v2 : montage du carter (corps + crémaillères + couvercle)", fontsize=24, fontweight="bold", y=0.99)
for i, (t, f, n) in enumerate(vues):
    ax = fig.add_subplot(2, 2, i + 1); ax.imshow(mpimg.imread(f)); ax.set_axis_off()
    ax.set_title(t, fontsize=19, fontweight="bold", loc="left"); ax.text(0.0, -0.01, n, transform=ax.transAxes, fontsize=15, va="top")
plt.subplots_adjust(left=0.01, right=0.99, top=0.95, bottom=0.07, wspace=0.03, hspace=0.17)
out = os.path.join(ICI, "..", "img", "pince_v2_montage_carter.png"); fig.savefig(out, dpi=80); print(os.path.abspath(out))
