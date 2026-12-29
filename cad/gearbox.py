"""Actionneur = moteur gimbal + reducteur planetaire (1 ou 2 etages empiles dans la meme couronne).

Repere du module : axe Z = axe de rotation, z = 0 au bas de la couronne (= haut du carter moteur).
Rapport par etage : 1 + zr/zs  (couronne fixe, entree solaire, sortie porte-satellites).
"""
import math
import cadquery as cq
from gears import gear_solid, ring_cutter, cyl, polar
from params import P, enc_standoff, enc_drop, enc_chamber, CAP_WEB, CAP_GAP


def stage_pitch(p):
    return p.plate_t + p.boss_h + p.face + p.boss_h + p.carrier_t


def stage_base(p, s):
    return p.gap + s * (stage_pitch(p) + p.gap)


def ring_height(p, stages):
    return stage_base(p, stages - 1) + stage_pitch(p) + p.gap


def planet_rot(p):
    """Rotation des satellites pour qu'un creux regarde le solaire (dent du solaire a l'angle 0)."""
    pitch = 2 * math.pi / p.zp
    return (math.pi - math.pi / p.zp) % pitch


def ring_rot(p):
    """Angle d'un creux de couronne : en face d'une dent de satellite cote exterieur."""
    pr = planet_rot(p)
    pitch = 2 * math.pi / p.zp
    tooth_at_zero = abs((pr + pitch / 2) % pitch - pitch / 2) < 1e-9
    return 0.0 if tooth_at_zero else math.pi / p.zr


def center_dist(p):
    return p.m * (p.zs + p.zp) / 2.0


# ----------------------------------------------------------------------------- pieces
def sun_teeth(p, z0, z1):
    return gear_solid(p.zs, p.m, z1 - z0, z0=z0, alpha_deg=p.alpha, backlash=p.backlash)


def rotor_adapter(p, mo, extra=0.0, hex_plus=None):
    """Adaptateur visse sur le rotor : disque + collerette d'appui + doigt hexagonal qui entraine le solaire.
    (les vis du rotor, sur un petit entraxe, seraient inaccessibles sous la denture d'un solaire monobloc)"""
    b = cyl(mo.rotor_bc + 8.0, -6.5 - extra, 3.0 + extra)   # extra : rehausse pour un carter prevu pour un moteur plus haut
    b = b.union(cyl(8.0, -3.5, 2.6))
    if hex_plus is None:
        hex_plus = mo.hex_plus
    b = b.union(cq.Workplane("XY").workplane(offset=-3.5).polygon(6, p.hex_af / math.cos(math.pi / 6)).extrude(8.5 + hex_plus))
    for x, y in polar(mo.rotor_bc / 2, mo.rotor_n, 45):
        b = b.cut(cyl(mo.rotor_d, -7 - extra, 4 + extra, x, y))
        if extra > 0:   # lamage : il reste 3 mm sous la tete, les vis M2x5 suffisent
            b = b.cut(cyl(4.2, -3.5 - extra, extra + 10, x, y))
        if mo.rotor_d > 3.2:   # vis M3 (FlyCat 5010, T-Mount a 12 mm) : degagement de tete dans le moyeu O8
            b = b.cut(cyl(5.6, -3.5, 3.3, x, y))
    if mo.shaft_d + 0.3 < p.hex_af - 1.0:                      # petit arbre plein : percage traversant
        return b.cut(cyl(mo.shaft_d + 0.3, -7 - extra, 14 + extra))
    return b.cut(cyl(mo.shaft_d + 0.3, -7 - extra, 1.5))       # arbre creux large : simple degagement de 1 mm


def sun_input(p):
    """Solaire d'entree, flottant sur le doigt hexagonal (meilleure repartition de charge)."""
    z_top = stage_base(p, 0) + p.plate_t + p.boss_h + p.face - 0.3
    # alesage hexagonal debouchant en bas, profond jusqu'a z = 7,5 (doigt allonge de 2 mm du 5010 + 0,5 de jeu)
    bore = cq.Workplane("XY").workplane(offset=-2).polygon(6, (p.hex_af + 0.2) / math.cos(math.pi / 6)).extrude(9.5)
    return sun_teeth(p, -0.7, z_top).cut(bore)


def planet(p):
    """Satellite centre sur l'origine, z de 0 a face."""
    g = gear_solid(p.zp, p.m, p.face, alpha_deg=p.alpha, backlash=p.backlash, rot=planet_rot(p))
    return g.cut(cyl(p.planet_bore, -1, p.face + 2))


def lower_plate(p):
    """Flasque inferieur du porte-satellites (vis M3 tete fraisee par dessous). z de 0 a plate_t(+bossages)."""
    a = center_dist(p)
    b = cyl(p.carrier_d, 0, p.plate_t).cut(cyl(p.m * p.zs + 2 * p.m + 2.0, -1, p.plate_t + 2))
    for x, y in polar(a, p.n_planets):
        b = b.union(cyl(5.0, p.plate_t, p.boss_h, x, y))
        b = b.cut(cyl(3.2, -1, p.plate_t + p.boss_h + 2, x, y))
        # fraisage 90 deg O7,2 x 2,0 : une tete fraisee M3 ISO (O6, h 1,7) finit ~0,3 mm SOUS la face (retrait FDM compris)
        cone = cq.Workplane("XY").add(cq.Solid.makeCone(3.6, 1.6, 2.0, cq.Vector(x, y, -0.001), cq.Vector(0, 0, 1)))
        b = b.cut(cone)
    return b


def _carrier_disc(p):
    """Disque du porte-satellites, z de 0 (dessous des bossages = -boss_h) a carrier_t."""
    a = center_dist(p)
    b = cyl(p.carrier_d, 0, p.carrier_t)
    for x, y in polar(a, p.n_planets):
        b = b.union(cyl(5.0, -p.boss_h, p.boss_h, x, y))
    return b


def carrier_mid(p):
    """Porte-satellites intermediaire : disque + solaire du 2e etage."""
    a = center_dist(p)
    sun_len = p.gap + p.plate_t + p.boss_h + p.face - 0.3
    b = _carrier_disc(p).union(sun_teeth(p, p.carrier_t, p.carrier_t + sun_len))
    for x, y in polar(a, p.n_planets):
        b = b.cut(cyl(2.5, -1, p.carrier_t + 2, x, y))
    return b


def carrier_out(p):
    """Porte-satellites de sortie : disque + epaulement + moyeu dans le 6806."""
    a = center_dist(p)
    t = p.carrier_t
    b = _carrier_disc(p)
    b = b.union(cyl(p.ob_d + 3.0, t, 2 * p.gap))                 # epaulement (bague interieure)
    b = b.union(cyl(p.hub_d, t + 2 * p.gap, p.ob_B - 0.3))      # moyeu
    top = t + 2 * p.gap + p.ob_B - 0.3
    for x, y in polar(a, p.n_planets):
        b = b.cut(cyl(2.5, -1, t + 2, x, y))
    for x, y in polar(9.0, 4):
        b = b.cut(cyl(2.5, top - 9, 10, x, y))                   # M3 auto-taraudees de la bride de sortie
    return b


def ring_housing(p, stages):
    h = ring_height(p, stages)
    b = cyl(p.ring_od, 0, h)
    b = b.cut(ring_cutter(p.zr, p.m, h + 2, z0=-1, alpha_deg=p.alpha, backlash=p.backlash, rot=ring_rot(p)))
    for x, y in polar(p.bolt_circle / 2, p.n_bolts):
        b = b.cut(cyl(3.4, -1, h + 2, x, y))
    return b


def cover(p):
    """Couvercle avec logement du 6806. z de 0 a ob_B + gap + 2."""
    t = p.ob_B + p.gap + 2.0
    b = cyl(p.ring_od, 0, t)
    b = b.cut(cyl(p.ob_seat, -1, p.ob_B + p.gap + 1))
    b = b.cut(cyl(p.ob_d + 6.0, -1, t + 2))
    for x, y in polar(p.bolt_circle / 2, p.n_bolts):
        b = b.cut(cyl(3.4, -1, t + 2, x, y))
        b = b.cut(cyl(p.cbore_d, t - p.cbore_h, p.cbore_h + 1, x, y))   # tete des tirants noyee
    return b


def output_flange(p):
    """Bride de sortie : serre la bague interieure du 6806 sur le moyeu. z de 0 a 2.5 + flange_t."""
    b = cyl(p.ob_d + 3.0, 0, 2.5).cut(cyl(p.ob_d - 8.0, -1, 2.0))
    b = b.union(cyl(p.flange_d, 2.5, p.flange_t))
    for x, y in polar(9.0, 4):
        b = b.cut(cyl(3.4, -1, 10, x, y))
        b = b.cut(cyl(6.2, 2.5 + p.flange_t - 3.2, 4, x, y))
    for x, y in polar(p.link_bc / 2, 4, 45):
        b = b.cut(cyl(4.0, 2.4, p.flange_t + 1, x, y))           # inserts M3
    return b


def cup_depth(p, mo):
    return 6.5 + p.gap + mo.h + p.floor_t + enc_chamber(p, mo)


def through_ties(p, mo):
    """Gros moteur (5010) : l'alesage moteur touche le cercle des tirants -> pas d'inserts en haut ;
    les tirants traversent la paroi jusqu'a des ecrous M3 pieges dans le plancher (pas de tirant a 180 deg,
    c'est la sortie des fils). Alesage moteur ouvert sur toute la hauteur (le moteur entre par le haut)."""
    return (mo.od + 3.0) / 2 + 1.5 > p.bolt_circle / 2 - 2.0


def stator_holes_cut(b, mo, fbot, t):
    """Trous du stator dans un plancher (dessous a fbot, epaisseur t), vis a tete fraisee par dessous."""
    for bc, n, start in mo.stator_holes:
        for x, y in polar(bc / 2, n, start):
            b = b.cut(cyl(mo.stator_d, fbot - 1, t + 2, x, y))
            hd = 2.0 * mo.stator_d
            if mo.stator_csk:
                cone = cq.Solid.makeCone(hd / 2, mo.stator_d / 2, (hd - mo.stator_d) / 2, cq.Vector(x, y, fbot), cq.Vector(0, 0, 1))
                b = b.cut(cq.Workplane("XY").add(cone))
            else:   # vis CHC (tete cylindrique) : lamage de 1 mm, la tete depasse dans la chambre encodeur
                b = b.cut(cyl(hd - 0.6, fbot - 1, 2.0, x, y))     # O6,2 pour tete M3 (5,5)
    return b


def _box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))


def magnet_jig(p):
    """Gabarit de centrage de l'aimant 6x4 (moteurs du bras) : tube qui se loge dans le trou O8 du plancher,
    carter retourne et moteur visse. L'aimant glisse dedans jusqu'au bout de l'arbre ; on retire le gabarit
    une fois la colle prise."""
    t = cyl(7.7, 0, p.floor_t - 0.2).union(cyl(14.0, p.floor_t - 0.2, 1.5))
    t = t.cut(cyl(6.15, -1, p.floor_t + 3))
    return t.cut(_box(-0.4, 0.4, -8, 8, -1, p.floor_t - 1.0))   # fente : le tube s'ouvre un peu pour se retirer


def magnet_holder(p, bore, peg_plus=0.0):
    """Porte-aimant pour moteur a ARBRE CREUX (MiToot) : disque O6 x 0,8 qui recoit l'aimant O6 x 4 colle,
    teton fendu O(alesage - 0,15) x 3 mm qui se clipse dans l'arbre creux cote stator."""
    peg = bore - 0.15 + peg_plus   # peg_plus : teton elargi si trop lache a l'impression
    b = cyl(6.0, 0, p.holder_disc)
    b = b.union(cyl(peg, p.holder_disc, 3.0).edges(">Z").chamfer(0.4))
    return b.cut(cq.Workplane("XY").box(0.6, 10, 2.6, centered=(True, True, False)).translate((0, 0, p.holder_disc + 0.6)))


def magnet_flat(p, peg, length=8.0):
    """Porte-aimant PLAT pour moteur a arbre creux (2805) : disque plein O5,8 (ne depasse pas de l'aimant O6), face
    d'aimant entierement plate, teton fendu O peg x length. Meme epaisseur de disque que magnet_holder : entrefer
    inchange. z = 0 : face de l'aimant (sur le plateau a l'impression), teton vers le haut."""
    t = p.holder_disc
    b = cyl(5.8, 0, t).union(cyl(peg, t, length).edges(">Z").chamfer(0.4))
    return b.cut(cq.Workplane("XY").box(0.6, 10, length, centered=(True, True, False)).translate((0, 0, t + 2.0)))


def magnet_cap(p, mo, bore_plus=0.0):
    """Capuchon porte-aimant pour arbre PLEIN (5010, O4) : emmanche + colle sur le bout de l'arbre qui depasse
    sous la base ; l'aimant O6 x 4 se colle dans la poche du dessous. Pousser jusqu'en butee."""
    eng = mo.shaft_below - p.floor_t - CAP_GAP
    L = 4.0 + CAP_WEB + eng
    b = cyl(8.0, 0, L)
    b = b.cut(cyl(mo.shaft_d + 0.05 + bore_plus, 4.0 + CAP_WEB, eng + 1))
    b = b.cut(cyl(6.1, -1, 5.0))
    return b.cut(cq.Workplane("XY").box(0.6, 10, L, centered=(True, True, False)).translate((0, 0, 4.0 + CAP_WEB + 0.6)))


def motor_cup(p, mo):
    """Carter moteur : chambre moteur, plancher (fixation du stator), chambre encodeur ouverte dessous."""
    zb = -cup_depth(p, mo)
    ftop = -(6.5 + p.gap + mo.h)
    fbot = ftop - p.floor_t
    big = through_ties(p, mo)
    bore = (mo.od + 2.0) if big else (mo.od + 3.0)
    b = cyl(p.ring_od, zb, -zb).cut(cyl(bore, ftop, -ftop + 1))
    b = b.cut(cyl(p.enc_d, zb - 1, enc_chamber(p, mo) + 1))
    b = b.cut(cyl(max(8.0, mo.boss_d + 0.6), fbot - 1, p.floor_t + 2))   # passage de l'aimant / de l'arbre
    b = stator_holes_cut(b, mo, fbot, p.floor_t)
    dr = enc_drop(p, mo)
    if dr > 0:                                                 # bossages pendants pour les colonnettes du support
        for x, y in polar(15.0, 2, 90):
            b = b.union(cyl(5.0, fbot - dr, dr + 0.5, x, y))
    for x, y in polar(15.0, 2, 90):
        b = b.cut(cyl(1.6, fbot - dr - 1, dr + 4.2, x, y))    # M2 du support encodeur
    if big:
        for a in (0, 60, 120, 240, 300):                       # 5 tirants traversants + ecrous M3 dans le plancher
            x, y = p.bolt_circle / 2 * math.cos(math.radians(a)), p.bolt_circle / 2 * math.sin(math.radians(a))
            b = b.cut(cyl(3.4, fbot - 3.0, -fbot + 4.0, x, y))
            nut = cq.Workplane("XY").box(8.5, 5.9, 2.8, centered=(False, True, False))
            b = b.cut(nut.translate((p.bolt_circle / 2 - 3.5, 0, fbot + 0.6)).rotate((0, 0, 0), (0, 0, 1), a))
    else:
        for x, y in polar(p.bolt_circle / 2, p.n_bolts):
            b = b.cut(cyl(4.0, -10, 11, x, y))                    # inserts M3 des tirants (prof. 10)
    for x, y in polar(p.mount_bc / 2, 4, 45):
        b = b.cut(cyl(4.0, zb - 1, 7, x, y))                      # inserts M3 de fixation
    slot = cq.Workplane("XY").box(24, 12, 9, centered=(False, True, False))
    b = b.cut(slot.translate((-p.ring_od / 2 - 2, 0, ftop)))      # sortie des fils moteur
    slot2 = cq.Workplane("XY").box(24, 9, 5, centered=(False, True, False))
    return b.cut(slot2.translate((-p.ring_od / 2 - 2, 0, zb - 1)))  # sortie du cable encodeur


def encoder_support(p, mo=None):
    """Support de la carte AS5048A (ronde 15 x 17, trous a 12 mm) : disque + 2 colonnettes vissees (M2)
    sous le plancher + 2 bossages a picots qui centrent la puce sur l'axe. z de 0 a 2 + enc_standoff."""
    so = enc_standoff(p, mo)
    shim = mo.enc_shim if mo is not None else 0.0
    b = cyl(p.enc_d - 0.5, 0, 2.0)
    for x, y in polar(15.0, 2, 90):
        b = b.union(cyl(5.0, 2.0, so - shim - enc_drop(p, mo), x, y))   # + rondelles M2 de reglage (shim)
        b = b.cut(cyl(2.2, -1, so + 4, x, y))
    for x, y in polar(p.enc_hole_pitch / 2, 2, 90):
        b = b.union(cyl(4.0, 2.0, p.enc_boss, x, y))
        b = b.union(cyl(p.enc_pin_d, 2.0 + p.enc_boss, p.enc_board_t + 0.8, x, y))
    b = b.cut(cyl(9.0, -1, 4))                        # lumiere : on voit la puce par dessous pour verifier le centrage
    notch = cq.Workplane("XY").box(8, 10, 4, centered=(False, True, False)).translate((-p.enc_d / 2 - 1, 0, -1))
    return b.cut(notch)


def encoder_board(p):
    """Carte AS5048A (illustration), posee sur le support. z de 0 (dessous du circuit) a board_t + chip_h."""
    pcb = cyl(17.0, 0, p.enc_board_t).intersect(
        cq.Workplane("XY").box(17, 15, 5, centered=(True, True, False)).translate((0, 0, -1)))
    for x, y in polar(p.enc_hole_pitch / 2, 2, 90):
        pcb = pcb.cut(cyl(2.0, -1, 3, x, y))
    chip = cq.Workplane("XY").box(5.0, 4.4, p.enc_chip_h, centered=(True, True, False)).translate((0, 0, p.enc_board_t))
    return pcb.union(chip)


def motor_dummy(p, mo):
    """Volume d'encombrement du moteur (pour l'assemblage seulement)."""
    return cyl(mo.od, -(6.5 + p.gap + mo.h), mo.h)


# ----------------------------------------------------------------------------- assemblage
def actuator(p, stages, mo):
    """Retourne (liste de (nom, piece_positionnee, couleur), Zc, Zo) dans le repere du module."""
    a = center_dist(p)
    hr = ring_height(p, stages)
    fbot = -(6.5 + p.gap + mo.h) - p.floor_t
    parts = [(f"carter_moteur_{mo.name}", motor_cup(p, mo), "gray"),
             ("moteur", motor_dummy(p, mo), "black"),
             ("support_encodeur", encoder_support(p, mo).translate((0, 0, fbot - enc_standoff(p, mo) - 2.0)), "steelblue"),
             ("adaptateur_rotor", rotor_adapter(p, mo), "firebrick"),
             ("solaire_entree", sun_input(p), "orange"),
             (f"couronne_{stages}et", ring_housing(p, stages), "lightgray")]
    for s in range(stages):
        zb = stage_base(p, s)
        parts.append((f"flasque_{s}", lower_plate(p).translate((0, 0, zb)), "steelblue"))
        zp = zb + p.plate_t + p.boss_h
        for i, (x, y) in enumerate(polar(a, p.n_planets)):
            ang = 360.0 * i / p.n_planets
            pl = planet(p).translate((a, 0, zp)).rotate((0, 0, 0), (0, 0, 1), ang)
            parts.append((f"satellite_{s}_{i}", pl, "gold"))
        zc = zp + p.face + p.boss_h
        last = s == stages - 1
        c = carrier_out(p) if last else carrier_mid(p)
        parts.append(("porte_sat_sortie" if last else "porte_sat_inter", c.translate((0, 0, zc)), "steelblue"))
    parts.append(("couvercle", cover(p).translate((0, 0, hr)), "gray"))
    parts.append(("bride_sortie", output_flange(p).translate((0, 0, hr + p.gap + p.ob_B)), "firebrick"))
    zo = hr + p.gap + p.ob_B + 2.5 + p.flange_t
    return parts, cup_depth(p, mo), zo
