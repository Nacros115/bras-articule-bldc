"""Croquis « brouillon » des premieres idees du bras PULPY (style dessin a main levee, matplotlib xkcd).
python docs/conception/scripts/croquis.py  ->  docs/conception/img/croquis_*.png"""
import math, os
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.patches import Circle, FancyBboxPatch, Rectangle, Polygon

OUT = "docs/conception/img"; os.makedirs(OUT, exist_ok=True)
plt.xkcd(scale=1.2, length=90, randomness=3)
plt.rcParams["font.family"] = "DejaVu Sans"


def actionneur(ax, x, y, w=1.1, h=1.3, lab=None, col="#dfe6ee"):
    ax.add_patch(FancyBboxPatch((x - w / 2, y - h / 2), w, h, boxstyle="round,pad=0.05", fc=col, ec="k", lw=1.6))
    ax.add_patch(Circle((x, y), 0.18, fc="white", ec="k", lw=1.2))
    if lab: ax.text(x + w / 2 + 0.15, y, lab, fontsize=10, va="center")


def segment(ax, a, b, lw=10, col="#bbb"):
    ax.plot([a[0], b[0]], [a[1], b[1]], color="k", lw=lw + 3, solid_capstyle="round")
    ax.plot([a[0], b[0]], [a[1], b[1]], color=col, lw=lw, solid_capstyle="round")


def page(titre, sous):
    fig, ax = plt.subplots(figsize=(8, 7.5)); ax.set_xlim(-4, 6); ax.set_ylim(-1, 9.5); ax.axis("off")
    fig.text(0.05, 0.94, titre, fontsize=16, fontweight="bold"); fig.text(0.05, 0.9, sous, fontsize=10, color="#444")
    ax.plot([-3, 4], [0, 0], color="k", lw=2)
    for x in range(-3, 4): ax.plot([x, x - 0.4], [0, -0.4], color="k", lw=1)
    return fig, ax


# ---------------------------------------------------------------- idee 1 : 3 axes, un BLDC gimbal par axe
fig, ax = page("Idée n°1 · bras 3 axes « tout BLDC »",
               "un moteur gimbal + un réducteur planétaire par axe, drivers SimpleFOC, une seule carte (FPB-RA6T3)")
ax.add_patch(Rectangle((-1.5, 0), 3, 0.5, fc="#ccc", ec="k", lw=1.5))
actionneur(ax, 0, 1.2, lab="J1 base (lacet)")
segment(ax, (0, 1.9), (0, 3.0))
actionneur(ax, 0, 3.4, lab="J2 épaule")
segment(ax, (0, 3.4), (1.6, 5.6))
actionneur(ax, 1.6, 5.6, lab="J3 coude")
segment(ax, (1.6, 5.6), (3.6, 6.4))
ax.plot([3.6, 4.2, 4.2], [6.4, 6.9, 7.3], color="k", lw=2); ax.plot([3.6, 4.4, 4.7], [6.4, 6.2, 6.5], color="k", lw=2)
ax.annotate("gimbal 2206 / 2805\n(kit cardan Storm32\ndéjà dans le tiroir)", xy=(0.4, 3.3), xytext=(-3.8, 5.8), fontsize=9,
            arrowprops=dict(arrowstyle="->", lw=1.2))
ax.annotate("réducteur planétaire\nimprimé 5:1 / 25:1", xy=(-0.5, 1.2), xytext=(-3.8, 2.4), fontsize=9,
            arrowprops=dict(arrowstyle="->", lw=1.2))
ax.annotate("encodeur magnétique\nsous chaque moteur", xy=(1.9, 5.2), xytext=(2.6, 3.4), fontsize=9,
            arrowprops=dict(arrowstyle="->", lw=1.2))
fig.savefig(f"{OUT}/croquis_1_trois_axes_gimbal.png", dpi=110); plt.close(fig)

# ---------------------------------------------------------------- idee 2 : + poignet 2 axes + pince a vis tactile
fig, ax = page("Idée n°2 · + poignet 2 axes et pince tactile",
               "tangage + rotation au poignet, pince entraînée par vis, un capteur tactile 4×8 sous chaque doigt")
ax.add_patch(Rectangle((-1.5, 0), 3, 0.5, fc="#ccc", ec="k", lw=1.5))
actionneur(ax, 0, 1.2); segment(ax, (0, 1.9), (0, 3.0)); actionneur(ax, 0, 3.4)
segment(ax, (0, 3.4), (0, 5.6)); actionneur(ax, 0, 5.6)
segment(ax, (0, 5.6), (0, 7.2)); actionneur(ax, 0, 7.4, w=0.9, h=0.8, lab="J4 tangage", col="#e8dff0")
actionneur(ax, 0, 8.25, w=0.8, h=0.6, lab="J5 rotation", col="#e8dff0")
ax.add_patch(Rectangle((-0.9, 8.6), 1.8, 0.25, fc="#f3e3c3", ec="k", lw=1.3))
ax.plot([-0.8, 0.8], [8.72, 8.72], color="#7a5", lw=2)
ax.add_patch(Rectangle((-0.8, 8.85), 0.25, 0.6, fc="#ddd", ec="k")); ax.add_patch(Rectangle((0.55, 8.85), 0.25, 0.6, fc="#ddd", ec="k"))
ax.add_patch(Rectangle((-0.55, 8.95), 0.08, 0.45, fc="#f5a", ec="k")); ax.add_patch(Rectangle((0.47, 8.95), 0.08, 0.45, fc="#f5a", ec="k"))
ax.annotate("vis + écrou :\nles doigts se\nrapprochent", xy=(0.4, 8.72), xytext=(2.0, 6.3), fontsize=9, arrowprops=dict(arrowstyle="->", lw=1.2))
ax.annotate("patins TPU +\ncapteurs DFRobot\nSEN0705 (4×8)", xy=(-0.5, 9.2), xytext=(-3.9, 7.6), fontsize=9, arrowprops=dict(arrowstyle="->", lw=1.2))
ax.annotate("2204 / 2805\nà acheter", xy=(0.45, 7.4), xytext=(2.4, 4.4), fontsize=9, arrowprops=dict(arrowstyle="->", lw=1.2))
fig.savefig(f"{OUT}/croquis_2_poignet_pince_vis.png", dpi=110); plt.close(fig)

# ---------------------------------------------------------------- idee 3 : pince a biellettes
fig, ax = plt.subplots(figsize=(8, 6)); ax.set_xlim(-4, 4); ax.set_ylim(-1, 6); ax.axis("off")
fig.text(0.05, 0.93, "Idée n°3 · pince à biellettes (style Makeblock)", fontsize=16, fontweight="bold")
fig.text(0.05, 0.88, "doigts longs à bouts recourbés, parallélogrammes : plus d'ouverture qu'une pince à vis", fontsize=10, color="#444")
ax.add_patch(FancyBboxPatch((-1.2, -0.6), 2.4, 1.2, boxstyle="round,pad=0.05", fc="#dfe6ee", ec="k", lw=1.6))
ax.text(0, 0, "2804 + vis M4\n(chariot)", ha="center", va="center", fontsize=9)
for s in (-1, 1):
    ax.plot([0.3 * s, 1.2 * s], [0.6, 2.2], color="k", lw=3); ax.plot([0.9 * s, 1.8 * s], [0.6, 2.2], color="k", lw=3)
    ax.plot([1.2 * s, 1.8 * s], [2.2, 2.2], color="k", lw=3)
    ax.add_patch(Polygon([[1.3 * s, 2.2], [1.75 * s, 2.2], [1.6 * s, 4.6], [1.0 * s, 5.3], [1.05 * s, 4.7], [1.3 * s, 4.4]], fc="#ddd", ec="k", lw=1.6))
    ax.add_patch(Rectangle((1.25 * s - (0.12 if s > 0 else -0.04), 2.6), 0.08, 1.4, fc="#f5a", ec="k"))
    for (x, y) in ((0.3 * s, 0.6), (0.9 * s, 0.6), (1.2 * s, 2.2), (1.8 * s, 2.2)):
        ax.add_patch(Circle((x, y), 0.09, fc="white", ec="k", lw=1.2))
ax.annotate("biellette basse / haute\n(axes M3)", xy=(-1.5, 1.4), xytext=(-3.9, 2.8), fontsize=9, arrowprops=dict(arrowstyle="->", lw=1.2))
ax.annotate("patin tactile", xy=(1.2, 3.3), xytext=(2.4, 4.6), fontsize=9, arrowprops=dict(arrowstyle="->", lw=1.2))
fig.savefig(f"{OUT}/croquis_3_pince_biellettes.png", dpi=110); plt.close(fig)

# ---------------------------------------------------------------- frise : evolution de la motorisation
fig, ax = plt.subplots(figsize=(13, 4.2)); ax.set_xlim(0, 13); ax.set_ylim(0, 4.2); ax.axis("off")
fig.text(0.02, 0.92, "Évolution de la motorisation : ce qu'on avait, ce qui a cassé, ce qu'il a fallu racheter", fontsize=14, fontweight="bold")
ax.annotate("", xy=(12.8, 1.6), xytext=(0.2, 1.6), arrowprops=dict(arrowstyle="->", lw=2))
etapes = [(0.8, "nov.", "kit cardan Storm32\n2206 ×2 + 2805\n(déjà possédés)", "#cfe8cf"),
          (3.0, "10/12", "2805 cassé\n→ J1, J2 en FlyCat 5010\n+ ESC PULPY maison\n(déjà possédés)", "#fbe3c0"),
          (5.4, "17/12", "ESC grillé (et 5010)\n→ J1–J3 en NEMA 17\n+ TMC2209 (rachetés)", "#f6c6c6"),
          (7.8, "21/12", "poignet : 2 × 2805\npince : kit 2804 +\nSimpleFOC Mini (achetés)", "#d8d6f2"),
          (10.2, "27–29/12", "pilotage complet,\n3 AS5048A, 2 tactiles\npremiers essais réels", "#cfe3f2")]
for x, d, t, c in etapes:
    ax.add_patch(Circle((x, 1.6), 0.12, fc="k"))
    ax.text(x, 1.15, d, ha="center", fontsize=11, fontweight="bold")
    ax.text(x, 2.05, t, ha="center", va="bottom", fontsize=9, bbox=dict(boxstyle="round", fc=c, ec="k"))
fig.savefig(f"{OUT}/frise_motorisation.png", dpi=110); plt.close(fig)
print("ok")
