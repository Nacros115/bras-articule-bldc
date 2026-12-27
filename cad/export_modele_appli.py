"""Exporte le modele 3D du bras pour l'appli Processing (appli_processing/bras_pulpy_controle/data/).

Chaque segment mobile est exporte dans le repere du bras en pose de reference (bras tendu vertical,
repere CAO : z vers le haut, origine = centre de J1 sur le dessus du socle). Un fichier OBJ par
(segment, matiere) : l'appli colore chaque matiere elle-meme. Les engrenages internes, caches, ne sont pas exportes.
La pince est exportee en plusieurs ouvertures (images cles).
Sortie : modele.txt (liste des maillages + axes des articulations) + *.obj.
"""
import os, sys, math, json, importlib
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import numpy as np
import cadquery as cq
import trimesh
from params import P
import arm
import gripper as G
import support_cartes as SC

OUT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "appli_processing", "bras_pulpy_controle", "data")
os.makedirs(OUT, exist_ok=True)
p = P()
g = arm.geometry(p)
w = arm.wrist_geometry(p)

CACHES = ("solaire", "satellite", "porte_sat", "flasque_0", "flasque_1", "entretoise", "adaptateur_rotor",
          "support_encodeur", "porte_aimant")


def matiere(nom):
    n = nom.lower()
    if n.startswith("bride"): return "bride"
    if n.startswith(("moteur", "ventilo")): return "moteur"
    if n.startswith(("carter", "flasque_nema", "couvercle")): return "carter"
    if n.startswith("carte"): return "pcb"
    if n.startswith("couronne"): return "couronne"
    if n.startswith(("doigt", "bielle_", "chariot")): return "pince"
    if n.startswith(("patin", "film")): return "patin"
    if n.startswith(("tige", "biellette")): return "metal"
    if n.startswith(("socle_large", "plaque_elec")): return "socle"
    return "structure"


meshes = {}   # (segment, matiere) -> liste de (V, F)


def ajoute(seg, nom, shape, loc=None, tol=0.25, ang=0.35):
    if loc is not None:
        shape = shape.val().moved(loc) if hasattr(shape, "val") else shape.moved(loc)
    else:
        shape = shape.val() if hasattr(shape, "val") else shape
    v, t = shape.tessellate(tol, ang)
    if not t: return
    V = np.array([[q.x, q.y, q.z] for q in v], float); F = np.array(t, int)
    meshes.setdefault((seg, matiere(nom)), []).append((V, F))


# ---- segment 0 : socle large 240, plaque electronique + cartes, corps de J1
cwd = os.getcwd(); os.chdir(os.path.dirname(os.path.abspath(__file__)))
socle = importlib.import_module("socle_large_240").b
os.chdir(cwd)
ajoute(0, "socle_large", socle, tol=0.6, ang=0.5)
pl = SC.plaque_unique(); bb = pl.val().BoundingBox(); dz = -bb.zmin
ajoute(0, "plaque_elec", pl.translate((0, 0, dz)))
ztop = dz + 0.0   # dessus de la plaque
fpb = cq.Workplane("XY").box(SC.BW, SC.BL, SC.BT, centered=(True, True, False)).translate((88, 0, ztop + SC.H_FPB))
ajoute(0, "carte_fpb", fpb)
hy = SC.BL / 2 + SC.J
for cy in (hy + 4 + 15.5, -(hy + 4 + 15.5)):
    ajoute(0, "carte_mini", cq.Workplane("XY").box(24, 25, 1.6, centered=(True, True, False)).translate((105, cy, ztop + SC.H_MINI)))

# ---- actionneurs : corps -> segment j, bride -> segment j + 1
locs = arm.placements(p)
for j, loc in enumerate(locs):
    parts, _, _ = arm.actuator_dims(p, j)
    for nom, s, c in parts:
        if nom.startswith(CACHES): continue
        if j >= 3 and nom.startswith("moteur"): continue          # 2805 enferme dans son carter
        ajoute(j + 1 if nom.startswith("bride") else j, nom, s, loc)

# ---- structure
st = arm.structure(p)
for nom, seg in (("equerre_epaule", 1), ("bras", 2), ("avant_bras", 3), ("console_poignet", 4)):
    ajoute(seg, nom, st[nom])

# ---- pince : fixe sur J5 (segment 5) ; parties mobiles en images cles
gl = arm.gripper_location(p)
MOBILES = ("chariot", "biellette", "bielle", "doigt", "patin", "film", "carte_capteur")
GAPS = [1, 8, 15, 22, 30, 38, 46, 53, 60]
for nom, s, c in G.parts(GAPS[0]):
    if not nom.startswith(MOBILES):
        ajoute(5, nom, s, gl, tol=0.2)
for k, gap in enumerate(GAPS):
    for nom, s, c in G.parts(gap):
        if nom.startswith(MOBILES):
            ajoute(f"pince{k}", nom, s, gl, tol=0.3, ang=0.4)


MAX_TRI = 16000


def ecrire_obj(nomf, liste):
    Vs, Fs, off = [], [], 0
    for V, F in liste:
        Vs.append(V); Fs.append(F + off); off += len(V)
    m = trimesh.Trimesh(np.vstack(Vs), np.vstack(Fs), process=True)
    if len(m.faces) > MAX_TRI:                       # socle : beaucoup de petits details invisibles a l'ecran
        m = m.simplify_quadric_decimation(face_count=MAX_TRI)
    m = trimesh.graph.smooth_shade(m, angle=math.radians(32))
    vn = m.vertex_normals
    with open(os.path.join(OUT, nomf), "w") as f:
        f.write("# PULPY - genere par cad/export_modele_appli.py\n")
        f.write("".join(f"v {a:.2f} {b:.2f} {c:.2f}\n" for a, b, c in m.vertices))
        f.write("".join(f"vn {a:.3f} {b:.3f} {c:.3f}\n" for a, b, c in vn))
        f.write("".join(f"f {a + 1}//{a + 1} {b + 1}//{b + 1} {c + 1}//{c + 1}\n" for a, b, c in m.faces))
    return len(m.faces)


for f in os.listdir(OUT):
    if f.endswith(".obj"): os.remove(os.path.join(OUT, f))
lignes, total = [], 0
for (seg, mat), liste in sorted(meshes.items(), key=lambda kv: str(kv[0])):
    nomf = f"seg{seg}_{mat}.obj"
    n = ecrire_obj(nomf, liste); total += n
    lignes.append(f"maillage {seg} {mat} {nomf}")
    print(nomf, n)

# axes (point, direction) en pose de reference, repere CAO
yb = locs[1].toTuple()[0][1]
axes = [((0, 0, 0), (0, 0, 1)),
        ((0, yb, g["H"]), (0, 1, 0)),
        ((0, yb, g["H"] + p.L1), (0, 1, 0)),
        ((0, w["y_fa"], w["z4"]), (0, 1, 0)),
        ((0, w["yc"], w["z_shelf"]), (0, 0, 1))]
for i, (o, d) in enumerate(axes):
    lignes.append("axe %d %.2f %.2f %.2f %g %g %g" % ((i + 1,) + tuple(o) + tuple(d)))
lignes.append("pince_ecarts " + " ".join(str(x) for x in GAPS))
lignes.append("outil %.2f %.2f %.2f" % (0, w["yc"], w["z_j5"] + G.tool_point_z()))
open(os.path.join(OUT, "modele.txt"), "w").write("\n".join(lignes) + "\n")
print("triangles", total)
