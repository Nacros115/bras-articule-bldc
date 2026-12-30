"""Pince v2 : ou vont les inserts et les vis (planche de 4 vues).
Code couleur : laiton = insert M3 ; bleu = vis dans un insert ; rouge = vis taraudee directement dans le plastique ;
gris fonce = vis dans le metal du moteur.
    python3 render_vis_inserts_v2.py   -> ../img/pince_v2_vis_inserts.png
"""
import math, os
import numpy as np
import cadquery as cq
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.image as mpimg
import gripper_v2 as v
import gripper as g1
import gearbox as gb
from gears import cyl, polar

ICI = os.path.dirname(os.path.abspath(__file__))
C = dict(plaque=(.35, .35, .38), socle=(.30, .58, .48), moteur=(.12, .12, .13), enc=(.35, .55, .78), adapt=(.78, .2, .2),
         embase=(.93, .55, .12), couronne=(.33, .36, .42), solaire=(.93, .76, .2), flasque=(.35, .55, .78), sat=(.93, .76, .2),
         porte=(1.0, .6, .15), corps=(.9, .9, .92), couv=(.82, .83, .86), crem=(1.0, .6, .15), doigt=(1.0, .8, .15),
         patin=(.12, .12, .13), roul=(.7, .7, .72),
         insert=(.85, .62, .2), bleu=(.1, .35, .95), rouge=(.9, .08, .08), metal=(.25, .25, .27))
NOM = {"pince_plaque": "plaque", "pince_socle": "socle", "moteur_2804": "moteur", "support_encodeur": "enc", "adaptateur": "adapt",
       "embase": "embase", "couronne": "couronne", "couronne_bas": "couronne", "couronne_haut": "couronne", "solaire": "solaire", "flasque": "flasque", "porte_sat_pignon": "porte",
       "corps": "corps", "couvercle": "couv", "roulement_623": "roul", "vis_623": "rouge"}
S = 10.0
P = {}
for n, s, c in v.parts(S):
    if n.startswith(("tirant", "vis_sat", "rondelle")): continue
    k = NOM.get(n) or next(kk for kk in ("satellite", "cremaillere", "doigt", "patin") if n.startswith(kk))
    k = {"satellite": "sat", "cremaillere": "crem"}.get(k, k)
    P[n] = (s, k)


def vis(x, y, z, L, ax=(0, 0, -1), d=3.0, tete="chc"):
    """Vis : dessus de la tete en (x,y,z), tige dans la direction ax."""
    a = cq.Vector(*ax); o = cq.Vector(x, y, z)
    if tete == "bombee":           # ISO 7380 : O5,7 x 1,65
        hd = cq.Workplane("XY").add(cq.Solid.makeCylinder(2.85, 1.65, o, a)).faces(">Z" if ax[2] < 0 else "<Z").fillet(1.0).val()
        t = cq.Solid.makeCylinder(d / 2, L, o + a * 1.65, a)
    elif tete == "fraisee":
        D = 2 * d; h = (D - d) / 2
        hd = cq.Solid.makeCone(D / 2, d / 2, h, o, a)
        t = cq.Solid.makeCylinder(d / 2, L, o, a)
    else:
        D, hh = (5.5, 3.0) if d >= 3 else (3.8, 2.0)
        hd = cq.Solid.makeCylinder(D / 2, hh, o, a)
        t = cq.Solid.makeCylinder(d / 2, L, o + a * hh, a)
    return cq.Workplane("XY").add(hd.fuse(t))


def insert(x, y, z0, h=5.0):
    return cyl(4.6, z0, h, x, y).cut(cyl(3.0, z0 - 1, h + 2, x, y))


_cache = {}


def mesh(shape, key):
    if key not in _cache:
        sh = shape.combine().val() if shape.solids().size() > 1 else shape.val()
        vv, t = sh.tessellate(0.3, 0.4)
        _cache[key] = (np.array([[q.x, q.y, q.z] for q in vv]), np.array(t))
    return _cache[key]


def actor(V, T, col):
    pts = vtk.vtkPoints(); pts.SetData(numpy_to_vtk(V.astype(np.float64), deep=True))
    cells = np.hstack([np.full((len(T), 1), 3), T]).astype(np.int64).ravel()
    ca = vtk.vtkCellArray(); ca.SetCells(len(T), numpy_to_vtkIdTypeArray(cells, deep=True))
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(ca)
    nm = vtk.vtkPolyDataNormals(); nm.SetInputData(pd); nm.SetFeatureAngle(35); nm.SplittingOn()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(nm.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*col)
    a.GetProperty().SetSpecular(0.25); a.GetProperty().SetSpecularPower(20)
    return a


def fleche(p0, p1, col=(.1, .1, .1)):
    p0, p1 = np.array(p0, float), np.array(p1, float); u = (p1 - p0) / np.linalg.norm(p1 - p0)
    ln = vtk.vtkLineSource(); ln.SetPoint1(*p0); ln.SetPoint2(*(p1 - u * 3))
    tb = vtk.vtkTubeFilter(); tb.SetInputConnection(ln.GetOutputPort()); tb.SetRadius(0.45); tb.SetNumberOfSides(10)
    cn = vtk.vtkConeSource(); cn.SetCenter(*(p1 - u * 1.5)); cn.SetDirection(*u); cn.SetHeight(3.5); cn.SetRadius(1.5); cn.SetResolution(14)
    out = []
    for src in (tb, cn):
        m = vtk.vtkPolyDataMapper(); m.SetInputConnection(src.GetOutputPort())
        a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*col); out.append(a)
    return out


def etiquette(txt, pos, col):
    t = vtk.vtkBillboardTextActor3D(); t.SetInput(txt); t.SetPosition(*pos)
    p = t.GetTextProperty(); p.SetFontSize(25); p.SetBold(True); p.SetColor(*col)
    p.SetBackgroundColor(1, 1, 1); p.SetBackgroundOpacity(0.85); p.SetFrame(True); p.SetFrameColor(*col); p.SetFrameWidth(2)
    p.SetJustificationToCentered(); p.SetVerticalJustificationToCentered()
    return t


def rendu(items, fleches, labels, fname, zl, az=-128, el=20):
    r = vtk.vtkRenderer(); r.SetBackground(1, 1, 1)
    for key, shape, col, dz in items:
        V, T = mesh(shape, key); r.AddActor(actor(V + np.array((0, 0, dz)), T, C[col] if isinstance(col, str) else col))
    for f in fleches:
        for a in fleche(*f): r.AddActor(a)
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(r); rw.SetSize(1300, 1100); rw.SetMultiSamples(8)
    cam = r.GetActiveCamera(); cam.ParallelProjectionOn()
    e, a = math.radians(el), math.radians(az); zc = (zl[0] + zl[1]) / 2
    cam.SetFocalPoint(0, 0, zc)
    cam.SetPosition(600 * math.cos(e) * math.cos(a), 600 * math.cos(e) * math.sin(a), zc + 600 * math.sin(e))
    cam.SetViewUp(0, 0, 1); cam.SetParallelScale((zl[1] - zl[0]) / 2 * 1.02); r.ResetCameraClippingRange()
    vd = np.array([math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)])
    for txt, pos, col in labels:   # avance vers la camera : meme place a l'ecran, jamais cachee
        r.AddActor(etiquette(txt, np.array(pos) + 200 * vd, C[col]))
    r.ResetCameraClippingRange()
    rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update()
    pw = vtk.vtkPNGWriter(); pw.SetFileName(fname); pw.SetInputConnection(w.GetOutputPort()); pw.Write()
    return fname


def pieces(noms, dz=0.0, dzs=None):
    dzs = dzs or {}
    return [(n, P[n][0], P[n][1], dzs.get(n, dz)) for n in noms]


ZS, ZG, ZL, ZF = v.ZS, v.ZG, v.ZL, v.ZF
pw = v.pw
FORK = polar(g1.R_FORK, 4, 0)
SAT = polar(gb.center_dist(pw), pw.n_planets)
ROT = polar(v.mo.rotor_bc / 2, v.mo.rotor_n, 45)
BAS = ["pince_plaque", "pince_socle", "moteur_2804", "support_encodeur"]
vues = []

# 1 : inserts de l'embase + embase sur le socle
E = 30.0
it = pieces(BAS + ["adaptateur"]) + pieces(["embase"], E)
it += [(f"ins_s{i}", insert(x, y, ZS - 5.0), "insert", 0) for i, (x, y) in enumerate(FORK)]
it += [(f"ins_e{i}", insert(x, y, ZG - 5.0), "insert", E + 14) for i, (x, y) in enumerate(v.TIES)]
it += [(f"v_e{i}", vis(x, y, ZG - 0.35, 8, tete="bombee"), "bleu", E + 32) for i, (x, y) in enumerate(FORK)]
fl = [((x, y, ZG - 3 + E + 20), (x, y, ZG - 3 + E + 2)) for x, y in FORK[:2]] + \
     [((x, y, ZG + E + 8), (x, y, ZG + E + 1)) for x, y in v.TIES[:1]] + [((FORK[0][0], FORK[0][1], ZS + E - 3), (FORK[0][0], FORK[0][1], ZS + 2))]
lb = [("4 inserts M3 à chaud\n(trous Ø4 de l'embase)", (-62, 0, ZG + E + 22), "insert"),
      ("4x M3x8 tête bombée", (30, 30, ZG + E + 46), "bleu"),
      ("inserts du socle\n(déjà posés en v1)", (40, -26, ZS - 8), "insert")]
vues.append(("1. Inserts de l'embase, puis embase → socle", rendu(it, fl, lb, "/tmp/v2_1.png", (0, 130)),
             "• Poser les 4 inserts M3 à chaud dans l'embase (côté dessus, à fleur).\n"
             "• Visser l'embase sur le socle : 4× M3×8 tête bombée (têtes noyées)\n  dans les inserts de la v1."))

# 2 : adaptateur moteur + cage des satellites
A, F = 24.0, -16.0
it = pieces(BAS) + pieces(["adaptateur"], A) + pieces(["flasque"], A + F) + pieces(["solaire"], A) + pieces(["satellite_0", "satellite_1", "satellite_2"], A) + \
     pieces(["porte_sat_pignon"], A + 18)
z0 = g1.Z_ROTOR + 0.5
it += [(f"v_a{i}", vis(x, y, z0 + 3.0, 5, d=2.5), "metal", A + 14) for i, (x, y) in enumerate(ROT)]
zf = ZG + pw.gap
it += [(f"v_s{i}", vis(x, y, ZG + 0.1 - 1.65, 16, ax=(0, 0, 1), tete="bombee"), "rouge", A + F - 18) for i, (x, y) in enumerate(SAT)]
it += [(f"r_s{i}", cyl(7.0, ZG + 0.1, 0.5, x, y).cut(cyl(3.2, ZG - 1, 3, x, y)), "roul", A + F - 9) for i, (x, y) in enumerate(SAT)]
zr = ZG + pw.gap + pw.plate_t + pw.boss_h + pw.face
it += [(f"r_c{i}", cyl(7.0, zr, 0.5, x, y).cut(cyl(3.2, zr - 1, 3, x, y)), "roul", A + 9) for i, (x, y) in enumerate(SAT)]
fl = [((ROT[0][0], ROT[0][1], z0 + 3 + A + 8), (ROT[0][0], ROT[0][1], z0 + 3 + A + 1)),
      ((SAT[0][0], SAT[0][1], zf + A + F - 12), (SAT[0][0], SAT[0][1], zf + A + F - 1))]
lb = [("4x M2,5x5 dans le rotor\n(vis du moteur)", (34, -30, z0 + A + 20), "metal"),
      ("3x M3x16 tête bombée + rondelle\nvissées dans le porte-satellites", (-58, 10, zf + A + F - 30), "rouge"),
      ("porte-satellites + pignon", (36, 30, 96 + A), "porte"),
      ("solaire à chevrons\n(sur l'hexagone de l'adaptateur)", (-46, -24, ZG + A + 14), "solaire"),
      ("3 rondelles M3 sur les satellites", (40, -20, zr + A + 16), "metal")]
vues.append(("2. Adaptateur sur le 2804, cage des satellites", rendu(it, fl, lb, "/tmp/v2_2.png", (0, 150)),
             "• Adaptateur : 4× M2,5×5 dans le rotor du 2804. Le solaire s'enfile sur son hexagone.\n"
             "• Satellites (2× 623ZZ chacun) entre flasque et porte-satellites :\n  3× M3×16 tête bombée + rondelle M3 par-dessous, taraudées dans le plastique.\n• 1 rondelle M3 (Ø7 × 0,5) sur chaque satellite, sous le porte-satellites."))

# 3 : tirants + vis du pignon
T = 34.0
it = pieces(BAS + ["adaptateur", "embase", "couronne_bas", "couronne_haut", "solaire", "flasque", "satellite_0", "satellite_1", "satellite_2",
                   "porte_sat_pignon", "corps", "cremaillere_A", "cremaillere_B", "couvercle", "roulement_623"])
it += [(f"ins_e{i}", insert(x, y, ZG - 5.0), "insert", 0) for i, (x, y) in enumerate(v.TIES)]
it += [(f"v_t{i}", vis(x, y, ZL + v.LID - 0.35, 40, tete="bombee"), "bleu", T) for i, (x, y) in enumerate(v.TIES)]
it += [("v_p", vis(0, 0, ZL + 7.5, 16), "rouge", T)]
fl = [((x, y, ZL + v.LID + T - 6), (x, y, ZL + v.LID + 1)) for x, y in v.TIES[2:]] + [((0, 0, ZL + T - 10), (0, 0, ZL + 9))]
lb = [("4x M3x40 tête bombée (tirants)\njusque dans les inserts de l'embase", (-46, -34, ZL + T + 10), "bleu"),
      ("1x M3x16 CHC a travers le 623\nvissée dans le pignon", (34, 34, ZL + T + 24), "rouge")]
vues.append(("3. Tirants et vis du pignon", rendu(it, fl, lb, "/tmp/v2_3.png", (0, 150)),
             "• 4× M3×40 tête bombée par le dessus (têtes noyées) : couvercle → corps → couronne → inserts de l'embase.\n"
             "• Serrer en croix, petit à petit. Vis du pignon : juste au contact."))

# 4 : doigts + patins
D = 26.0
it = pieces(BAS + ["adaptateur", "embase", "couronne_bas", "couronne_haut", "corps", "cremaillere_A", "cremaillere_B", "couvercle", "roulement_623", "vis_623"])
it += pieces(["doigt_A", "doigt_B"], D) + pieces(["patin_A", "patin_B"], D)
it += [(f"t{i}", vis(x, y, ZL + v.LID - 0.35, 40, tete="bombee"), "bleu", 0) for i, (x, y) in enumerate(v.TIES)]
yc = (v.Y_IN + 0.9 + v.Y_OUT) / 2
for sgn in (1, -1):
    for dx in (3.5, 10.5):
        x = -S + v.X_TOW[0] + dx
        it.append((f"v_d{sgn}{dx}", vis(sgn * x, sgn * yc, ZF + 5.0, 12), "rouge", D + 22))
    pz = v.Z_PAD0 + v.g.pad_h / 2
    for dz in g1.Z_VIS_PATIN:
        it.append((f"v_m{sgn}{dz}", vis(sgn * (-S + 12), 0, pz + dz, 8, ax=(-sgn, 0, 0), d=2.0), "bleu", D))
        xa, xb = sorted((sgn * (-S - v.g.pad_t), sgn * (-S - v.g.pad_t - 3.0)))
        it.append((f"i_m{sgn}{dz}", cq.Workplane("YZ").workplane(offset=xa).center(0, pz + dz).circle(1.6).extrude(xb - xa)
                   .cut(cq.Workplane("YZ").workplane(offset=xa - 1).center(0, pz + dz).circle(1.0).extrude(xb - xa + 2)), "insert", D))
x0 = -S + v.X_TOW[0] + 3.5
fl = [((x0, yc, ZF + 5 + D + 14), (x0, yc, ZF + 5 + D + 1)), ((S - 12 + 10 + 2, 0, v.Z_PAD0 + 2.5 + D), (S - 12 + 2, 0, v.Z_PAD0 + 2.5 + D))]
lb = [("2x M3x12 par doigt\ntaraudées dans la tour\nde la crémaillère", (-44, 40, ZF + D + 40), "rouge"),
      ("2x M2x8 par patin\ndans 2 inserts M2", (40, -10, v.Z_PAD0 + D + 46), "bleu")]
vues.append(("4. Doigts et patins", rendu(it, fl, lb, "/tmp/v2_4.png", (0, 185)),
             "• Doigt sur la tour de la crémaillère : 2× M3×12 par le dessus du pied.\n"
             "• Patins TPU : 2× M2×8 chacun, dans 2 inserts M2 posés à chaud côté patin."))

fig = plt.figure(figsize=(24, 21), dpi=80)
fig.suptitle("Pince v2 à crémaillères : où mettre les inserts et les vis", fontsize=22, fontweight="bold", y=0.985)
fig.text(0.5, 0.958, "laiton = insert M3     bleu = vis dans un insert     rouge = vis directement dans le plastique     gris foncé = vis dans le moteur",
         ha="center", fontsize=14)
for i, (t, f, n) in enumerate(vues):
    ax = fig.add_subplot(2, 2, i + 1); ax.imshow(mpimg.imread(f)); ax.set_axis_off()
    ax.set_title(t, fontsize=17, fontweight="bold", loc="left")
    ax.text(0.0, -0.01, n, transform=ax.transAxes, fontsize=13.5, va="top")
plt.subplots_adjust(left=0.02, right=0.98, top=0.935, bottom=0.06, wspace=0.04, hspace=0.16)
out = os.path.join(ICI, "..", "img", "pince_v2_vis_inserts.png")
fig.savefig(out, dpi=80)
print(os.path.abspath(out))
