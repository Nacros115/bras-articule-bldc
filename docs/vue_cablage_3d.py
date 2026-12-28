"""Vue 3D du cablage sur la plaque electronique (socle 240). Sortie : docs/cablage_3D.png
Disposition des connecteurs de la FPB indicative : se reperer a la serigraphie (D9, Pmod2, J3...)."""
import os, sys, math
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "cad"))
import numpy as np
import cadquery as cq
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import support_cartes as SC

W, H = 2200, 1400


def hexc(h):
    h = h.lstrip("#"); return tuple(int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))


R = vtk.vtkRenderer(); R.SetBackground(*hexc("#101215")); R.SetBackground2(*hexc("#1C2129")); R.GradientBackgroundOn()


def acteur_cq(shape, col, spec=0.2, op=1.0):
    v, t = (shape.val() if hasattr(shape, "val") else shape).tessellate(0.2, 0.3)
    V = np.array([[q.x, q.y, q.z] for q in v]); T = np.array(t)
    pts = vtk.vtkPoints(); pts.SetData(numpy_to_vtk(V.astype(np.float64), deep=True))
    ca = vtk.vtkCellArray(); ca.SetCells(len(T), numpy_to_vtkIdTypeArray(np.hstack([np.full((len(T), 1), 3), T]).astype(np.int64).ravel(), deep=True))
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(ca)
    nm = vtk.vtkPolyDataNormals(); nm.SetInputData(pd); nm.SetFeatureAngle(35)
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(nm.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); p = a.GetProperty(); p.SetColor(*hexc(col)); p.SetSpecular(spec); p.SetSpecularPower(25); p.SetOpacity(op)
    R.AddActor(a); return a


def bloc(x0, x1, y0, y1, z0, z1, col, spec=0.2, op=1.0, r=0):
    b = cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))
    if r: b = b.edges("|Z").fillet(r)
    return acteur_cq(b, col, spec, op)


def tube(pts, col, r=0.75):
    P = vtk.vtkPoints()
    for p in pts: P.InsertNextPoint(*p)
    sp = vtk.vtkParametricSpline(); sp.SetPoints(P)
    fn = vtk.vtkParametricFunctionSource(); fn.SetParametricFunction(sp); fn.SetUResolution(120)
    tb = vtk.vtkTubeFilter(); tb.SetInputConnection(fn.GetOutputPort()); tb.SetRadius(r); tb.SetNumberOfSides(14); tb.CappingOn()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(tb.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); a.GetProperty().SetColor(*hexc(col)); a.GetProperty().SetSpecular(0.5); a.GetProperty().SetSpecularPower(40)
    R.AddActor(a)


def fil(a, b, col, h=14, r=0.75):
    """fil souple de a vers b, en arc au-dessus des cartes."""
    a, b = np.array(a, float), np.array(b, float)
    h = h * 0.55
    zt = max(a[2], b[2]) + h
    tube([a, a + [0, 0, h * 0.5], (a + b) / 2 + np.array([0, 0, zt - (a[2] + b[2]) / 2]), b + [0, 0, h * 0.5], b], col, r)


def broche(x, y, z, col="#D4AF37"):
    bloc(x - 0.32, x + 0.32, y - 0.32, y + 0.32, z, z + 6, col, 0.6)


# ------------------------------------------------------------------ socle (coin +X) et plaque
socle = cq.Workplane("XY").box(150, 220, 10, centered=False).translate((-30, -110, -10)).edges("|Z").fillet(6)
acteur_cq(socle, "#22262C", 0.1)
pl = SC.plaque_unique(); bb = pl.val().BoundingBox(); dz = -bb.zmin
acteur_cq(pl.translate((0, 0, dz)), "#D9DEE6", 0.25)
ZP = dz                                  # dessus de la plaque
# carter de J1 (repere)
acteur_cq(cq.Workplane("XY").circle(33.5).circle(30.5).extrude(1.2), "#FF8A1F", 0.5)        # empreinte de J1

# ------------------------------------------------------------------ FPB-RA6T3 + shield CNC
CX, BW, BL = 88.0, SC.BW, SC.BL
zf = ZP + SC.H_FPB; zft = zf + SC.BT
bloc(CX - BW / 2, CX + BW / 2, -BL / 2, BL / 2, zf, zft, "#1E5C8A", 0.3)          # FPB (pcb)
bloc(CX - 5, CX + 5, -BL / 2 + 52, -BL / 2 + 62, zft, zft + 1.4, "#111111", 0.4)   # MCU
bloc(CX - 4, CX + 4, BL / 2 - 6, BL / 2 + 1, zft, zft + 3, "#AEB6C0", 0.6)        # micro-USB
# connecteurs Arduino (femelles) le long des grands cotes, cote -Y de la carte (zone du shield)
YA0, YA1 = -BL / 2 + 3, -BL / 2 + 66
for sx in (-1, 1):
    bloc(CX + sx * (BW / 2 - 4.5) - 1.3, CX + sx * (BW / 2 - 4.5) + 1.3, YA0, YA1, zft, zft + 8.5, "#151515")
# J3 : rangee de trous breakout cote -X (bord de carte), J3-9 et J3-10 equipees
XJ3 = CX - BW / 2 + 1.6
for i in range(32):
    y = -BL / 2 + 2.5 + i * 2.54
    if i in (8, 9): broche(XJ3, y, zft, "#E8C547")
pJ3 = {9: (XJ3, -BL / 2 + 2.5 + 8 * 2.54, zft + 6), 10: (XJ3, -BL / 2 + 2.5 + 9 * 2.54, zft + 6)}
# Pmod2 (coude, 2 x 6) au bout +Y
XP = CX + 8
bloc(XP - 8, XP + 8, BL / 2 - 4, BL / 2 + 4, zft, zft + 5.5, "#151515")
pmod2 = {k: (XP - 6.35 + ((k - 1) % 6) * 2.54, BL / 2 + 4, zft + 4.2) for k in (1, 4, 7, 9)}
pmod2 = {1: (XP - 6.35, BL / 2 + 4, zft + 4.2), 4: (XP - 6.35 + 3 * 2.54, BL / 2 + 4, zft + 4.2), 7: (XP - 6.35, BL / 2 + 4, zft + 1.6)}
# SDA / SCL : en bout du connecteur Arduino numerique (cote +X), depassent du shield
ZS = zft + 11.0                                      # dessous du shield
bloc(CX + BW / 2 - 6, CX + BW / 2 - 3, YA1 + 0.5, YA1 + 6, zft, zft + 8.5, "#151515")
pSDA, pSCL = (CX + BW / 2 - 4.5, YA1 + 2, zft + 9), (CX + BW / 2 - 4.5, YA1 + 4.5, zft + 9)
# shield CNC V3 (rouge) + 3 TMC2209 + bornier 12 V
SY0, SY1 = -BL / 2 + 1, -BL / 2 + 69.6
bloc(CX - BW / 2 - 0.2, CX + BW / 2 + 0.2, SY0, SY1, ZS, ZS + 1.6, "#B3202A", 0.3)
for i in range(3):
    y = SY0 + 12 + i * 18
    bloc(CX - 8, CX + 8, y - 7.5, y + 7.5, ZS + 1.6 + 9, ZS + 1.6 + 10.6, "#1D5E3A", 0.3)              # module
    bloc(CX - 5.5, CX + 5.5, y - 5.5, y + 5.5, ZS + 12.2, ZS + 19, "#7F8894", 0.7)                       # dissipateur
    for k in range(4): broche(CX + BW / 2 - 4, y - 3.8 + k * 2.54, ZS + 1.6, "#E8C547")                  # sortie moteur
bloc(CX - BW / 2 + 1, CX - BW / 2 + 11, SY0 + 1, SY0 + 9, ZS + 1.6, ZS + 11, "#2F7BD8", 0.3)           # bornier 12 V
# connecteurs du shield utilises : X-lim, Y-lim (D9, D10), Z-lim (D11), SpnEn (D12), Hold (A1), Resume (A2)
xe = CX - BW / 2 + 4
heads = {"D9": (xe, SY1 - 6, ZS + 7.6), "D10": (xe, SY1 - 8.5, ZS + 7.6), "D11": (xe, SY1 - 11, ZS + 7.6), "D12": (xe, SY1 - 13.5, ZS + 7.6),
         "A1": (xe + 9, SY1 - 3, ZS + 7.6), "A2": (xe + 11.5, SY1 - 3, ZS + 7.6), "D0": (xe + 17, SY1 - 3, ZS + 7.6), "D1": (xe + 19.5, SY1 - 3, ZS + 7.6)}
for p in heads.values(): broche(p[0], p[1], ZS + 1.6, "#E8C547")
p3v3, pgnd, p5v = (CX + BW / 2 - 4.5, SY0 + 30, ZS + 7.6), (CX + BW / 2 - 4.5, SY0 + 33, ZS + 7.6), (CX + BW / 2 - 4.5, SY0 + 36, ZS + 7.6)
for p in (p3v3, pgnd, p5v): broche(p[0], p[1], ZS + 1.6, "#E8C547")

# ------------------------------------------------------------------ 3 SimpleFOC Mini v2
hy = BL / 2 + SC.J
minis = [(105, hy + 4 + 15.5), (105, -(hy + 4 + 15.5)), (32, -82)]       # n°1 pince, n°2 J5, n°3 J4 (sans support)
MCOL = ["#4FA3FF", "#3DDC84", "#C77DFF"]
pins_mini = []
for k, (mx, my) in enumerate(minis):
    zb = ZP + SC.H_MINI if k < 2 else 0.0 + 6
    if k == 2: bloc(mx - 13, mx + 13, my - 13, my + 13, 0, 6, "#D9DEE6", 0.2, 0.35, r=2)       # emplacement a prevoir
    bloc(mx - 12, mx + 12, my - 12.5, my + 12.5, zb, zb + 1.6, "#3B1F5C", 0.3)
    bloc(mx - 3, mx + 3, my - 3, my + 3, zb + 1.6, zb + 2.6, "#111111")                     # DRV8316
    bloc(mx - 11, mx + 3, my + 7.5, my + 12, zb + 1.6, zb + 10, "#2F7BD8", 0.3)              # bornier moteur
    bloc(mx + 5, mx + 11, my + 7.5, my + 12, zb + 1.6, zb + 10, "#2F7BD8", 0.3)              # bornier VIN
    pp = {}
    for i, n in enumerate(("IN1", "IN2", "IN3", "EN", "GND")):
        x = mx - 5 + i * 2.54; broche(x, my - 10.5, zb + 1.6); pp[n] = (x, my - 10.5, zb + 7.6)
    pp["M"] = [(mx - 9 + i * 4.5, my + 12, zb + 6) for i in range(3)]; pp["VIN"] = (mx + 8, my + 12, zb + 6)
    pins_mini.append(pp)

# ------------------------------------------------------------------ fils
C12, CGND, C33, C5, CS, CAS, CT = "#FF5C5C", "#9AA3AF", "#FFB020", "#FF8A1F", "#F4E04D", "#FF7EB6", "#6EE7F9"
src = [[heads["D9"], heads["D10"], pmod2[1]], [pSDA, pSCL, pJ3[9]], [pmod2[4], pJ3[10], pmod2[7]]]
for k in range(3):
    for i, n in enumerate(("IN1", "IN2", "IN3")):
        fil(src[k][i], pins_mini[k][n], MCOL[k], h=14 + i * 3, r=0.7)
    fil(p3v3, pins_mini[k]["EN"], C33, h=8 + k * 3, r=0.55)
    fil(pgnd, pins_mini[k]["GND"], CGND, h=6 + k * 3, r=0.55)
# moteurs : fils qui partent hors champ
cible_m = [(140, 100, 25), (140, -100, 25), (5, -110, 25)]
for k in range(3):
    for i, p in enumerate(pins_mini[k]["M"]):
        fil(p, np.array(cible_m[k]) + [i * 2.5, 0, 0], ["#E05050", "#F2F2F2", "#202020"][i], h=10, r=0.85)
    fil(pins_mini[k]["VIN"], (135 + k * 2, 0, 30), C12, h=10, r=0.9)
# 12 V : bornier du shield vers le point de raccordement (alim)
bornier = (CX - BW / 2 + 6, SY0 + 5, ZS + 11)
fil(bornier, (135, 0, 30), C12, h=10, r=1.1)
tube([(135, 0, 30), (150, 0, 30), (160, 0, 30)], C12, 1.3)
# pas a pas : sorties X Y Z vers les moteurs (hors champ, cote -Y)
for i in range(3):
    y = SY0 + 12 + i * 18
    p = (CX + BW / 2 - 4, y, ZS + 7.6)
    fil(p, (150, -30 - i * 12, 28), "#F4E04D", h=6, r=1.0)
# AS5600, USB-serie, tactile : vers le haut (vers le bras / le PC)
fil(heads["A1"], (30, 55, 45), CAS, h=8); fil(heads["A2"], (32, 57, 45), CAS, h=9)
fil(heads["D0"], (45, 75, 40), CS, h=8); fil(heads["D1"], (47, 77, 40), CS, h=9)
fil(heads["D11"], (25, 20, 45), CT, h=8); fil(heads["D12"], (27, 22, 45), CT, h=9); fil(p5v, (29, 24, 45), C5, h=12)

# ------------------------------------------------------------------ eclairage / camera
for pos, it, col in (((300, -250, 400), 0.9, "#FFF4E6"), ((-250, 200, 250), 0.35, "#9DB8E8"), ((150, 300, -100), 0.2, "#FFB070")):
    L = vtk.vtkLight(); L.SetPosition(*pos); L.SetFocalPoint(80, 0, 10); L.SetIntensity(it); L.SetColor(*hexc(col)); R.AddLight(L)
rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(R); rw.SetSize(W, H); rw.SetMultiSamples(8)
cam = R.GetActiveCamera()
cam.SetFocalPoint(80, -2, 12); cam.SetPosition(80 + 150, -2 - 240, 12 + 330); cam.SetViewUp(0, 0, 1); cam.SetViewAngle(33)
R.ResetCameraClippingRange(); rw.Render()
wi = vtk.vtkWindowToImageFilter(); wi.SetInput(rw); wi.Update()
pw = vtk.vtkPNGWriter(); pw.SetFileName("/tmp/cab3d.png"); pw.SetInputConnection(wi.GetOutputPort()); pw.Write()


def ecran(p):
    c = vtk.vtkCoordinate(); c.SetCoordinateSystemToWorld(); c.SetValue(*p)
    x, y = c.GetComputedDoubleDisplayValue(R); return x, H - y


# ------------------------------------------------------------------ etiquettes
img = plt.imread("/tmp/cab3d.png")
fig = plt.figure(figsize=(W / 100, H / 100), dpi=100); ax = fig.add_axes([0, 0, 1, 1]); ax.imshow(img); ax.axis("off")
TXT = "#E6E9EE"


def etiquette(p, txt, dx, dy, col=TXT, fs=13):
    x, y = ecran(p)
    ax.annotate(txt, (x, y), (x + dx, y + dy), color=col, fontsize=fs, fontweight="bold", ha="center", va="center",
                bbox=dict(boxstyle="round,pad=0.35", fc="#15181DE6", ec=col, lw=1.4),
                arrowprops=dict(arrowstyle="-", color=col, lw=1.3, shrinkA=0, shrinkB=2))


LAB = [((CX, SY0 + 20, ZS + 19), "Shield CNC V3 + 3 × TMC2209\n(X = J1, Y = J2, Z = J3)", "#FF7B83", (-250, 170)),
       ((CX + 20, BL / 2 - 10, zft), "FPB-RA6T3", "#6FB6F0", (230, -60)),
       (pins_mini[0]["IN1"], "Mini n°1 → pince (2804)\nIN1 D9 · IN2 D10 · IN3 Pmod2-1", MCOL[0], (330, -170)),
       (pins_mini[1]["IN1"], "Mini n°2 → J5 (2805)\nIN1 SDA · IN2 SCL · IN3 J3-9", MCOL[1], (300, 150)),
       (pins_mini[2]["IN1"], "Mini n°3 → J4 (2805)\nIN1 Pmod2-4 · IN2 J3-10 · IN3 Pmod2-7\n(pas encore de support sur la plaque)", MCOL[2], (-300, 150)),
       (pJ3[9], "J3-9 / J3-10 (broches à souder)", "#E8C547", (-330, 20)),
       (pmod2[1], "Pmod2 : broches 1, 4, 7", "#E8C547", (120, -200)),
       (bornier, "Bornier 12 V du shield", "#FF5C5C", (-280, -90)),
       ((160, 0, 30), "→ alimentation 12 V", "#FF5C5C", (170, 40)),
       ((150, -54, 28), "→ moteurs J1 J2 J3", "#F4E04D", (190, 90)),
       ((31, 56, 45), "→ 3 AS5048A : PWM sur A1 / A2 / A3 (Hold, Resume, CoolEn)", CAS, (-260, -60)),
       ((46, 76, 40), "→ USB-série (D0 / D1) → PC", CS, (-140, -150)),
       ((27, 22, 45), "→ tactiles : doigt 1 D11 / D12, doigt 2 Pmod1-7 / 8", CT, (-320, -10)),
       ((0, -32, 1), "centre de J1", "#FF8A1F", (-120, 90))]
for p, t, c, (dx, dy) in LAB: etiquette(p, t, dx, dy, c, 12)
ax.text(30, 40, "PULPY - câblage sur la plaque électronique (vue 3D)", color=TXT, fontsize=22, fontweight="bold", va="top")
ax.text(30, 80, "EN des 3 Mini → 3V3 (orange) · GND commun (gris) · 12 V (rouge) vers le bornier du shield et le VIN de chaque Mini · "
        "position des connecteurs de la FPB indicative : se repérer à la sérigraphie", color="#8A93A0", fontsize=12.5, va="top")
fig.savefig(os.path.join(os.path.dirname(os.path.abspath(__file__)), "cablage_3D.png"), dpi=100, facecolor="#101215")
print("ok")
