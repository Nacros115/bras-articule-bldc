import sys, math
sys.path.insert(0, "/home/claude/bras-articule-bldc/cad")
import numpy as np, vtk
from params import P, wrist_params
import arm
exec(open('/home/claude/render_montage.py').read().split('import vtk\n')[1].split('def render(')[0])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.image as mpimg
p = P(); locs = arm.placements(p)
def mesh2(shape):
    v, t = shape.tessellate(0.4, 0.5); return np.array([[q.x, q.y, q.z] for q in v]), np.array(t)
RED = (.95, .45, .1); PUR = (.55, .3, .85); GRY = (.75, .76, .78); STR = (.8, .82, .8)
def is_red(nm): return nm.startswith(("couronne", "couvercle", "bride"))
def setup(r, size, foc, el, az, scale, fname):
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(r); rw.SetSize(*size); rw.SetMultiSamples(8)
    cam = r.GetActiveCamera(); cam.ParallelProjectionOn(); el, az = math.radians(el), math.radians(az)
    cam.SetFocalPoint(*foc); cam.SetPosition(foc[0]+1000*math.cos(el)*math.cos(az), foc[1]+1000*math.cos(el)*math.sin(az), foc[2]+1000*math.sin(el))
    cam.SetViewUp(0, 0, 1); cam.SetParallelScale(scale); r.ResetCameraClippingRange(); rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update()
    pw = vtk.vtkPNGWriter(); pw.SetFileName(fname); pw.SetInputConnection(w.GetOutputPort()); pw.Write()
# 1) bras complet
r = vtk.vtkRenderer(); r.SetBackground(1, 1, 1)
for nm, s in arm.structure(p).items():
    V, T = mesh2(s.val()); r.AddActor(_actor(V, T, STR))
cJ4 = None
for j, loc in enumerate(locs):
    for nm, s, c in arm.actuator_dims(p, j)[0]:
        if nm.startswith(("satellite", "porte_sat", "flasque_porte", "solaire", "support_enc", "porte_aimant", "carte_as", "adaptateur")): continue
        sh = s.val().moved(loc)
        col = (RED if is_red(nm) else PUR if nm.startswith("carter") else GRY) if j == 4 else GRY
        V, T = mesh2(sh); r.AddActor(_actor(V, T, col))
        if j == 4 and nm.startswith("couronne"): cJ4 = sh.Center()
setup(r, (1100, 1500), (0, 60, 260), 14, -150, 300, "/tmp/j5_bras.png")
# 2) zoom J4 seul (sans moteur interne), éclaté vertical
pw_ = wrist_params()
parts = arm.actuator_dims(p, 4)[0]
r2 = vtk.vtkRenderer(); r2.SetBackground(1, 1, 1)
for nm, s, c in parts:
    if nm.startswith(("support_enc", "porte_aimant", "carte_as")): continue
    off = 0
    if is_red(nm): off = 35 if nm.startswith("couronne") else 55
    elif nm.startswith(("satellite", "porte_sat", "flasque_porte", "solaire", "adaptateur")): off = 18
    col = RED if is_red(nm) else PUR if nm.startswith("carter") else (.3, .3, .3) if nm.startswith("moteur") else (.4, .6, .9)
    V, T = mesh2(s.val()); V = V + np.array([0, 0, off]); r2.AddActor(_actor(V, T, col))
bb = [s.val().BoundingBox() for _, s, _ in parts]; z0 = min(b.zmin for b in bb); z1 = max(b.zmax for b in bb) + 55
setup(r2, (900, 1300), (0, 0, (z0 + z1) / 2), 18, -55, (z1 - z0) / 2 * 1.05, "/tmp/j5_zoom.png")
fig = plt.figure(figsize=(22, 14), dpi=85)
fig.suptitle("J5 = rotation du poignet : actionneur vertical en haut, réducteur 1 étage", fontsize=20, fontweight="bold")
ax = fig.add_axes([0.0, 0.03, 0.45, 0.9]); ax.imshow(mpimg.imread("/tmp/j5_bras.png")); ax.set_axis_off()
ax.set_title("Sur le bras : J5 debout sur la console, il fait tourner la pince", fontsize=15, fontweight="bold")
ax = fig.add_axes([0.45, 0.03, 0.33, 0.9]); ax.imshow(mpimg.imread("/tmp/j5_zoom.png")); ax.set_axis_off()
ax.set_title("J5 éclaté", fontsize=15, fontweight="bold")
tx = fig.add_axes([0.79, 0.03, 0.2, 0.9]); tx.axis("off")
for i, (c, t) in enumerate([(RED, "couronne 1 étage (≈ 26,5 mm avec couvercle)\n+ couvercle (roulement 6805)\n+ bride de sortie"),
                            (PUR, "carter moteur du poignet\n(même modèle que J4)"),
                            ((.4, .6, .9), "intérieur du réducteur :\nsolaire, 3 satellites,\nporte-satellites"),
                            ((.3, .3, .3), "moteur 2805")]):
    tx.add_patch(plt.Rectangle((0, 0.9 - i * 0.13), 0.12, 0.05, color=c, transform=tx.transAxes))
    tx.text(0.16, 0.925 - i * 0.13, t, fontsize=13, va="center")
tx.text(0, 0.35, "Montage J5 :\n• 2805 vissé dans le carter\n   (4 × M2,5 fraisées)\n• adaptateur rotor 2805\n   + solaire d'entrée\n• réducteur posé dessus\n• 6 tirants M3×30\n\nJ4 (tangage) = même carter,\nmais couronne 2 étages\n(≈ 43 mm : ta pièce).\nLa pince se fixe sur\nla bride de sortie de J5.", fontsize=13, va="top")
fig.savefig("/home/claude/maj5010/j5_rotation_poignet.png", dpi=85); print("ok")
