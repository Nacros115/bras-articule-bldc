"""ANCIENNE VERSION (pince a cremailleres, remplacee par gripper.py a biellettes). Conservee pour reference.

Principe : le moteur tourne la tige M4 ; un ecrou M4 captif entraine le coulisseau A (doigt gauche).
Le coulisseau A porte une cremaillere qui fait tourner un pignon libre, lequel entraine en sens
inverse la cremaillere du coulisseau B (doigt droit) : les deux doigts se ferment symetriquement.
La vis M4 (pas 0,7) est irreversible : la pince garde sa prise sans courant.

Repere : origine au centre de la face superieure de la bride de J5, z vers les doigts,
x = sens de deplacement des doigts (A cote -x, B cote +x).
Chaque doigt recoit un patin TPU 95A qui emprisonne le film tactile DFRobot SEN0705 (4x8) ;
la carte adaptatrice se loge au dos du doigt.
"""
import math
import cadquery as cq
from gears import gear_points, cyl, polar
from params import P, G, M2204, wrist_params, enc_standoff
import gearbox as gb

g = G()
pw = wrist_params()
mo = M2204

WALL = 4.5
HALF = g.stroke + g.s_min + 4.0 + 6.0          # demi-longueur du canal (doigt ouvert + patin + doigt)
CH_X = HALF + 2.0                              # canal x in [-CH_X, CH_X]
SHOE_A = (g.rod_y - 6.0, g.rod_y + 6.0 - 1.25 * g.m)   # y du corps du coulisseau A (dents sur la face +y)
PIN_Y = g.rod_y + 6.0 + g.m * g.pinion_z / 2           # axe du pignon
RACK_B_PITCH = PIN_Y + g.m * g.pinion_z / 2
SHOE_B = (RACK_B_PITCH + 1.25 * g.m, RACK_B_PITCH + 12.0)
CH_Y = (SHOE_A[0] - 0.3, SHOE_B[1] + 0.3)
X_WALL = -CH_X - 25.0                          # face interieure du mur moteur (base du stator)
BODY_X = (X_WALL - pw.floor_t, CH_X + WALL)
BODY_Y = (min(CH_Y[0] - WALL, g.rod_y - 18.0), CH_Y[1] + WALL)
MOTOR_R = 18.0                                 # demi-largeur de la chambre moteur (encodeur O36)
END_SCREWS_Y = (CH_Y[0] + 1.8, CH_Y[1] - 4.0)


def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def xcyl(d, x0, length, y, z):
    """Cylindre d'axe X."""
    return cq.Workplane("YZ").workplane(offset=x0).center(y, z).circle(d / 2).extrude(length)


def rack(x0, length, pitch_y, teeth_side, z0, h, xgap=0.0):
    """Cremaillere module g.m, angle de pression pw.alpha ; teeth_side = +1 (dents vers +y) ou -1.
    xgap : abscisse d'un creux (calage avec le pignon)."""
    m, a = g.m, math.radians(pw.alpha)
    p_ = math.pi * m
    ha, hf, bl = m, 1.25 * m, 0.15
    pts = []
    n = int(length / p_) + 3
    s = teeth_side
    base_y = pitch_y - s * hf
    xs = xgap + math.floor((x0 - xgap) / p_ - 1) * p_     # premier creux avant x0
    pts.append((xs, base_y - s * 2.0))
    for k in range(n):
        xc = xs + k * p_
        half_tip = p_ / 4 - ha * math.tan(a) - bl / 2
        half_root = p_ / 4 + hf * math.tan(a) - bl / 2
        t = xc + p_ / 2                                   # centre de dent
        pts += [(t - half_root, base_y), (t - half_tip, pitch_y + s * ha),
                (t + half_tip, pitch_y + s * ha), (t + half_root, base_y)]
    pts.append((xs + n * p_, base_y))
    pts.append((xs + n * p_, base_y - s * 2.0))
    prof = cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(h)
    return prof.intersect(box(x0, x0 + length, -100, 100, z0 - 1, z0 + h + 1))


# ----------------------------------------------------------------------------- corps
def body():
    zt = g.lip_top
    b = box(*BODY_X, *BODY_Y, 0, zt)
    b = b.union(box(X_WALL - pw.floor_t, X_WALL + 26, g.rod_y - MOTOR_R, g.rod_y + MOTOR_R, 0, g.rod_z + MOTOR_R))
    # canal des coulisseaux + gorge du pignon
    b = b.cut(box(-CH_X, CH_X, CH_Y[0], CH_Y[1], g.floor_z, zt + 1))
    # levres anti-soulevement au bord du canal (3 mm au-dessus des coulisseaux)
    for y0, y1 in ((CH_Y[0], CH_Y[0] + 3.0), (CH_Y[1] - 3.0, CH_Y[1])):
        b = b.union(box(-CH_X, CH_X, y0, y1, g.shoe_top + 0.3, zt))
    # glissiere : les coulisseaux s'enfilent par l'extremite +x avant de poser le mur d'about
    # chambre moteur
    b = b.cut(xcyl(mo.od + 2.0, X_WALL, 26.5, g.rod_y, g.rod_z))
    b = b.cut(box(X_WALL, X_WALL + 26.5, g.rod_y - (mo.od + 2) / 2, g.rod_y + (mo.od + 2) / 2, g.rod_z, g.rod_z + 30))
    # mur moteur : trou d'aimant, vis fraisees du stator (par l'exterieur), 2 x M2 du support encodeur
    b = b.cut(xcyl(8.0, X_WALL - pw.floor_t - 1, pw.floor_t + 2, g.rod_y, g.rod_z))
    for bc, n, st in mo.stator_holes:
        for yy, zz in polar(bc / 2, n, st):
            b = b.cut(xcyl(mo.stator_d, X_WALL - pw.floor_t - 1, pw.floor_t + 2, g.rod_y + yy, g.rod_z + zz))
            cone = cq.Solid.makeCone(mo.stator_d, mo.stator_d / 2, mo.stator_d / 2,
                                     cq.Vector(X_WALL - pw.floor_t, g.rod_y + yy, g.rod_z + zz), cq.Vector(1, 0, 0))
            b = b.cut(cq.Workplane("XY").add(cone))
    for zz, yy in polar(15.0, 2, 90):
        b = b.cut(xcyl(1.6, X_WALL - pw.floor_t - 1, 4.2, g.rod_y + yy, g.rod_z + zz))
    # palier de la tige cote +x (mur d'about rapporte)
    # pignon : logement du tourillon
    b = b.cut(cyl(5.4, g.floor_z - 4, 5, 0, PIN_Y))
    # fixation sur la bride de J5 : 4 x M3x20, acces par le canal (avant de poser les coulisseaux)
    for x, y in polar(pw.link_bc / 2, 4, 45):
        b = b.cut(cyl(3.4, -1, g.floor_z + 2, x, y)).cut(cyl(6.5, 5.0, g.floor_z, x, y))
    # bouchon d'about : 2 x M3 auto-taraudeuses dans le fond
    for y in END_SCREWS_Y:
        b = b.cut(cyl(2.5, g.floor_z - 8, 9, CH_X + WALL / 2, y))
    b = b.cut(box(CH_X, BODY_X[1] + 1, CH_Y[0], CH_Y[1], g.floor_z, zt + 1))   # le canal debouche cote +x
    # passe-cables : goulotte laterale (face +y) + 2 pontets pour colliers
    b = b.cut(box(-14, 14, BODY_Y[1] - 3.0, BODY_Y[1] + 1, 4, 12))
    for x in (-20, 16):
        eye = box(x, x + 6, BODY_Y[1], BODY_Y[1] + 4.5, 4, 12)
        eye = eye.cut(box(x - 1, x + 7, BODY_Y[1] + 0.8, BODY_Y[1] + 3.2, 6.5, 9.5))
        b = b.union(eye)
    # sortie des fils moteur
    b = b.cut(box(X_WALL + 2, X_WALL + 14, g.rod_y - MOTOR_R - 1, g.rod_y - MOTOR_R + 4, 8, 16))
    return b


def end_cap():
    """Bouchon d'about : ferme le canal cote +x (une fois les coulisseaux enfiles) et porte le palier
    de la tige (bague imprimee O4,3, a graisser). 2 x M3x16 auto-taraudeuses dans le fond."""
    t = WALL
    c = box(CH_X + 0.1, CH_X + t, CH_Y[0] + 0.1, CH_Y[1] - 0.1, g.floor_z, g.lip_top)
    c = c.union(box(CH_X - 1.5, CH_X + 0.1, CH_Y[0] + 3.2, CH_Y[1] - 3.2, g.floor_z + 0.2, g.floor_z + 5))
    c = c.cut(xcyl(4.3, CH_X - 3, t + 4, g.rod_y, g.rod_z))
    for y in END_SCREWS_Y:
        c = c.cut(cyl(3.4, g.floor_z - 1, 20, CH_X + WALL / 2, y))
    return c


def rod_adapter():
    """Adaptateur rotor du 2204 -> tige M4 : ecrou M4 captif colle (frein filet fort)."""
    t0 = X_WALL + mo.h + 0.5
    d = cq.Workplane("YZ").workplane(offset=t0).center(g.rod_y, g.rod_z).circle((mo.rotor_bc + 8) / 2).extrude(3.0)
    d = d.union(xcyl(12.0, t0 + 3.0, 9.0, g.rod_y, g.rod_z))
    for yy, zz in polar(mo.rotor_bc / 2, mo.rotor_n, 45):
        d = d.cut(xcyl(mo.rotor_d, t0 - 1, 5, g.rod_y + yy, g.rod_z + zz))
        d = d.cut(xcyl(4.2, t0 + 3.0, 10, g.rod_y + yy, g.rod_z + zz))
    d = d.cut(xcyl(mo.shaft_d + 0.3, t0 - 1, 3.0, g.rod_y, g.rod_z))
    d = d.cut(xcyl(4.3, t0 + 1.0, 12, g.rod_y, g.rod_z))
    hexp = (cq.Workplane("YZ").workplane(offset=t0 + 12.0 - 3.4).center(g.rod_y, g.rod_z)
            .polygon(6, 7.2 / math.cos(math.pi / 6)).extrude(3.5))
    return d.cut(hexp)


def rod_adapter_x1():
    return X_WALL + mo.h + 0.5 + 12.0


# ----------------------------------------------------------------------------- coulisseaux, pignon
def _shoe_x(s, side):
    """x de debut du coulisseau pour un demi-ecart s (s = distance du plan median au patin)."""
    xf = s + g.pad_t + g.finger_t      # face exterieure du doigt
    return -xf if side < 0 else xf - g.rack_len


def shoe_a(s=None):
    """Coulisseau A (doigt cote -x) : ecrou M4 captif + cremaillere dents vers +y."""
    s = g.s_min if s is None else s
    x0 = _shoe_x(s, -1)
    L = g.rack_len
    b = box(x0, x0 + L, SHOE_A[0], SHOE_A[1], g.floor_z + 0.2, g.shoe_top)
    b = b.union(rack(x0, L, g.rod_y + 6.0, +1, g.floor_z + 1.0, g.shoe_top - g.floor_z - 2.0, xgap=-(s - g.s_min)))
    b = b.cut(xcyl(4.6, x0 - 1, L + 2, g.rod_y, g.rod_z))
    nut = (cq.Workplane("YZ").workplane(offset=x0 + 8).center(g.rod_y, g.rod_z)
           .polygon(6, 7.2 / math.cos(math.pi / 6)).extrude(3.4))
    b = b.cut(nut).cut(box(x0 + 8, x0 + 11.4, g.rod_y - 3.6, g.rod_y + 3.6, g.rod_z, g.shoe_top + 1))  # ecrou par le haut
    # pied du doigt (passe entre les levres) + doigt, d'une seule piece
    b = b.union(box(x0, x0 + g.finger_t, SHOE_A[0] + 3.3, SHOE_A[1] - 0.5, g.shoe_top - 0.5, g.finger_z0 + 1))
    return b.union(finger(-1, s))


def shoe_b(s=None):
    """Coulisseau B (doigt cote +x) : cremaillere dents vers -y."""
    s = g.s_min if s is None else s
    x0 = _shoe_x(s, +1)
    L = g.rack_len
    b = box(x0, x0 + L, SHOE_B[0], SHOE_B[1], g.floor_z + 0.2, g.shoe_top)
    b = b.union(rack(x0, L, RACK_B_PITCH, -1, g.floor_z + 1.0, g.shoe_top - g.floor_z - 2.0, xgap=(s - g.s_min)))
    b = b.union(box(x0 + L - g.finger_t, x0 + L, SHOE_B[0] + 0.5, SHOE_B[1] - 3.3, g.shoe_top - 0.5, g.finger_z0 + 1))
    return b.union(finger(+1, s))


def pinion(rot=0.0):
    zp = g.pinion_z
    h = g.shoe_top - g.floor_z - 2.0
    p_ = cq.Workplane("XY").workplane(offset=g.floor_z + 1.0).polyline(
        gear_points(zp, g.m, alpha_deg=pw.alpha, backlash=0.15, rot=rot)).close().extrude(h)
    p_ = p_.translate((0, PIN_Y, 0))
    p_ = p_.union(cyl(5.0, g.floor_z - 3.5, 4.6, 0, PIN_Y))           # tourillon dans le fond du canal
    return p_


def pinion_phase():
    """Le pignon a une dent a 90 et 270 deg (12 dents) : les cremailleres ont un creux en x = 0."""
    return 0.0


# ----------------------------------------------------------------------------- doigts et patins
def finger(side, s=None):
    """Doigt : plaque verticale + logements du patin et de la carte adaptatrice. side = -1 (A) / +1 (B)."""
    s = g.s_min if s is None else s
    xi = side * (s + g.pad_t)                  # face interieure (cote patin)
    xo = side * (s + g.pad_t + g.finger_t)
    x0, x1 = min(xi, xo), max(xi, xo)
    z0, z1 = g.finger_z0, g.finger_z0 + g.finger_h
    y0, y1 = g.finger_y
    yc = 0.5 * (y0 + y1)
    f = box(x0, x1, y0, y1, z0, z1)
    f = f.edges("|X and >Z").fillet(4.0)
    # patin : 2 trous M2 (avant-trous) hors du film
    pz = z1 - 2.0 - g.pad_h / 2
    for dz in (-(g.pad_h / 2 - 2.5), g.pad_h / 2 - 2.5):
        f = f.cut(xcyl(1.6, x0 - 1, g.finger_t + 2, yc, pz + dz))
    # fente de passage de la queue du film vers le dos du doigt
    zslot = pz - g.film_h / 2 - 1.5
    f = f.cut(box(x0 - 1, x1 + 1, yc - 6.5, yc + 6.5, zslot - 0.8, zslot + 0.8))
    # cadre de la carte adaptatrice au dos du doigt, a hauteur du patin (la queue du film remonte)
    xb0 = x1 if side > 0 else x0 - 5.0
    zb0, zb1 = pz - g.adapter_h / 2, pz + g.adapter_h / 2
    frame = box(xb0, xb0 + 5.0, yc - g.adapter_w / 2 - 1.6, yc + g.adapter_w / 2 + 1.6, zb0 - 1.6, zb1 + 1.6)
    frame = frame.cut(box(xb0 - 1, xb0 + 6, yc - g.adapter_w / 2, yc + g.adapter_w / 2, zb0, zb1))
    frame = frame.cut(box(xb0 - 1, xb0 + 6, yc - 6.5, yc + 6.5, zb0 - 3, zb0 + 1))     # arrivee de la queue du film
    frame = frame.cut(box(xb0 - 1, xb0 + 6, yc + 4, yc + g.adapter_w / 2 + 3, zb1 - 1, zb1 + 3))  # sortie du cable
    f = f.union(frame)
    # pontet pour collier sous le cadre (maintien du cable silicone)
    eye = box(xb0, xb0 + 5.0, yc + 6, yc + 12, z0 + 10, z0 + 15)      # au-dessus du bloc moteur (doigt ouvert)
    eye = eye.cut(box(xb0 - 1, xb0 + 6, yc + 7, yc + 11, z0 + 11.2, z0 + 13.8))
    return f.union(eye)


def pad(side, s=None):
    """Patin TPU 95A : le film tactile se loge dans la poche du dos, 1,5 mm de TPU devant."""
    s = g.s_min if s is None else s
    xi = side * (s + g.pad_t)
    xs = side * s
    x0, x1 = min(xi, xs), max(xi, xs)
    yc = 0.5 * sum(g.finger_y)
    z1 = g.finger_z0 + g.finger_h - 2.0
    pz = z1 - g.pad_h / 2
    p_ = box(x0, x1, yc - g.pad_w / 2, yc + g.pad_w / 2, z1 - g.pad_h, z1)
    p_ = p_.edges("|X").fillet(2.0)
    # poche du film (cote doigt)
    xb = xi
    pocket = box(min(xb, xb - side * g.film_t), max(xb, xb - side * g.film_t),
                 yc - g.film_w / 2 - 0.2, yc + g.film_w / 2 + 0.2, pz - g.film_h / 2 - 0.2, pz + g.film_h / 2 + 0.2)
    p_ = p_.cut(pocket)
    # chemin de la queue du film vers la fente du doigt
    p_ = p_.cut(box(min(xb, xb - side * g.film_t), max(xb, xb - side * g.film_t), yc - 6.5, yc + 6.5,
                    z1 - g.pad_h - 1, pz - g.film_h / 2))
    for dz in (-(g.pad_h / 2 - 2.5), g.pad_h / 2 - 2.5):
        p_ = p_.cut(xcyl(2.4, x0 - 1, g.pad_t + 2, yc, pz + dz))
    # stries d'adherence sur la face de contact (0,4 mm)
    xf = xs
    for k in range(-5, 6):
        p_ = p_.cut(box(min(xf, xf - side * 0.4), max(xf, xf - side * 0.4), yc - g.pad_w / 2 - 1, yc + g.pad_w / 2 + 1,
                        pz + 3 * k - 0.5, pz + 3 * k + 0.5))
    return p_


def film(side, s=None):
    """Film tactile (illustration)."""
    s = g.s_min if s is None else s
    xi = side * (s + g.pad_t)
    yc = 0.5 * sum(g.finger_y)
    pz = g.finger_z0 + g.finger_h - 2.0 - g.pad_h / 2
    return box(min(xi, xi - side * g.film_t * 0.8), max(xi, xi - side * g.film_t * 0.8),
               yc - g.film_w / 2, yc + g.film_w / 2, pz - g.film_h / 2, pz + g.film_h / 2)


def adapter_board(side, s=None):
    s = g.s_min if s is None else s
    xo = side * (s + g.pad_t + g.finger_t)
    yc = 0.5 * sum(g.finger_y)
    pz = g.finger_z0 + g.finger_h - 2.0 - g.pad_h / 2
    xb0 = xo + 0.3 if side > 0 else xo - 1.9
    return box(xb0, xb0 + 1.6, yc - 10, yc + 10, pz - 6, pz + 6)


# ----------------------------------------------------------------------------- moteur, tige, encodeur
def motor_dummy():
    return xcyl(mo.od, X_WALL, mo.h, g.rod_y, g.rod_z)


def rod():
    x0 = rod_adapter_x1() - 3.4
    return xcyl(4.0, x0, CH_X + WALL + 1.0 - x0, g.rod_y, g.rod_z)


def encoder_support_placed():
    """Meme support que les actionneurs, visse sur le mur moteur (cote exterieur)."""
    s = gb.encoder_support(pw)            # z de 0 a 2 + standoff ; colonnettes vers +z
    so = enc_standoff(pw)
    s = s.rotate((0, 0, 0), (0, 1, 0), 90)            # +z -> +x
    return s.translate((X_WALL - pw.floor_t - so - 2.0, g.rod_y, g.rod_z))


def tool_point_z():
    """Hauteur du centre des patins au-dessus de la bride de J5."""
    return g.finger_z0 + g.finger_h - 2.0 - g.pad_h / 2


def parts(s=None):
    """Liste (nom, solide, couleur) de la pince a l'ouverture s."""
    s = g.s_min if s is None else s
    ds = s - g.s_min
    return [("corps_pince", body(), "seagreen"),
            ("mur_about", end_cap(), "seagreen"),
            ("moteur_2204", motor_dummy(), "black"),
            ("adaptateur_tige", rod_adapter(), "firebrick"),
            ("tige_M4", rod(), "lightgray"),
            ("support_encodeur", encoder_support_placed(), "steelblue"),
            ("doigt_A", shoe_a(s), "steelblue"),
            ("doigt_B", shoe_b(s), "steelblue"),
            ("pignon", pinion(rot=-ds / (g.m * g.pinion_z / 2)), "orange"),
            ("patin_A", pad(-1, s), "dimgray"),
            ("patin_B", pad(+1, s), "dimgray"),
            ("film_A", film(-1, s), "gold"),
            ("film_B", film(+1, s), "gold"),
            ("carte_capteur_A", adapter_board(-1, s), "black"),
            ("carte_capteur_B", adapter_board(+1, s), "black")]
