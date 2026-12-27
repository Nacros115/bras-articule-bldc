"""Entretoises pour monter le SimpleFOC Mini n°3 en etage au-dessus du Mini n°2 (memes trous M2, 20,955 x 19,939 mm).
Hauteur 14 mm : laisse passer les borniers a vis du Mini du dessous (~10 mm). Vis M2 x 25 a travers les 2 cartes,
vissees dans les bossages de la plaque (avant-trou 1,7 mm)."""
import cadquery as cq
from cadquery import exporters
H, D, TROU = 14.0, 5.5, 2.4
e = cq.Workplane("XY").circle(D / 2).circle(TROU / 2).extrude(H).edges(">Z or <Z").chamfer(0.4)
# 4 pieces sur un meme plateau, reliees par rien (impression en une fois)
plateau = None
for i, (x, y) in enumerate([(0, 0), (9, 0), (0, 9), (9, 9)]):
    p = e.translate((x, y, 0)); plateau = p if plateau is None else plateau.union(p)
exporters.export(plateau, "out/stl/entretoises_mini3_sur_mini2_x4.stl", tolerance=0.02, angularTolerance=0.1)
print("ok", plateau.val().isValid())
