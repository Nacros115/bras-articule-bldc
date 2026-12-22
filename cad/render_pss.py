src = open("/home/claude/render_main.py").read().split("GHOST =")[0]
exec(src)
from params import P
import nema17 as n, cadquery as cq
p = P(); M = n.PANCAKE
parts, _, _ = n.actuator(p, 2, mo=M)
parts = [x for x in parts if not x[0].startswith(("porte_aimant", "support_encodeur", "carte_as", "ventilo"))]
print([x[0] for x in parts])
def col(nm, c):
    if nm.startswith("porte_sat_sortie"): return "red"
    if nm.startswith(("roulement",)): return "gold"
    if nm.startswith("couvercle"): return "#bbbbbb"
    if nm.startswith("bride"): return "#555555"
    return "#dcdcdc"
bb = [s.val().BoundingBox() for _, s, _ in parts]; z0 = min(b.zmin for b in bb); z1 = max(b.zmax for b in bb)
def half(s): return s.intersect(cq.Workplane("XY").box(300, 150, 400, centered=(True, False, True)).translate((0, -150, 0)))
cut = [("c" + nm, half(s), col(nm, c), (0, 0, 0)) for nm, s, c in parts]
f1 = render(cut, "/tmp/pss_cut.png", 0, 90, (z1 - 45, z1 + 3), size=(1000, 800))
ex = []
for nm, s, c in parts:
    o = 0
    if nm.startswith("porte_sat_sortie"): o = 25
    if nm.startswith(("couvercle", "roulement")): o = 50
    if nm.startswith("bride"): o = 75
    if nm.startswith(("carter", "moteur", "flasque_nema", "solaire")): continue
    ex.append((nm, s, col(nm, c), (0, 0, o)))
f2 = render(ex, "/tmp/pss_ex.png", 20, -55, (z1 - 50, z1 + 82), size=(900, 1200))
fig = plt.figure(figsize=(22, 11), dpi=85)
fig.suptitle("Porte-satellites de sortie (ROUGE) : juste sous le roulement, son moyeu traverse le roulement et reçoit la bride", fontsize=17, fontweight="bold")
ax = fig.add_axes([0.0, 0.05, 0.42, 0.85]); ax.imshow(mpimg.imread(f2)); ax.set_axis_off(); ax.set_title("Haut du réducteur, éclaté", fontsize=14, fontweight="bold")
ax = fig.add_axes([0.42, 0.25, 0.4, 0.65]); ax.imshow(mpimg.imread(f1)); ax.set_axis_off(); ax.set_title("Coupe du haut du réducteur monté", fontsize=14, fontweight="bold")
tx = fig.add_axes([0.83, 0.05, 0.16, 0.85]); tx.axis("off")
for i, (c, t) in enumerate([("#555555", "bride de sortie\n(ce que le bras visse)"), ("#bbbbbb", "couvercle (le roulement\n6806 se loge dedans)"),
                            ("red", "porte-satellites\nde sortie"), ("#dcdcdc", "satellites, couronne,\nreste du réducteur")]):
    tx.add_patch(plt.Rectangle((0, 0.9 - i * 0.13), 0.15, 0.06, color=rgb(c), transform=tx.transAxes)); tx.text(0.2, 0.93 - i * 0.13, t, fontsize=13, va="center")
fig.savefig("/home/claude/maj5010/porte_sat_sortie_position.png", dpi=85); print("ok")
