"""Couple de gravite a l'epaule et au coude, bras tendu a l'horizontale (estimation depuis la CAO).
Pieces imprimees : PLA 1,24 g/cm3 x taux de remplissage effectif ; moteurs et roulements : masses catalogue."""
import sys
import cadquery as cq
from params import P, JOINTS, WRIST_JOINTS
import arm, gripper as grp

FILL = 0.55                    # parois + remplissage 20-30 %
BEARING = {"6806": 19.0, "6805": 13.0}
p = P()
g = arm.geometry(p)
H = g["H"]


def items():
    st = arm.structure(p)
    for n in ("bras", "avant_bras", "console_poignet"):
        yield n, st[n].val(), None
    locs = arm.placements(p)
    allj = JOINTS + WRIST_JOINTS
    for j in range(1, 5):
        parts, _, _ = arm.actuator_dims(p, j)
        mo = allj[j][0]
        for n, s, _ in parts:
            yield f"J{j+1}_{n}", s.val().moved(locs[j]), (mo.mass_g or {"2206": 33.0, "2805": 40.0}[mo.name]) if n == "moteur" else None
        yield f"J{j+1}_roulement", None, BEARING["6806" if j < 3 else "6805"]
    gl = arm.gripper_location(p)
    for n, s, _ in grp.parts():
        m = grp.mo.mass_g if n.startswith("moteur") else (0.3 if n.startswith("film") else None)
        yield f"pince_{n}", s.val().moved(gl), m
    yield "goupilles_vis_capteurs_cables", None, 25.0


def torques(extra_g=0.0):
    t_sh = t_el = 0.0
    tot = 0.0
    zc_last = None
    for n, s, m in items():
        if s is None:
            z = arm.wrist_geometry(p)["z4"] if "J5" in n or "goupilles" in n else (H + p.L1 if "J3" in n else H + p.L1 + p.L2)
            if "J2" in n:
                continue                     # roulement de l'epaule : sur l'axe
        else:
            z = s.Center().z if m is not None else s.CenterOfMass(s).z if hasattr(s, "CenterOfMass") else s.Center().z
            if n.startswith("J2_"):
                continue                     # actionneur d'epaule : fixe sur l'equerre
        if m is None:
            if "moteur" in n:
                continue
            m = s.Volume() / 1000.0 * 1.24 * FILL
        tot += m
        t_sh += m * 9.81e-3 * (z - H) / 1000.0
        if z > H + p.L1 - 40:                # au-dela du carter de J3
            t_el += m * 9.81e-3 * max(0.0, z - (H + p.L1)) / 1000.0
    return tot, t_sh, t_el


tot, ts, te = torques()
print(f"masse portee par l'epaule ~{tot:.0f} g ; couple epaule {ts:.2f} N.m ; coude {te:.2f} N.m (+ objet de 50 g : "
      f"+{0.05*9.81*(arm.wrist_geometry(p)['z4']-H+arm.wrist_geometry(p)['tool'])/1000:.2f} / "
      f"+{0.05*9.81*(p.L2+arm.wrist_geometry(p)['tool'])/1000:.2f} N.m)")
