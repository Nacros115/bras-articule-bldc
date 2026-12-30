"""Pince a biellettes (2 doigts en parallelogramme) pour le bras : moteur gimbal 2804 + encodeur AS5048A,
tige filetee M4 verticale, chariot central.

Principe : le 2804 tourne la tige M4 ; l'ecrou captif du chariot le fait monter / descendre (8,9 mm de course).
Deux bielles relient le chariot aux manivelles des biellettes basses ; chaque doigt est porte par
2 biellettes paralleles (A-C et B-D), il reste donc vertical : les patins restent face a face.
Ouverture : 1 a 60 mm entre patins. Les bouts des doigts sont recourbes et decales (un a gauche,
un a droite) pour se croiser a la fermeture. Tous les pivots sont des goupilles acier 3 x 8 mm.

Repere : origine au centre du dessus de la bride de J5, z vers les doigts, x = sens d'ouverture
(doigt A cote -x, doigt B cote +x), y = epaisseur (les pieces mobiles sont en couches suivant y).
"""
import math
import cadquery as cq
from gears import cyl, polar
from params import GRIPPER_MOTOR, wrist_params, enc_standoff, G
import gearbox as gb

pw = wrist_params()
mo = GRIPPER_MOTOR
g = G()

# ------------------------------------------------------------------ cinematique (cf. README)
AX, L, CR, DELTA = 12.0, 38.0, 8.0, math.radians(-70.0)   # pivot A, biellettes, manivelle, calage manivelle
EX, ROD = 8.5, 14.0                                       # pivot du chariot, longueur de bielle
H_PAR = 14.0                                              # B = A + (0, H_PAR)
TH_CLOSED, TH_OPEN = math.radians(-10.0), math.radians(38.0)
W_PAD = AX + L * math.sin(TH_CLOSED) - 0.5                # decalage pivot C -> face du patin (ecart mini 1 mm)
PIN_FREE, PIN_PRESS = 3.2, 2.9                            # goupilles 3 mm : trou libre / trou serre

# hauteurs
PLATE_T = 4.0
Z_ENC0 = PLATE_T
Z_FLOOR0 = Z_ENC0 + enc_standoff(pw, mo) + 2.5            # dessous du plancher (2 = disque du support, 0,5 de jeu)
Z_FLOOR1 = Z_FLOOR0 + pw.floor_t                          # base du stator
Z_ROTOR = Z_FLOOR1 + mo.h
Z_ADAPT1 = Z_ROTOR + 0.5 + 3.0 + 9.0                      # haut de l'adaptateur
CAR_H = 10.0
A_Z = Z_ADAPT1 + 24.9                       # pivots A (meme implantation relative qu'avec le 2204)
B_Z = A_Z + H_PAR

# couches suivant y (pieces mobiles)
Y_FINGER = (-6.0, 6.0)
Y_LOW = (6.3, 9.7)          # biellettes basses + manivelles
Y_UP = (-9.7, -6.3)         # biellettes hautes
Y_ROD = (2.6, 6.0)          # bielles
Y_CHEEK = 10.0, 13.5        # flasques fixes (|y|)
Y_BOSS = (-2.2, 2.4)        # tenons du chariot
CAR_X, CAR_Y = 5.2, 9.6


def u(th):
    return math.sin(th), math.cos(th)


def crank_F(th, side=1):
    s, c = u(th + DELTA)
    return side * (AX - CR * s), A_Z - CR * c


def carriage_s(th):
    """Hauteur du chariot sous A pour un angle de biellette th (branche retenue)."""
    fx, fz = crank_F(th)
    dx = fx - EX
    return -(fz - A_Z) + math.sqrt(ROD * ROD - dx * dx)


def gap_of_theta(th):
    return 2.0 * (AX + L * math.sin(th) - W_PAD)


def theta_of_gap(gap):
    s = (gap / 2.0 + W_PAD - AX) / L
    return math.asin(max(-1.0, min(1.0, s)))


# ------------------------------------------------------------------ outils 2D (plan XZ) -> couche en y
def layer(sk, y0, y1):
    """sk : Workplane XY dessine avec (x, z) -> solide dans la couche y0..y1."""
    t = y1 - y0
    return sk.extrude(t).rotate((0, 0, 0), (1, 0, 0), 90).translate((0, y1, 0))


def ycyl(d, x, z, y0, y1):
    return cq.Workplane("XZ").workplane(offset=-y1).center(x, z).circle(d / 2).extrude(y1 - y0)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


# ------------------------------------------------------------------ pieces fixes
def plate():
    """Plaque vissee sur la bride de J5 (4 x M3 fraisees), 4 inserts M3 pour le corps."""
    p_ = cyl(PLATE_OD, 0, PLATE_T)
    for x, y in polar(pw.link_bc / 2, 4, 45):
        p_ = p_.cut(cyl(3.4, -1, PLATE_T + 2, x, y))
        p_ = p_.cut(cq.Workplane("XY").add(cq.Solid.makeCone(1.7, 3.4, 1.7, cq.Vector(x, y, PLATE_T - 1.7), cq.Vector(0, 0, 1))))
    for x, y in polar(R_PLATE, 4, 0):
        p_ = p_.cut(cyl(4.0, PLATE_T - 4.0, 5, x, y))
    for x, y in polar(15.0, 2, 90):    # v2 : lamages pour les tetes des vis du support encodeur (collision v1)
        p_ = p_.cut(cyl(4.8, PLATE_T - 2.2, 3, x, y))
    return p_


HOUSING_OD = 52.0
R_FORK = 22.0           # vis de la fourche dans le haut du socle
PLATE_OD = 68.0
R_PLATE = 29.5          # vis du socle dans la plaque


def socle():
    """Socle : chambre encodeur (fermee par la plaque), plancher, chambre moteur."""
    b = cyl(PLATE_OD, PLATE_T, 4.0).union(cyl(HOUSING_OD, PLATE_T, Z_ADAPT1 + 1.0 - PLATE_T))
    for x, y in polar(R_PLATE, 4, 0):
        b = b.cut(cyl(3.4, PLATE_T - 1, 6, x, y))          # 4 x M3x8 dans les inserts de la plaque
        b = b.cut(cyl(6.4, PLATE_T + 4.0 - 2.0, 3, x, y))  # 18/12 : tete BOUTON (ISO 7380) noyee
    b = b.cut(cyl(36.5, Z_ENC0 - 1, Z_FLOOR0 - Z_ENC0 + 1))
    b = b.cut(box(-PLATE_OD / 2 - 1, -14, -5, 5, Z_ENC0 - 1, Z_FLOOR0 - 1.0))   # cable encodeur
    b = b.cut(cyl(max(8.0, mo.boss_d + 0.6), Z_FLOOR0 - 1, pw.floor_t + 2))      # bossage d'arbre + aimant
    b = gb.stator_holes_cut(b, mo, Z_FLOOR0, pw.floor_t)
    for x, y in polar(15.0, 2, 90):
        b = b.cut(cyl(1.6, Z_FLOOR0 - 1, 4.2, x, y))
    b = b.cut(cyl(mo.od + 2.5, Z_FLOOR1, 60))
    b = b.cut(box(-HOUSING_OD / 2 - 1, -12, -6, 6, Z_FLOOR1 + 0.5, Z_FLOOR1 + 9))  # fils moteur
    for x, y in polar(R_FORK, 4, 0):
        b = b.cut(cyl(4.0, Z_ADAPT1 + 1.0 - 6.0, 7, x, y))                     # inserts de la fourche
    return b


def fork(vis=4):
    """Fourche : anneau + 2 flasques (pivots A sur +y, B sur -y) + pont qui porte la tige M4."""
    z0 = Z_ADAPT1 + 1.0
    zt = B_Z + 6.0
    f = cyl(HOUSING_OD, z0, 3.0).cut(cyl(mo.od + 2.5, z0 - 1, 5))
    for x, y in polar(R_FORK, 4, 0):           # vis accessibles par le haut (hors des flasques)
        f = f.union(cyl(8.5, z0, 4.0, x, y))   # 18/12 : bossage pour noyer une tete bouton
        f = f.cut(cyl(3.4, z0 - 1, 7, x, y)).cut(cyl(6.4, z0 + 4.0 - 2.0, 3, x, y))
    for sy in (1, -1):
        y0, y1 = (Y_CHEEK[0], Y_CHEEK[1]) if sy > 0 else (-Y_CHEEK[1], -Y_CHEEK[0])
        ch = box(-20, 20, y0, y1, z0, zt)
        zp = A_Z if sy > 0 else B_Z
        for sx in (1, -1):
            ch = ch.cut(ycyl(PIN_PRESS, sx * AX, zp, y0 - 1, y1 + 1))
            if sy > 0:   # fentes pour enfoncer les goupilles E (bielle -> chariot) une fois la fourche posee
                e_lo = A_Z - carriage_s(TH_OPEN) - 2.0
                e_hi = A_Z - carriage_s(TH_CLOSED) + 2.0
                ch = ch.cut(box(sx * EX - 1.8, sx * EX + 1.8, y0 - 1, y1 + 1, e_lo, e_hi))
        f = f.union(ch)
    zb = A_Z - 4.0
    f = f.union(box(-CAR_X - 0.5, CAR_X + 0.5, -Y_CHEEK[0] - 0.5, Y_CHEEK[0] + 0.5, zb, zb + 4.0))
    f = f.cut(cyl(VIS[vis]["trou"], zb - 1, 6))
    # degager l'anneau la ou passent les vis de la fourche (acces tournevis) : rien a faire, vis par le haut
    # passe-cables : 2 pontets sur la flasque -y (cables des capteurs et du moteur)
    for x in (-16, 10):
        eye = box(x, x + 6, -Y_CHEEK[1] - 4.5, -Y_CHEEK[1], A_Z - 16, A_Z - 11)
        eye = eye.cut(box(x - 1, x + 7, -Y_CHEEK[1] - 3.2, -Y_CHEEK[1] - 0.8, A_Z - 15, A_Z - 12))
        f = f.union(eye)
    return f


# 23/12 : variante M3 (pas de visserie M4 sous la main) -> vis M3 x 30..45 tete en bas + 2 ecrous M3
VIS = {4: dict(trou=4.3, tete=8.4, ecrou_plats=7.2, ecrou_h=3.5, passage=4.6, ecrou_ch=3.4),
       3: dict(trou=3.4, tete=6.4, ecrou_plats=5.7, ecrou_h=2.7, passage=3.6, ecrou_ch=2.7)}


def rod_adapter(vis=4):
    """Adaptateur rotor du moteur -> vis M4 (ou M3) tete en bas, bloquee par l'ecrou du haut."""
    V = VIS[vis]
    z0 = Z_ROTOR + 0.5
    d = cyl(mo.rotor_bc + 8.0, z0, 3.0).union(cyl(12.0, z0 + 3.0, 9.0))
    for x, y in polar(mo.rotor_bc / 2, mo.rotor_n, 45):
        d = d.cut(cyl(mo.rotor_d, z0 - 1, 5, x, y)).cut(cyl(4.2, z0 + 3.0, 10, x, y))
    d = d.cut(cyl(mo.shaft_d + 0.3, z0 - 1, 2.0)).cut(cyl(V["trou"], z0 + 1, 12))   # degagement de 1 mm sur l'arbre
    hexp = cq.Workplane("XY").workplane(offset=Z_ADAPT1 - V["ecrou_h"] + 0.1).polygon(6, V["ecrou_plats"] / math.cos(math.pi / 6)).extrude(V["ecrou_h"])
    # 20/12 : sans tige filetee -> vis M4 x 30/35 tete EN BAS (CHC O7 ou H 7 mm), tete logee dans l'adaptateur,
    # bloquee par l'ecrou M4 du haut. Poche O8,4 de z0-1 a z0+5,2 (tete 4 mm au-dessus du degagement d'arbre).
    d = d.cut(cyl(V["tete"], z0 - 1, 6.2))
    return d.cut(hexp)


def rod():
    return cyl(4.0, Z_ADAPT1 - 3.4, A_Z - (Z_ADAPT1 - 3.4) + 1.0)


def motor_dummy():
    return cyl(mo.od, Z_FLOOR1, mo.h)


def encoder_support_placed():
    so = enc_standoff(pw, mo)
    return gb.encoder_support(pw, mo).translate((0, 0, Z_FLOOR0 - so - 2.0))


# ------------------------------------------------------------------ pieces mobiles (a un angle th)
def carriage(th, vis=4):
    V = VIS[vis]
    ez = A_Z - carriage_s(th)
    c = box(-CAR_X, CAR_X, -CAR_Y, CAR_Y, ez - CAR_H / 2, ez + CAR_H / 2)
    for sx in (1, -1):
        bo = box(min(sx * CAR_X, sx * (EX + 3.0)), max(sx * CAR_X, sx * (EX + 3.0)), *Y_BOSS, ez - 3.0, ez + 3.0)
        bo = bo.union(ycyl(6.0, sx * EX, ez, *Y_BOSS))
        bo = bo.cut(ycyl(PIN_PRESS, sx * EX, ez, Y_BOSS[0] - 1, Y_BOSS[1] + 1))
        c = c.union(bo)
    c = c.cut(cyl(V["passage"], ez - 10, 20))
    hh, wf = V["ecrou_ch"] / 2, V["ecrou_plats"] / 2
    nut = cq.Workplane("XY").workplane(offset=ez - hh).polygon(6, V["ecrou_plats"] / math.cos(math.pi / 6)).extrude(2 * hh)
    c = c.cut(nut).cut(box(-wf, wf, -CAR_Y - 1, 0, ez - hh, ez + hh))     # ecrou introduit par le cote
    return c


def _pts(th, sx):
    a = (sx * AX, A_Z)
    s, c = u(th)
    cpt = (sx * (AX + L * s), A_Z + L * c)
    fx, fz = crank_F(th, sx)
    ez = A_Z - carriage_s(th)
    return a, cpt, (fx, fz), (sx * EX, ez)


def _bar_layer(pts, r, y0, y1, holes):
    s = None
    for (x, z) in pts:
        c = cq.Workplane("XY").center(x, z).circle(r).extrude(y1 - y0)
        s = c if s is None else s.union(c)
    for (x0, z0), (x1, z1) in zip(pts, pts[1:]):
        dx, dz = x1 - x0, z1 - z0
        n = math.hypot(dx, dz)
        ox, oz = -dz / n * r, dx / n * r
        s = s.union(cq.Workplane("XY").polyline([(x0 + ox, z0 + oz), (x1 + ox, z1 + oz), (x1 - ox, z1 - oz),
                                                  (x0 - ox, z0 - oz)]).close().extrude(y1 - y0))
    for (x, z, d) in holes:
        s = s.cut(cq.Workplane("XY").center(x, z).circle(d / 2).extrude(y1 - y0 + 2).translate((0, 0, -1)))
    return s.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, y1, 0))


def lower_link(th, sx):
    """Biellette basse A-C avec sa manivelle A-F (couche Y_LOW)."""
    a, cpt, f, _ = _pts(th, sx)
    return _bar_layer([f, a, cpt], 3.8, *Y_LOW, [(*a, PIN_FREE), (*cpt, PIN_FREE), (*f, PIN_PRESS)])


def upper_link(th, sx):
    a, cpt, _, _ = _pts(th, sx)
    b = (a[0], B_Z)
    d = (cpt[0], cpt[1] + H_PAR)
    return _bar_layer([b, d], 3.8, *Y_UP, [(*b, PIN_FREE), (*d, PIN_FREE)])


def conn_rod(th, sx):
    _, _, f, e = _pts(th, sx)
    return _bar_layer([e, f], 3.0, *Y_ROD, [(*e, PIN_FREE), (*f, PIN_FREE)])


def finger_frame(th, sx):
    """Reperes du doigt : x de la face du patin, x de la face du doigt, z de C."""
    _, cpt, _, _ = _pts(th, sx)
    x_pad = cpt[0] - sx * W_PAD
    return cpt, x_pad, x_pad + sx * g.pad_t


def finger(th, sx):
    """Doigt (sx = -1 : A, +1 : B). Zone des pivots : y = -6..6 ; zone du patin : y = -11..11 ;
    bout recourbe sur une demi-largeur (y < 0 pour B, y > 0 pour A) pour croiser l'autre a la fermeture."""
    cpt, x_pad, x_in = finger_frame(th, sx)
    cx, cz = cpt
    x_out = cx + sx * 5.0
    lo, hi = min(x_in, x_out), max(x_in, x_out)
    z_d = cz + H_PAR
    z_pad0 = z_d + 6.0
    z_top = z_pad0 + g.pad_h
    f = box(lo, hi, *Y_FINGER, cz - 4.5, z_pad0 + 1)
    f = f.union(ycyl(9.0, cx, cz, *Y_FINGER)).union(ycyl(9.0, cx, z_d, *Y_FINGER))
    f = f.union(box(lo, hi, -11.0, 11.0, z_pad0, z_top))
    f = f.cut(ycyl(PIN_PRESS, cx, cz, Y_FINGER[0] - 1, Y_FINGER[1] + 1))
    f = f.cut(ycyl(PIN_PRESS, cx, z_d, Y_FINGER[0] - 1, Y_FINGER[1] + 1))
    # bout recourbe (demi-largeur)
    yy = (-11.0, -0.4) if sx > 0 else (0.4, 11.0)
    tip = (cq.Workplane("XY").polyline([(x_in, 0), (x_out, 0), (x_out - sx * 4.0, 14.0), (x_in - sx * 7.0, 16.0),
                                        (x_in - sx * 7.0, 12.0)]).close()
           .extrude(yy[1] - yy[0]).rotate((0, 0, 0), (1, 0, 0), 90).translate((0, yy[1], z_top)))
    f = f.union(tip)
    yc, pz = 0.0, z_pad0 + g.pad_h / 2
    # trous des 2 vis M2 du patin + fente de la queue du film
    f = f.cut(trous_inserts_patin(x_in, sx, pz))     # le doigt est du cote +sx de x_in
    zs = pz + Z_QUEUE
    f = f.cut(box(lo - 1, hi + 1, -6.5, 6.5, zs - 0.8, zs + 0.8))
    # cadre de la carte adaptatrice au dos du doigt, carte tenue par 4 clips
    fr, rel = cadre_carte(x_out, sx, pz, y_plateau=-11.0)
    return f.cut(rel).union(fr)


# Vis du patin : 2 x M2x8 dans des inserts M2 (3 x O3,2) poses a chaud dans le doigt, cote patin.
Z_VIS_PATIN = (-15.5, 15.0)          # par rapport a pz ; celle du haut ferme l'entree de la fente du film
INS_M2_D, INS_M2_L = 3.1, 4.0        # trou de l'insert (insert M2 x 3 mm, O ext 3,2) ; 1 mm de rab au fond


def trous_inserts_patin(x_face, dirn, pz):
    """Trous des inserts M2 du patin. x_face = face du doigt contre le patin, dirn = +1 / -1 : sens qui entre dans le
    doigt. O3,1 sur 4 mm pour l'insert (pose a chaud par la face du patin), puis O1,8 sur 2 mm pour le bout de la vis."""
    out = None
    for dz in Z_VIS_PATIN:
        for d, L in ((INS_M2_D, INS_M2_L), (1.8, INS_M2_L + 2.0)):
            x0, x1 = sorted((x_face - dirn * 0.5, x_face + dirn * L))
            c = cq.Workplane("YZ").workplane(offset=x0).center(0, pz + dz).circle(d / 2).extrude(x1 - x0)
            out = c if out is None else out.union(c)
    return out


# Trajet de la nappe (cotes par rapport au centre du patin pz) : tete du film debout dans la fente du patin, zone sensible
# centree 2 mm au-dessus du centre ; la queue sort sous la tete, traverse le patin et le doigt par une fente (Z_QUEUE),
# remonte le long du dos du doigt et entre PAR LE BAS dans le connecteur de la carte, posee debout composants vers le
# doigt. Longueur utile de queue ~22 mm pour ~19 mm de trajet : ~3 mm de mou qui se loge sous la carte.
Z_FILM_HAUT, Z_FILM_BAS = 13.5, -11.0      # bout du film / debut du col
Z_QUEUE = -12.0                            # fente de traversee (patin + doigt)
Z_CARTE_BAS = -6.0                         # bord bas de la carte (entree du connecteur)
CARTE_EP = 1.6     # epaisseur de la carte adaptatrice du SEN0705 (A MESURER : changer ici si besoin)
CARTE_CALE = 3.0   # carte a 3 mm du dos du doigt : place pour la puce et le connecteur FPC (tournes vers le doigt)
CLIP_T, CLIP_D, CLIP_RELIEF = 1.0, 0.5, 4.0      # bras du clip : epaisseur, accroche, longueur noyee dans le doigt


def cadre_carte(x_dos, sens, pz, y_plateau=None):
    """Cadre de la carte adaptatrice (12 x 20, debout) au dos du doigt.
    En bas : 2 levres fixes sous lesquelles on engage le bord de la carte (cote connecteur) + passage de la nappe.
    En haut : 2 clips (flexion suivant z, dans le plan des couches) + passage des fils de sortie.
    Les cotes de la carte s'appuient sur 2 rails a CARTE_CALE du doigt (puce et connecteur tournes vers le doigt).
    x_dos = face arriere du doigt, sens = +1 / -1 vers l'exterieur. Les bras des clips prennent racine 4 mm a
    l'interieur du doigt (fentes de degagement) : ~1 % de deformation en PETG a l'emboitement.
    y_plateau : face du doigt posee sur le plateau (impression couchee, y vers le haut) : le cadre descend jusqu'a elle
    et le rail du haut est un gousset a 45 deg -> aucun support.
    Retour : (cadre a ajouter, degagements a retirer du doigt avant l'ajout)."""
    X = lambda a, b: (x_dos + sens * a, x_dos + sens * b)
    bx = lambda a, b, y0, y1, z0, z1: box(min(X(a, b)), max(X(a, b)), y0, y1, z0, z1)
    w2 = g.adapter_w / 2
    zb0 = pz + Z_CARTE_BAS - 0.3
    zb1 = zb0 + g.adapter_h
    lip0 = CARTE_CALE + CARTE_EP + 0.15            # face exterieure de la carte (+ jeu)
    prof = lip0 + 0.8 + 1.6
    fr = bx(0, prof, -w2 - 1.6, w2 + 1.6, zb0 - 1.6, zb1 + 1.6).cut(bx(-1, prof + 1, -w2, w2, zb0, zb1))
    fr = fr.cut(bx(-1, prof + 1, -4.0, 4.0, zb0 - 3, zb0 + 0.01))     # passage de la nappe (languette 7 mm)
    fr = fr.cut(bx(-1, prof + 1, -2.5, 2.5, zb1 - 0.01, zb1 + 3))     # sortie des fils
    if y_plateau is not None:                                          # pied plein jusqu'au plateau
        fr = fr.union(bx(0, prof, y_plateau, -w2 - 1.6 + 0.01, zb0 - 1.6, zb1 + 1.6))
    fr = fr.union(bx(0, CARTE_CALE, -w2, -w2 + 0.8, zb0 + 6.0, zb1))   # rails d'appui (au-dessus du connecteur)
    gp = [X(0, 0)[0], X(CARTE_CALE, 0)[0]]
    fr = fr.union(cq.Workplane("XY").workplane(offset=zb0 + 6.0).polyline(       # rail du haut en gousset 45 deg
        [(gp[0], w2 - 0.8 - CARTE_CALE), (gp[0], w2 + 0.01), (gp[1], w2 + 0.01), (gp[1], w2 - 0.8)]).close().extrude(zb1 - zb0 - 6.0))
    for sy in (1, -1):
        y0, y1 = sorted((sy * 4.4, sy * w2))
        fr = fr.union(bx(lip0, lip0 + 0.8, y0, y1, zb0 - 0.5, zb0 + 1.1))   # levres fixes du bas
    rel = None
    for sy in (1, -1):                                                  # 2 clips en haut
        y0, y1 = sorted((sy * 3.0, sy * (w2 - 0.5)))
        fr = fr.cut(bx(-1, prof + 1, y0 - 0.5, y1 + 0.5, zb1, zb1 + 1.6))
        r = bx(-CLIP_RELIEF, 0.01, y0 - 0.5, y1 + 0.5, zb1 - 0.6, zb1 + CLIP_T + 0.6)
        rel = r if rel is None else rel.union(r)
        fr = fr.union(bx(-CLIP_RELIEF - 0.6, lip0 + 2.3, y0, y1, zb1, zb1 + CLIP_T))
        xa, xb = X(lip0, lip0 + 0.8); xc = X(lip0 + 2.3, 0)[0]
        pts = [(xa, zb1), (xa, zb1 - CLIP_D), (xb, zb1 - CLIP_D), (xc, zb1)]     # face plate cote carte, rampe d'entree
        fr = fr.union(cq.Workplane("XZ").polyline(pts).close().extrude(-(y1 - y0)).translate((0, y0, 0)))
    return fr, rel


def pad(th, sx):
    """Patin TPU 95A visse (2 x M2), avec une fente interne ouverte en haut : on y glisse le film,
    queue en premier ; la queue ressort au dos du patin par une fente, en face de celle du doigt.
    La vis du haut traverse l'entree de la fente et empeche le film de ressortir."""
    cpt, x_pad, x_in = finger_frame(th, sx)
    lo, hi = min(x_pad, x_in), max(x_pad, x_in)
    z_pad0 = cpt[1] + H_PAR + 6.0
    z1 = z_pad0 + g.pad_h
    pz = z_pad0 + g.pad_h / 2
    p_ = box(lo, hi, -g.pad_w / 2, g.pad_w / 2, z_pad0, z1)
    p_ = p_.edges("|X").fillet(2.0)
    # fente du film : de 0,3 mm sous le bas du film jusqu'en haut du patin
    a, b = x_pad + sx * g.pad_skin, x_pad + sx * (g.pad_skin + g.pad_gap)
    fw = g.film_w / 2 + 0.3
    zb = pz + Z_FILM_BAS - 0.3
    p_ = p_.cut(box(min(a, b), max(a, b), -fw, fw, zb, z1 + 1))
    # fente de la queue au dos, au bas du film, en face de la fente du doigt
    zs = pz + Z_QUEUE
    p_ = p_.cut(box(min(a, x_in), max(a, x_in) + 0.01 if sx > 0 else max(a, x_in), -6.5, 6.5, zs - 0.8, zb + 0.6))
    for dz in Z_VIS_PATIN:
        p_ = p_.cut(cq.Workplane("YZ").workplane(offset=lo - 1).center(0, pz + dz).circle(1.2).extrude(hi - lo + 2))
    return p_


def film(th, sx):
    cpt, x_pad, x_in = finger_frame(th, sx)
    pz = cpt[1] + H_PAR + 6.0 + g.pad_h / 2
    a = x_pad + sx * (g.pad_skin + 0.15)
    b = a + sx * g.film_t
    return box(min(a, b), max(a, b), -g.film_w / 2, g.film_w / 2, pz + Z_FILM_BAS, pz + Z_FILM_HAUT)


def adapter_board(th, sx):
    cpt, x_pad, x_in = finger_frame(th, sx)
    x_out = cpt[0] + sx * 5.0
    pz = cpt[1] + H_PAR + 6.0 + g.pad_h / 2
    xb0 = x_out + CARTE_CALE if sx > 0 else x_out - CARTE_CALE - CARTE_EP
    return box(xb0, xb0 + CARTE_EP, -6, 6, pz + Z_CARTE_BAS, pz + Z_CARTE_BAS + 20)


def pins(th):
    """Goupilles 3 x 8 (illustration)."""
    out = []
    for sx in (1, -1):
        a, cpt, f, e = _pts(th, sx)
        out += [ycyl(3.0, a[0], a[1], Y_LOW[0] - 0.6, Y_CHEEK[1]), ycyl(3.0, a[0], B_Z, -Y_CHEEK[1], Y_UP[1] + 0.6),
                ycyl(3.0, cpt[0], cpt[1], Y_LOW[1] - 8.0, Y_LOW[1]), ycyl(3.0, cpt[0], cpt[1] + H_PAR, Y_UP[0], Y_UP[0] + 8.0),
                ycyl(3.0, e[0], e[1], Y_BOSS[0], Y_ROD[1]), ycyl(3.0, f[0], f[1], Y_LOW[1] - 8.0, Y_LOW[1])]
    return out


# ------------------------------------------------------------------ assemblage
def theta_default():
    return theta_of_gap(10.0)


def tool_point_z(th=None):
    th = theta_default() if th is None else th
    return A_Z + L * math.cos(th) + H_PAR + 6.0 + g.pad_h / 2


def parts(gap=None):
    th = theta_default() if gap is None else theta_of_gap(gap)
    P_ = [("plaque_pince", plate(), "dimgray"),
          ("socle_pince", socle(), "seagreen"),
          ("fourche_pince", fork(), "seagreen"),
          (f"moteur_{mo.name}", motor_dummy(), "black"),
          ("support_encodeur", encoder_support_placed(), "steelblue"),
          ("adaptateur_tige", rod_adapter(), "firebrick"),
          ("tige_M4", rod(), "lightgray"),
          ("chariot", carriage(th), "orange")]
    for sx, n in ((-1, "A"), (1, "B")):
        P_ += [(f"biellette_basse_{n}", lower_link(th, sx), "steelblue"),
               (f"biellette_haute_{n}", upper_link(th, sx), "steelblue"),
               (f"bielle_{n}", conn_rod(th, sx), "gold"),
               (f"doigt_{n}", finger(th, sx), "seagreen"),
               (f"patin_{n}", pad(th, sx), "dimgray"),
               (f"film_{n}", film(th, sx), "gold"),
               (f"carte_capteur_{n}", adapter_board(th, sx), "black")]
    return P_
