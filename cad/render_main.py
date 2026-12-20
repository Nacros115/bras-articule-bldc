src = open("/home/claude/render_montage.py").read().split("p = P()")[0]
exec(src)
import math, vtk, numpy as np
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
import matplotlib.image as mpimg
import gripper as G
from colors import COL as CC
import matplotlib.colors as mc
parts = G.parts()
pins = G.pins(G.theta_default())
cache = {}
def mesh(s, k):
    if k not in cache:
        v, t = s.val().tessellate(0.25, 0.3)
        cache[k] = (np.array([[q.x, q.y, q.z] for q in v]), np.array(t))
    return cache[k]
def actor(V, T, col, op=1.0):
    pts = vtk.vtkPoints(); pts.SetData(numpy_to_vtk(V.astype(np.float64), deep=True))
    cells = np.hstack([np.full((len(T), 1), 3), T]).astype(np.int64).ravel()
    ca = vtk.vtkCellArray(); ca.SetCells(len(T), numpy_to_vtkIdTypeArray(cells, deep=True))
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(ca)
    nm = vtk.vtkPolyDataNormals(); nm.SetInputData(pd); nm.SetFeatureAngle(35); nm.SplittingOn()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(nm.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); p = a.GetProperty(); p.SetColor(*col); p.SetOpacity(op)
    p.SetSpecular(.3); p.SetSpecularPower(25); return a
def rgb(c):
    try: return mc.to_rgb(c)
    except Exception: return (.6, .6, .6)
def render(items, fname, el, az, zl, size=(900, 1000), ortho=True):
    r = vtk.vtkRenderer(); r.SetBackground(1, 1, 1)
    for it in items:
        k, s, c, off = it[:4]; op = it[4] if len(it) > 4 else 1.0
        V, T = mesh(s, k)
        if len(V) == 0 or len(T) == 0: continue
        r.AddActor(actor(V + np.array(off), T, rgb(c), op))
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(r); rw.SetSize(*size); rw.SetMultiSamples(8)
    cam = r.GetActiveCamera(); cam.ParallelProjectionOn()
    e, a = math.radians(el), math.radians(az); zc = (zl[0] + zl[1]) / 2
    cam.SetFocalPoint(0, 0, zc); cam.SetPosition(600*math.cos(e)*math.cos(a), 600*math.cos(e)*math.sin(a), zc + 600*math.sin(e))
    cam.SetViewUp(0, 0, 1) if abs(el) < 85 else cam.SetViewUp(0, 1, 0)
    cam.SetParallelScale((zl[1] - zl[0]) / 2 * 1.02); r.ResetCameraClippingRange(); rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update()
    pw = vtk.vtkPNGWriter(); pw.SetFileName(fname); pw.SetInputConnection(w.GetOutputPort()); pw.Write(); return fname

GHOST = ("socle_pince", "fourche_pince")
items = [(n, s, c, (0, 0, 0), 0.28 if n in GHOST else 1.0) for n, s, c in parts] + [(f"pin{i}", s, "silver", (0, 0, 0)) for i, s in enumerate(pins)]
bb = [s.val().BoundingBox() for _, s, _ in parts]
z0 = min(b.zmin for b in bb); z1 = max(b.zmax for b in bb)
zl = (z0 - 6, z1 + 6)
views = [("3/4 avant", 22, -55), ("Face (ouverture des doigts)", 0, -90), ("Côté", 0, 0), ("3/4 arrière", 22, 125),
         ("Contre-plongée", -30, -40), ("Moteur seul dans le socle (doigts retirés)", 30, -60)]
files = [render(items, f"/tmp/main_{i}.png", el, az, zl) for i, (t, el, az) in enumerate(views[:-1])]
low = [it[:4] + ((0.3 if it[0] == "socle_pince" else 1.0),) for it in items if it[0].startswith(("plaque", "moteur", "support_enc", "socle", "adaptateur", "tige", "chariot"))]
mb = PARTS_MAXZ = max(s.val().BoundingBox().zmax for n, s, c in parts if n.startswith(("socle", "adaptateur", "tige")))
files.append(render(low, "/tmp/main_low.png", 30, -60, (-4, mb + 8)))

# éclaté
order = ["plaque_pince", "moteur_", "support_encodeur", "socle_pince", "adaptateur_tige", "tige_M4", "chariot", "fourche_pince",
         "bielle_", "biellette_basse", "biellette_haute", "doigt_", "patin_", "film_", "carte_capteur"]
dz = {"plaque_pince": -70, "support_encodeur": -50, "moteur_": -20, "socle_pince": 20, "adaptateur_tige": 50, "tige_M4": 70,
      "chariot": 95, "fourche_pince": 125}
def off(n):
    for k, v in dz.items():
        if n.startswith(k): return (0, 0, v)
    sx = -1 if n.endswith("_A") else 1
    if n.startswith("bielle_"): return (sx * 22, 0, 95)
    if n.startswith("biellette_basse"): return (sx * 38, 30, 130)
    if n.startswith("biellette_haute"): return (sx * 38, -30, 130)
    return (sx * 60, 0, 150)
ex = [(n, s, c, off(n)) for n, s, c in parts]
fex = render(ex, "/tmp/main_ex.png", 15, -60, (zl[0] - 80, zl[1] + 160), size=(1000, 1500))

fig = plt.figure(figsize=(27, 17), dpi=85)
fig.suptitle("Pince (main) complète : moteur gimbal 2804 + AS5048A, tige M4, chariot, biellettes en parallélogramme (ouverture 10 mm)",
             fontsize=17, fontweight="bold")
pos = [(0.0, 0.5), (0.2, 0.5), (0.4, 0.5), (0.0, 0.03), (0.2, 0.03), (0.4, 0.03)]
for (t, el, az), f, (x, y) in zip(views, files, pos):
    ax = fig.add_axes([x + 0.005, y, 0.19, 0.42]); ax.text(0.5, -0.02, "socle et fourche en transparence", transform=ax.transAxes, ha="center", fontsize=9, color="#777"); ax.imshow(mpimg.imread(f)); ax.set_axis_off(); ax.set_title(t, fontsize=14, fontweight="bold")
ax = fig.add_axes([0.60, 0.03, 0.17, 0.9]); ax.imshow(mpimg.imread(fex)); ax.set_axis_off(); ax.set_title("Vue éclatée", fontsize=14, fontweight="bold")
leg = [("dimgray", "plaque_pince (sur la bride de J5)"), ("black", "moteur 2804"), ("steelblue", "support_encodeur + biellettes"),
       ("seagreen", "socle, fourche (transparents), doigts"), ("firebrick", "adaptateur rotor → tige"), ("lightgray", "tige M4"),
       ("orange", "chariot (écrou M4 captif)"), ("gold", "bielles, films capteurs"), ("silver", "goupilles Ø3×8")]
tx = fig.add_axes([0.79, 0.03, 0.21, 0.9]); tx.axis("off")
y = 0.98
tx.text(0, y, "Couleurs", fontsize=15, fontweight="bold"); y -= 0.04
for c, t in leg:
    tx.add_patch(plt.Rectangle((0, y - 0.012), 0.05, 0.022, color=rgb(c), transform=tx.transAxes)); tx.text(0.07, y, t, fontsize=11.5, va="center"); y -= 0.035
txt = ("Ordre de montage (de bas en haut)\n\n"
 "1. plaque_pince → bride de J5 (vis fraisées) ;\n    inserts M3 dans la plaque.\n"
 "2. support_encodeur + carte AS5048A\n    (puce vers le haut, sous l'axe du moteur).\n"
 "3. moteur 2804 dans le socle_pince,\n    socle → plaque : 4 × M3×8 tête bouton.\n"
 "4. adaptateur sur le rotor, tige M4\n    vissée dedans (frein-filet fort).\n"
 "5. chariot sur la tige : écrou M4 glissé\n    par le côté.\n"
 "6. fourche sur le socle (flasques = pivots\n    fixes A et B).\n"
 "7. bielles : tenons du chariot (E) →\n    manivelles (F).\n"
 "8. biellettes basses (A–C) et hautes (B–D)\n    + doigts : goupilles Ø3×8 ;\n    Ø3,2 = libre, Ø2,9 = serré.\n"
 "9. patins TPU + films capteurs + cartes.\n\n"
 "Test : tourner le rotor à la main → les deux\ndoigts doivent s'ouvrir/fermer ensemble,\nfaces des patins parallèles, sans point dur.")
tx.text(0, y - 0.02, txt, fontsize=11, va="top", family="DejaVu Sans")
fig.savefig("/home/claude/maj5010/montage_main_complete.png", dpi=85)
for i, f in enumerate(files): pass
print("ok", z0, z1)
