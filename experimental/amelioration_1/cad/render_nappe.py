"""Coupe du doigt de la pince v2 (y = 0) : trajet de la nappe du SEN0705, du patin jusqu'au connecteur de la carte.
    python3 render_nappe.py -> ../img/pince_v2_trajet_nappe.png"""
import os, math, numpy as np, cadquery as cq
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
from matplotlib.patches import Polygon
import gripper_v2 as v, gripper as g1
from gripper import box
ICI = os.path.dirname(os.path.abspath(__file__))
S = 10.0
xi = -S - v.g.pad_t; xo = xi - v.T_FIN; pz = v.Z_PAD0 + v.g.pad_h / 2
doigt, patin = v.finger_A(S), v.pad_A(S)
cal, ep = g1.CARTE_CALE, g1.CARTE_EP
carte = box(xo - cal - ep, xo - cal, -6, 6, pz + g1.Z_CARTE_BAS, pz + g1.Z_CARTE_BAS + 20)
conn = box(xo - cal, xo - 0.8, -5, 5, pz + g1.Z_CARTE_BAS, pz + g1.Z_CARTE_BAS + 4.5)
puce = box(xo - cal, xo - cal + 1.0, -3.5, 3.5, pz + g1.Z_CARTE_BAS + 8, pz + g1.Z_CARTE_BAS + 15)


def coupe(shape, y=0.0):
    w = shape.val() if hasattr(shape, "val") else shape
    pl = cq.Face.makePlane(400, 400, basePnt=cq.Vector(0, y, 100), dir=cq.Vector(0, 1, 0))
    tris, lines = [], []
    for f in w.intersect(pl).Faces():
        V, T = f.tessellate(0.05)
        V = np.array([[p.x, p.z] for p in V]); tris += [V[list(t)] for t in T]
        for e in f.Edges():
            lines.append(np.array([[q.x, q.z] for q in (e.positionAt(t) for t in np.linspace(0, 1, 16))]))
    return tris, lines


from matplotlib.collections import PolyCollection, LineCollection
fig, ax = plt.subplots(figsize=(9, 13), dpi=90)
tr, li = coupe(doigt, 5.0)
ax.add_collection(PolyCollection(tr, fc="#ffe9a8", ec="#ffe9a8", lw=0.3, label="cadre (coupe à y = 5 : clip et lèvre)"))
ax.add_collection(LineCollection(li, colors="#b08a00", lw=0.6, linestyles="--"))
for sh, col, lab in ((doigt, "#ffcc26", "doigt (PETG)"), (patin, "#333333", "patin TPU"), (carte, "#1c7a3a", "carte 20 × 12"),
                     (conn, "#cccccc", "connecteur FPC"), (puce, "#111111", None)):
    tr, li = coupe(sh)
    ax.add_collection(PolyCollection(tr, fc=col, ec=col, lw=0.3, label=lab, alpha=0.6 if col == "#333333" else 1.0))
    ax.add_collection(LineCollection(li, colors="k", lw=0.7))
# trajet de la nappe
a = -S - v.g.pad_skin - 0.4                     # dans la fente du patin
zh, zl, zq, zc = pz + g1.Z_FILM_HAUT, pz + g1.Z_FILM_BAS, pz + g1.Z_QUEUE, pz + g1.Z_CARTE_BAS
xc = xo - 1.6
path = [(a, zh), (a, zl), (a, zq + 0.8), (a - 1, zq), (xo + 0.3, zq), (xo - 0.6, zq + 1), (xo - 0.6, zc - 3.5), (xo - 2.6, zc - 1.5),
        (xc, zc - 0.5), (xc, zc + 3.5)]
P = np.array(path)
ax.plot(P[:, 0], P[:, 1], color="#ff3b00", lw=3.2, label="nappe du capteur", zorder=5)
ax.plot([a, a], [pz - 8, pz + 12], color="#ff3b00", lw=7, alpha=0.5, zorder=4)
ax.annotate("zone sensible 20 × 10\n(tête du film glissée\npar le haut du patin)", (a, pz + 4), (a + 9, pz + 10), fontsize=11,
            arrowprops=dict(arrowstyle="->"), ha="left")
ax.annotate("fente de traversée\npatin + doigt (13 × 1,6)", (xo + 3, zq), (xo + 9, zq - 9), fontsize=11, arrowprops=dict(arrowstyle="->"))
ax.annotate("remonte le long du dos\n(~3 mm de mou ici)", (xo - 0.6, zq + 4), (xo - 22, zq - 3), fontsize=11, arrowprops=dict(arrowstyle="->"))
ax.annotate("entre par le bas\ndans le connecteur", (xc, zc + 2), (xo - 24, zc + 7), fontsize=11, arrowprops=dict(arrowstyle="->"))
ax.annotate("carte debout, puce et\nconnecteur vers le doigt", (xo - cal - ep, zc + 14), (xo - 26, zc + 20), fontsize=11, arrowprops=dict(arrowstyle="->"))
ax.annotate("clip", (xo - cal - ep - 0.5, zc + 20.3), (xo - 16, zc + 26), fontsize=11, arrowprops=dict(arrowstyle="->"))
ax.annotate("lèvre fixe", (xo - cal - ep - 0.5, zc - 0.2), (xo - 22, zc - 12), fontsize=11, arrowprops=dict(arrowstyle="->"))
ax.set_aspect("equal"); ax.set_xlim(xo - 28, -S + 14); ax.set_ylim(pz - 26, pz + 34); ax.axis("off")
ax.text(-S + 1, pz - 24, "face de serrage →", fontsize=11, ha="left")
ax.legend(loc="upper right", fontsize=11)
ax.set_title("Trajet de la nappe dans le doigt (coupe au milieu)", fontsize=16, fontweight="bold", loc="left")
out = os.path.join(ICI, "..", "img", "pince_v2_trajet_nappe.png"); fig.savefig(out, dpi=90, bbox_inches="tight"); print(os.path.abspath(out))
