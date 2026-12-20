src = open("/home/claude/render_main.py").read().split("GHOST =")[0]
exec(src)
from params import P
import nema17 as n
import cadquery as cq
p = P(); M = n.PANCAKE
res = {}
for st in (1, 2):
    parts, zc, zo = n.actuator(p, st, mo=M)
    res[st] = [(nm, s, c) for nm, s, c in parts if not nm.startswith(("porte_aimant", "support_encodeur", "carte_as"))]
def zr(parts):
    bb = [s.val().BoundingBox() for _, s, _ in parts]; return min(b.zmin for b in bb), max(b.zmax for b in bb)
def half(s):  # coupe : garde y < 0
    return s.intersect(cq.Workplane("XY").box(300, 150, 400, centered=(True, False, True)).translate((0, -150, 0)))
def build(st):
    parts = res[st]; z0, z1 = zr(parts); zl = (z0 - 5, z1 + 5)
    it = [(f"{st}{nm}", s, c, (0, 0, 0)) for nm, s, c in parts]
    ghost = [(k, s, c, o, 0.25 if "carter" in k else 1.0) for k, s, c, o in it]
    f = [render(it, f"/tmp/a{st}_0.png", 22, -50, zl), render(it, f"/tmp/a{st}_1.png", 22, 130, zl),
         render(ghost, f"/tmp/a{st}_2.png", 15, -120, zl)]
    cut = [(f"{st}c{nm}", half(s), c, (0, 0, 0)) for nm, s, c in parts]
    f.append(render(cut, f"/tmp/a{st}_3.png", 0, 90, zl))
    # éclaté : écart vertical selon l'ordre en z
    order = sorted(parts, key=lambda x: x[1].val().BoundingBox().zmin)
    ex = []; gap = 0
    for i, (nm, s, c) in enumerate(order):
        if nm.startswith("ventilo"): ex.append((f"{st}{nm}", s, c, (30, 0, 0))); continue
        ex.append((f"{st}{nm}", s, c, (0, 0, gap))); gap += 14
    f.append(render(ex, f"/tmp/a{st}_4.png", 15, -50, (zl[0] - 5, zl[1] + gap + 5), size=(900, 1500)))
    return f, [nm for nm, _, _ in parts]
F2, names = build(2)
F1, _ = build(1)
fig = plt.figure(figsize=(27, 17), dpi=85)
fig.suptitle("Actionneur NEMA 17 pancake 42×23 (iMetrx) : assemblage complet — J3 coude (2 étages) · J1 base (1 étage)", fontsize=18, fontweight="bold")
titles = ["3/4 avant", "3/4 arrière (côté câbles)", "Carter transparent", "Coupe (moitié avant retirée)"]
for i in range(4):
    ax = fig.add_axes([0.005 + i * 0.15, 0.5, 0.145, 0.42]); ax.imshow(mpimg.imread(F2[i])); ax.set_axis_off(); ax.set_title("J3 · " + titles[i], fontsize=13, fontweight="bold")
for i in (0, 3):
    ax = fig.add_axes([0.005 + (0 if i == 0 else 0.15), 0.03, 0.145, 0.42]); ax.imshow(mpimg.imread(F1[i])); ax.set_axis_off(); ax.set_title("J1 · " + titles[i], fontsize=13, fontweight="bold")
ax = fig.add_axes([0.31, 0.03, 0.15, 0.45]); ax.imshow(mpimg.imread(F1[2])); ax.set_axis_off(); ax.set_title("J1 · carter transparent", fontsize=13, fontweight="bold")
ax = fig.add_axes([0.61, 0.03, 0.15, 0.9]); ax.imshow(mpimg.imread(F2[4])); ax.set_axis_off(); ax.set_title("J3 · vue éclatée", fontsize=13, fontweight="bold")
tx = fig.add_axes([0.78, 0.03, 0.21, 0.9]); tx.axis("off")
txt = ("Empilement (de bas en haut)\n\n"
 "• carter_nema17_42x23 (+ ventilo 30×30 côté +X)\n   4 inserts dessous, 2 inserts en haut\n"
 "• moteur pancake 42×23, connecteur côté −X\n   (dans la rainure verticale)\n"
 "• flasque_nema17_42x23 : moteur vissé dessous\n   4 × M3×8 ; flasque → carter 2 × M3×12\n   6 inserts sur le dessus (tirants)\n"
 "• solaire_nema17_42x23 sur l'arbre en D\n   + vis sans tête M3 (accès par le trou à 30°)\n"
 "• réducteur planétaire : couronne(s), satellites,\n   porte-satellites (intermédiaire si 2 étages)\n"
 "• couvercle à roulement + bride de sortie\n"
 "• 6 tirants M3 : ×30 (J1, 1 étage) / ×45 (J3, 2 étages),\n   têtes noyées, serrer en croix\n\n"
 "Visserie par actionneur\n"
 "• 4 × M3×8 (moteur), 2 × M3×12 (flasque)\n"
 "• 6 × M3×30 ou ×45 (tirants)\n• 4 × M3 (carter → structure)\n"
 "• 12 inserts M3 × 4 × Ø5\n• 1 vis sans tête M3×4 (solaire)\n"
 "• 4 vis ventilo (autotaraudeuses M2,5–M3)\n\n"
 "Version du 20/12 : passage du carter 47,6 mm,\nvis flasque→carter à r = 29 mm\n(ne pas mélanger avec carter/flasque d'avant).")
tx.text(0, 1, txt, fontsize=12, va="top")
fig.savefig("/home/claude/maj5010/assemblage_actionneur_nema17_42x23.png", dpi=85)
print(names)
