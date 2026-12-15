"""Profils d'engrenages a developpante de cercle pour CadQuery (droits, exterieurs + couronne interieure)."""
import math
import cadquery as cq


def inv(a):
    return math.tan(a) - a


def gear_points(z, m, alpha_deg=25.0, ha=1.0, hf=1.25, backlash=0.0, rot=0.0, n_flank=8, n_arc=3):
    """Points (x, y) du contour d'une roue exterieure. Une dent est centree sur l'angle `rot`.
    backlash : amincissement tangentiel de la dent au primitif (mm). Negatif = dent plus epaisse."""
    a = math.radians(alpha_deg)
    r = m * z / 2.0
    rb = r * math.cos(a)
    ra = r + m * ha
    rf = r - m * hf
    psi = (m * math.pi / 2.0 - backlash) / (2.0 * r)

    def half(rho):
        if rho <= rb:
            return psi + inv(a)
        return psi + inv(a) - inv(math.acos(rb / rho))

    r0 = max(rb, rf)
    pitch = 2.0 * math.pi / z
    ht = half(ra)
    h0 = half(r0)
    if ht <= 0:
        raise ValueError("dent pointue : reduire ha ou augmenter z")
    if pitch - 2 * h0 <= 0:
        raise ValueError("pas de fond de dent : geometrie invalide")
    pol = []
    for k in range(z):
        c = k * pitch + rot
        if rf < rb:
            pol.append((rf, c - h0))
        for i in range(n_flank + 1):
            rho = r0 + (ra - r0) * i / n_flank
            pol.append((rho, c - half(rho)))
        for i in range(1, n_arc):
            pol.append((ra, c - ht + 2 * ht * i / n_arc))
        for i in range(n_flank, -1, -1):
            rho = r0 + (ra - r0) * i / n_flank
            pol.append((rho, c + half(rho)))
        if rf < rb:
            pol.append((rf, c + h0))
        s, e = c + h0, c + pitch - h0
        for i in range(1, n_arc):
            pol.append((rf, s + (e - s) * i / n_arc))
    return [(p * math.cos(t), p * math.sin(t)) for p, t in pol]


def gear_solid(z, m, height, z0=0.0, **kw):
    pts = gear_points(z, m, **kw)
    return cq.Workplane("XY").workplane(offset=z0).polyline(pts).close().extrude(height)


def ring_cutter(z, m, height, z0=0.0, alpha_deg=25.0, backlash=0.0, rot=0.0):
    """Volume a soustraire d'un cylindre pour obtenir une couronne interieure de z dents.
    `rot` = angle du centre d'un CREUX de la couronne."""
    return gear_solid(z, m, height, z0=z0, alpha_deg=alpha_deg, ha=1.25, hf=1.0,
                      backlash=-backlash, rot=rot)


def cyl(d, z0, h, x=0.0, y=0.0):
    return cq.Workplane("XY").workplane(offset=z0).center(x, y).circle(d / 2.0).extrude(h)


def polar(r, n, start_deg=0.0):
    return [(r * math.cos(math.radians(start_deg + 360.0 * i / n)),
             r * math.sin(math.radians(start_deg + 360.0 * i / n))) for i in range(n)]
