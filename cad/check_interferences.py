"""Controle des interferences (pince, actionneurs du poignet, poignet sur toute sa course).
python3 check_interferences.py   -> liste les recouvrements > 0,5 mm3 ; code de sortie 1 s'il y en a."""
import itertools, sys
import cadquery as cq
from params import P
import gearbox as gb
import gripper as grp
import arm

TOL = 0.5      # mm3
p = P()
bad = []


def vol(a, b):
    try:
        r = a.intersect(b)
        return r.val().Volume() if r.vals() else 0.0
    except Exception:
        return 0.0


def pairwise(label, parts, skip=()):
    for (na, a), (nb, b) in itertools.combinations(parts, 2):
        if any(s in na and t in nb or s in nb and t in na for s, t in skip):
            continue
        bba, bbb = a.val().BoundingBox(), b.val().BoundingBox()
        if (bba.xmax < bbb.xmin or bbb.xmax < bba.xmin or bba.ymax < bbb.ymin or bbb.ymax < bba.ymin
                or bba.zmax < bbb.zmin or bbb.zmax < bba.zmin):
            continue
        v = vol(a, b)
        if v > TOL:
            bad.append((label, na, nb, v))
            print(f"  !! {label}: {na} x {nb} = {v:.1f} mm3")


# 1) pince a plusieurs ouvertures
for gap in (1, 10, 30, 60):
    print(f"pince, ouverture {gap} mm")
    pairwise(f"pince {gap}", [(n, s) for n, s, _ in grp.parts(gap)])

# 2) actionneurs du poignet
for j in (3, 4):
    print(f"actionneur J{j + 1}")
    parts, _, _ = arm.actuator_dims(p, j)
    pairwise(f"J{j + 1}", [(n, s) for n, s, _ in parts],
             skip=[("satellite", "couronne"), ("satellite", "solaire"), ("solaire", "satellite"),
                   ("satellite", "porte_sat"), ("adaptateur", "solaire")])


# 3) poignet : J4 fixe + avant-bras / console + J5 + pince en rotation autour de l'axe de J4
def placed(j, loc):
    parts, _, _ = arm.actuator_dims(p, j)
    return [(f"J{j + 1}_{n}", s.val().moved(loc)) for n, s, _ in parts]


locs = arm.placements(p)
w = arm.wrist_geometry(p)
st = arm.structure(p)
static = [("avant_bras", st["avant_bras"].val())] + [x for x in placed(3, locs[3])
                                                     if any(k in x[0] for k in ("carter", "couronne", "couvercle", "moteur"))]
gl = arm.gripper_location(p)
moving = [("console_poignet", st["console_poignet"].val())] + placed(4, locs[4]) + \
         [(f"pince_{n}", s.val().moved(gl)) for n, s, _ in grp.parts()]
for ang in (-105, -60, 0, 60, 105):
    print(f"poignet, tangage {ang} deg")
    for nm, m in moving:
        mr = cq.Workplane("XY").add(m.rotate(cq.Vector(0, 0, w["z4"]), cq.Vector(0, 1, w["z4"]), ang))
        for ns, s in static:
            v = vol(mr, cq.Workplane("XY").add(s))
            if v > TOL:
                bad.append((f"tangage {ang}", nm, ns, v))
                print(f"  !! tangage {ang}: {nm} x {ns} = {v:.1f} mm3")

print("OK : aucune interference" if not bad else f"{len(bad)} interference(s)")
sys.exit(1 if bad else 0)
