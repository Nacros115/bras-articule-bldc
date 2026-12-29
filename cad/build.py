"""Genere toutes les pieces en STEP + STL, les assemblages STEP et un apercu SVG.  python3 build.py"""
import os, sys, json
import cadquery as cq
from cadquery import exporters
from params import P, ratio, JOINTS, M2206, M2805, M2804, M5010, wrist_params, WRIST_JOINTS
import gripper as grp
import gearbox as gb
import arm
import nema17 as n17
from colors import COL

p = P()
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "out")
for d in ("step", "stl"):
    os.makedirs(os.path.join(out, d), exist_ok=True)

assert p.zr == p.zs + 2 * p.zp, "zr doit valoir zs + 2*zp"
assert (p.zs + p.zr) % p.n_planets == 0, "(zs + zr) doit etre multiple du nombre de satellites"

pieces = {
    "adaptateur_rotor_2206": gb.rotor_adapter(p, M2206),
    "adaptateur_rotor_2805": gb.rotor_adapter(p, M2805),
    # pour les carters deja imprimes avec l'ancienne hauteur moteur (22 mm)
    "gabarit_aimant": gb.magnet_jig(p),
    "adaptateur_rotor_2206_rehausse_8mm": gb.rotor_adapter(p, M2206, 8.0),
    "adaptateur_rotor_2805_rehausse_8.8mm": gb.rotor_adapter(p, M2805, 8.8),
    "solaire_entree": gb.sun_input(p),
    "support_encodeur": gb.encoder_support(p),
    "satellite": gb.planet(p),
    "flasque_porte_sat": gb.lower_plate(p),
    "porte_sat_inter": gb.carrier_mid(p),
    "porte_sat_sortie": gb.carrier_out(p),
    "couronne_1etage": gb.ring_housing(p, 1),
    "couronne_2etages": gb.ring_housing(p, 2),
    "couvercle": gb.cover(p),
    "bride_sortie": gb.output_flange(p),
    "carter_moteur_2206": gb.motor_cup(p, M2206),
    "carter_moteur_2805": gb.motor_cup(p, M2805),
    # ---- J1 et J2 en FlyCat 5010 750 KV (10-11/12)
    "carter_moteur_5010": gb.motor_cup(p, M5010),
    "adaptateur_rotor_5010": gb.rotor_adapter(p, M5010),
    "support_encodeur_5010": gb.encoder_support(p, M5010),
    "porte_aimant_arbre_4mm_5010": gb.magnet_cap(p, M5010),
    # ---- porte-aimants pour arbres creux MiToot
    "porte_aimant_alesage_3.4_MiToot_2204_2206": gb.magnet_holder(p, 3.4),
    "porte_aimant_alesage_3.4_MiToot_2204_2206_teton+0.2": gb.magnet_holder(p, 3.4, 0.2),
    "porte_aimant_alesage_5.4_MiToot_2805_2804": gb.magnet_holder(p, 5.4),
    # ---- pas a pas NEMA 17 (17/12) : pancake 42x23 (J1, J3) et 42x40 (J2) ; variantes de poches de tete de vis
    **{f"carter_nema17_{m['name']}": n17.body(p, mo=m) for m in (n17.PANCAKE, n17.N40)},
    **{f"solaire_nema17_{m['name']}": n17.sun(p, mo=m) for m in (n17.PANCAKE, n17.N40)},
    **{f"flasque_nema17_{m['name']}_vis_{t}": n17.flange(p, t, mo=m) for m in (n17.PANCAKE, n17.N40) for t in n17.TETES},
    # pour plus tard (moteur double arbre) : clip encodeur + porte-aimant
    **{f"futur_support_encodeur_clip_vis_{t}": n17.encoder_clip(p, t) for t in n17.TETES},
    "futur_porte_aimant_arbre_arriere_O5": n17.magnet_cap(p),
    "base": arm.base(p),
    "equerre_epaule": arm.shoulder_bracket(p),
    "bras": arm.upper_arm(p),
    "avant_bras": arm.forearm(p),
}
# ---- poignet (actionneurs compacts, module 0,8) : suffixe _poignet
pw = wrist_params()
pieces.update({
    "carter_moteur_2804_poignet": gb.motor_cup(pw, M2804),
    "adaptateur_rotor_2804_poignet": gb.rotor_adapter(pw, M2804),
    "support_encodeur_2804": gb.encoder_support(pw, M2804),
    # 21/12 : poignet J4/J5 en 2805 (le 2804 va a la pince)
    "carter_moteur_2805_poignet": gb.motor_cup(pw, M2805),
    "adaptateur_rotor_2805_poignet": gb.rotor_adapter(pw, M2805),
    "support_encodeur_2805_poignet": gb.encoder_support(pw, M2805),
    "porte_aimant_alesage_5.4_2805_poignet": gb.magnet_holder(pw, 5.4),
    # 29/12 : plat, teton de 8 mm ; O5,10 valide sur le vrai 2805
    "porte_aimant_2805_plat_L8_teton_5.10": gb.magnet_flat(pw, 5.10),
    "solaire_entree_poignet": gb.sun_input(pw),
    "satellite_poignet": gb.planet(pw),
    "flasque_porte_sat_poignet": gb.lower_plate(pw),
    "porte_sat_inter_poignet": gb.carrier_mid(pw),
    "porte_sat_sortie_poignet": gb.carrier_out(pw),
    "couronne_1etage_poignet": gb.ring_housing(pw, 1),
    "couronne_2etages_poignet": gb.ring_housing(pw, 2),
    "couvercle_poignet": gb.cover(pw),
    "bride_sortie_poignet": gb.output_flange(pw),
    "console_poignet": arm.wrist_bracket(p),
    # ---- pince a biellettes (les pieces gauche/droite sont identiques : imprimer 2 fois)
    "pince_plaque": grp.plate(),
    "pince_socle": grp.socle(),
    "pince_fourche": grp.fork(),
    "pince_chariot": grp.carriage(grp.theta_default()),
    "pince_biellette_basse_x2": grp.lower_link(grp.theta_default(), 1),
    "pince_biellette_haute_x2": grp.upper_link(grp.theta_default(), 1),
    "pince_bielle_x2": grp.conn_rod(grp.theta_default(), 1),
    "pince_doigt_x2": grp.finger(grp.theta_default(), 1),
    "pince_patin_TPU_x2": grp.pad(grp.theta_default(), 1),
    "pince_adaptateur_tige_2804": grp.rod_adapter(),
    "pince_adaptateur_vis_M3_2804": grp.rod_adapter(3),
    "pince_chariot_M3": grp.carriage(grp.theta_default(), 3),
    "pince_fourche_M3": grp.fork(3),
})
for name, s in pieces.items():
    assert s.val().isValid(), name
    exporters.export(s, os.path.join(out, "step", name + ".step"))
    exporters.export(s, os.path.join(out, "stl", name + ".stl"), tolerance=0.02, angularTolerance=0.15)
    bb = s.val().BoundingBox()
    print(f"{name:20s} {bb.xlen:6.1f} x {bb.ylen:6.1f} x {bb.zlen:6.1f} mm   {s.val().Volume()/1000:6.1f} cm3")

for j, nm in enumerate(("J1_base", "J2_epaule", "J3_coude", "J4_poignet_tangage", "J5_poignet_rotation")):
    parts, zc, zo = arm.actuator_dims(p, j)
    a = cq.Assembly(name=nm)
    for n, sh, col in parts:
        a.add(sh, name=n, color=COL(col))
    a.export(os.path.join(out, "step", f"actionneur_{nm}_assemblage.step"))

asm = arm.assembly(p)
asm.export(os.path.join(out, "step", "bras3axes_assemblage.step"))
g = arm.geometry(p)
wg = arm.wrist_geometry(p)
allj = JOINTS + WRIST_JOINTS
info = dict(rapport_1etage=ratio(p), rapport_2etages=ratio(p) ** 2, H=g["H"], L1=p.L1, L2=p.L2, D=g["D"],
            outil_depuis_centre_poignet=wg["tool"],
            actionneurs=[dict(moteur=allj[j][0].name, etages=allj[j][1], rapport=ratio(p) ** allj[j][1],
                              longueur=sum(arm.actuator_dims(p, j)[1:])) for j in range(5)])
json.dump(info, open(os.path.join(out, "geometrie.json"), "w"), indent=1)
print(info)

# Apercu (necessite rsvg-convert + ImageMagick ; facultatif)
comp = asm.toCompound()
exporters.export(cq.Workplane("XY").add(comp), os.path.join(out, "apercu_iso.svg"),
                 opt=dict(width=900, height=1100, projectionDir=(-1.0, 1.6, -0.7), showAxes=False,
                          showHidden=False, strokeWidth=0.4, marginLeft=40, marginTop=40))
os.system(f"cd '{out}' && rsvg-convert -b white -w 800 apercu_iso.svg -o apercu_iso.png "
          "&& convert apercu_iso.png -rotate 180 -trim -bordercolor white -border 20 apercu_iso.png && rm apercu_iso.svg")
