src = open("/home/claude/render_montage.py").read().split("fig = plt.figure")[0]
exec(src)
import math

def render2(items, arrows, fname, zl, el=28, az=-128, size=(900, 900)):
    r = vtk.vtkRenderer(); r.SetBackground(1, 1, 1)
    for key, shape, col, off in items:
        V, Tt = mesh(shape, key); a = _actor(V + np.array(off), Tt, col[:3])
        if len(col) == 4: a.GetProperty().SetOpacity(col[3])
        r.AddActor(a)
    for a in arrows:
        for ac in _arrow(*a): r.AddActor(ac)
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(r); rw.SetSize(*size); rw.SetMultiSamples(8)
    cam = r.GetActiveCamera(); cam.ParallelProjectionOn()
    e, a = math.radians(el), math.radians(az); zc_ = (zl[0] + zl[1]) / 2
    cam.SetFocalPoint(0, 0, zc_); cam.SetPosition(600*math.cos(e)*math.cos(a), 600*math.cos(e)*math.sin(a), zc_+600*math.sin(e))
    cam.SetViewUp(0, 0, 1); cam.SetParallelScale((zl[1]-zl[0])/2*1.02); r.ResetCameraClippingRange(); rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update()
    pw = vtk.vtkPNGWriter(); pw.SetFileName(fname); pw.SetInputConnection(w.GetOutputPort()); pw.Write(); return fname

RED = (.9, .15, .1)
lift = 14
# 1 flasque : 6 inserts au-dessus des trous
ins_up = [(f"if{i}", insert(x, y, -5.0), RED, (0, 0, lift)) for i, (x, y) in enumerate(bolts)]
f1 = render2([("fl", fl, COL["gray"], (0, 0, 0))] + ins_up,
             [((x, y, lift + 4), (x, y, 1.5)) for (x, y) in bolts[:2]], "/tmp/ins1.png", (-30, 40), el=40)
# 2 carter haut : 2 inserts
ins2 = [(f"ic{i}", insert(x, y, -T - 5.0), RED, (0, 0, lift)) for i, (x, y) in enumerate(ab)]
f2 = render2([("ca", ca, COL["gray"], (0, 0, 0))] + ins2,
             [((x, y, -T + lift + 3), (x, y, -T + 1.5)) for (x, y) in ab], "/tmp/ins2.png", (-zc - 5, 15), el=40)
# 3 carter dessous : 4 inserts (vue de dessous)
ins3 = [(f"im{i}", insert(x, y, -zc), RED, (0, 0, -lift - 5)) for i, (x, y) in enumerate(mounts)]
f3 = render2([("ca", ca, COL["gray"], (0, 0, 0))] + ins3,
             [((x, y, -zc - lift - 8), (x, y, -zc - 1.5)) for (x, y) in mounts[:2]], "/tmp/ins3.png", (-zc - 30, 0), el=-40)

fig = plt.figure(figsize=(21, 9.6), dpi=90)
fig.suptitle("Où mettre les inserts M3 (longueur 4 mm, Ø ext. 5 mm) sur un actionneur NEMA : 12 par actionneur, 36 pour J1 + J2 + J3",
             fontsize=17, fontweight="bold")
data = [(f1, "① Flasque : 6 inserts (face du haut)", "Trous Ø4 × 10 mm sur le cercle de 57 mm.\nIls reçoivent les 6 tirants M3×30 / M3×45\nqui serrent couronnes + couvercle à roulement."),
        (f2, "② Carter, bord du haut : 2 inserts", "Trous Ø4 × 8 mm, à 180° l'un de l'autre.\nIls reçoivent les 2 vis M3×12\nqui fixent le flasque sur le carter."),
        (f3, "③ Carter, dessous : 4 inserts", "Trous Ø4 × 6 mm (vue de dessous).\nIls servent à fixer le carter\nsur la structure (base, équerre…).")]
for i, (f, t, nt) in enumerate(data):
    ax = fig.add_subplot(1, 3, i + 1); ax.imshow(mpimg.imread(f)); ax.set_axis_off()
    ax.set_title(t, fontsize=15, fontweight="bold", loc="left")
    ax.text(0, -0.02, nt, transform=ax.transAxes, fontsize=12.5, va="top")
fig.text(0.5, 0.015, "En rouge : les inserts. Fer à ~220 °C (PETG), enfoncer bien droit sans forcer, affleurer à plat avant refroidissement.",
         ha="center", fontsize=13, color="#a01000")
plt.subplots_adjust(top=0.9, bottom=0.2, wspace=0.03)
fig.savefig("/home/claude/maj5010/inserts_actionneur_nema.png", dpi=90)
print("ok")
