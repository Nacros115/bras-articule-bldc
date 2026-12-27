"""Planches de montage d'un actionneur pas a pas (J3 : pancake 42x23, 2 etages)."""
import sys, math
sys.path.insert(0, ".")
import numpy as np
import cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from mpl_toolkits.mplot3d.art3d import Poly3DCollection
from params import P
import nema17 as n
from gears import cyl

p = P()
M = n.PANCAKE
parts, zc, zo = n.actuator(p, 2, mo=M)
S = {nm: s for nm, s, c in parts}

COL = dict(gray=(.62, .64, .68), dark=(.18, .18, .2), orange=(.95, .55, .12), steel=(.35, .55, .78),
           gold=(.93, .76, .2), red=(.75, .2, .2), brass=(.85, .65, .25), screw=(.3, .3, .32), light=(.82, .83, .86))


def motor_shape():
    T = n.tf(M); zf = -T; zr = zf - M["length"]; s = M["side"]
    m = cq.Workplane("XY").box(s, s, M["length"], centered=(True, True, False)).translate((0, 0, zr)).edges("|Z").chamfer(3)
    m = m.union(cyl(M["pilot_d"], zf, M["pilot_h"])).union(cyl(5.0, zf, M["front_shaft"]))
    conn = cq.Workplane("XY").box(M["conn_out"], M["conn_w"], M["conn_len"], centered=False).translate(
        (-s / 2 - M["conn_out"], -M["conn_w"] / 2, zr))
    return m.union(conn)


def screw(x, y, z, L, axis=(0, 0, -1), head=5.5, hh=3.0):
    """Vis M3 : tete en (x,y,z), tige dans la direction axis."""
    ax = cq.Vector(*axis)
    h = cq.Solid.makeCylinder(head / 2, hh, cq.Vector(x, y, z) - ax * hh, ax)
    t = cq.Solid.makeCylinder(1.5, L, cq.Vector(x, y, z), ax)
    return cq.Workplane("XY").add(h.fuse(t))


def insert(x, y, z0):
    return cyl(4.6, z0, 5.0, x, y)


_cache = {}


def mesh(shape, key):
    if key not in _cache:
        v, t = shape.val().tessellate(0.35, 0.4)
        V = np.array([[q.x, q.y, q.z] for q in v]); _cache[key] = (V, np.array(t))
    return _cache[key]


import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
import matplotlib.image as mpimg


def _actor(V, T, col):
    pts = vtk.vtkPoints(); pts.SetData(numpy_to_vtk(V.astype(np.float64), deep=True))
    cells = np.hstack([np.full((len(T), 1), 3), T]).astype(np.int64).ravel()
    ca = vtk.vtkCellArray(); ca.SetCells(len(T), numpy_to_vtkIdTypeArray(cells, deep=True))
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(ca)
    nm = vtk.vtkPolyDataNormals(); nm.SetInputData(pd); nm.SetFeatureAngle(35); nm.SplittingOn()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(nm.GetOutputPort())
    ac = vtk.vtkActor(); ac.SetMapper(m); ac.GetProperty().SetColor(*col)
    ac.GetProperty().SetSpecular(0.25); ac.GetProperty().SetSpecularPower(20)
    return ac


def _arrow(p0, p1):
    p0, p1 = np.array(p0, float), np.array(p1, float)
    d = p1 - p0; L = np.linalg.norm(d); u = d / L
    ln = vtk.vtkLineSource(); ln.SetPoint1(*p0); ln.SetPoint2(*(p1 - u * 4))
    tb = vtk.vtkTubeFilter(); tb.SetInputConnection(ln.GetOutputPort()); tb.SetRadius(0.8); tb.SetNumberOfSides(12)
    cn = vtk.vtkConeSource(); cn.SetCenter(*(p1 - u * 2)); cn.SetDirection(*u); cn.SetHeight(5); cn.SetRadius(2.2); cn.SetResolution(16)
    out = []
    for src in (tb, cn):
        m = vtk.vtkPolyDataMapper(); m.SetInputConnection(src.GetOutputPort())
        a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(.85, .1, .1); a.GetProperty().LightingOff() if False else None
        out.append(a)
    return out


def render(items, arrows, fname, zl):
    r = vtk.vtkRenderer(); r.SetBackground(1, 1, 1)
    for key, shape, col, off in items:
        V, T = mesh(shape, key)
        r.AddActor(_actor(V + np.array(off), T, col))
    for a in arrows:
        for ac in _arrow(*a):
            r.AddActor(ac)
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(r); rw.SetSize(900, 1000)
    rw.SetMultiSamples(8)
    cam = r.GetActiveCamera(); cam.ParallelProjectionOn()
    el, az = math.radians(18), math.radians(-128)
    zc_ = (zl[0] + zl[1]) / 2
    cam.SetFocalPoint(0, 0, zc_)
    cam.SetPosition(600 * math.cos(el) * math.cos(az), 600 * math.cos(el) * math.sin(az), zc_ + 600 * math.sin(el))
    cam.SetViewUp(0, 0, 1)
    cam.SetParallelScale((zl[1] - zl[0]) / 2 * 1.02)
    r.ResetCameraClippingRange()
    rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update()
    pw = vtk.vtkPNGWriter(); pw.SetFileName(fname); pw.SetInputConnection(w.GetOutputPort()); pw.Write()
    return fname


def panel(fig, idx, title, items, arrows=(), lim=None, notes=""):
    zl = lim or (-80, 90)
    f = render(items, arrows, f"/tmp/panel_{idx}.png", zl)
    ax = fig.add_subplot(2, 3, idx)
    ax.imshow(mpimg.imread(f)); ax.set_axis_off()
    ax.set_title(title, fontsize=15, fontweight="bold", loc="left")
    if notes:
        ax.text(0.0, -0.01, notes, transform=ax.transAxes, fontsize=11.5, va="top")
    return ax


mot = motor_shape()
fl, ca, so = S["flasque_nema17_42x23"], S["carter_nema17_42x23"], S["solaire_nema17_42x23"]
T = n.tf(M)
h = M["hole_sq"] / 2
corners = [(h, h), (-h, h), (-h, -h), (h, -h)]
bolts = [(p.bolt_circle / 2 * math.cos(math.radians(a)), p.bolt_circle / 2 * math.sin(math.radians(a))) for a in range(0, 360, 60)]
ab = [(0, n.AB_R), (0, -n.AB_R)]
mounts = [(p.mount_bc / 2 * math.cos(math.radians(a)), p.mount_bc / 2 * math.sin(math.radians(a))) for a in (45, 135, 225, 315)]

ins_fl = [(f"insf{i}", insert(x, y, -5.0), COL["brass"], (0, 0, 0)) for i, (x, y) in enumerate(bolts)]
ins_ca = [(f"insc{i}", insert(x, y, -T - 5.0), COL["brass"], (0, 0, 0)) for i, (x, y) in enumerate(ab)] + \
         [(f"insm{i}", insert(x, y, -zc), COL["brass"], (0, 0, 0)) for i, (x, y) in enumerate(mounts)]
seat = -T + n.UNDER_HEAD

fig = plt.figure(figsize=(21, 18), dpi=90)
fig.suptitle("Montage d'un actionneur pas à pas (ici J3 : pancake 42×23, réducteur 2 étages)", fontsize=17, fontweight="bold")

# 1 : inserts + moteur sous la flasque
dz = -30
panel(fig, 1, "1. Moteur → flasque (4× M3×8)",
      [("fl", fl, COL["gray"], (0, 0, 0)), ("mot", mot, COL["dark"], (0, 0, dz))] + ins_fl +
      [(f"s1{i}", screw(x, y, seat + 22, 8), COL["screw"], (0, 0, 0)) for i, (x, y) in enumerate(corners)],
      arrows=[((0, 0, dz - 18), (0, 0, -16)), ((h, -h, seat + 30), (h, -h, seat + 8))],
      notes="• Poser d'abord les 6 inserts M3 en haut de la flasque (tirants).\n"
            "• Centrage Ø22 du moteur dans le lamage, 4 vis M3×8 par le dessus.")

# 2 : dans le carter
up = 45
panel(fig, 2, "2. Moteur + flasque dans le carter",
      [("ca", ca, COL["gray"], (0, 0, 0)), ("fl", fl, COL["gray"], (0, 0, up)), ("mot", mot, COL["dark"], (0, 0, up))] + ins_ca,
      arrows=[((-38, 0, up - 15), (-38, 0, -20))], lim=(-80, 110),
      notes="• Inserts : 2 en haut du carter, 4 dessous (fixation structure).\n"
            "• CONNECTEUR DU MOTEUR FACE À LA FENÊTRE (côté −X).")

# 3 : 2 vis flasque -> carter
panel(fig, 3, "3. Flasque → carter (2× M3×12)",
      [("ca", ca, COL["gray"], (0, 0, 0)), ("fl", fl, COL["gray"], (0, 0, 0)), ("mot", mot, COL["dark"], (0, 0, 0))] + ins_ca +
      [(f"s3{i}", screw(x, y, seat + 20, 12), COL["screw"], (0, 0, 0)) for i, (x, y) in enumerate(ab)],
      arrows=[((0, -n.AB_R, seat + 28), (0, -n.AB_R, seat + 6))],
      notes="• Les têtes se logent dans les poches : le dessus reste plat.\n"
            "• Les fils sortent par la fenêtre −X.")

# 4 : solaire + vis sans tete
ang = math.radians(n.SET_ANG)
gx, gy = 30 * math.cos(ang), 30 * math.sin(ang)
grub = screw(gx, gy, n.SET_Z, 6, axis=(-math.cos(ang), -math.sin(ang), 0), head=3.0, hh=0.1)
panel(fig, 4, "4. Solaire sur l'arbre en D + vis sans tête",
      [("ca", ca, COL["gray"], (0, 0, 0)), ("fl", fl, COL["gray"], (0, 0, 0)), ("mot", mot, COL["dark"], (0, 0, 0)),
       ("so", so, COL["orange"], (0, 0, 28)), ("grub", grub, COL["screw"], (0, 0, 0))],
      arrows=[((0, 0, 55), (0, 0, 20)), ((gx + 14, gy + 8, n.SET_Z), (gx + 1, gy, n.SET_Z))],
      notes="• Enfoncer le solaire à fond sur l'arbre.\n"
            "• Tourner l'arbre pour voir la vis par le trou latéral (30°),\n  serrer M3×6 sans tête sur le méplat (clé de 1,5).")

# 5 : reducteur eclate
stack = ["flasque_0", "satellite_0_0", "satellite_0_1", "satellite_0_2", "porte_sat_inter", "flasque_1",
         "satellite_1_0", "satellite_1_1", "satellite_1_2", "porte_sat_sortie", "couronne_2et", "couvercle", "bride_sortie"]
off = {"flasque_0": 8, "satellite_0_0": 16, "satellite_0_1": 16, "satellite_0_2": 16, "porte_sat_inter": 26, "flasque_1": 34,
       "satellite_1_0": 42, "satellite_1_1": 42, "satellite_1_2": 42, "porte_sat_sortie": 56, "couronne_2et": 98,
       "couvercle": 118, "bride_sortie": 134}
cc = {"flasque": COL["steel"], "satellite": COL["gold"], "porte": COL["steel"], "couronne": COL["light"],
      "couvercle": COL["gray"], "bride": COL["red"]}
items5 = [("ca", ca, COL["gray"], (0, 0, 0)), ("fl", fl, COL["gray"], (0, 0, 0)), ("so", so, COL["orange"], (0, 0, 0))]
for k in stack:
    col = next(v for kk, v in cc.items() if k.startswith(kk))
    items5.append((k, S[k], col, (0, 0, off[k])))
panel(fig, 5, "5. Réducteur (inchangé)", items5, lim=(-75, 190),
      notes="• Ordre : flasque, 3 satellites, porte-sat. inter, flasque,\n  3 satellites, porte-sat. sortie, couronne, couvercle, bride.\n"
            "• Graisse PTFE sur les dentures.")

# 6 : assemble + tirants
items6 = [("ca", ca, COL["gray"], (0, 0, 0)), ("fl", fl, COL["gray"], (0, 0, 0))]
for k in ["couronne_2et", "couvercle", "bride_sortie"]:
    col = next(v for kk, v in cc.items() if k.startswith(kk))
    items6.append((k, S[k], col, (0, 0, 0)))
items6 += [(f"t{i}", screw(x, y, 43.0 + 18, 40), COL["screw"], (0, 0, 0)) for i, (x, y) in enumerate(bolts)]
panel(fig, 6, "6. 6 tirants M3 → inserts de la flasque", items6,
      arrows=[((bolts[4][0], bolts[4][1], 75), (bolts[4][0], bolts[4][1], 50))], lim=(-75, 110),
      notes="• Tirants M3×45 (2 étages) / M3×30 (1 étage), têtes noyées. Serrer en croix.\n"
            "• Vérifier que la bride tourne librement à la main.\n"
            "• Fixer le carter sur la structure : 4 vis M3 dans les inserts du dessous.")

plt.subplots_adjust(left=0.02, right=0.98, top=0.94, bottom=0.05, wspace=0.05, hspace=0.22)
out = "../docs/img/montage_actionneur_pas_a_pas.png"
fig.savefig(out, dpi=90)
print(out)
