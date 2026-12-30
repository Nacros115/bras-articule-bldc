import sys, math, numpy as np, trimesh, vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.image as mpimg
R = "/home/claude/bras-articule-bldc/"
def load(f, rot=None):
    m = trimesh.load(R + f)
    if rot is not None: m.apply_transform(trimesh.transformations.rotation_matrix(rot, [1, 0, 0]))
    m.apply_translation(-np.array([m.bounds[:, 0].mean(), m.bounds[:, 1].mean(), m.bounds[0, 2]])); return m
def actor(m, col):
    pts = vtk.vtkPoints(); pts.SetData(numpy_to_vtk(m.vertices.astype(float), deep=True))
    ca = vtk.vtkCellArray(); ca.SetCells(len(m.faces), numpy_to_vtkIdTypeArray(np.hstack([np.full((len(m.faces), 1), 3), m.faces]).astype(np.int64).ravel(), deep=True))
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(ca)
    nm = vtk.vtkPolyDataNormals(); nm.SetInputData(pd); nm.SetFeatureAngle(35)
    mp = vtk.vtkPolyDataMapper(); mp.SetInputConnection(nm.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(mp); a.GetProperty().SetColor(*col); a.GetProperty().SetSpecular(.2); return a
def rendu(m, col, fn):
    r = vtk.vtkRenderer(); r.SetBackground(1, 1, 1); r.AddActor(actor(m, col))
    L = max(m.extents[:2]) * 0.8 + 10
    pl = vtk.vtkCubeSource(); pl.SetBounds(-L, L, -L, L, -1.2, 0)
    mp = vtk.vtkPolyDataMapper(); mp.SetInputConnection(pl.GetOutputPort()); a = vtk.vtkActor(); a.SetMapper(mp); a.GetProperty().SetColor(.55, .58, .62); r.AddActor(a)
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(r); rw.SetSize(700, 600); rw.SetMultiSamples(8)
    c = r.GetActiveCamera(); e, az = math.radians(28), math.radians(-60)
    c.SetFocalPoint(0, 0, m.extents[2] / 3); c.SetPosition(400 * math.cos(e) * math.cos(az), 400 * math.cos(e) * math.sin(az), 400 * math.sin(e)); c.SetViewUp(0, 0, 1)
    r.ResetCamera(); c.Zoom(1.25); r.ResetCameraClippingRange(); rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update(); p = vtk.vtkPNGWriter(); p.SetFileName(fn); p.SetInputConnection(w.GetOutputPort()); p.Write(); return fn
P = [("Doigt v2 (pince_v2_doigt_x2)", load("experimental/amelioration_1/stl/pince_v2_doigt_x2.stl"), (1, .8, .15),
      "Tel qu'exporté : grand côté plat sur le plateau,\ncadre de la carte sur le côté. SANS support."),
     ("Doigt v1 (pince_doigt_x2)", load("cad/out/stl/pince_doigt_x2.stl", math.pi / 2), (.3, .6, .45),
      "Pivoter de 90° autour de X : côté y = −11 au plateau.\nSupports « depuis le plateau » sous la zone des pivots."),
     ("Patin TPU (patin_TPU_x2_a_reimprimer)", load("cad/out/stl/pince_patin_TPU_x2.stl"), (.2, .2, .22),
      "Tel qu'exporté : debout sur son petit côté du bas,\nfente ouverte en haut. Bordure (brim) 5 mm."),
     ("Crémaillère v2 (pince_v2_cremaillere_x2)", load("experimental/amelioration_1/stl/pince_v2_cremaillere_x2.stl"), (1, .6, .15),
      "Tel qu'exporté : à plat, tour vers le haut.\nSANS support.")]
fig = plt.figure(figsize=(16, 15), dpi=80)
for i, (t, m, col, n) in enumerate(P):
    ax = fig.add_subplot(2, 2, i + 1); ax.imshow(mpimg.imread(rendu(m, col, f"/tmp/orient/o{i}.png"))); ax.set_axis_off()
    ax.set_title(t, fontsize=16, fontweight="bold", loc="left"); ax.text(0, -0.02, n, transform=ax.transAxes, fontsize=14, va="top")
fig.suptitle("Orientation sur le plateau", fontsize=20, fontweight="bold")
fig.text(0.02, 0.01, "Le reste de la pince v2 (embase, adaptateur, porte-satellites, corps, couvercle) : tel qu'exporté, face plate en bas, sans support.", fontsize=14)
plt.subplots_adjust(left=0.01, right=0.99, top=0.93, bottom=0.08, wspace=0.03, hspace=0.18)
fig.savefig(R + "experimental/amelioration_1/img/pince_v2_orientation_impression.png", dpi=80); print("ok")
