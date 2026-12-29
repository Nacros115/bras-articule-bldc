"""Amelioration 1 (EXPERIMENTAL, jamais imprimee) : changeur d'outil a baionnette entre J5 et la main.

- cote bras : se visse sur la bride de J5 (4 x M3x10 fraisees), reste en place ;
- cote outil : une piece par outil. Son dessus reproduit EXACTEMENT la bride de J5 (4 inserts M3 sur O32) :
  la pince a biellettes, la pince v2 ou toute autre main s'y visse sans modification.
Poser, tourner de 60 deg jusqu'a la butee, serrer 2 vis M3x12. Portees coniques : rattrapent le jeu et s'impriment sans support.
Repere : z = 0 sur la bride de J5.
"""
import math, os, sys
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "..", "..", "..", "cad"))
import cadquery as cq
import gripper as g1
from params import wrist_params
from gears import cyl, polar

pw = wrist_params()
T0 = 4.0                              # disque cote bras
RB, RL = 23.0, 27.5                   # rayon du bossage, des ergots
ZK = 8.0                              # bas du cone des ergots (au rayon RB)
ZE = 14.5                             # dessus des ergots
J = 0.2                               # jeu
ZP = ZE + 0.4                         # dessous du plateau outil
TP = 6.5
HT = ZP + TP                          # hauteur ajoutee au bras
RO = 32.0
A_ERG, A_ENT = 50.0, 57.0
C_ERG = (75, 195, 315)                # ergots, position verrouillee
C_ENT = (135, 255, 15)                # entrees (60 deg avant)
A_VIS = (15, 255)                     # 2 vis sur 3 places : un seul sens de montage possible


def rev(pts):
    return cq.Workplane("XZ").polyline(pts).close().revolve(360, (0, 0, 0), (0, 1, 0))


def secteur(c, a, z0, h, r=60):
    n = 8
    P_ = [(0, 0)] + [(r * math.cos(math.radians(c - a / 2 + a * i / n)), r * math.sin(math.radians(c - a / 2 + a * i / n))) for i in range(n + 1)]
    return cq.Workplane("XY").workplane(offset=z0).polyline(P_).close().extrude(h)


def rad(d, r0, r1, ang, z):
    return cq.Workplane("YZ").workplane(offset=r0).center(0, z).circle(d / 2).extrude(r1 - r0).rotate((0, 0, 0), (0, 0, 1), ang)


def cote_bras():
    b = cyl(2 * RO, 0, T0).union(cyl(2 * RB, 0, ZE))
    dR = RL - RB
    erg = rev([(RB - 1, ZK - 1), (RL, ZK + dR), (RL, ZE), (RB - 1, ZE)])
    for c in C_ERG:
        b = b.union(erg.intersect(secteur(c, A_ERG, 0, 40)))
    for x, y in polar(pw.link_bc / 2, 4, 45):                       # vis fraisees : tete au fond d'un puits
        b = b.cut(cyl(3.4, -1, 40, x, y)).cut(cyl(6.8, T0, 40, x, y))
        b = b.cut(cq.Workplane("XY").add(cq.Solid.makeCone(1.7, 3.4, 1.7, cq.Vector(x, y, T0 - 1.7), cq.Vector(0, 0, 1))))
    for a in A_VIS:
        b = b.cut(rad(4.0, RB - 6.0, RB + 1, a, 8.0))               # inserts M3
    return b.cut(cyl(20.0, -1, 40))                                 # passage central des cables


def cote_outil():
    b = cyl(2 * RO, T0 + 0.3, HT - T0 - 0.3)
    ri, re = RB + 0.3, RL + 0.4
    # cavite : cone parallele a celui des ergots
    cav = rev([(0, ZK + (ri - RB) - J), (ri, ZK + (ri - RB) - J), (re, ZK + (re - RB) - J), (re, ZP), (0, ZP)])
    b = b.cut(cav).cut(cyl(2 * ri, 0, ZP))
    for c in C_ENT:
        b = b.cut(cyl(2 * re, 0, ZP).intersect(secteur(c, A_ENT, 0, ZP)))
    for c in C_ERG:                                                 # butees en fin de rotation
        b = b.union(cyl(2 * re + 1, ZK + 1, ZP - ZK - 1).cut(cyl(2 * ri, 0, 40)).intersect(secteur(c - A_ERG / 2 - 3.4, 4.8, 0, 40)))
    for a in A_VIS:
        b = b.cut(rad(3.4, RB, RO + 2, a, 8.0)).cut(rad(6.4, RO - 1.5, RO + 2, a, 8.0))
    for x, y in polar(pw.link_bc / 2, 4, 45):
        b = b.cut(cyl(4.0, HT - 5.5, 7, x, y))                      # inserts M3 = bride de J5
    return b.cut(cyl(20.0, 0, 60))


PIECES = {"changeur_cote_bras": (cote_bras, 0), "changeur_cote_outil": (cote_outil, 180)}

if __name__ == "__main__":
    from cadquery import exporters
    vol = lambda w: sum(o.Volume() for o in w.vals())
    A, B = cote_bras(), cote_outil(); ok = True
    def test(nom, b):
        global ok
        v = vol(A.intersect(b))
        if v > 0.01: ok = False; print("COLLISION", nom, round(v, 2))
    for d in (0, 10, 20, 30, 40, 50, 59): test(f"rotation {d}", B.rotate((0, 0, 0), (0, 0, 1), -d))
    # presentation : outil tourne de -60 (ses entrees C_ENT tombent sur les ergots), a plusieurs hauteurs
    for h in (0, 3, 6, 10): test(f"entree h={h}", B.rotate((0, 0, 0), (0, 0, 1), -60).translate((0, 0, h)))
    v = vol(A.intersect(B.translate((0, 0, 0.6)))); print("retenue quand on tire l'outil de 0,6 mm :", round(v, 1), "mm3 (doit etre > 0)"); ok &= v > 1
    v = vol(A.intersect(B.rotate((0, 0, 0), (0, 0, 1), 4))); print("butee si on tourne trop :", round(v, 1), "mm3 (doit etre > 0)"); ok &= v > 0.5
    test("plaque de pince", g1.plate().translate((0, 0, HT)))
    print("controle :", "OK" if ok else "A REVOIR", "| hauteur ajoutee", HT, "mm")
    for n, (f, r) in PIECES.items():
        q = f(); exporters.export(q, f"{ICI}/../step/{n}.step"); s = q.solids().size(), q.val().isValid()
        q = q.rotate((0, 0, 0), (1, 0, 0), r); bb = q.val().BoundingBox(); q = q.translate((-bb.center.x, -bb.center.y, -bb.zmin))
        print("  ", n, s, [round(v, 1) for v in (bb.xlen, bb.ylen, bb.zlen)], round(q.val().Volume() / 1000, 1), "cm3")
        exporters.export(q, f"{ICI}/../stl/{n}.stl", tolerance=0.03, angularTolerance=0.1)
