src = open("/home/claude/render_main.py").read().split("GHOST =")[0]
exec(src)
import json, cadquery as cq
from PIL import Image, ImageOps
D = "/home/claude/bras-articule-bldc/cad/out/step/"
H = json.load(open("/tmp/inserts.json"))
parts = [("carter_nema17_42x23", "Carter NEMA 42x23", "J1, J3", 2, "4 dessous (fixation) + 2 en haut (flasque)"),
         ("carter_nema17_42x40", "Carter NEMA 42x40", "J2", 1, "4 dessous + 2 en haut"),
         ("flasque_nema17_42x23_vis_chc", "Flasque NEMA (42x23 / 42x40)", "J1, J2, J3", 3, "6 dessus : tirants du réducteur"),
         ("bride_sortie", "Bride de sortie NEMA", "J1, J2, J3", 3, "4 : fixation de la pièce entraînée"),
         ("carter_moteur_2805_poignet", "Carter moteur poignet", "J4, J5", 2, "6 dessus (tirants) + 4 dessous (fixation)"),
         ("bride_sortie_poignet", "Bride de sortie poignet", "J4, J5", 2, "4 : console / plaque de pince"),
         ("pince_plaque", "Plaque de pince", "pince", 1, "4 : socle du 2804"),
         ("pince_socle", "Socle pince", "pince", 1, "4 : fourche"),
         ("platine_electronique", "Platine électronique", "base", 1, "16 : cartes (FPB-RA6T3, drivers)")]
import math, vtk
def render2(items, fname, el, az, bb, size=(700, 700)):
    r = vtk.vtkRenderer(); r.SetBackground(1, 1, 1)
    for k, sh, c, off, op in items:
        V, T = mesh(sh, k)
        if len(V) == 0: continue
        a = actor(V, T, rgb(c), op)
        if op < 1: a.GetProperty().SetOpacity(op)
        r.AddActor(a)
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(r); rw.SetSize(*size); rw.SetMultiSamples(8)
    cam = r.GetActiveCamera(); cam.ParallelProjectionOn(); e, a_ = math.radians(el), math.radians(az)
    cx, cy, cz = bb.center.x, bb.center.y, bb.center.z
    cam.SetFocalPoint(cx, cy, cz); cam.SetPosition(cx + 800*math.cos(e)*math.cos(a_), cy + 800*math.cos(e)*math.sin(a_), cz + 800*math.sin(e))
    cam.SetViewUp(0, 0, 1); cam.SetParallelScale(max(bb.xlen, bb.ylen, bb.zlen) * 0.62); r.ResetCameraClippingRange(); rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update()
    pw = vtk.vtkPNGWriter(); pw.SetFileName(fname); pw.SetInputConnection(w.GetOutputPort()); pw.Write(); return fname
files = []
for i, (n, t, ax, q, note) in enumerate(parts):
    s = cq.importers.importStep(D + n + ".step")
    items = [(f"p{i}", s, "#b8bcc2", (0, 0, 0), 1.0)]
    for k, (key, c) in enumerate(H[n]):
        d = cq.Vector(key[2], key[3], key[4]); 
        ins = cq.Workplane(cq.Plane(origin=cq.Vector(*c) - d * 7, xDir=(d.y, d.z, d.x) if abs(d.x) < 0.9 else (0, 1, 0), normal=d)).circle(2.2).extrude(14)
        items.append((f"i{i}_{k}", ins, "red", (0, 0, 0), 1.0))
    bb = s.val().BoundingBox()
    el = 35 if n not in ("carter_nema17_42x23", "carter_nema17_42x40", "carter_moteur_2805_poignet") else 25
    f = render2(items, f"/tmp/ins_{i}.png", el, -60, bb)
    files.append(f)
fig = plt.figure(figsize=(24, 17), dpi=80)
fig.suptitle("Où mettre les inserts M3 (L 4 mm, Ø ext. 5 mm, trous Ø4,0) — en rouge", fontsize=22, fontweight="bold")
tot = 0
for i, ((n, t, ax, q, note), f) in enumerate(zip(parts, files)):
    a = fig.add_axes([0.01 + (i % 5) * 0.16, 0.5 - (i // 5) * 0.46, 0.15, 0.36]); a.imshow(mpimg.imread(f)); a.set_axis_off()
    nb = len(H[n]); tot += nb * q
    a.set_title(f"{t}\n{nb} inserts × {q} pièce{'s' if q > 1 else ''} ({ax})", fontsize=13, fontweight="bold")
    a.text(0.5, -0.04, note, transform=a.transAxes, ha="center", va="top", fontsize=11)
tx = fig.add_axes([0.82, 0.05, 0.17, 0.85]); tx.axis("off")
lines = [f"{t} : {len(H[n])} × {q} = {len(H[n]) * q}" for n, t, ax, q, note in parts]
tx.text(0, 1, "TOTAL\n\n" + "\n".join(lines) + f"\n\n= {tot} inserts\n(prévoir un kit de 120)\n\n"
        "PAS d'inserts dans :\nbase, équerre, bras, avant-bras,\nconsole, couronnes, couvercles,\nfourche (vis traversantes\n+ écrous ou têtes noyées).\n\n"
        "Pose : fer ~220 °C (PETG),\nenfoncer droit, finir à plat.\nLongueur max : 5,7 mm\nsous les carters (trous de 6).",
        fontsize=12.5, va="top", family="DejaVu Sans")
fig.savefig("/home/claude/maj5010/inserts_tout_le_projet.png", dpi=80); print("total", tot)
