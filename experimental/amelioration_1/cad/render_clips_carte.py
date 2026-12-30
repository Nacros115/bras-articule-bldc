"""Gros plan : carte adaptatrice du SEN0705 clipsee au dos du doigt (pince v2, meme cadre sur la pince v1).
    python3 render_clips_carte.py  -> ../img/pince_v2_clips_carte.png"""
import math, os, numpy as np, vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
import matplotlib; matplotlib.use("Agg")
import matplotlib.pyplot as plt, matplotlib.image as mpimg
import gripper_v2 as v
import gripper as g1
from gripper import box
ICI = os.path.dirname(os.path.abspath(__file__))
S = 10.0
doigt = v.finger_A(S)
xo = -S - v.g.pad_t - v.T_FIN
pz = v.Z_PAD0 + v.g.pad_h / 2
carte = box(xo - g1.CARTE_CALE - g1.CARTE_EP, xo - g1.CARTE_CALE, -6, 6, pz + g1.Z_CARTE_BAS, pz + g1.Z_CARTE_BAS + 20)


def actor(shape, col, dx=0.0):
    vv, t = shape.val().tessellate(0.15, 0.3)
    V = np.array([[q.x + dx, q.y, q.z] for q in vv]); T = np.array(t)
    pts = vtk.vtkPoints(); pts.SetData(numpy_to_vtk(V, deep=True))
    ca = vtk.vtkCellArray(); ca.SetCells(len(T), numpy_to_vtkIdTypeArray(np.hstack([np.full((len(T), 1), 3), T]).astype(np.int64).ravel(), deep=True))
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(ca)
    nm = vtk.vtkPolyDataNormals(); nm.SetInputData(pd); nm.SetFeatureAngle(35)
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(nm.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*col); a.GetProperty().SetSpecular(.25)
    return a


def rendu(dx, fn):
    r = vtk.vtkRenderer(); r.SetBackground(1, 1, 1)
    r.AddActor(actor(doigt, (1.0, .8, .15))); r.AddActor(actor(carte, (.1, .45, .2), dx))
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(r); rw.SetSize(900, 900); rw.SetMultiSamples(8)
    c = r.GetActiveCamera(); c.ParallelProjectionOn()
    e, a = math.radians(22), math.radians(200)
    f = np.array((xo - 5, 0, pz + 4)); c.SetFocalPoint(*f)
    c.SetPosition(*(f + 300 * np.array((math.cos(e) * math.cos(a), math.cos(e) * math.sin(a), math.sin(e)))))
    c.SetViewUp(0, 0, 1); c.SetParallelScale(21); r.ResetCameraClippingRange(); rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update()
    p = vtk.vtkPNGWriter(); p.SetFileName(fn); p.SetInputConnection(w.GetOutputPort()); p.Write(); return fn


fig, ax = plt.subplots(1, 2, figsize=(16, 8.6), dpi=80)
for k, (dx, t) in enumerate(((-12.0, "1. Brancher la nappe, engager le bas sous les lèvres"), (0.0, "2. Pousser le haut : les 2 clips se referment"))):
    ax[k].imshow(mpimg.imread(rendu(dx, f"/tmp/clip{k}.png"))); ax[k].set_axis_off(); ax[k].set_title(t, fontsize=16, fontweight="bold", loc="left")
fig.suptitle("Carte du capteur tactile clipsée au dos du doigt (sans vis ni colle)", fontsize=19, fontweight="bold")
fig.text(0.02, 0.02, f"• Carte {g1.CARTE_EP:.1f} mm d'épaisseur prévue (à mesurer : CARTE_EP dans cad/gripper.py).  "
         "• Pour l'enlever : écarter les 2 clips du haut avec un petit tournevis.\n• Puce et connecteur tournés vers le doigt ; la nappe arrive par le bas.  "
         "• Les clips plient dans le plan des couches (doigt imprimé couché) : ils ne cassent pas au délaminage.", fontsize=13)
plt.subplots_adjust(left=0.01, right=0.99, top=0.88, bottom=0.1, wspace=0.02)
out = os.path.join(ICI, "..", "img", "pince_v2_clips_carte.png"); fig.savefig(out, dpi=80); print(os.path.abspath(out))
