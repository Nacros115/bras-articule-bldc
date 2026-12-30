"""Amelioration 1 (EXPERIMENTAL, jamais imprimee). Pince v2 a cremailleres : memes plaque, socle, moteur 2804, support encodeur, patins TPU et capteurs que gripper.py.
Seul le mecanisme au-dessus du socle change : plus de vis, de chariot ni de goupilles.

Principe : 2804 -> reducteur planetaire 5:1 du poignet (memes satellites, flasque, solaire et couronne) -> pignon de
16 dents -> 2 cremailleres opposees, une par doigt. Les doigts restent paralleles et bougent ensemble (0 a 60 mm).
Reversible : la pince se bouge a la main hors tension (elle ne tient donc pas sa prise sans courant).

Repere : celui de gripper.py (z = 0 sur la bride de J5, x = sens d'ouverture). s = demi-ouverture (mm).
La cremaillere B et le doigt B sont les pieces A tournees de 180 deg autour de z : memes fichiers, x2.
    python3 gripper_v2.py     -> controle des collisions + export STL / STEP
"""
import math, os, sys, functools
ICI = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(ICI, "..", "..", "..", "cad"))
import cadquery as cq
import gripper as g1
import gearbox as gb
from gears import cyl, polar, gear_solid, gear_points
from gripper import box, pw, mo, g

ZS = g1.Z_ADAPT1 + 1.0            # dessus du socle
EMB = 6.0                         # epaisseur de l'embase (6 mm : tetes bombees noyees)
ZG = ZS + EMB                     # z = 0 du reducteur (bas de la couronne)
EXTRA = ZG - (g1.Z_ROTOR + 6.5 + pw.gap)   # rehausse de l'adaptateur par rapport au poignet
RING_H = gb.ring_height(pw, 1)    # 17
ZB = ZG + RING_H                  # dessous du corps
FLOOR = 4.0
ZC = ZB + FLOOR                   # fond du canal
CH_H = 10.5                       # hauteur du canal
ZL = ZC + CH_H                    # dessous du couvercle
LID = 6.0
ZF = ZL + LID + 2.5               # dessous des doigts
TIES = [t for t in polar(pw.bolt_circle / 2, 6) if abs(t[1]) > 1]   # 4 des 6 trous de la couronne du poignet
ZP, MP = 16, 1.0                  # pignon
RP = ZP * MP / 2
Y_IN, Y_OUT = RP + 1.25 * MP + 0.05, 16.0      # corps de la cremaillere A (dents vers -y)
BX, BY = 38.0, 21.5               # demi-dimensions du corps
S_MIN, S_MAX = 0.5, 30.0
X_TOW = (-18.0, -4.0)             # tour de la cremaillere, par rapport a la face du patin
TAIL = 45.0
BETA = 25.0                       # angle d'helice des chevrons (pignon + cremailleres)
X_STOP = 37.5                    # au-dela, plus de creux : butee mecanique vers 65 mm d'ouverture
T_FIN = 6.5


VB_D, VB_H = 5.7, 1.65           # vis M3 a tete bombee (ISO 7380)
LAMAGE = 2.0                      # profondeur des lamages pour ces tetes
L_TIRANT = 40.0                   # 4 x M3x40 tete bombee


def csk(x, y, z_top, d=3.4, D=6.6):
    h = (D - d) / 2
    return cyl(d, z_top - 30, 31, x, y).union(cq.Workplane("XY").add(
        cq.Solid.makeCone(d / 2, D / 2, h, cq.Vector(x, y, z_top - h - 0.2), cq.Vector(0, 0, 1)))).union(cyl(D, z_top - 0.2, 1.2, x, y))


Z_CHEV = ZC + (CH_H - 0.5) / 2   # hauteur de la pointe des chevrons (milieu du pignon)


def pignon_chevron(z0, h, rot):
    """Pignon a chevrons (herringbone) : deux moities helicoidales opposees, pointe a mi-hauteur.
    `rot` = angle d'une dent a la pointe ; plus on s'eloigne de la pointe, plus la dent tourne (sens trigo)."""
    tw = math.degrees(math.tan(math.radians(BETA)) * (h / 2) / RP)
    pts = lambda r: gear_points(ZP, MP, alpha_deg=pw.alpha, backlash=0.15, rot=r)
    bas = cq.Workplane("XY").workplane(offset=z0).polyline(pts(rot + math.radians(tw))).close().twistExtrude(h / 2, -tw)
    haut = cq.Workplane("XY").workplane(offset=z0 + h / 2).polyline(pts(rot)).close().twistExtrude(h / 2, tw)
    return bas.union(haut)


def adapter():
    """Rotor du 2804 (4 x M2,5x5) -> doigt hexagonal du solaire du poignet."""
    z0 = g1.Z_ROTOR + 0.5
    b = cyl(mo.rotor_bc + 7.5, z0, 3.0).union(cyl(10.5, z0 + 3.0, ZG - 3.5 - z0 - 3.0)).union(cyl(8.0, ZG - 3.5, 2.6))
    b = b.union(cq.Workplane("XY").workplane(offset=ZG - 3.5).polygon(6, pw.hex_af / math.cos(math.pi / 6)).extrude(8.5))
    for x, y in polar(mo.rotor_bc / 2, mo.rotor_n, 45):
        b = b.cut(cyl(mo.rotor_d, z0 - 1, 5, x, y)).cut(cyl(4.9, z0 + 3.0, 30, x, y))
    return b.cut(cyl(mo.shaft_d + 0.3, z0 - 1, 2.0))


def base():
    """Embase : 4 x M3x8 tete bombee dans les inserts du socle ; 4 inserts M3 pour les tirants."""
    b = cyl(pw.ring_od, ZS, EMB).cut(cyl(26.0, ZS - 1, EMB + 2))
    b = b.cut(cyl(35.5, ZG - 2.2, 3.2))                     # degagement des tetes bombees des vis des satellites (tournent)
    for x, y in polar(g1.R_FORK, 4, 0):
        b = b.cut(cyl(3.4, ZS - 1, EMB + 2, x, y)).cut(cyl(6.2, ZG - LAMAGE, LAMAGE + 1, x, y))   # tete noyee sous la couronne
    for x, y in TIES:
        b = b.cut(cyl(4.0, ZS - 1, EMB + 2, x, y))
    return b


# ---- reducteur planetaire a chevrons (herringbone) -------------------------------------------------------------
# Pointe des chevrons a mi-hauteur des satellites. Sens des helices : solaire +, satellites -, couronne - (une roue
# exterieure qui engrene une autre exterieure a l'helice inverse ; avec une couronne, la meme).
ZA_LOC = pw.gap + pw.plate_t + pw.boss_h + pw.face / 2     # hauteur de la pointe, repere du reducteur
TB = math.tan(math.radians(BETA))
CHEV_JEU = 0.30     # amincissement par dent (mm) : jeu total 0,6 mm a chaque engrenement, necessaire en FDM avec des helices


def chevron(pts, z0, z1, za, k):
    """Roue a chevrons. pts(a) = contour tourne de a (rad) ; k = rotation des dents (rad/mm) en s'eloignant de za."""
    out = None
    if z0 < za:
        a = k * (za - z0)
        out = cq.Workplane("XY").workplane(offset=z0).polyline(pts(a)).close().twistExtrude(za - z0, -math.degrees(a))
    if z1 > za:
        h = cq.Workplane("XY").workplane(offset=za).polyline(pts(0.0)).close().twistExtrude(z1 - za, math.degrees(k * (z1 - za)))
        out = h if out is None else out.union(h)
    return out


@functools.lru_cache(None)
def sun_chevron():
    z_top = gb.stage_base(pw, 0) + pw.plate_t + pw.boss_h + pw.face - 0.3
    k = TB / (pw.m * pw.zs / 2)
    t = chevron(lambda a: gear_points(pw.zs, pw.m, alpha_deg=pw.alpha, backlash=CHEV_JEU, rot=a), -0.7, z_top, ZA_LOC, k)
    bore = cq.Workplane("XY").workplane(offset=-2).polygon(6, (pw.hex_af + 0.2) / math.cos(math.pi / 6)).extrude(9.5)
    return t.cut(bore).translate((0, 0, ZG))


@functools.lru_cache(None)
def planet_chevron():
    """Satellite centre sur l'origine, z de 0 a face."""
    k = -TB / (pw.m * pw.zp / 2)
    pr = gb.planet_rot(pw)
    g_ = chevron(lambda a: gear_points(pw.zp, pw.m, alpha_deg=pw.alpha, backlash=CHEV_JEU, rot=pr + a), 0, pw.face, pw.face / 2, k)
    return g_.cut(cyl(pw.planet_bore, -1, pw.face + 2))


@functools.lru_cache(None)
def ring_halves():
    """Couronne a chevrons coupee en deux a la pointe : chaque moitie a une seule helice et se visse (en tournant)
    sur les satellites deja en place. Retour (bas, haut) en position."""
    h = RING_H
    k = -TB / (pw.m * pw.zr / 2)
    rr = gb.ring_rot(pw)
    cut = chevron(lambda a: gear_points(pw.zr, pw.m, alpha_deg=pw.alpha, ha=1.25, hf=1.0, backlash=-CHEV_JEU, rot=rr + a),
                  -1, h + 1, ZA_LOC, k)
    out = []
    d_pied = pw.m * pw.zr + 2 * 1.25 * pw.m + 0.3        # fond des dents de la couronne
    for z0, z1 in ((0.0, ZA_LOC), (ZA_LOC, h)):
        b = cyl(pw.ring_od, z0, z1 - z0).cut(cut)
        # degagement de 0,4 mm a la pointe (de chaque cote du joint) : la bavure de la 1re couche et le petit
        # decalage de hauteur des satellites ne font plus buter les 2 moities l'une contre l'autre
        b = b.cut(cyl(d_pied, ZA_LOC - 0.4, 0.8))
        for x, y in polar(pw.bolt_circle / 2, pw.n_bolts):
            b = b.cut(cyl(3.4, z0 - 1, z1 - z0 + 2, x, y))
        out.append(b.translate((0, 0, ZG)))
    return out


def ring():
    b, h = ring_halves()
    return b.union(h)


def carrier(s=S_MIN):
    """Porte-satellites de sortie + pignon des cremailleres (une seule piece), suspendu a un 623ZZ dans le couvercle."""
    z = pw.gap + pw.plate_t + pw.boss_h + pw.face + pw.boss_h
    b = cyl(pw.carrier_d, ZG + z, pw.carrier_t)          # dessous plat (imprimable sans support) : bossages remplaces par 3 rondelles M3 0,5 mm
    zt = ZG + z + pw.carrier_t
    b = b.union(cyl(20.0, zt, ZC - zt))                # moyeu : palier lisse dans le fond du corps
    b = b.union(pignon_chevron(ZC, CH_H - 0.5, math.pi / 2 - (-(s - S_MIN)) / RP))
    b = b.union(cyl(5.0, ZL - 0.5, 0.5 + 1.5))               # portee sous la bague interieure du 623
    for x, y in polar(gb.center_dist(pw), pw.n_planets):
        b = b.cut(cyl(2.5, ZG + z - 1, pw.carrier_t + 2, x, y))
    return b.cut(cyl(2.5, ZL - 14.0, 20))                    # vis M3 taraudee dans le plastique


def body():
    b = cyl(pw.ring_od, ZB, ZL - ZB).union(box(-BX, BX, -BY, BY, ZB, ZL).edges("|Z").chamfer(3.0))
    b = b.cut(box(-BX - 1, BX + 1, -Y_OUT - 0.25, Y_OUT + 0.25, ZC, ZL + 1))
    for sx in (1, -1):                                       # nervures centrales : guident le dos des dents
        b = b.union(box(min(sx * 11.0, sx * BX), max(sx * 11.0, sx * BX), -(RP - MP - 0.35), RP - MP - 0.35, ZC - 0.1, ZL))
    b = b.cut(cyl(20.4, ZB - 1, FLOOR + 2))
    for x, y in TIES:
        b = b.cut(cyl(3.4, ZB - 1, 30, x, y))
    return b


def lid():
    b = cyl(pw.ring_od, ZL, LID).union(box(-BX, BX, -BY, BY, ZL, ZL + LID).edges("|Z").chamfer(3.0))
    b = b.cut(cyl(8.0, ZL - 1, LID + 2)).cut(cyl(10.1, ZL + 1.5, LID))      # 623ZZ pose par le dessus
    sl = box(-60, -S_MIN + X_TOW[1] + 0.4, Y_IN + 0.6, Y_OUT + 0.3, ZL - 1, ZL + LID + 1)
    b = b.cut(sl).cut(sl.rotate((0, 0, 0), (0, 0, 1), 180))
    for x, y in TIES:
        b = b.cut(cyl(3.4, ZL - 1, LID + 2, x, y)).cut(cyl(6.2, ZL + LID - LAMAGE, LAMAGE + 1, x, y))   # tetes bombees noyees
    for sx in (1, -1):                                       # 2 pontets pour colliers (cables des capteurs)
        x0 = 20.0 if sx > 0 else -26.0
        y0 = BY if sx > 0 else -BY - 4.5
        e = box(x0, x0 + 6, y0, y0 + 4.5, ZL, ZL + 5).cut(box(x0 - 1, x0 + 7, y0 + (0.6 if sx > 0 else 1.2), y0 + (3.3 if sx > 0 else 3.9), ZL + 1.2, ZL + 3.8))
        b = b.union(e)
    return b


def rack_A(s):
    """Cremaillere du doigt A (cote -x), dents vers le pignon. Imprimer a plat, tour vers le haut."""
    m, a = MP, math.radians(pw.alpha)
    z0, z1 = ZC + 0.25, ZL - 0.3
    x0, x1 = -s + X_TOW[0], -s + TAIL
    b = box(x0, x1, Y_IN, Y_OUT, z0, z1)
    p_, bl = math.pi * m, 0.2
    yp = RP + 0.05
    ht, hr = p_ / 4 - m * math.tan(a) - bl / 2, p_ / 4 + 1.25 * m * math.tan(a) - bl / 2
    gap0 = -(s - S_MIN)                                      # creux en face de la dent du pignon
    tb = math.tan(math.radians(BETA))
    dec = lambda z: -tb * abs(z - Z_CHEV)                    # chevron : decalage de la dent suivant la hauteur
    for k in range(-3, 16):
        t = gap0 + (k + 0.5) * p_
        if t - hr + min(dec(z0), dec(z1)) < x0 or t + hr > -s + X_STOP: continue
        yr = yp + 1.25 * m
        prof = lambda d: [(t + d - hr, yr + 0.1), (t + d - hr, yr), (t + d - ht, yp - m), (t + d + ht, yp - m), (t + d + hr, yr), (t + d + hr, yr + 0.1)]
        b = b.union(cq.Workplane("XY").workplane(offset=z0).polyline(prof(dec(z0))).close()
                    .workplane(offset=Z_CHEV - z0).polyline(prof(0.0)).close()
                    .workplane(offset=z1 - Z_CHEV).polyline(prof(dec(z1))).close().loft(ruled=True))
    b = b.union(box(-s + X_STOP, x1, RP - MP + 0.05, Y_IN + 0.1, z0, z1))     # butee d'ouverture : zone sans creux
    tw = box(-s + X_TOW[0], -s + X_TOW[1], Y_IN + 0.9, Y_OUT, z0, ZF + 2.0)      # tour : depasse de 2 mm dans le pied
    b = b.union(tw)
    for dx in (3.5, 10.5):
        b = b.cut(cyl(2.6, ZF + 2.0 - 14.0, 15, -s + X_TOW[0] + dx, (Y_IN + 0.9 + Y_OUT) / 2))   # M3 taraudee dans le plastique
    return b


FOOT = 8.0
Z_PAD0 = ZF + 5.0


def finger_A(s):
    """Doigt : pied visse sur la tour (2 x M3x12), meme patin, meme capteur et meme cadre de carte que la pince v1."""
    xi, xo = -s - g.pad_t, -s - g.pad_t - T_FIN
    zt = Z_PAD0 + g.pad_h
    f = box(-s + X_TOW[0] - 1.6, xi, -11.9, Y_OUT + 1.6, ZF, ZF + FOOT)
    f = f.union(box(xo, xi, -11.9, 11.0, ZF, zt)).union(box(xo, xi, 10.9, Y_OUT + 1.6, ZF, ZF + 18.0))
    f = f.cut(box(-s + X_TOW[0] - 0.15, -s + X_TOW[1] + 0.15, Y_IN + 0.75, Y_OUT + 0.15, ZF - 1, ZF + 2.15))   # logement de la tour
    yc = (Y_IN + 0.9 + Y_OUT) / 2
    for dx in (3.5, 10.5):
        f = f.cut(cyl(3.4, ZF - 1, 20, -s + X_TOW[0] + dx, yc)).cut(cyl(6.2, ZF + 5.0, 40, -s + X_TOW[0] + dx, yc))
    tip = (cq.Workplane("XY").polyline([(xi, 0), (xo, 0), (xo + 4.0, 14.0), (xi + 7.0, 16.0), (xi + 7.0, 12.0)]).close()
           .extrude(11.5).rotate((0, 0, 0), (1, 0, 0), 90).translate((0, -0.4, zt)))
    f = f.union(tip)
    pz = Z_PAD0 + g.pad_h / 2
    f = f.cut(g1.trous_inserts_patin(xi, -1, pz))                 # 2 inserts M2 pour les vis du patin
    zs = pz + g1.Z_QUEUE
    f = f.cut(box(xo - 30, xi + 1, -6.5, 6.5, zs - 0.8, zs + 0.8))                 # queue du film
    fr, rel = g1.cadre_carte(xo, -1, pz, y_plateau=-11.9)                         # carte adaptatrice tenue par 4 clips
    return f.cut(rel).union(fr)


def pad_A(s):
    th = g1.theta_of_gap(2 * s)
    cpt, _, _ = g1.finger_frame(th, -1)
    return g1.pad(th, -1).translate((0, 0, Z_PAD0 - (cpt[1] + g1.H_PAR + 6.0)))


def rot(b):
    return b.rotate((0, 0, 0), (0, 0, 1), 180)


def planets():
    a = gb.center_dist(pw); out = []
    z = ZG + pw.gap + pw.plate_t + pw.boss_h
    for i in range(3):
        out.append(planet_chevron().translate((a, 0, z)).rotate((0, 0, 0), (0, 0, 1), 120 * i))
    return out


def parts(s=10.0):
    R = [("pince_plaque", g1.plate(), "dimgray"), ("pince_socle", g1.socle(), "socle"), ("moteur_2804", g1.motor_dummy(), "black"),
         ("support_encodeur", g1.encoder_support_placed(), "steelblue"),
         ("adaptateur", adapter(), "firebrick"), ("embase", base(), "embase"), ("couronne_bas", ring_halves()[0], "couronne"),
         ("couronne_haut", ring_halves()[1], "couronne"), ("solaire", sun_chevron(), "gold"),
         ("flasque", gb.lower_plate(pw).translate((0, 0, ZG + pw.gap)), "steelblue"),
         ("porte_sat_pignon", carrier(s), "orange"), ("corps", body(), "corps"), ("couvercle", lid(), "lid"),
         ("roulement_623", cyl(10.0, ZL + 1.5, 4.0).cut(cyl(3.0, ZL, 9)), "lightgray"),
         ("vis_623", cyl(3.0, ZL - 9.0, 14.5).union(cyl(5.5, ZL + 5.5, 2.0)), "lightgray")]
    R += [(f"satellite_{i}", b, "gold") for i, b in enumerate(planets())]
    for n, f in (("cremaillere", rack_A), ("doigt", finger_A), ("patin", pad_A)):
        b = f(s); R += [(n + "_A", b, n), (n + "_B", rot(b), n)]
    for i, (x, y) in enumerate(TIES):
        zt = ZL + LID - LAMAGE
        R.append((f"tirant_{i}", cyl(3.0, zt - L_TIRANT, L_TIRANT, x, y).union(cyl(VB_D, zt, VB_H, x, y)), "lightgray"))
    zf = ZG + pw.gap + 0.1 - 0.5     # M3x16 tete bombee + rondelle M3 (O7 x 0,5) posee dans le fraisage O7,2 de la flasque
    zr = ZG + pw.gap + pw.plate_t + pw.boss_h + pw.face
    for i, (x, y) in enumerate(polar(gb.center_dist(pw), pw.n_planets)):
        R.append((f"vis_sat_{i}", cyl(VB_D, zf - VB_H, VB_H, x, y).union(cyl(3.0, zf, 16.0, x, y)), "lightgray"))
        R.append((f"rondelle_vis_{i}", cyl(7.0, zf, 0.5, x, y).cut(cyl(3.2, zf - 1, 3, x, y)), "lightgray"))
        R.append((f"rondelle_{i}", cyl(7.0, zr, 0.5, x, y).cut(cyl(3.2, zr - 1, 3, x, y)), "lightgray"))
    return R


PIECES = {   # nom -> (piece posee pour l'impression, quantite)
    "pince_v2_adaptateur_2804": lambda: adapter(),
    "pince_v2_embase": lambda: base(),
    "pince_v2_porte_satellites_pignon": lambda: carrier(),
    "pince_v2_corps": lambda: body(),
    "pince_v2_couvercle": lambda: lid(),
    "pince_v2_cremaillere_x2": lambda: rack_A(S_MIN),
    "pince_v2_solaire_chevron": lambda: sun_chevron(),
    "pince_v2_satellite_chevron_x3": lambda: planet_chevron(),
    "pince_v2_couronne_chevron_bas": lambda: ring_halves()[0],
    "pince_v2_couronne_chevron_haut": lambda: ring_halves()[1].rotate((0, 0, 0), (1, 0, 0), 180),   # imprimee face du joint en haut
    "pince_v2_doigt_x2": lambda: finger_A(S_MIN).rotate((0, 0, 0), (1, 0, 0), 90),   # couche sur le cote plat (y = -11,9)
}

if __name__ == "__main__":
    import sys
    from cadquery import exporters
    ok = True
    vol = lambda w: sum(o.Volume() for o in w.vals())
    permis = {frozenset(x) for x in (("porte_sat_pignon", "vis_623"),)}
    permis |= {frozenset((f"vis_sat_{i}", n)) for i in range(3) for n in ("porte_sat_pignon", "flasque", f"satellite_{i}", f"rondelle_{i}", f"rondelle_vis_{i}")}
    permis |= {frozenset((f"rondelle_vis_{i}", "flasque")) for i in range(3)}
    for s in (S_MIN, 1.3, 8.0, 15.0, 22.7, S_MAX):
        L = parts(s)
        for i in range(len(L)):
            for j in range(i + 1, len(L)):
                a, b = L[i], L[j]
                if frozenset((a[0], b[0])) in permis or ("tirant" in a[0] + b[0] and "embase" in a[0] + b[0]): continue
                A, B = a[1].val().BoundingBox() if a[1].solids().size() == 1 else a[1].combine().val().BoundingBox(), b[1].combine().val().BoundingBox()
                if A.xmin > B.xmax or B.xmin > A.xmax or A.ymin > B.ymax or B.ymin > A.ymax or A.zmin > B.zmax or B.zmin > A.zmax: continue
                v = vol(a[1].intersect(b[1]))
                if v > 0.01: ok = False; print(f"s={s}: COLLISION {a[0]} / {b[0]} : {v:.2f} mm3")
    print("collisions :", "aucune" if ok else "voir ci-dessus")
    print("hauteur du centre des patins : v2 %.1f mm, v1 %.1f mm" % (Z_PAD0 + g.pad_h / 2, g1.tool_point_z()))
    print("course moteur : %.2f rad (%.2f tours)" % ((S_MAX - S_MIN) / RP * 5, (S_MAX - S_MIN) / RP * 5 / 2 / math.pi))
    for n, f in PIECES.items():
        q = f(); bb = q.val().BoundingBox(); q = q.translate((-bb.center.x, -bb.center.y, -bb.zmin))
        print(f"{n:36s} {bb.xlen:6.1f} x {bb.ylen:5.1f} x {bb.zlen:5.1f}  solides {q.solids().size()} valide {q.val().isValid()} vol {q.val().Volume()/1000:.1f} cm3")
        exporters.export(q, f"{ICI}/../stl/{n}.stl", tolerance=0.02, angularTolerance=0.1); exporters.export(q, f"{ICI}/../step/{n}.step")
