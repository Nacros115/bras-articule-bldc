"""Actionneurs J1 / J2 / J3 en moteur pas a pas NEMA 17 double arbre (STEPPERONLINE 17HS19-2004D).

Meme interface que les carters gimbal : z = 0 en haut du carter (= bas de la couronne), les 6 tirants M3 du
reducteur se vissent dans des inserts en haut de la flasque, le carter se fixe sur la structure par 4 inserts M3
sous le fond (entraxe mount_bc a 45 deg). Le reste du reducteur (couronne, satellites, porte-satellites,
couvercle, bride) ne change pas.

Pieces :
  flasque_nema17      plaque epaisse vissee sur la face avant du moteur (4 x M3 a 31 mm) ; recoit les tirants.
  carter_nema17       corps ferme qui entoure le moteur et l'encodeur ; 2 vis M3 vers la flasque ;
                      fenetre de sortie des fils (moteur + encodeur) cote -X.
  solaire_nema17      solaire d'entree a moyeu, alesage en D pour l'arbre O5, vis sans tete M3 (acces lateral).
  porte_aimant_O5     capuchon emmanche sur l'arbre ARRIERE O5 ; aimant O6 x 4 colle dessus.
  support_encodeur_clip  capot qui se CLIPSE a l'arriere du moteur (4 doigts a bossette), pose a plat sur la
                      face arriere avec une poche pour chaque tete de vis du moteur ; porte la carte AS5048A.

Les poches de tete de vis existent en 4 variantes (TETES) : chc, bombee (bouton ISO 7380), hex (tete de boulon
ou ecrou), fraisee. COTES MOTEUR A VERIFIER AU PIED A COULISSE (voir NEMA ci-dessous).
"""
import math
import cadquery as cq
from gears import cyl, polar, gear_solid
from params import P
import gearbox as gb

# ----------------------------------------------------------------------------- cotes moteur
# Pancake iMetrx 42-23 (plan vendeur, 17/12) : 13 Ncm a 1 A, corps 23,5 max, centrage O22 x 2,
# 4 x M3 a 31 mm (filet 3 mm MINI), arbre O5 x 21 avec meplat de 18 mm (4,5 sur plat),
# connecteur 6 broches sur un cote, a l'arriere (17 mm de large).
PANCAKE = dict(name="42x23", side=42.3, length=23.5, hole_sq=31.0, thread_depth=3.0, pilot_d=22.0, pilot_h=2.0,
               shaft_d=5.0, front_shaft=21.0, d_flat=4.5, d_from=3.0, rear_shaft=13.0, rear_screw_sq=31.0,
               conn_w=17.0, conn_out=5.0, conn_len=9.0, mass_g=150.0)
# J2 : STEPPERONLINE lot de 3, 42 Ncm, 1,5 A, 42 x 42 x 39 (plan vendeur, 17/12) : corps 38 REF (39 pris),
# arbre O5 x 23,5 avec meplat de 20 mm (4,5 sur plat), centrage O22 x 2, 4 x M3 a 31 (filet 4 mm mini),
# connecteur PH 6 broches sur un cote a l'arriere : 16 de large, depasse de 6,5, 10 de long.
N40 = dict(name="42x40", side=42.3, length=39.0, hole_sq=31.0, thread_depth=4.0, pilot_d=22.0, pilot_h=2.0,
           shaft_d=5.0, front_shaft=23.5, d_flat=4.5, d_from=3.5, rear_shaft=13.0, rear_screw_sq=31.0,
           conn_w=16.0, conn_out=6.5, conn_len=10.0, mass_g=280.0)
# Variante J2 trouvee sur Amazon (lot de 5) : STEPPERONLINE 17HS19-2004S1 : 59 Ncm, 2 A, 1,4 ohm, 42 x 42 x 48,
# arbre O5 x 24 avec meplat de 15 mm.
N48 = dict(name="42x48", side=42.3, length=48.0, hole_sq=31.0, thread_depth=4.5, pilot_d=22.0, pilot_h=2.0,
           shaft_d=5.0, front_shaft=24.0, d_flat=4.5, d_from=9.0, rear_shaft=13.0, rear_screw_sq=31.0,
           conn_w=17.0, conn_out=5.0, conn_len=9.0, mass_g=400.0)
MOTEURS = {"42x23": PANCAKE, "42x40": N40, "42x48": N48}
# Version double arbre (future) : l'arbre arriere (rear_shaft, suppose 13 mm) porte l'aimant. La place du clip
# encodeur est DEJA dans le carter : on n'aura qu'a imprimer le clip + le porte-aimant.
NEMA = N40   # valeur par defaut des fonctions

TETES = ("chc", "bombee", "hex", "fraisee")
# (diametre ou cote sur plats, hauteur de tete) des vis M3
HEAD = {"chc": (5.5, 3.0), "bombee": (5.7, 1.65), "hex": (5.5, 2.4), "fraisee": (6.0, 1.7)}
CLR = 0.5          # jeu au diametre des poches

UNDER_HEAD = 5.0   # matiere sous la tete des vis moteur -> vis M3 x 8 (3 mm de filet en prise)
FLOOR_T = 7.0      # fond du carter (inserts de fixation)
SKIRT = 9.0        # longueur des doigts du clip sur le corps moteur
SUP_W = 2.2        # paroi du clip
SUP_LEDGE = 14.5   # demi-largeur interieure de la paroi qui pose a plat sur la face arriere
SUP_R = 28.0       # alesage du carter = 2*SUP_R + 0,6 = O56,6
CLIP_JEU = 0.7     # 20/12 : clip rogne a O54,6 -> 1 mm de jeu au rayon dans le carter (O56 = trop serre en PETG)
CAP_WEB = 0.6
CAP_ENG = 8.0      # longueur d'arbre arriere engagee dans le porte-aimant
SET_Z = -2.5       # hauteur de la vis sans tete du solaire (sur le meplat)
SET_ANG = 30.0     # direction de la vis sans tete / du trou d'acces
AB_ANG = (90.0, 270.0)   # vis flasque -> carter
# ventilateur 30 x 30 x 10 (entraxe 24) sur un plat cote +X du carter ; l'air ressort par la fenetre -X
CONN_W_MAX = 20.0      # largeur max du connecteur / bloc de cable cote moteur
CONN_OUT_MAX = 8.5     # depassement max hors du carre de 42,3
FAN = 30.0; FAN_T = 10.0; FAN_PITCH = 24.0; FAN_X = 27.0
GB_LIFT = 1.0        # 21/12 : entretoise de 1 mm flasque -> couronne (tetes des vis du porte-satellites)
AB_R = 29.0          # 20/12 : 27 -> 29 (passage elargi pour le clip encodeur ; paroi >= 2 mm autour des inserts)


def _box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def _hexagon(af, z0, h, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).polygon(6, af / math.cos(math.pi / 6)).extrude(h)


def head_pocket(tete, x, y, z_seat, up=True, depth=None):
    """Poche de tete de vis M3 dont le fond (appui de la tete) est en z_seat, ouverte vers +z (up) ou -z.
    depth = None -> poche de la hauteur de tete + 0,4 ; sinon profondeur imposee."""
    d, h = HEAD[tete]
    hh = (h + 0.4) if depth is None else depth
    z0 = z_seat if up else z_seat - hh
    if tete == "hex":
        s = _hexagon(d + CLR, z0, hh, x, y)
    else:
        s = cyl(d + CLR, z0, hh, x, y)
    if tete == "fraisee":    # cone d'appui sous le plan d'appui
        cone = cq.Solid.makeCone(3.4 / 2, (d + CLR) / 2, 1.7, cq.Vector(x, y, z_seat - 1.7), cq.Vector(0, 0, 1)) if up \
            else cq.Solid.makeCone((d + CLR) / 2, 3.4 / 2, 1.7, cq.Vector(x, y, z_seat), cq.Vector(0, 0, 1))
        s = s.union(cq.Workplane("XY").add(cone))
    return s


def _corners(sq):
    h = sq / 2
    return [(h, h), (-h, h), (-h, -h), (h, -h)]


def tf(M):
    """Epaisseur de la flasque : l'arbre avant s'arrete 0,3 mm sous le haut du solaire (z = 10,4)."""
    return max(10.6, M["front_shaft"] - 10.4)


# ----------------------------------------------------------------------------- cotes d'assemblage
def z_face(mo=None):
    M = mo or NEMA; T = tf(M)
    return -T


def z_rear(mo=None):
    M = mo or NEMA; T = tf(M)
    return -T - M["length"]


def mag_top(mo=None):
    """Distance face arriere -> face de l'aimant (vers l'exterieur)."""
    M = mo or NEMA; T = tf(M)
    return M["rear_shaft"] + CAP_WEB + 4.0


def sup_dims(p, mo=None):
    M = mo or NEMA; T = tf(M)
    chip_face = mag_top(mo=M) + p.enc_gap
    board_back = chip_face + p.enc_chip_h + p.enc_board_t
    plate_in = board_back + p.enc_boss
    return dict(chip_face=chip_face, board_back=board_back, plate_in=plate_in, plate_out=plate_in + 2.5)


def cup_depth(p, mo=None):
    M = mo or NEMA; T = tf(M)
    return T + M["length"] + sup_dims(p, mo=M)["plate_out"] + 1.0 + FLOOR_T


# ----------------------------------------------------------------------------- pieces
def flange(p, tete="chc", mo=None):
    """Flasque : z de -T a 0. Le moteur se visse dessous (face avant contre z = -T)."""
    M = mo or NEMA; T = tf(M)
    b = cyl(p.ring_od, -T, T)
    b = b.cut(cyl(M["pilot_d"] + 0.4, -T - 1, M["pilot_h"] + 0.4 + 1))   # centrage
    b = b.cut(cyl(17.0, -T - 1, T + 2))                                       # moyeu du solaire
    seat = -T + UNDER_HEAD
    for x, y in _corners(M["hole_sq"]):                                       # 4 vis moteur M3 x 8
        b = b.cut(cyl(3.4, -T - 1, T + 2, x, y))
        b = b.cut(head_pocket(tete, x, y, seat, depth=-seat + 1))
    for x, y in polar(p.bolt_circle / 2, p.n_bolts):                              # inserts des tirants
        b = b.cut(cyl(4.0, -10, 11, x, y))
    for a in AB_ANG:                                                              # 2 vis M3 x 12 -> carter
        x, y = AB_R * math.cos(math.radians(a)), AB_R * math.sin(math.radians(a))
        b = b.cut(cyl(3.4, -T - 1, T + 2, x, y))
        b = b.cut(head_pocket(tete, x, y, seat, depth=-seat + 1))
    # trou d'acces a la vis sans tete du solaire (cle 1,5)
    acc = cq.Workplane("YZ").circle(1.9).extrude(40).translate((0, 0, SET_Z))
    b = b.cut(acc.rotate((0, 0, 0), (0, 0, 1), SET_ANG))
    return b


def body(p, mo=None, passage_clip=True):
    """Carter : z de -cup_depth a -T. Ferme en bas (inserts de fixation), ouvert en haut."""
    M = mo or NEMA; T = tf(M)
    zb = -cup_depth(p, mo=M)
    ztop = -T
    zr = z_rear(mo=M)
    b = cyl(p.ring_od, zb, ztop - zb)
    # 20/12 : le passage du haut laisse descendre le moteur AVEC le clip encodeur monte (46,9 de cote) :
    # carre 47,6 rogne par l'alesage O56,6. Le moteur ne s'appuie plus sur ce carre : c'est la flasque
    # (2 vis M3 x 12 dans le carter) qui le tient et l'empeche de tourner.
    if passage_clip:
        sq = 2 * (M["side"] / 2 + 0.1 + SUP_W) + 0.7
        pas = _box(-sq / 2, sq / 2, -sq / 2, sq / 2, zr + SKIRT - 0.5, ztop + 1).intersect(
            cyl(2 * SUP_R + 0.6, zr + SKIRT - 1.0, ztop - zr - SKIRT + 3.0))
    else:   # carter O64 sans encodeur : carre ajuste au moteur (anti-rotation), paroi epaisse autour des inserts a r=27
        sq = M["side"] + 0.3
        pas = _box(-sq / 2, sq / 2, -sq / 2, sq / 2, zr + SKIRT - 0.5, ztop + 1)
    b = b.cut(pas)
    b = b.cut(cyl(2 * SUP_R + 0.6, zb + FLOOR_T, zr + SKIRT + 0.5 - (zb + FLOOR_T)))  # clip encodeur
    for a in AB_ANG:                                                                  # inserts M3 flasque
        x, y = AB_R * math.cos(math.radians(a)), AB_R * math.sin(math.radians(a))
        b = b.cut(cyl(4.0, ztop - 8, 9, x, y))
    for x, y in polar(p.mount_bc / 2, 4, 45):                                         # inserts de fixation
        b = b.cut(cyl(4.0, zb - 1, 7, x, y))
    # fenetre des fils (sortie laterale des fils moteur pres de l'arriere + cable encodeur) cote -X
    b = b.cut(_box(-p.ring_od / 2 - 2, -10, -9.5, 9.5, zb + FLOOR_T, zr + 16))   # + connecteur 6 broches
    # 18/12 : RAINURE de montage cote -X sur toute la hauteur : le connecteur 6 broches (pancake, 42x39) ou le bloc
    # plastique du cable deja soude (17HS19 & co, ~12 x 8 mm) descend avec le moteur quand on l'enfile par le haut.
    b = b.cut(_box(-M["side"] / 2 - CONN_OUT_MAX, -M["side"] / 2 + 1.0, -CONN_W_MAX / 2, CONN_W_MAX / 2,
                   zr - 1.0, ztop + 1.0))
    # ventilateur 30 x 30 cote +X : plat d'appui, ouie O27, 4 avant-trous O2,6 pour les vis du ventilo
    zf_ = fan_z(p, mo=M)
    b = b.cut(_box(FAN_X, p.ring_od, -p.ring_od, p.ring_od, zf_ - FAN / 2 - 2, zf_ + FAN / 2 + 2))
    ouie = cq.Workplane("YZ").circle(13.5).extrude(20).translate((FAN_X - 15, 0, zf_))
    b = b.cut(ouie)
    for dy in (-FAN_PITCH / 2, FAN_PITCH / 2):
        for dz in (-FAN_PITCH / 2, FAN_PITCH / 2):
            b = b.cut(cq.Workplane("YZ").circle(1.3).extrude(6).translate((FAN_X - 6, dy, zf_ + dz)))
    return b


def fan_z(p, mo=None):
    """Hauteur du centre du ventilateur : au niveau du moteur, sans deborder du carter."""
    M = mo or NEMA; T = tf(M)
    zb = -cup_depth(p, mo=M); zr = z_rear(mo=M)
    return max(zb + FLOOR_T + FAN / 2 + 1, min(-T - FAN / 2 - 1, (-T + zr) / 2 - 3))


def fan_dummy(p, mo=None):
    M = mo or NEMA
    zf_ = fan_z(p, mo=M)
    f = _box(FAN_X, FAN_X + FAN_T, -FAN / 2, FAN / 2, zf_ - FAN / 2, zf_ + FAN / 2).edges("|X").fillet(2.5)
    return f.cut(cq.Workplane("YZ").circle(13.8).extrude(FAN_T + 2).translate((FAN_X - 1, 0, zf_))).union(
        cq.Workplane("YZ").circle(5.5).extrude(FAN_T).translate((FAN_X, 0, zf_)))


def sun(p, mo=None):
    """Solaire d'entree a moyeu pour arbre O5 en D, vis sans tete M3 (taraudee dans le PETG) sur le meplat."""
    M = mo or NEMA; T = tf(M)
    z_top = gb.stage_base(p, 0) + p.plate_t + p.boss_h + p.face - 0.3 + GB_LIFT   # 21/12 : +1 mm (entretoise)
    zh = -T + M["pilot_h"] + 0.9                       # bas du moyeu : au-dessus du centrage
    s = gb.sun_teeth(p, -0.7, z_top).union(cyl(15.0, zh, -0.7 - zh))
    zd = -T + M["d_from"] - 0.5                         # debut du meplat (un peu avant, par securite)
    s = s.cut(cyl(M["shaft_d"] + 0.12, zh - 1, z_top - zh + 2))   # partie ronde
    # ... puis la partie en D : on remet de la matiere cote meplat
    flat_off = M["d_flat"] - M["shaft_d"] / 2 + 0.05           # centre -> plat
    plug = _box(flat_off, 4.0, -3.0, 3.0, zd, z_top).intersect(cyl(M["shaft_d"] + 0.2, zd, z_top - zd))   # 21/12 : affleurant (depassait de 1 mm)
    s = s.union(plug.rotate((0, 0, 0), (0, 0, 1), SET_ANG))
    # vis sans tete M3 (avant-trou O2,6) dirigee vers le plat
    hole = cq.Workplane("YZ").circle(1.3).extrude(10).translate((0, 0, SET_Z))
    s = s.cut(hole.rotate((0, 0, 0), (0, 0, 1), SET_ANG))
    return s


def magnet_cap(p, bore_plus=0.0, mo=None):
    """Porte-aimant sur l'arbre ARRIERE O5 : z = 0 contre la face arriere (cote moteur), aimant en haut."""
    M = mo or NEMA; T = tf(M)
    L = CAP_ENG + CAP_WEB + 4.0
    z0 = M["rear_shaft"] - CAP_ENG
    b = cyl(9.0, z0, L)
    b = b.cut(cyl(M["shaft_d"] + 0.05 + bore_plus, z0 - 1, CAP_ENG + 1))
    b = b.cut(cyl(6.1, z0 + CAP_ENG + CAP_WEB, 5.0))
    return b.cut(_box(-0.3, 0.3, -6, 6, z0 - 1, CAP_ENG - 0.6 + 1))   # fente : serre sur l'arbre


def encoder_clip(p, tete="chc", mo=None):
    """Support encodeur clipse. Repere : z = 0 sur la face arriere du moteur, +z vers l'exterieur.
    Le moteur est en z < 0 ; les doigts descendent de SKIRT mm sur le corps."""
    M = mo or NEMA; T = tf(M)
    d = sup_dims(p, mo=M)
    hi = M["side"] / 2 + 0.1                 # interieur de la jupe (contre le corps)
    ho = hi + SUP_W
    outer = _box(-ho, ho, -ho, ho, -SKIRT, d["plate_out"]).intersect(cyl(2 * (SUP_R - CLIP_JEU), -SKIRT - 1, d["plate_out"] + SKIRT + 2))
    b = outer.cut(_box(-hi, hi, -hi, hi, -SKIRT - 1, SKIRT + 1))              # jupe
    b = b.cut(_box(-SUP_LEDGE, SUP_LEDGE, -SUP_LEDGE, SUP_LEDGE, -1, d["plate_in"] + 0.001))   # interieur
    # doigts : 2 fentes par cote, bossette 0,35 mm vers l'interieur au bout
    fw = 18.0
    for k in range(4):
        sl = _box(hi - 1, ho + 1, fw / 2, fw / 2 + 1.2, -SKIRT - 1, 4.0).union(
             _box(hi - 1, ho + 1, -fw / 2 - 1.2, -fw / 2, -SKIRT - 1, 4.0))
        zs = -SKIRT
        bump = (cq.Workplane("XZ").polyline([(hi + 0.01, zs + 0.5), (hi - 0.35, zs + 1.6), (hi - 0.35, zs + 2.2),
                                             (hi + 0.01, zs + 2.8)]).close()
                .extrude(fw - 2).translate((0, fw / 2 - 1, 0)))      # bossette a rampe d'entree
        rot = 90.0 * k
        if k == 2:      # cote -X : pas de doigt, passage des fils moteur
            b = b.cut(_box(-ho - 1, -hi + 1, -9.5, 9.5, -SKIRT - 1, 3.0))
            continue
        b = b.cut(sl.rotate((0, 0, 0), (0, 0, 1), rot)).union(bump.rotate((0, 0, 0), (0, 0, 1), rot))
    # poches des tetes de vis arriere du moteur : le clip pose A PLAT sur la face arriere
    for x, y in _corners(M["rear_screw_sq"]):
        b = b.cut(head_pocket(tete, x, y, 0.0, up=True) if tete != "fraisee" else cyl(6.5, -1, 1.5, x, y))
    # carte AS5048A : bossages + picots (a ecraser au fer), puce face a l'aimant (vers -z)
    for x, y in polar(p.enc_hole_pitch / 2, 2, 90):
        b = b.union(cyl(4.0, d["board_back"], p.enc_boss + 0.01, x, y))
        b = b.union(cyl(p.enc_pin_d, d["board_back"] - p.enc_board_t - 0.8, p.enc_board_t + 0.8 + 0.01, x, y))
    b = b.cut(cyl(9.0, d["plate_in"] - 1, 5))                                 # lumiere : controle du centrage
    b = b.cut(_box(-ho - 1, -SUP_LEDGE + 1, -6, 6, d["plate_in"] - 7, d["plate_in"] - 0.5))   # cable encodeur
    return b


def encoder_board_clip(p, mo=None):
    """Illustration : carte AS5048A posee dans le clip, puce vers le moteur. Repere du clip."""
    M = mo or NEMA; T = tf(M)
    d = sup_dims(p, mo=M)
    return gb.encoder_board(p).mirror("XY").translate((0, 0, d["board_back"]))


def motor_dummy(mo=None):
    M = mo or NEMA; T = tf(M)
    s = M["side"]
    m = _box(-s / 2, s / 2, -s / 2, s / 2, z_rear(mo=M), z_face(mo=M)).edges("|Z").chamfer(3.0)
    m = m.union(cyl(M["pilot_d"], z_face(mo=M), M["pilot_h"]))
    m = m.union(cyl(M["shaft_d"], z_face(mo=M), M["front_shaft"]))
    m = m.union(cyl(M["shaft_d"], z_rear(mo=M) - M["rear_shaft"], M["rear_shaft"]))
    return m.union(_box(-s / 2 - M["conn_out"], -s / 2 + 0.5, -M["conn_w"] / 2, M["conn_w"] / 2,
                        z_rear(mo=M), z_rear(mo=M) + M["conn_len"]))


# ----------------------------------------------------------------------------- assemblage
def spacer(p, t=None):
    """Entretoise entre le dessus de la flasque (z = 0) et la couronne : anneau aux 6 tirants, centre degage
    pour le porte-satellites (O carrier_d + 2) -> les tetes des vis du flasque inferieur ne touchent plus."""
    t = GB_LIFT if t is None else t
    b = cyl(p.ring_od, 0, t).cut(cyl(p.carrier_d + 2.0, -1, t + 2))
    for x, y in polar(p.bolt_circle / 2, p.n_bolts):
        b = b.cut(cyl(3.4, -1, t + 2, x, y))
    return b


def actuator(p, stages, tete="chc", mo=None):
    M = mo or NEMA; T = tf(M)
    parts, _, zo = gb.actuator(p, stages, _GimbalStub())
    keep = [(nm, sh.translate((0, 0, GB_LIFT)), c) for nm, sh, c in parts
            if not nm.startswith(("carter_moteur", "moteur", "support_encodeur", "adaptateur_rotor", "solaire_entree"))]
    zo = zo + GB_LIFT
    keep.append(("entretoise_1mm", spacer(p), "dimgray"))
    zr = z_rear(mo=M)
    flip = lambda s: s.mirror("XY").translate((0, 0, zr))     # repere clip / porte-aimant -> repere module
    mine = [(f"flasque_nema17_{M['name']}", flange(p, tete, mo=M), "gray"),
            (f"carter_nema17_{M['name']}", body(p, mo=M), "gray"),
            ("moteur", motor_dummy(mo=M), "black"),
            ("ventilo_30x30", fan_dummy(p, mo=M), "dimgray"),
            (f"solaire_nema17_{M['name']}", sun(p, mo=M), "orange"),
            ("porte_aimant_O5", flip(magnet_cap(p, mo=M)), "firebrick"),
            ("support_encodeur_clip", flip(encoder_clip(p, tete, mo=M)), "steelblue"),
            ("carte_as5048a", flip(encoder_board_clip(p, mo=M)), "seagreen")]
    return mine + keep, cup_depth(p, mo=M), zo


class _GimbalStub:
    """Pour reutiliser gb.actuator (reducteur seul) : moteur fictif, ses pieces sont ensuite retirees."""
    name = "stub"; od = 20.0; h = 12.0; rotor_bc = 12.0; rotor_n = 2; rotor_d = 2.4
    stator_holes = [(16.0, 2, 0.0)]; stator_d = 3.4; shaft_d = 3.0; boss_d = 0.0; boss_h = 0.0
    mag_drop = None; enc_shim = 0.0; stator_csk = True; mass_g = 0.0; hex_plus = 0.0; shaft_below = 0.0
    pole_pairs = 7
