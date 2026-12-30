"""Pince v2 : ou poser les inserts a chaud (embase : 4 x M3, chaque doigt : 2 x M2).
    python3 render_inserts.py  -> ../img/pince_v2_inserts.png"""
import math, os, numpy as np, vtk, cadquery as cq
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.image as mpimg
import gripper_v2 as v
import gripper as g1
from gears import cyl, polar

ICI = os.path.dirname(os.path.abspath(__file__))
LAITON, ORANGE, JAUNE, VERT = (.85, .62, .2), (.93, .55, .12), (1.0, .8, .15), (.30, .58, .48)


def actor(shape, col, d=(0, 0, 0), op=1.0):
    sh = shape.combine().val() if shape.solids().size() > 1 else shape.val()
    vv, t = sh.tessellate(0.15, 0.3)
    V = np.array([[q.x + d[0], q.y + d[1], q.z + d[2]] for q in vv]); T = np.array(t)
    pts = vtk.vtkPoints(); pts.SetData(numpy_to_vtk(V, deep=True))
    ca = vtk.vtkCellArray(); ca.SetCells(len(T), numpy_to_vtkIdTypeArray(np.hstack([np.full((len(T), 1), 3), T]).astype(np.int64).ravel(), deep=True))
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(ca)
    nm = vtk.vtkPolyDataNormals(); nm.SetInputData(pd); nm.SetFeatureAngle(35)
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(nm.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*col); a.GetProperty().SetSpecular(.3); a.GetProperty().SetOpacity(op)
    return a


def fleche(p0, p1):
    p0, p1 = np.array(p0, float), np.array(p1, float); u = (p1 - p0) / np.linalg.norm(p1 - p0); out = []
    ln = vtk.vtkLineSource(); ln.SetPoint1(*p0); ln.SetPoint2(*(p1 - u * 2.5))
    tb = vtk.vtkTubeFilter(); tb.SetInputConnection(ln.GetOutputPort()); tb.SetRadius(0.35); tb.SetNumberOfSides(10)
    cn = vtk.vtkConeSource(); cn.SetCenter(*(p1 - u * 1.2)); cn.SetDirection(*u); cn.SetHeight(2.8); cn.SetRadius(1.1); cn.SetResolution(14)
    for src in (tb, cn):
        m = vtk.vtkPolyDataMapper(); m.SetInputConnection(src.GetOutputPort()); a = vtk.vtkActor(); a.SetMapper(m)
        a.GetProperty().SetColor(.1, .1, .1); out.append(a)
    return out


def rendu(acteurs, fleches, labels, fn, foc, scale, az, el):
    r = vtk.vtkRenderer(); r.SetBackground(1, 1, 1)
    for a in acteurs: r.AddActor(a)
    for f in fleches:
        for a in fleche(*f): r.AddActor(a)
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(r); rw.SetSize(1100, 950); rw.SetMultiSamples(8)
    c = r.GetActiveCamera(); c.ParallelProjectionOn()
    e, a = math.radians(el), math.radians(az); vd = np.array((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))
    c.SetFocalPoint(*foc); c.SetPosition(*(np.array(foc) + 400 * vd)); c.SetViewUp(0, 0, 1); c.SetParallelScale(scale)
    for txt, pos, col in labels:
        t = vtk.vtkBillboardTextActor3D(); t.SetInput(txt); t.SetPosition(*(np.array(pos) + 200 * vd))
        p = t.GetTextProperty(); p.SetFontSize(24); p.SetBold(True); p.SetColor(*col); p.SetBackgroundColor(1, 1, 1)
        p.SetBackgroundOpacity(0.9); p.SetFrame(True); p.SetFrameColor(*col); p.SetFrameWidth(2)
        p.SetJustificationToCentered(); p.SetVerticalJustificationToCentered(); r.AddActor(t)
    r.ResetCameraClippingRange(); rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update()
    p = vtk.vtkPNGWriter(); p.SetFileName(fn); p.SetInputConnection(w.GetOutputPort()); p.Write(); return fn


def insert(x, y, z0, h, D, d, ax="z"):
    if ax == "z":
        return cyl(D, z0, h, x, y).cut(cyl(d, z0 - 1, h + 2, x, y))
    return (cq.Workplane("YZ").workplane(offset=z0).center(x, y).circle(D / 2).extrude(h)
            .cut(cq.Workplane("YZ").workplane(offset=z0 - 1).center(x, y).circle(d / 2).extrude(h + 2)))


ZS, ZG = v.ZS, v.ZG
vues = []
# 1 : embase
L, M = 5.7, 14.0
ac = [actor(v.base(), ORANGE)]
ac += [actor(insert(x, y, ZG - L, L, 4.6, 3.0), LAITON, (0, 0, M)) for x, y in v.TIES]
fl = [((x, y, ZG + M - 1), (x, y, ZG + 0.5)) for x, y in v.TIES]
lb = [("4 inserts M3 x 5,7 (Ø ext. 4,6)\ndans les trous Ø4,0\npar le DESSUS, à fleur", (-40, -30, ZG + 24), LAITON),
      ("les 4 trous à lamage\n= vis M3x8 vers le socle\n(pas d'insert ici)", (36, 34, ZG + 16), (.35, .35, .38))]
vues.append(("1. Embase : 4 inserts M3", rendu(ac, fl, lb, "/tmp/ins1.png", (0, 0, ZG + 4), 34, -120, 38),
             "• Les 4 trous Ø4 traversants qui sont SOUS les tirants (pas les 4 à lamage).\n"
             "• Insert posé à chaud par la face du dessus (celle où se pose la couronne), à fleur.\n"
             "• Insert M3 longueur 5 à 5,7 mm, Ø ext. 4,5 à 4,6 (type Ruthex M3 x 5,7). Pas plus de 6 mm."))

# 2 : doigt (cote patin)
S = 10.0
xi = -S - v.g.pad_t; pz = v.Z_PAD0 + v.g.pad_h / 2
ac = [actor(v.finger_A(S), JAUNE)]
ac += [actor(insert(0, pz + dz, xi - 3.0, 3.0, 3.2, 2.0, ax="x"), LAITON, (12, 0, 0)) for dz in g1.Z_VIS_PATIN]
fl = [((xi + 10, 0, pz + dz), (xi + 0.6, 0, pz + dz)) for dz in g1.Z_VIS_PATIN]
lb = [("2 inserts M2 x 3 (Ø ext. 3,2)\ndans les trous Ø3,1\ncôté PATIN, à fleur", (xi + 18, -14, pz + 6), LAITON),
      ("fente de la nappe\n(ne pas boucher)", (xi + 12, 16, pz + g1.Z_QUEUE - 6), (.35, .35, .38))]
vues.append(("2. Chaque doigt : 2 inserts M2", rendu(ac, fl, lb, "/tmp/ins2.png", (xi - 3, 0, pz + 2), 30, -25, 18),
             "• Les 2 trous de la face de serrage (là où se visse le patin TPU), en haut et en bas.\n"
             "• Insert M2 longueur 3 mm, Ø ext. 3,2. Pousser doucement : il reste ~1 mm de matière autour.\n"
             "• 2 doigts → 4 inserts M2 en tout."))

fig = plt.figure(figsize=(23, 11.5), dpi=80)
fig.suptitle("Pince v2 : où poser les inserts à chaud (8 en tout : 4 × M3 + 4 × M2)", fontsize=22, fontweight="bold", y=0.985)
for i, (t, f, n) in enumerate(vues):
    ax = fig.add_subplot(1, 2, i + 1); ax.imshow(mpimg.imread(f)); ax.set_axis_off()
    ax.set_title(t, fontsize=18, fontweight="bold", loc="left"); ax.text(0.0, -0.01, n, transform=ax.transAxes, fontsize=14, va="top")
fig.text(0.02, 0.015, "Les inserts du socle (pince v1) sont déjà posés. Toutes les autres vis se vissent directement dans le plastique.",
         fontsize=14)
plt.subplots_adjust(left=0.01, right=0.99, top=0.9, bottom=0.17, wspace=0.03)
out = os.path.join(ICI, "..", "img", "pince_v2_inserts.png"); fig.savefig(out, dpi=80); print(os.path.abspath(out))
