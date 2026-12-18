"""Structure du bras 3 axes (base lacet, epaule, coude). Pose de reference : bras tendu a la verticale."""
import math
import cadquery as cq
from gears import cyl, polar
from gearbox import actuator
from params import P, JOINTS, WRIST_JOINTS, wrist_params
from colors import COL
import gripper as grp

PW = wrist_params()
WRIST_SHELF_R = 30.0   # rayon (autour de l'axe de J4) du dessous de la console qui porte J5
WRIST_T = 6.0

BRACKET_T = 6.5        # 18/12 : 5 -> 6,5 pour noyer les tetes de vis
PLATE_T = 6.0
SHOULDER_RISE = 42.0   # axe de l'epaule au-dessus de l'equerre
YP = -24.0             # face arriere de la platine verticale de l'equerre


def geometry(p):
    """Cotes cinematiques deduites de la CAO (reportees dans arm_config.h)."""
    (_, zc1, zo1), (_, zc2, zo2), (_, zc3, zo3) = (actuator_dims(p, j) for j in range(3))
    zf1 = zc1 + zo1                        # dessus de la bride de J1
    h = zf1 + BRACKET_T + SHOULDER_RISE    # hauteur de l'axe d'epaule
    yl = YP + PLATE_T + zc2 + zo2          # face de la bride de J2 = face du bras
    yf = yl - (zc3 + zo3) - p.link_t / 2   # plan median de l'avant-bras
    return dict(zf1=zf1, H=h, yl=yl, D=yf, zc=(zc1, zc2, zc3), zo=(zo1, zo2, zo3))


_dims = {}


def actuator_dims(p, j):
    """j = 0..2 : bras ; j = 3, 4 : poignet (actionneurs compacts)."""
    if j not in _dims:
        if j < 3:
            mo, stages = JOINTS[j]
            if mo.name.startswith("NEMA17"):
                import nema17
                _dims[j] = nema17.actuator(p, stages, mo=nema17.MOTEURS[mo.name.split("_")[1]])
            else:
                _dims[j] = actuator(p, stages, mo)
        else:
            mo, stages = WRIST_JOINTS[j - 3]
            _dims[j] = actuator(PW, stages, mo)
    return _dims[j]


def wrist_geometry(p):
    """Poignet : J4 (tangage, axe Y) sur la face +Y du bout de l'avant-bras ; une console en C ramene
    J5 (rotation, axe Z) dans le plan de l'avant-bras : son axe coupe celui de J4 (centre du poignet)."""
    gm = geometry(p)
    _, zc4, zo4 = actuator_dims(p, 3)
    _, zc5, zo5 = actuator_dims(p, 4)
    y_fa = gm["yl"] - gm["zc"][2] - gm["zo"][2]        # face +Y de l'avant-bras
    z4 = gm["H"] + p.L1 + p.L2                          # axe de J4 = centre du poignet
    yc = y_fa - p.link_t / 2                            # plan median de l'avant-bras
    y_flange = y_fa + zc4 + zo4                         # face de la bride de J4
    z_shelf = z4 + WRIST_SHELF_R + WRIST_T              # dessus de la console (fond du carter de J5)
    z_j5 = z_shelf + zc5 + zo5                          # face de la bride de J5 (base de la pince)
    return dict(y_fa=y_fa, z4=z4, yc=yc, y_flange=y_flange, z_shelf=z_shelf, z_j5=z_j5,
                zc4=zc4, zc5=zc5, tool=z_j5 + grp.tool_point_z() - z4)


def tie_eye(x0, y0, z0, along="y", up=1):
    """Pontet pour collier de serrage (largeur 2,5 mm) : bloc 6 x 7 x 5 perce d'une fente 3,5 x 2,6."""
    if along == "y":
        e = cq.Workplane("XY").box(7, 6, 5, centered=(True, True, False)).translate((x0, y0, z0 if up > 0 else z0 - 5))
        e = e.cut(cq.Workplane("XY").box(9, 3.5, 2.6, centered=(True, True, False))
                  .translate((x0, y0, (z0 + 1.2) if up > 0 else z0 - 3.8)))
    else:
        e = cq.Workplane("XY").box(6, 7, 5, centered=(True, True, False)).translate((x0, y0, z0 if up > 0 else z0 - 5))
        e = e.cut(cq.Workplane("XY").box(3.5, 9, 2.6, centered=(True, True, False))
                  .translate((x0, y0, (z0 + 1.2) if up > 0 else z0 - 3.8)))
    return e


def base(p):
    b = cq.Workplane("XY").box(130, 130, 6, centered=(True, True, False)).translate((0, 0, -6))
    b = b.edges("|Z").fillet(10)
    b = b.cut(cyl(20, -7, 8))
    for x, y in polar(p.mount_bc / 2, 4, 45):
        b = b.cut(cyl(3.4, -7, 8, x, y)).cut(cyl(p.cbore_d, -7, 1 + p.cbore_h, x, y))
    for x, y in ((55, 55), (-55, 55), (55, -55), (-55, -55)):        # fixation sur la table : M3, tete noyee
        b = b.cut(cyl(3.4, -7, 8, x, y)).cut(cyl(p.cbore_d, -p.cbore_h, p.cbore_h + 1, x, y))
    # passage de cables cote -X (cote des fenetres des carters) : encoche + 2 pontets
    b = b.cut(cq.Workplane("XY").box(14, 22, 8, centered=(True, True, False)).translate((-65, 0, -7)).edges("|Z").fillet(3))
    for y in (-30, 30):
        b = b.union(tie_eye(-50, y, 0, along="x"))
    return b


def shoulder_bracket(p):
    g = geometry(p)
    z0 = g["zf1"]
    hz = g["H"]
    w = p.ring_od
    b = cq.Workplane("XY").box(w, 56, BRACKET_T, centered=(True, True, False)).translate((0, 0, z0))
    plate = cq.Workplane("XY").box(w, PLATE_T, hz - z0, centered=(True, False, False)).translate((0, YP, z0))
    top = cq.Workplane("XZ").center(0, hz).circle(w / 2).extrude(-PLATE_T).translate((0, YP, 0))
    b = b.union(plate).union(top)
    for sx in (-1, 1):   # goussets
        rib = (cq.Workplane("YZ").polyline([(YP + PLATE_T, z0 + BRACKET_T), (YP + PLATE_T + 30, z0 + BRACKET_T),
                                            (YP + PLATE_T, z0 + BRACKET_T + 22)]).close().extrude(5)
               .translate((sx * (w / 2) - (5 if sx > 0 else 0), 0, 0)))
        b = b.union(rib)
    for x, y in polar(p.link_bc / 2, 4, 45):   # vis vers la bride de J1 (tete noyee dans le plancher)
        b = b.cut(cyl(3.4, z0 - 1, BRACKET_T + 2, x, y))
        b = b.cut(cyl(p.cbore_d, z0 + BRACKET_T - p.cbore_h, p.cbore_h + 1, x, y))
    # fixation du carter de J2 (axe +Y) + passage de cables
    hole = lambda d, x, z: cq.Workplane("XZ").center(x, z).circle(d / 2).extrude(-(PLATE_T + 2)).translate((0, YP - 1, 0))
    b = b.cut(hole(20, 0, hz))
    for x, z in polar(p.mount_bc / 2, 4, 45):
        b = b.cut(hole(3.4, x, hz + z))
        # lamage cote -Y (la tete est cote exterieur de la platine)
        b = b.cut(cq.Workplane("XZ").center(x, hz + z).circle(p.cbore_d / 2).extrude(-(p.cbore_h + 1)).translate((0, YP - 1, 0)))
    # passages de cables : 2 pontets sur le chant -X de la platine (descente vers la base)
    for zz in (z0 + 25, hz - 20):
        e = (cq.Workplane("XY").box(5, 7, 6, centered=(False, True, True)).translate((-w / 2 - 5, YP + PLATE_T / 2, zz))
             .cut(cq.Workplane("XY").box(2.6, 9, 3.5, centered=(False, True, True)).translate((-w / 2 - 3.8, YP + PLATE_T / 2, zz))))
        b = b.union(e)
    return b


def _link2d(length, r_a, r_b, width):
    s = cq.Workplane("XY").circle(r_a).extrude(1)
    s = s.union(cq.Workplane("XY").center(0, length).circle(r_b).extrude(1))
    s = s.union(cq.Workplane("XY").center(0, length / 2).rect(width, length).extrude(1))
    return s


def _link(p, length, r_a, r_b, width, holes_a, holes_b, centre_b=None, eyes=(0.33, 0.67)):
    t = p.link_t
    s = cq.Workplane("XY").circle(r_a).extrude(t)
    s = s.union(cq.Workplane("XY").center(0, length).circle(r_b).extrude(t))
    s = s.union(cq.Workplane("XY").center(0, length / 2).rect(width, length).extrude(t))
    for d, x, y in holes_a:
        s = s.cut(cyl(d, -1, t + 2, x, y))
        if d < 4:   # vis M3 : tete noyee cote exterieur (z = 0)
            s = s.cut(cyl(p.cbore_d, -1, 1 + p.cbore_h, x, y))
    for d, x, y in holes_b:
        s = s.cut(cyl(d, -1, t + 2, x, y + length))
        if d < 4:
            s = s.cut(cyl(p.cbore_d, -1, 1 + p.cbore_h, x, y + length))
    # allegement
    s = s.cut(cq.Workplane("XY").center(0, length / 2).slot2D(length - r_a - r_b - 16, width - 22, 90).extrude(t))
    # passages de cables : 2 pontets sur le chant -X (cote des fenetres des carters), face exterieure
    for yy in (length * f for f in eyes):
        e = (cq.Workplane("XY").box(5, 7, t, centered=(False, True, False)).translate((-width / 2 - 5, yy, 0))
             .cut(cq.Workplane("XY").box(2.6, 3.5, t + 2, centered=(False, True, False)).translate((-width / 2 - 3.8, yy, -1))))
        s = s.union(e)
    return s


def upper_arm(p):
    """Bras : cote A sur la bride de J2, cote B porte le carter de J3. Piece a plat (XY), epaisseur en Z."""
    ha = [(3.4, x, y) for x, y in polar(p.link_bc / 2, 4, 45)]
    hb = [(3.4, x, y) for x, y in polar(p.mount_bc / 2, 4, 45)] + [(20, 0, 0)]
    return _link(p, p.L1, 28, p.ring_od / 2, 44, ha, hb)


def forearm(p):
    """Avant-bras : cote A sur la bride de J3, cote B porte le carter de J4 (poignet)."""
    ha = [(3.4, x, y) for x, y in polar(p.link_bc / 2, 4, 45)]
    hb = [(3.4, x, y) for x, y in polar(PW.mount_bc / 2, 4, 45)] + [(18, 0, 0)]
    return _link(p, p.L2, 28, PW.ring_od / 2, 40, ha, hb, eyes=(0.3, 0.5))   # loin du poignet (debattement)


def wrist_bracket(p):
    """Console en C du poignet, en coordonnees globales (pose zero). Imprimee couchee sur la platine."""
    w = wrist_geometry(p)
    z4, yF, yc, zs = w["z4"], w["y_flange"], w["yc"], w["z_shelf"]
    t = WRIST_T
    r = PW.flange_d / 2
    # platine contre la bride de J4 (plan XZ)
    plate = cq.Workplane("XZ").center(0, z4).circle(r).extrude(-t).translate((0, yF, 0))
    rw = 31.0                          # la platine et la console debordent du carter de J4 (goussets dehors) - fige (ring_od 57,5)
    plate = plate.union(cq.Workplane("XY").box(2 * rw, t, zs - z4, centered=(True, False, False)).translate((0, yF, z4)))
    for x, z in polar(PW.link_bc / 2, 4, 45):
        plate = plate.cut(cq.Workplane("XZ").center(x, z4 + z).circle(1.7).extrude(-(t + 2)).translate((0, yF - 1, 0)))
        plate = plate.cut(cq.Workplane("XZ").center(x, z4 + z).circle(PW.cbore_d / 2).extrude(-(PW.cbore_h + 1))
                          .translate((0, yF + t - PW.cbore_h, 0)))
    # console horizontale qui passe au-dessus de J4 et porte le carter de J5
    y0 = yc - PW.ring_od / 2 - 3.0
    shelf = cq.Workplane("XY").box(2 * rw, yF + t - y0, t, centered=(True, False, False)).translate((0, y0, zs - t))
    shelf = shelf.union(cyl(60.0, zs - t, t, 0, yc))
    for x, y in polar(PW.mount_bc / 2, 4, 45):
        shelf = shelf.cut(cyl(3.4, zs - t - 1, t + 2, x, yc + y)).cut(cyl(6.4, zs - t - 1, 1 + 3.3, x, yc + y))
    shelf = shelf.cut(cyl(18.0, zs - t - 1, t + 2, 0, yc))
    b = plate.union(shelf)
    # goussets
    for sx in (-1, 1):
        rib = (cq.Workplane("YZ").polyline([(yF, zs - t), (yF - 26, zs - t), (yF, zs - t - 22)]).close()
               .extrude(4).translate((sx * rw - (4 if sx > 0 else 0), 0, 0)))
        b = b.union(rib)
    # pontets pour colliers (cables de J5 et de la pince) sur le bord de la console
    for y in (yc + 20, yF - 30):
        eye = cq.Workplane("XY").box(6, 6, 5, centered=(False, True, False)).translate((rw, y, zs - t))
        eye = eye.cut(cq.Workplane("XY").box(8, 3.5, 2.6, centered=(False, True, False)).translate((rw - 1, y, zs - t + 1.2)))
        b = b.union(eye)
    return b


def to_xz(shape, y_max, z0):
    """Piece dessinee a plat (XY, epaisseur Z) -> plan XZ global, epaisseur de y_max - t a y_max."""
    return shape.rotate((0, 0, 0), (1, 0, 0), 90).translate((0, y_max, z0))


def placements(p):
    g = geometry(p)
    w = wrist_geometry(p)
    zc, zo, yl = g["zc"], g["zo"], g["yl"]
    return [cq.Location(cq.Vector(0, 0, zc[0])),
            cq.Location(cq.Vector(0, YP + PLATE_T + zc[1], g["H"]), cq.Vector(1, 0, 0), -90),   # J2 : axe +Y
            cq.Location(cq.Vector(0, yl - zc[2], g["H"] + p.L1), cq.Vector(1, 0, 0), 90),      # J3 : axe -Y
            cq.Location(cq.Vector(0, w["y_fa"] + w["zc4"], w["z4"]), cq.Vector(1, 0, 0), -90),  # J4 : axe +Y
            cq.Location(cq.Vector(0, w["yc"], w["z_shelf"] + w["zc5"]))]                          # J5 : axe +Z


def gripper_location(p):
    w = wrist_geometry(p)
    return cq.Location(cq.Vector(0, w["yc"], w["z_j5"]))


def structure(p):
    g = geometry(p)
    yl = g["yl"]
    return {"base": base(p), "equerre_epaule": shoulder_bracket(p),
            "bras": to_xz(upper_arm(p), yl + p.link_t, g["H"]),
            "avant_bras": to_xz(forearm(p), yl - g["zc"][2] - g["zo"][2], g["H"] + p.L1),
            "console_poignet": wrist_bracket(p)}


def assembly(p):
    asm = cq.Assembly(name="bras3axes")
    for n, s in structure(p).items():
        asm.add(s, name=n, color=COL("dimgray" if n == "base" else "seagreen"))
    for j, loc in enumerate(placements(p)):
        parts, _, _ = actuator_dims(p, j)
        sub = cq.Assembly(name=f"J{j + 1}")
        for n, s, col in parts:
            sub.add(s, name=f"J{j + 1}_{n}", color=COL(col))
        asm.add(sub, name=f"J{j + 1}", loc=loc)
    sub = cq.Assembly(name="pince")
    for n, s, col in grp.parts():
        sub.add(s, name=f"pince_{n}", color=COL(col))
    asm.add(sub, name="pince", loc=gripper_location(p))
    return asm
