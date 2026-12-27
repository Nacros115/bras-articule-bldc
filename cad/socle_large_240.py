"""Socle large 240 x 240 (nervures arrondies + conges, poches de lest, logements de patins). Lancer depuis cad/ : PYTHONPATH=. python3 socle_large_240.py"""
import cadquery as cq
from params import P
from gears import cyl, polar
from cadquery import exporters
import arm
p = P()
S, T = 240.0, 10.0
b = cq.Workplane("XY").box(S, S, T, centered=(True, True, False)).translate((0, 0, -T)).edges("|Z").fillet(15)
prof = [(40, 0), (135, 0), (135, 4), (40, 14)]
for ang in (45, 135, 225, 315):
    rib = cq.Workplane("XZ").polyline(prof).close().extrude(3, both=True)
    rib = rib.edges("not <Z").fillet(2.0)                           # arrondis sur tous les bords des triangles
    b = b.union(rib.translate((0, 0, -0.01)).rotate((0, 0, 0), (0, 0, 1), ang))
# conges R3 au pied des nervures (raccordement nervure / plateau)
import math
class PiedNervure(cq.Selector):
    def filter(self, objs):
        out = []
        for e in objs:
            a, b2 = e.startPoint(), e.endPoint()
            if abs(a.z) > 0.05 or abs(b2.z) > 0.05: continue
            ra, rb = math.hypot(a.x, a.y), math.hypot(b2.x, b2.y)
            if 36 < min(ra, rb) and max(ra, rb) < 140 and e.Length() > 3: out.append(e)
        return out
b = b.edges(PiedNervure()).fillet(3.0)
for sx in (-1, 1):
    for sy in (-1, 1):
        b = b.cut(cq.Workplane("XY").box(60, 60, 6, centered=(True, True, False)).translate((sx * 58, sy * 58, -T - 1)).edges("|Z").fillet(6))
b = b.cut(cyl(20, -T - 1, T + 20))
for x, y in polar(p.mount_bc / 2, 4, 45):
    b = b.cut(cyl(3.4, -T - 1, T + 20, x, y)).cut(cyl(p.cbore_d, -T - 1, 1 + p.cbore_h, x, y))
for x, y in ((105, 105), (-105, 105), (105, -105), (-105, -105)):
    b = b.cut(cyl(3.4, -T - 1, T + 2, x, y)).cut(cyl(p.cbore_d, -p.cbore_h, p.cbore_h + 1, x, y))
for x, y in [(95, 95), (-95, 95), (95, -95), (-95, -95), (0, 105), (0, -105), (105, 0)]:
    b = b.cut(cyl(21.0, -T - 1, 2.5, x, y))
b = b.cut(cq.Workplane("XY").box(16, 24, T + 2, centered=(True, True, False)).translate((-S / 2, 0, -T - 1)).edges("|Z").fillet(3))
for y in (-30, 30):
    b = b.union(arm.tie_eye(-60, y, 0, along="x"))
print(b.val().isValid())
exporters.export(b, "out/stl/socle_large_240_patins.stl", tolerance=0.03, angularTolerance=0.1)
exporters.export(b, "out/step/socle_large_240_patins.step")
