src = open("/home/claude/render_main.py").read().split("GHOST =")[0]
exec(src)
from params import P
import nema17 as n, gearbox as gb, cadquery as cq
p = P(); M = n.PANCAKE
new = n.sun(p, mo=M)
T = n.tf(M); z_top = gb.stage_base(p, 0) + p.plate_t + p.boss_h + p.face - 0.3 + n.GB_LIFT
zd = -T + M["d_from"] - 0.5
flat_off = M["d_flat"] - M["shaft_d"] / 2 + 0.05
tab = n._box(flat_off, 4.0, -3.0, 3.0, z_top - 0.01, z_top + 1).intersect(n.cyl(M["shaft_d"] + 0.2, z_top - 0.01, 1.01))
tab = tab.rotate((0, 0, 0), (0, 0, 1), n.SET_ANG)
bb = new.val().BoundingBox(); zl = (bb.zmin - 2, bb.zmax + 3)
f1 = render([("old", new, "orange", (0, 0, 0)), ("tab", tab, "red", (0, 0, 0))], "/tmp/s1.png", 35, -30, zl, size=(900, 900))
f2 = render([("old", new, "orange", (0, 0, 0)), ("tab", tab, "red", (0, 0, 0))], "/tmp/s2.png", 75, -30, (z_top - 9, z_top + 9), size=(900, 900))
f3 = render([("new", new, "orange", (0, 0, 0))], "/tmp/s3.png", 35, -30, zl, size=(900, 900))
fig = plt.figure(figsize=(24, 9.5), dpi=85)
fig.suptitle("Solaire NEMA : la languette rouge (1 mm) dépasse au-dessus des dents → la couper à ras au cutter", fontsize=19, fontweight="bold")
for i, (f, t) in enumerate(((f1, "Ancien solaire : languette en rouge"), (f2, "Vue de dessus (zoom) : elle est dans l'alésage,\ncôté méplat de l'arbre"), (f3, "Après : dessus plat, à ras des dents (nouveau fichier)"))):
    ax = fig.add_axes([0.01 + i * 0.33, 0.08, 0.31, 0.78]); ax.imshow(mpimg.imread(f)); ax.set_axis_off(); ax.set_title(t, fontsize=15, fontweight="bold")
fig.text(0.5, 0.03, "La languette fait environ 3 × 2 mm et 1 mm de haut. Elle touchait le dessous du porte-satellites intermédiaire (0,2 mm). "
         "Coupe-la à plat avec le cutter, sans toucher aux dents ni au méplat en dessous (c'est lui qui entraîne l'arbre).",
         ha="center", fontsize=13)
fig.savefig("/home/claude/maj5010/solaire_languette_a_couper.png", dpi=85); print("ok")
