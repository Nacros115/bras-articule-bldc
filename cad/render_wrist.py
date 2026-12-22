import sys, math
sys.path.insert(0, "/home/claude/bras-articule-bldc/cad")
import numpy as np, vtk
from params import P
import arm, gripper as G
exec(open('/home/claude/render_montage.py').read().split('import vtk\n')[1].split('def render(')[0])
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.image as mpimg, matplotlib.colors as mc
p = P(); locs = arm.placements(p); st = arm.structure(p); gl = arm.gripper_location(p)
cache = {}
def mesh2(key, shape):
    if key not in cache:
        v, t = shape.tessellate(0.3, 0.4); cache[key] = (np.array([[q.x, q.y, q.z] for q in v]), np.array(t))
    return cache[key]
SKIP = ("satellite", "porte_sat", "flasque_porte", "solaire", "support_enc", "porte_aimant", "carte_as", "adaptateur", "moteur")
items = {}   # groupe -> liste (key, shape, couleur)
fa = st["avant_bras"].val(); fb = fa.BoundingBox()
import cadquery as cq
fa_top = cq.Workplane("XY").add(fa).intersect(cq.Workplane("XY").box(400, 400, 70).translate((0, 0, fb.zmax - 35))).val()
items["avant_bras"] = [("avant_bras", fa_top, "seagreen")]
for j, g in ((3, "J4"), (4, "J5")):
    L = []
    for nm, s, c in arm.actuator_dims(p, j)[0]:
        if nm.startswith(SKIP): continue
        col = "mediumpurple" if nm.startswith("carter") else "darkorange" if nm.startswith("couronne") else "silver" if nm.startswith("couvercle") else "dimgray"
        L.append((f"{g}_{nm}", s.val().moved(locs[j]), col))
    items[g] = L
items["console"] = [("console", st["console_poignet"].val(), "seagreen")]
th = G.theta_default()
items["pince"] = [(f"p_{nm}", s.val().moved(gl), c) for nm, s, c in G.parts()] + [(f"pin{i}", s.val().moved(gl), "silver") for i, s in enumerate(G.pins(th))]
allsh = [s for L in items.values() for _, s, _ in L if not _.startswith("avant")]
bbs = [s.BoundingBox() for s in allsh]
cx = (min(b.xmin for b in bbs) + max(b.xmax for b in bbs)) / 2; cy = (min(b.ymin for b in bbs) + max(b.ymax for b in bbs)) / 2
cz = (min(b.zmin for b in bbs) + max(b.zmax for b in bbs)) / 2
span = max(max(b.zmax for b in bbs) - min(b.zmin for b in bbs), max(b.ymax for b in bbs) - min(b.ymin for b in bbs)) / 2 * 1.15
def rgb(c): return mc.to_rgb(c)
def render(groups, fname, el, az, hl=None, size=(1400, 1600), scale=None, shift=None):
    r = vtk.vtkRenderer(); r.SetBackground(1, 1, 1)
    for g in groups:
        for k, s, c in items[g]:
            V, T = mesh2(k, s)
            if shift and g in shift: V = V + np.array(shift[g])
            col = rgb(c) if (hl is None or g in hl) else (.82, .83, .85)
            if hl is not None and g in hl and k.startswith(("J4", "J5")) is False and g != "pince": col = rgb("crimson") if c == "seagreen" else rgb(c)
            r.AddActor(_actor(V, T, col))
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(r); rw.SetSize(*size); rw.SetMultiSamples(8)
    cam = r.GetActiveCamera(); cam.ParallelProjectionOn(); e, a = math.radians(el), math.radians(az)
    cam.SetFocalPoint(cx, cy, cz); cam.SetPosition(cx + 1000*math.cos(e)*math.cos(a), cy + 1000*math.cos(e)*math.sin(a), cz + 1000*math.sin(e))
    cam.SetViewUp(0, 0, 1); cam.SetParallelScale(scale or span); r.ResetCameraClippingRange(); rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update()
    pw = vtk.vtkPNGWriter(); pw.SetFileName(fname); pw.SetInputConnection(w.GetOutputPort()); pw.Write()
    from PIL import Image, ImageOps
    im = Image.open(fname).convert("RGB"); bb = ImageOps.invert(im).getbbox()
    if bb: im.crop((max(0, bb[0]-25), max(0, bb[1]-25), min(im.width, bb[2]+25), min(im.height, bb[3]+25))).save(fname)
    return fname
ALL = ["avant_bras", "J4", "console", "J5", "pince"]
views = [("3/4 avant", 20, -50), ("Face", 0, -90), ("Côté (axe de J4)", 0, 0), ("3/4 arrière", 25, 130), ("Dessus", 80, -90), ("Contre-plongée", -30, -60)]
F = [render(ALL, f"/tmp/w_{i}.png", el, az) for i, (_, el, az) in enumerate(views)]
# étapes : pièces ajoutées en couleur, déjà montées en gris, nouvelle pièce décalée (éclaté)
steps = [("① J4 sur l'avant-bras", ["avant_bras", "J4"], ["J4"], {"J4": (0, 35, 0)}),
         ("② Console sur la bride de J4", ["avant_bras", "J4", "console"], ["console"], {"console": (0, 30, 0)}),
         ("③ J5 debout sur la console", ["avant_bras", "J4", "console", "J5"], ["J5"], {"J5": (0, 0, 40)}),
         ("④ Pince sur la bride de J5", ALL, ["pince"], {"pince": (0, 0, 45)})]
S = [render(g, f"/tmp/ws_{i}.png", 20, -50, hl=h, shift=sh, scale=span * 1.25) for i, (_, g, h, sh) in enumerate(steps)]
fig = plt.figure(figsize=(30, 22), dpi=80)
fig.suptitle("Poignet (J4 + J5) + pince : assemblage complet", fontsize=24, fontweight="bold")
fig.text(0.24, 0.93, "VUES DU POIGNET + PINCE MONTÉS", ha="center", fontsize=17, fontweight="bold")
fig.text(0.62, 0.93, "ÉTAPES DE MONTAGE (pièce ajoutée en couleur, décalée)", ha="center", fontsize=17, fontweight="bold", color="crimson")
for i, ((t, _, _), f) in enumerate(zip(views, F)):
    ax = fig.add_axes([0.005 + (i % 3) * 0.16, 0.48 - (i // 3) * 0.45, 0.155, 0.42]); ax.imshow(mpimg.imread(f)); ax.set_axis_off(); ax.set_title(t, fontsize=15, fontweight="bold")
for i, ((t, _, _, _), f) in enumerate(zip(steps, S)):
    ax = fig.add_axes([0.49 + (i % 2) * 0.13, 0.5 - (i // 2) * 0.46, 0.125, 0.4]); ax.imshow(mpimg.imread(f)); ax.set_axis_off(); ax.set_title(t, fontsize=15, fontweight="bold", color="crimson")
tx = fig.add_axes([0.765, 0.03, 0.23, 0.9]); tx.axis("off")
leg = [("mediumpurple", "carters moteur 2805 (J4, J5)"), ("darkorange", "couronnes (J4 : 2 étages, J5 : 1)"), ("silver", "couvercles (roulement 6805)"),
       ("dimgray", "brides de sortie / plaque pince"), ("seagreen", "avant-bras, console, socle pince")]
for i, (c, t) in enumerate(leg):
    tx.add_patch(plt.Rectangle((0, 0.97 - i * 0.035), 0.06, 0.022, color=rgb(c), transform=tx.transAxes)); tx.text(0.09, 0.98 - i * 0.035, t, fontsize=13.5, va="center")
tx.text(0, 0.78,
 "ÉTAPES\n\n"
 "① J4 (tangage) : monter l'actionneur complet\n"
 "   (2805 + réducteur 2 étages, tirants M3×45).\n"
 "   Son carter se visse sur l'avant-bras\n"
 "   (4 × M3 dans les inserts du carter),\n"
 "   axe horizontal, câbles côté −X.\n\n"
 "② Console du poignet : vissée sur la BRIDE\n"
 "   de sortie de J4 (4 × M3, têtes noyées).\n"
 "   C'est elle qui pivote avec J4.\n\n"
 "③ J5 (rotation) : actionneur 1 étage\n"
 "   (tirants M3×30), carter posé DEBOUT sur\n"
 "   l'étagère de la console, 4 × M3 par dessous.\n\n"
 "④ Pince : la plaque_pince se visse sur la\n"
 "   bride de J5 (vis fraisées), puis socle +\n"
 "   2804 + mécanisme (voir montage de la pince).\n\n"
 "CÂBLES : moteur + encodeur de J5 descendent\n"
 "le long de la console, ceux de la pince passent\n"
 "à côté de J5 ; laisser une boucle à J4\n"
 "(débattement −60° … +105°) et à J5.\n\n"
 "TEST : avant de serrer, tourner chaque sortie\n"
 "à la main : aucun point dur, aucun frottement\n"
 "entre la console et le carter de J4.", fontsize=13.5, va="top")
fig.savefig("/home/claude/maj5010/assemblage_poignet_pince.png", dpi=80); print("ok")
