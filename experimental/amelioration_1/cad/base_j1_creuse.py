"""Amelioration 1 (EXPERIMENTAL, jamais imprimee) : axe J1 CREUX, tous les cables passent au centre dans un slip ring O22.

Le centre du J1 actuel est bouche (arbre du NEMA, solaire, porte-satellites). Ici le meme pancake NEMA 17 42x23 est
decale de 48 mm et entraine la tourelle par un engrenage 16 / 80 dents : meme rapport 5:1, sens inverse.
La tourelle tourne sur 2 roulements 6806-2RS ; son arbre est creux (O24). Le slip ring capsule O22 est au centre.
Le dessus de la tourelle est a la meme hauteur que la bride du J1 actuel : le reste du bras ne bouge pas.

Repere : z = 0 sur le dessus du socle, axe de J1 = z, moteur cote +Y (quart libre du socle 240).
    python3 base_j1_creuse.py   -> controle des collisions + STL / STEP
"""
import math, os, sys
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "..", "..", "..", "cad"))
import cadquery as cq
import arm
from params import P
from gears import cyl, polar, gear_solid

p = P()
ZT = arm.geometry(p)["zf1"]            # dessus de la tourelle = dessus de la bride J1 actuelle
M, ZPI, ZR, FACE = 1.0, 16, 80, 10.0
CD = M * (ZPI + ZR) / 2 + 0.1          # entraxe (0,1 de jeu ; reglable par les trous oblongs)
ZG1 = ZT - 7.5                         # dessus des dents
ZG0 = ZG1 - FACE
ZP1 = ZG0 - 1.0                        # dessus de la platine moteur
PLT = 5.0
ZM = ZP1 - PLT                         # face avant du moteur
MOT_H, MOT_SQ = 23.5, 42.3
BO, BD, BB, BSEAT = 42.0, 30.0, 7.0, 42.15       # 6806-2RS
ZB_H = ZP1 - 1.0                       # dessus du roulement haut
ZB_B = 50.0                            # dessous du roulement bas
D_CH, D_EXT = 46.0, 52.0               # chambre du slip ring, exterieur du fut
SR_D, SR_FL = 22.0, 44.5               # slip ring : corps, collerette
ZC0, C_H = 14.0, 10.0                  # collier du slip ring


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def xcyl(d, x0, x1, y, z):
    return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(d / 2).extrude(x1 - x0)


def radial(d, r0, r1, ang, z):
    return xcyl(d, r0, r1, 0, z).rotate((0, 0, 0), (0, 0, 1), ang)


ANG_COL = (180, 300, 60)               # vis de la bague d'arret
ANG_SR = (180, 270, 0)


def fut():
    """Fut fixe : visse sur le socle par les 4 trous du carter J1, porte les 2 roulements et le moteur.
    A imprimer a l'envers (platine sur le plateau)."""
    b = cyl(D_EXT, 0, ZP1).union(cyl(p.ring_od, 0, 8.0))
    b = b.union(cq.Workplane("XY").add(cq.Solid.makeCone(p.ring_od / 2, D_EXT / 2, 8.0, cq.Vector(0, 0, 8.0), cq.Vector(0, 0, 1))))
    pl = box(-25.5, 25.5, 0, CD + 25, ZM, ZP1).edges("|Z and >Y").fillet(4)
    b = b.union(pl)
    for sx in (-1, 1):                 # 2 joues : la platine ne flechit pas
        j = cq.Workplane("YZ").polyline([(12, ZP1), (CD + 21, ZP1), (CD + 21, ZM - 6), (24, 34), (12, 34)]).close().extrude(3.0)
        b = b.union(j.translate((sx * 24.0 - 1.5, 0, 0)))
    b = b.cut(cyl(D_CH, -1, ZB_B + 1)).cut(cyl(BSEAT, ZB_B - 1, BB + 1))       # chambre, roulement bas
    b = b.cut(cyl(38.0, 0, ZP1 + 1)).cut(cyl(BSEAT, ZB_H - BB, BB + 5))        # passage, roulement haut
    b = b.cut(box(-MOT_SQ / 2 - 0.4, MOT_SQ / 2 + 0.4, CD - MOT_SQ / 2 - 0.4, CD + 60, ZM - MOT_H - 30, ZM))
    b = b.cut(cyl(23.5, ZM - 1, PLT + 2, 0, CD))                               # centrage du moteur + pignon
    for sx in (-1, 1):
        for sy in (-1, 1):             # 4 x M3x8, trous oblongs (+-1,2 mm) : regler l'engrenement
            for d, z0, h in ((3.4, ZM - 1, 8), (6.4, ZM + 3.0, 5)):
                s = cq.Workplane("XY").workplane(offset=z0).center(sx * 15.5, CD + sy * 15.5).slot2D(d + 2.4, d, 90).extrude(h)
                b = b.cut(s)
    for x, y in polar(p.mount_bc / 2, 4, 45):
        b = b.cut(cyl(4.0, -1, 7.5, x, y))                                     # inserts M3 (vis par le dessous du socle)
    b = b.cut(box(15, 40, -9, 9, -1, 12))                                      # sortie des fils cote electronique (+X)
    for a in ANG_COL:
        b = b.cut(radial(4.0, 15, 40, a, ZB_B - 5.0))                          # acces a la bague d'arret
    for a in ANG_SR:
        b = b.cut(radial(3.4, 15, 40, a, ZC0 + C_H / 2))                       # vis du collier du slip ring
    return b


def tourelle():
    """Roue de 80 dents + arbre creux. A imprimer a l'envers (dessus sur le plateau)."""
    b = gear_solid(ZR, M, FACE, z0=ZG0, alpha_deg=p.alpha, backlash=0.15, rot=math.pi / 2)
    b = b.union(cq.Workplane("XY").add(cq.Solid.makeCone(38.5, p.ring_od / 2, ZT - ZG1, cq.Vector(0, 0, ZG1), cq.Vector(0, 0, 1))))
    b = b.union(cyl(34.0, ZB_H, ZG0 - ZB_H)).union(cyl(BD - 0.05, ZB_B - 9.5, ZG0 - ZB_B + 9.5))
    b = b.cut(cyl(24.0, ZB_B - 11, 100))
    for x, y in polar(p.link_bc / 2, 4, 45):
        b = b.cut(cyl(4.0, ZT - 7.0, 8, x, y))                                 # inserts M3 de l'equerre
    for a in ANG_COL:
        b = b.cut(radial(2.6, 10, 16, a, ZB_B - 5.0))                          # la vis traverse la paroi
    return b


def bague():
    """Bague d'arret sous le roulement bas : 3 vis sans tete M3x6."""
    b = cyl(40.0, ZB_B - 9.0, 8.0).union(cyl(34.0, ZB_B - 1.0, 0.9)).cut(cyl(BD + 0.15, ZB_B - 10, 11))
    for a in ANG_COL:
        b = b.cut(radial(2.6, 10, 25, a, ZB_B - 5.0))
    return b


def collier():
    """Tient le slip ring par son corps O22 ; 3 vis M3x16 a travers le fut."""
    b = cyl(D_CH - 0.4, ZC0, C_H).cut(cyl(SR_D + 0.4, ZC0 - 1, C_H + 2))
    b = b.cut(box(-1.0, 1.0, 0, 40, ZC0 - 1, ZC0 + C_H + 1))
    for a in ANG_SR:
        b = b.cut(radial(2.6, 5, 30, a, ZC0 + C_H / 2))
    return b


def pignon():
    """16 dents sur l'arbre O5 en D ; vis sans tete M3x6 au-dessus des dents, sur le meplat."""
    b = gear_solid(ZPI, M, FACE + 1.0, z0=ZG0 - 0.5, alpha_deg=p.alpha, backlash=0.15, rot=math.pi / 2 + math.pi / ZPI)
    b = b.union(cyl(13.0, ZG1 + 0.5, 6.0))
    d = cyl(5.15, ZG0 - 2, 30).intersect(box(-5, 5, -5, 2.05, ZG0 - 2, ZG0 + 30))
    b = b.cut(d).cut(cq.Workplane("XZ").center(0, ZG1 + 3.5).circle(1.3).extrude(-10))
    return b.translate((0, CD, 0))


def equerre():
    """Equerre d'epaule actuelle + passage central O24 dans le plancher (chanfreine)."""
    b = arm.shoulder_bracket(p)
    b = b.cut(cyl(24.0, ZT - 1, arm.BRACKET_T + 2))
    return b


def slip_ring(L=48.0):
    z0 = ZC0 - 6.0
    return cyl(SR_D, z0, L).union(cyl(8.0, z0 + L, 8.0))


def parts():
    import nema17
    mot = box(-MOT_SQ / 2, MOT_SQ / 2, CD - MOT_SQ / 2, CD + MOT_SQ / 2, ZM - MOT_H, ZM).edges("|Z").chamfer(4)
    mot = mot.union(cyl(22, ZM, 2, 0, CD)).union(cyl(5, ZM, 21, 0, CD).intersect(box(-5, 5, CD - 5, CD + 2.0, ZM, ZM + 30)))
    br = lambda z: cyl(BO, z, BB).cut(cyl(BD, z - 1, BB + 2))
    return [("socle", cq.importers.importStep(os.path.join(ICI, "../../../cad/out/step/socle_large_240_patins.step")), "dimgray"),
            ("fut", fut(), "corps"), ("tourelle", tourelle(), "orange"), ("pignon", pignon(), "gold"), ("bague", bague(), "steelblue"),
            ("collier", collier(), "steelblue"), ("slip_ring", slip_ring(), "black"), ("moteur", mot, "moteur"),
            ("roulement_haut", br(ZB_H - BB), "lightgray"), ("roulement_bas", br(ZB_B), "lightgray"), ("equerre", equerre(), "vert")]


PIECES = {"j1_creux_fut": (fut, 180), "j1_creux_tourelle_80_dents": (tourelle, 180), "j1_creux_pignon_16_dents": (pignon, 0),
          "j1_creux_bague_arret": (bague, 180), "j1_creux_collier_slip_ring": (collier, 0), "j1_creux_equerre_epaule_percee": (equerre, 0)}

if __name__ == "__main__":
    from cadquery import exporters
    vol = lambda w: sum(o.Volume() for o in w.vals())
    L = parts(); ok = True
    for i in range(len(L)):
        for j in range(i + 1, len(L)):
            v = vol(L[i][1].intersect(L[j][1]))
            if v > 0.01: ok = False; print("COLLISION", L[i][0], "/", L[j][0], round(v, 2))
    # l'equerre et la tourelle tournent : on verifie aussi a d'autres angles contre les pieces fixes
    fixe = [x for x in L if x[0] in ("fut", "moteur", "pignon", "socle")]
    eq = equerre()
    for a in range(0, 360, 15):
        e = eq.rotate((0, 0, 0), (0, 0, 1), a)
        for n, s, _ in fixe:
            v = vol(e.intersect(s))
            if v > 0.01: ok = False; print("COLLISION equerre a", a, "deg /", n, round(v, 2))
    print("collisions :", "aucune" if ok else "voir ci-dessus", "| dessus tourelle z =", round(ZT, 2), "| moteur z", round(ZM - MOT_H, 1), "a", round(ZM, 1))
    print("place pour le slip ring : corps O22 jusqu'a", round(ZT - ZC0 + 6, 0), "mm de long ; collerette <= O45 sous z =", ZB_B - 9)
    for n, (f, r) in PIECES.items():
        q = f(); print("  ", n, "solides", q.solids().size(), "valide", q.val().isValid(), end=" ")
        exporters.export(q, f"{ICI}/../step/{n}.step")
        q = q.rotate((0, 0, 0), (1, 0, 0), r); bb = q.val().BoundingBox(); q = q.translate((-bb.center.x, -bb.center.y, -bb.zmin))
        print([round(v, 1) for v in (bb.xlen, bb.ylen, bb.zlen)], round(q.val().Volume() / 1000, 1), "cm3")
        exporters.export(q, f"{ICI}/../stl/{n}.stl", tolerance=0.03, angularTolerance=0.1)
