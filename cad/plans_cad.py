"""Mises en plan « CAO » des pieces du bras PULPY : format A3, cadre a zones, cartouche, projection europeenne,
3 vues orthogonales a l'echelle normalisee + vue isometrique ombree, cotation selective (encombrements, alesages,
percages, entraxes, cercles de percage, niveaux), axes et reperes de centres, engrenages en representation
conventionnelle avec tableau de denture.

    cd <depot> && python cad/plans_cad.py [piece ...]
    -> docs/plans/plans_2D_bras_PULPY.pdf (un plan A3 par piece)  +  docs/plans/dxf/<groupe>/<piece>.dxf (1:1, Fusion 360)
"""
import math, os, sys, datetime, re
import numpy as np
import cadquery as cq
import ezdxf
from ezdxf import units
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
plt.rcParams["lines.scale_dashes"] = False
from matplotlib.backends.backend_pdf import PdfPages
from matplotlib.patches import Polygon, Rectangle, Circle as MCircle

sys.path.insert(0, os.path.dirname(__file__))
from plans_2d import GROUPES, hlr, geom, bornes, STEP
import vtk
from vtk.util.numpy_support import numpy_to_vtk, numpy_to_vtkIdTypeArray

OUT = "docs/plans"
AUTEUR = "Nayel KHOUATRA"
DATE = datetime.date.today().strftime("%d/%m/%Y")
A3 = (420.0, 297.0)
ECHELLES = [(10, 1), (5, 1), (4, 1), (2, 1), (1, 1), (1, 2), (1, 2.5), (1, 5)]
LW_VIS, LW_FIN = 0.7, 0.25          # epaisseurs de trait (mm papier)
PT = 72 / 25.4                      # points par mm
COTE = "#000000"
ROUGE_AXE = "#000000"
# vues en projection europeenne : face (vers +Y), dessus (sous la face), gauche (a droite de la face)
VUES = {"face": ((0, -1, 0), (1, 0, 0)), "dessus": ((0, 0, 1), (1, 0, 0)), "gauche": ((-1, 0, 0), (0, -1, 0))}
ENGRENAGES = {"solaire": (12, "solaire"), "satellite": (18, "satellite"), "couronne": (48, "couronne (denture intérieure)")}


# ============================================================================ geometrie des vues
def prims_bornes(pr):
    return bornes(pr) if pr else (0, 0, 0, 0)


def filtre_dents(prims):
    """Vue de cote d'un engrenage : retire les aretes de flancs (nombreux segments verticaux de meme hauteur),
    garde les 2 plus externes (diametre de tete)."""
    vert = [p for p in prims if p[0] == "L" and abs(p[1][0] - p[2][0]) < 1e-3]
    groupes = {}
    for p in vert:
        k = (round(min(p[1][1], p[2][1]), 1), round(max(p[1][1], p[2][1]), 1))
        groupes.setdefault(k, []).append(p)
    retire = set()
    for k, g in groupes.items():
        if len(g) >= 8:
            g = sorted(g, key=lambda p: p[1][0])
            for p in g[1:-1]: retire.add(id(p))
    return [p for p in prims if id(p) not in retire], len(retire) > 0


def redresse(prims):
    """Courbes vues par la tranche (cercle -> segment) : la HLR les rend en B-spline ; on les remet en segments."""
    out = []
    for p in prims:
        if p[0] == "P":
            q = np.array(p[1])
            if np.ptp(q[:, 1]) < 1e-3 and np.ptp(q[:, 0]) > 1e-3:
                out.append(("L", (q[:, 0].min(), q[0, 1]), (q[:, 0].max(), q[0, 1]))); continue
            if np.ptp(q[:, 0]) < 1e-3 and np.ptp(q[:, 1]) > 1e-3:
                out.append(("L", (q[0, 0], q[:, 1].min()), (q[0, 0], q[:, 1].max()))); continue
        out.append(p)
    return out


def charger(nom):
    sh = cq.importers.importStep(os.path.join(STEP, nom + ".step")).val()
    bb = sh.BoundingBox()
    sh = sh.translate(cq.Vector(-bb.xmin, -bb.ymin, -bb.zmin))
    vues = {}
    engr = next((v for k, v in ENGRENAGES.items() if nom.startswith(k)), None)
    for k, (n, x) in VUES.items():
        r = hlr(sh, n, x)
        vis, cach = redresse(geom(r["vis"])), redresse(geom(r["cach"]))
        dents = False
        if engr and k != "dessus":
            vis, dents = filtre_dents(vis)
            cach = []
        cach = [p for p in cach if not (p[0] == "L" and math.dist(p[1], p[2]) < 0.4)]
        if len(cach) > 260: cach = []          # trop d'aretes cachees : illisible, on ne les trace pas
        vues[k] = dict(vis=vis, cach=cach, b=prims_bornes(vis + cach), dents=dents)
    return sh, vues, (bb.xlen, bb.ylen, bb.zlen), engr


# ============================================================================ analyse : cercles, percages
def cercles_vue(prims):
    cs = []
    for p in prims:
        if p[0] == "C":
            if not any(abs(p[1][0] - c[0]) < 0.05 and abs(p[1][1] - c[1]) < 0.05 and abs(p[2] - c[2]) < 0.05 for c in cs):
                cs.append((p[1][0], p[1][1], p[2]))
    return cs


def analyse_dessus(v):
    x0, y0, x1, y1 = v["b"]
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    cs = cercles_vue(v["vis"])
    conc = sorted({round(2 * r, 2) for x, y, r in cs if abs(x - cx) < 0.3 and abs(y - cy) < 0.3}, reverse=True)
    arcs_c = sorted({round(2 * p[2], 2) for p in v["vis"] if p[0] == "A" and abs(p[1][0] - cx) < 0.3 and abs(p[1][1] - cy) < 0.3
                     and p[2] < 0.45 * min(x1 - x0, y1 - y0)}, reverse=True)
    conc += [d for d in arcs_c if all(abs(d - c) > 0.05 for c in conc)][:2]
    autres = [(x, y, r) for x, y, r in cs if not (abs(x - cx) < 0.3 and abs(y - cy) < 0.3)]
    grp = {}
    for x, y, r in autres:
        grp.setdefault(round(2 * r, 2), []).append((x, y))
    fus = {}
    for d, pts in grp.items():
        cle = tuple(sorted((round(x, 1), round(y, 1)) for x, y in pts))
        fus.setdefault(cle, []).append(d)
    grp2 = {}
    for cle, ds in fus.items():
        ds = sorted(ds); grp2[ds[0]] = ([(x, y) for x, y in cle], ds[1:])
    groupes = []
    for d, (pts, lam) in sorted(grp2.items(), key=lambda kv: -kv[0]):
        rr = [math.hypot(x - cx, y - cy) for x, y in pts]
        pcd = len(pts) >= 3 and max(rr) - min(rr) < 0.15 and min(rr) > 0.5
        groupes.append(dict(d=d, pts=pts, pcd=2 * np.mean(rr) if pcd else None, lam=lam))
    return (cx, cy), conc, groupes


def uniq(v, tol=0.2):
    out = []
    for a in sorted(v):
        if not out or a - out[-1] > tol: out.append(a)
    return out


def analyse_vue(v):
    (cx, cy), conc, groupes = analyse_dessus(v)
    return dict(c=(cx, cy), conc=conc, groupes=groupes)


def niveaux(prims, b, n=4):
    """Hauteurs des aretes horizontales longues (marches) d'une vue de cote, hors haut et bas."""
    x0, y0, x1, y1 = b
    W = x1 - x0
    ys = {}
    for p in prims:
        if p[0] == "L" and abs(p[1][1] - p[2][1]) < 1e-3:
            ys[round(p[1][1], 2)] = ys.get(round(p[1][1], 2), 0) + abs(p[1][0] - p[2][0])
    out = [y for y in sorted(ys, key=lambda y: -ys[y]) if y0 + 0.5 < y < y1 - 0.5 and ys[y] > 0.3 * W]
    res = []
    for y in out:
        if all(abs(y - r) > 0.8 for r in res): res.append(y)
    return sorted(res[:n])


# ============================================================================ trace papier
class Feuille:
    def __init__(self):
        self.fig = plt.figure(figsize=(A3[0] / 25.4, A3[1] / 25.4))
        self.ax = self.fig.add_axes([0, 0, 1, 1]); self.ax.set_xlim(0, A3[0]); self.ax.set_ylim(0, A3[1])
        self.ax.set_aspect("equal"); self.ax.axis("off")

    def ligne(self, pts, lw=LW_FIN, style="-", col="k", z=3):
        pts = np.asarray(pts)
        ls = {"-": "-", "cache": (0, (3 * PT, 1.5 * PT)), "axe": (0, (9 * PT, 1.5 * PT, 1.2 * PT, 1.5 * PT))}[style]
        self.ax.plot(pts[:, 0], pts[:, 1], color=col, lw=lw * PT, ls=ls, solid_capstyle="butt", zorder=z)

    def texte(self, x, y, t, h=2.5, rot=0, ha="center", va="center", gras=False, col="k", z=6, fond=False):
        self.ax.text(x, y, t, fontsize=h * PT * 1.25, rotation=rot, ha=ha, va=va, color=col, zorder=z,
                     fontweight="bold" if gras else "normal", family="DejaVu Sans",
                     bbox=dict(fc="white", ec="none", pad=0.3) if fond else None)

    def fleche(self, pointe, dirv, L=3.0, l=1.0):
        d = np.array(dirv, float); d /= np.linalg.norm(d); nrm = np.array([-d[1], d[0]])
        p = np.array(pointe); b = p - d * L
        self.ax.add_patch(Polygon([p, b + nrm * l / 2, b - nrm * l / 2], closed=True, fc="k", ec="k", lw=0, zorder=5))

    def cote_lin(self, p1, p2, dim_pos, horizontal, txt):
        """Cote lineaire : p1, p2 points de la piece (papier) ; dim_pos = y (horizontale) ou x (verticale) de la ligne."""
        g, d = 1.0, 2.0
        if horizontal:
            for p in (p1, p2):
                s = 1 if dim_pos > p[1] else -1
                self.ligne([(p[0], p[1] + s * g), (p[0], dim_pos + s * d)])
            a, b = (p1[0], dim_pos), (p2[0], dim_pos)
        else:
            for p in (p1, p2):
                s = 1 if dim_pos > p[0] else -1
                self.ligne([(p[0] + s * g, p[1]), (dim_pos + s * d, p[1])])
            a, b = (dim_pos, p1[1]), (dim_pos, p2[1])
        L = math.dist(a, b)
        if L < 0.5: return
        self.ligne([a, b])
        if L > 8:
            self.fleche(a, np.subtract(a, b)); self.fleche(b, np.subtract(b, a))
        else:                                     # fleches exterieures
            u = np.subtract(b, a) / L
            self.fleche(a, u); self.fleche(b, -u)
            self.ligne([np.subtract(a, u * 5), np.add(b, u * 5)])
        m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        if horizontal: self.texte(m[0], m[1] + 1.8, txt, fond=True)
        else: self.texte(m[0] - 1.8, m[1], txt, rot=90, fond=True)

    def etiquette(self, pointe, angle_deg, txt, L=9):
        """Ligne de rappel (diametre, rayon, nombre de trous) : depuis un point du cercle vers l'exterieur."""
        a = math.radians(angle_deg)
        p0 = np.array(pointe); p1 = p0 + L * np.array([math.cos(a), math.sin(a)])
        s = 1 if math.cos(a) >= 0 else -1
        w = len(txt) * 1.75 + 1
        p2 = p1 + np.array([s * w, 0])
        self.ligne([p0, p1, p2]); self.fleche(p0, p0 - p1, L=2.5, l=0.9)
        self.texte(p1[0] + s * w / 2, p1[1] + 1.6, txt)


def cadre(F, num, titre, groupe, echelle, matiere, qte, masse, dims, note):
    ax = F.ax
    W, H = A3
    F.ligne([(10, 10), (W - 10, 10), (W - 10, H - 10), (10, H - 10), (10, 10)], lw=0.7)
    F.ligne([(5, 5), (W - 5, 5), (W - 5, H - 5), (5, H - 5), (5, 5)], lw=0.25)
    # zones (8 x 6)
    for i in range(1, 8):
        x = 10 + i * (W - 20) / 8
        for y in (5, H - 10): F.ligne([(x, y), (x, y + 5)])
    for i in range(1, 6):
        y = 10 + i * (H - 20) / 6
        for x in (5, W - 10): F.ligne([(x, y), (x + 5, y)])
    for i in range(8):
        x = 10 + (i + .5) * (W - 20) / 8
        for y in (7.5, H - 7.5): F.texte(x, y, str(i + 1), h=2.5)
    for i, L in enumerate("FEDCBA"):
        y = 10 + (i + .5) * (H - 20) / 6
        for x in (7.5, W - 7.5): F.texte(x, y, L, h=2.5)
    # cartouche 180 x 52
    x0, y0, w, h = W - 10 - 180, 10, 180, 52
    F.ligne([(x0, y0), (x0, y0 + h), (x0 + w, y0 + h)], lw=0.7)
    rows = [y0 + 0, y0 + 10, y0 + 20, y0 + 30, y0 + 40, y0 + 52]
    for y in rows[1:-1]: F.ligne([(x0, y), (x0 + w, y)])
    for x in (x0 + 45, x0 + 90, x0 + 135):
        F.ligne([(x, y0), (x, y0 + 30)])
    F.ligne([(x0 + 135, y0 + 30), (x0 + 135, y0 + 52)])
    def case(cx, cy, lab, val, gras=False, hv=3.0):
        F.texte(cx + 1.5, cy + 7.6, lab, h=1.8, ha="left", col="#444")
        F.texte(cx + 1.5, cy + 3.2, val, h=hv, ha="left", gras=gras)
    case(x0, y0 + 20, "MATIÈRE", matiere); case(x0 + 45, y0 + 20, "QUANTITÉ", str(qte))
    case(x0 + 90, y0 + 20, "MASSE (pleine)", f"≈ {masse:.0f} g"); case(x0 + 135, y0 + 20, "ÉCHELLE", echelle, gras=True)
    case(x0, y0 + 10, "DESSINÉ PAR", AUTEUR, hv=2.6); case(x0 + 45, y0 + 10, "DATE", DATE)
    case(x0 + 90, y0 + 10, "ENCOMBREMENT (mm)", f"{dims[0]:.1f}×{dims[1]:.1f}×{dims[2]:.1f}", hv=2.4)
    case(x0 + 135, y0 + 10, "FORMAT", "A3")
    case(x0, y0, "TOLÉRANCES GÉN.", "ISO 2768-m", hv=2.6); case(x0 + 45, y0, "UNITÉ", "mm")
    case(x0 + 90, y0, "FABRICATION", "impression 3D", hv=2.6); case(x0 + 135, y0, "N° DE PLAN", num, gras=True, hv=2.8)
    F.texte(x0 + 2, y0 + 47.5, "PULPY · BRAS ARTICULÉ 5 AXES", h=2.4, ha="left", col="#444")
    F.texte(x0 + 2, y0 + 40.5 + 0.2, titre, h=4.2, ha="left", gras=True) if len(titre) < 34 else F.texte(x0 + 2, y0 + 41, titre, h=3.2, ha="left", gras=True)
    F.texte(x0 + 2, y0 + 33.5, groupe, h=2.4, ha="left", col="#333")
    # symbole projection europeenne (methode E)
    sx, sy = x0 + 140, y0 + 41
    F.texte(sx + 18, y0 + 49, "PROJECTION", h=1.8, col="#444")
    F.ligne([(sx, sy - 3), (sx + 12, sy - 5), (sx + 12, sy + 5), (sx, sy + 3), (sx, sy - 3)])
    F.ligne([(sx - 2, sy), (sx + 14, sy)], style="axe")
    for r in (5, 3):
        t = np.linspace(0, 2 * math.pi, 60); F.ligne(np.c_[sx + 28 + r * np.cos(t), sy + r * np.sin(t)])
    F.ligne([(sx + 21, sy), (sx + 35, sy)], style="axe"); F.ligne([(sx + 28, sy - 7), (sx + 28, sy + 7)], style="axe")
    if note:
        F.texte(15, 14, note, h=2.0, ha="left", va="bottom", col="#222")


def tracer_prims(F, prims, T, lw, style):
    for p in prims:
        if p[0] == "L": F.ligne([T(p[1]), T(p[2])], lw=lw, style=style)
        elif p[0] == "C":
            t = np.linspace(0, 2 * math.pi, 120); c = T(p[1]); r = p[2] * T.s
            F.ligne(np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)], lw=lw, style=style)
        elif p[0] == "A":
            a0, a1 = math.radians(p[3]), math.radians(p[4])
            if a1 < a0: a1 += 2 * math.pi
            t = np.linspace(a0, a1, 60); c = T(p[1]); r = p[2] * T.s
            F.ligne(np.c_[c[0] + r * np.cos(t), c[1] + r * np.sin(t)], lw=lw, style=style)
        else:
            F.ligne([T(q) for q in p[1]], lw=lw, style=style)


class Tr:
    def __init__(self, s, ox, oy, b): self.s, self.ox, self.oy, self.b = s, ox, oy, b
    def __call__(self, q): return (self.ox + (q[0] - self.b[0]) * self.s, self.oy + (q[1] - self.b[1]) * self.s)


def rendu_iso(sh, fname, px=900):
    v, t = sh.tessellate(0.08, 0.25)
    V = np.array([[q.x, q.y, q.z] for q in v]); T = np.array(t)
    pts = vtk.vtkPoints(); pts.SetData(numpy_to_vtk(V.astype(np.float64), deep=True))
    cells = np.hstack([np.full((len(T), 1), 3), T]).astype(np.int64).ravel()
    ca = vtk.vtkCellArray(); ca.SetCells(len(T), numpy_to_vtkIdTypeArray(cells, deep=True))
    pd = vtk.vtkPolyData(); pd.SetPoints(pts); pd.SetPolys(ca)
    nm = vtk.vtkPolyDataNormals(); nm.SetInputData(pd); nm.SetFeatureAngle(30); nm.SplittingOn()
    m = vtk.vtkPolyDataMapper(); m.SetInputConnection(nm.GetOutputPort())
    a = vtk.vtkActor(); a.SetMapper(m); pr = a.GetProperty(); pr.SetColor(0.80, 0.82, 0.86); pr.SetSpecular(.25); pr.SetSpecularPower(20)
    fe = vtk.vtkFeatureEdges(); fe.SetInputConnection(nm.GetOutputPort()); fe.BoundaryEdgesOn(); fe.FeatureEdgesOn()
    fe.SetFeatureAngle(30); fe.ManifoldEdgesOff(); fe.NonManifoldEdgesOff(); fe.ColoringOff()
    me = vtk.vtkPolyDataMapper(); me.SetInputConnection(fe.GetOutputPort()); me.SetResolveCoincidentTopologyToPolygonOffset()
    ae = vtk.vtkActor(); ae.SetMapper(me); ae.GetProperty().SetColor(0.1, 0.1, 0.12); ae.GetProperty().SetLineWidth(1.4)
    r = vtk.vtkRenderer(); r.SetBackground(1, 1, 1); r.AddActor(a); r.AddActor(ae)
    rw = vtk.vtkRenderWindow(); rw.SetOffScreenRendering(1); rw.AddRenderer(r); rw.SetSize(px, px); rw.SetMultiSamples(8)
    cam = r.GetActiveCamera(); cam.ParallelProjectionOn()
    c = V.mean(axis=0); cam.SetFocalPoint(*c); cam.SetPosition(c[0] + 500, c[1] - 500, c[2] + 420); cam.SetViewUp(0, 0, 1)
    r.ResetCamera(); cam.Zoom(1.15); r.ResetCameraClippingRange(); rw.Render()
    w = vtk.vtkWindowToImageFilter(); w.SetInput(rw); w.Update()
    pw = vtk.vtkPNGWriter(); pw.SetFileName(fname); pw.SetInputConnection(w.GetOutputPort()); pw.Write()
    return fname


# ============================================================================ une mise en plan
def plan(pdf, groupe, nom, num, dxf_path):
    sh, vues, dims, engr = charger(nom)
    vol = sh.Volume() / 1000.0
    matiere = "TPU 95A" if "patin" in nom else "PETG"
    masse = vol * (1.21 if matiere.startswith("TPU") else 1.27)
    m = re.search(r"_x(\d+)$", nom); qte = int(m.group(1)) if m else 1
    titre = nom.replace("_x" + str(qte), "") if m else nom

    bf, bt, bl = vues["face"]["b"], vues["dessus"]["b"], vues["gauche"]["b"]
    wf, hf = bf[2] - bf[0], bf[3] - bf[1]; ht = bt[3] - bt[1]; wl = bl[2] - bl[0]; wt = bt[2] - bt[0]
    # ---------------- analyse des 3 vues (avant la mise en page : il faut connaitre la place des cotes)
    A = {k: analyse_vue(vues[k]) for k in vues}
    deja = set()                                    # diametres deja cotes (pas de repetition d'une vue a l'autre)
    for k in ("dessus", "face", "gauche"):
        A[k]["conc_aff"] = [d for d in A[k]["conc"] if d not in deja]; deja.update(A[k]["conc_aff"])
        A[k]["grp_aff"] = []
        for g in A[k]["groupes"]:
            if g["d"] >= 0.8 and (g["d"], len(g["pts"])) not in deja:
                A[k]["grp_aff"].append(g); deja.add((g["d"], len(g["pts"])))
        xs = [q[0] for g in A[k]["grp_aff"] if not g["pcd"] for q in g["pts"]]
        ys = [q[1] for g in A[k]["grp_aff"] if not g["pcd"] for q in g["pts"]]
        A[k]["cx"], A[k]["cy"] = uniq(xs)[:6], uniq(ys)[:6]
        A[k]["niv"] = niveaux(vues[k]["vis"], vues[k]["b"]) if k != "dessus" else []
    gap = 26.0
    ISO = [((294, 160, 412, 284), (300, 168, 405, 273), (312, 156)), ((294, 66, 412, 162), (300, 70, 405, 160), (312, 272))]
    def rects(s):
        nfx, nfy = len(A["face"]["cx"]), len(A["face"]["cy"])
        ngy = len(set(A["gauche"]["cy"]) | set(A["gauche"]["niv"])); ngx = len(A["gauche"]["cx"])
        ntx, nty = len(A["dessus"]["cx"]), len(A["dessus"]["cy"])
        top_f = 12 + 6 * max(nfx, 0); top_g = 12 + 6 * ngx
        left_f = 12 + 6 * nfy; right_f = 8 + 6 * len(A["face"]["niv"])
        left_t = 12 + 6 * nty; bot_t = 12 + 6 * max(ntx, 1)
        Ytop = 268.0 - max(top_f, top_g)
        X0 = 16.0 + max(left_f, left_t)
        oxf = X0; oyf = Ytop - hf * s; oyt = oyf - gap - ht * s; oxl = oxf + wf * s + max(gap, right_f + 14)
        R = [(oxf - left_f, oyf - 4, oxf + wf * s + right_f, Ytop + top_f),
             (oxf - left_t, oyt - bot_t, oxf + wt * s + 14, oyt + ht * s + 6),
             (oxl - 4, oyf - 4, oxl + wl * s + 10 + 6 * ngy, Ytop + top_g)]
        return (oxf, oyf, oyt, oxl), R
    def ok(R, io):
        zi, _, tab = ISO[io]
        INTERDIT = [(228, 8, 412, 66), zi] + ([(300, tab[1] - 56, 412, tab[1] + 4)] if engr else [])
        for r in R:
            if r[0] < 13 or r[1] < 13 or r[2] > 407 or r[3] > 284: return False
            for q in INTERDIT:
                if r[0] < q[2] and r[2] > q[0] and r[1] < q[3] and r[3] > q[1]: return False
        return True
    choix = None
    for num_e, den in ECHELLES:
        s = num_e / den
        pos, R = rects(s)
        io = next((i for i in range(len(ISO)) if ok(R, i)), None)
        if io is not None: choix = (num_e, den, s, pos, io); break
    if choix is None: num_e, den = ECHELLES[-1]; s = num_e / den; pos, R = rects(s); io = 0
    else: num_e, den, s, pos, io = choix
    ech = f"{num_e}:{den:g}"
    oxf, oyf, oyt, oxl = pos
    T = {"face": Tr(s, oxf, oyf, bf), "dessus": Tr(s, oxf, oyt, bt), "gauche": Tr(s, oxl, oyf, bl)}

    F = Feuille()
    note = ("Arêtes cachées en traits interrompus fins · cotes en mm · inserts M3 posés à chaud après impression\n"
            "Source : cad/out/step/" + nom + ".step")
    cadre(F, num, titre, groupe.split("_", 1)[1].replace("_", " "), ech, matiere, qte, masse, dims, note)
    for k in ("face", "dessus", "gauche"):
        v = vues[k]; t = T[k]
        tracer_prims(F, v["cach"], t, LW_FIN, "cache")
        tracer_prims(F, v["vis"], t, LW_VIS * 0.75, "-")

    axisym = bool(A["dessus"]["conc"]) and abs(A["dessus"]["conc"][0] - wt) < 0.6 and abs(A["dessus"]["conc"][0] - ht) < 0.6
    for k in ("face", "dessus", "gauche"):
        v = vues[k]; t = T[k]; a = A[k]
        x0, y0, x1, y1 = v["b"]; P0, P1 = t((x0, y0)), t((x1, y1)); C = t(a["c"])
        lab = {"face": "VUE DE FACE", "dessus": "VUE DE DESSUS", "gauche": "VUE DE GAUCHE"}[k]
        # cotes du cote haut (face, gauche) ou bas (dessus)
        haut = k != "dessus"
        ybase = (P1[1] + 7) if haut else (P0[1] - 7)
        sgn = 1 if haut else -1
        # axes
        if a["conc"]:
            e = 3
            F.ligne([(P0[0] - e, C[1]), (P1[0] + e, C[1])], style="axe"); F.ligne([(C[0], P0[1] - e), (C[0], P1[1] + e)], style="axe")
        elif k != "dessus" and (axisym or engr):
            xm = (P0[0] + P1[0]) / 2; F.ligne([(xm, P0[1] - 3), (xm, P1[1] + 3)], style="axe")
        # diametres concentriques (etiquettes vers la droite)
        trous = [t(q) for g in a["groupes"] for q in g["pts"]]
        pris = []
        for i, d in enumerate(a["conc_aff"][:5]):
            if engr and i > 0 and d > 0.7 * a["conc"][0]: continue
            r0 = d / 2 * t.s
            def score(ang):
                q = (C[0] + r0 * math.cos(math.radians(ang)), C[1] + r0 * math.sin(math.radians(ang)))
                m1 = min([math.dist(q, h) for h in trous] + [99])
                m2 = min([abs((ang - b + 180) % 360 - 180) for b in pris] + [180]) / 4
                return min(m1, m2)
            ang = max(list(range(-55, 60, 10)), key=score); pris.append(ang)
            F.etiquette((C[0] + r0 * math.cos(math.radians(ang)), C[1] + r0 * math.sin(math.radians(ang))), ang, f"Ø{round(d, 1):g}", L=7 + 4 * i)
        # percages
        for i, g in enumerate(a["grp_aff"][:5]):
            n = len(g["pts"]); r = g["d"] / 2 * t.s
            for q0 in g["pts"]:
                q = t(q0); e = r + 1.5
                F.ligne([(q[0] - e, q[1]), (q[0] + e, q[1])], style="axe"); F.ligne([(q[0], q[1] - e), (q[0], q[1] + e)], style="axe")
            px, py = t(max(g["pts"], key=lambda q: (q[0], q[1])))
            ang = 50 if py >= C[1] else -50
            F.etiquette((px + r * math.cos(math.radians(ang)), py + r * math.sin(math.radians(ang))), ang,
                        (f"{n}× " if n > 1 else "") + f"Ø{round(g['d'], 1):g}" + "".join(f" / lamage Ø{round(l, 1):g}" for l in g["lam"]), L=6 + 3 * i)
            if g["pcd"]:
                R_ = g["pcd"] / 2 * t.s
                tt_ = np.linspace(0, 2 * math.pi, 160); F.ligne(np.c_[C[0] + R_ * np.cos(tt_), C[1] + R_ * np.sin(tt_)], style="axe")
                a2 = -20 - 18 * i
                F.etiquette((C[0] + R_ * math.cos(math.radians(a2)), C[1] + R_ * math.sin(math.radians(a2))), a2, f"Ø{g['pcd']:.1f} (entraxe)", L=8)
        # positions des percages : cotes en cascade depuis le bord gauche (x) et le bas (y)
        niv = 0
        for X in a["cx"]:
            F.cote_lin(t((x0, y1 if haut else y0)), t((X, y1 if haut else y0)), ybase + sgn * 6 * (niv + 1), True, f"{X - x0:.1f}"); niv += 1
        xg = P0[0] - 8 if k != "gauche" else None
        ys_k = a["cy"] if k != "gauche" else sorted(set(a["cy"]) | set(a["niv"]))
        if k == "gauche":
            for i, Y in enumerate(ys_k):
                F.cote_lin(t((x1, y0)), t((x1, Y)), P1[0] + 7 + 6 * i, False, f"{Y - y0:.1f}")
        else:
            for i, Y in enumerate(ys_k):
                F.cote_lin(t((x0, y0)), t((x0, Y)), P0[0] - 8 - 6 * (i + 1), False, f"{Y - y0:.1f}")
        # encombrements
        if k == "face":
            F.cote_lin(t((x0, y1)), t((x1, y1)), ybase, True, f"{x1 - x0:.1f}")
            F.cote_lin(t((x0, y0)), t((x0, y1)), P0[0] - 8, False, f"{y1 - y0:.1f}")
            for i, Y in enumerate(a["niv"]):
                F.cote_lin(t((x1, y0)), t((x1, Y)), P1[0] + 7 + 6 * i, False, f"{Y - y0:.1f}")
        elif k == "gauche":
            F.cote_lin(t((x0, y1)), t((x1, y1)), ybase, True, f"{x1 - x0:.1f}")
        elif not axisym:
            F.cote_lin(t((x1, y0)), t((x1, y1)), P1[0] + 8, False, f"{y1 - y0:.1f}")
            if not a["cx"]: F.cote_lin(t((x0, y0)), t((x1, y0)), ybase, True, f"{x1 - x0:.1f}")
        # titre de la vue
        ylab = (ybase + 6 * (len(a["cx"]) + 1) + 2) if haut else (P1[1] + 4)
        F.texte(P0[0], ylab, lab, h=2.5, ha="left", gras=True)
        if engr and k != "dessus" and v["dents"]:
            z, _ = engr; mod = 0.8 if "poignet" in nom else 1.0
            xm = (P0[0] + P1[0]) / 2; dp = mod * z * t.s
            for sg in (-1, 1): F.ligne([(xm + sg * dp / 2, P0[1] - 2), (xm + sg * dp / 2, P1[1] + 2)], style="axe")
    tt = T["dessus"]; cx, cy = A["dessus"]["c"]

    if engr:
        z, lib = engr; mod = 0.8 if "poignet" in nom else 1.0
        tdes = tt((cx, cy)); R = mod * z / 2 * tt.s
        t_ = np.linspace(0, 2 * math.pi, 200); F.ligne(np.c_[tdes[0] + R * np.cos(t_), tdes[1] + R * np.sin(t_)], style="axe")
        # tableau de denture
        tx, ty = ISO[io][2]
        rows = [("DENTURE", lib), ("Module m", f"{mod:g}"), ("Nombre de dents z", str(z)), ("Angle de pression", "20°"),
                ("Ø primitif d = m·z", f"{mod * z:g}"), ("Largeur de denture b", "8" if "satellite" in nom or "solaire" in nom else "voir vues"),
                ("Profil", "développante, denture droite")]
        for i, (a, b) in enumerate(rows):
            y = ty - i * 6
            F.ligne([(tx, y), (tx + 85, y)]); F.texte(tx + 1.5, y - 3, a, h=2.2, ha="left", gras=(i == 0)); F.texte(tx + 47, y - 3, b, h=2.2, ha="left")
        F.ligne([(tx, ty - len(rows) * 6), (tx + 85, ty - len(rows) * 6)])
        F.ligne([(tx, ty), (tx, ty - len(rows) * 6)]); F.ligne([(tx + 85, ty), (tx + 85, ty - len(rows) * 6)]); F.ligne([(tx + 45, ty), (tx + 45, ty - len(rows) * 6)])

    # ---------------- vue isometrique
    img = rendu_iso(sh, "/tmp/_iso.png")
    im = plt.imread(img)
    x0i, y0i, x1i, y1i = ISO[io][1]
    c = min(x1i - x0i, y1i - y0i); xm, ym = (x0i + x1i) / 2, (y0i + y1i) / 2
    F.ax.imshow(im, extent=(xm - c / 2, xm + c / 2, ym - c / 2, ym + c / 2), zorder=2)
    F.ax.set_xlim(0, A3[0]); F.ax.set_ylim(0, A3[1])
    F.texte(xm - c / 2, ym + c / 2 + 4, "VUE ISOMÉTRIQUE (sans échelle)", h=2.5, ha="left", gras=True)
    pdf.savefig(F.fig); plt.close(F.fig)

    # ---------------- DXF 1:1
    ecrire_dxf(dxf_path, nom, vues, T, s, dims)
    return ech


def ecrire_dxf(chemin, nom, vues, T, s, dims):
    doc = ezdxf.new("R2010", setup=True); doc.units = units.MM; doc.header["$INSUNITS"] = 4
    for cal, col, lt in (("VISIBLE", 7, "CONTINUOUS"), ("CACHE", 8, "DASHED"), ("AXES", 1, "CENTER"), ("COTES", 2, "CONTINUOUS"), ("TEXTE", 3, "CONTINUOUS")):
        doc.layers.add(cal, color=col, linetype=lt)
    msp = doc.modelspace()
    for k, v in vues.items():
        t = T[k]
        ox, oy = (t.ox - 32) / s, (t.oy - 30) / s       # meme disposition qu'en papier, mais a l'echelle 1:1
        dx, dy = ox - v["b"][0], oy - v["b"][1]
        for prims, cal in ((v["vis"], "VISIBLE"), (v["cach"], "CACHE")):
            for p in prims:
                a = {"layer": cal}
                if p[0] == "L": msp.add_line((p[1][0] + dx, p[1][1] + dy), (p[2][0] + dx, p[2][1] + dy), dxfattribs=a)
                elif p[0] == "C": msp.add_circle((p[1][0] + dx, p[1][1] + dy), p[2], dxfattribs=a)
                elif p[0] == "A": msp.add_arc((p[1][0] + dx, p[1][1] + dy), p[2], p[3], p[4], dxfattribs=a)
                else: msp.add_lwpolyline([(q[0] + dx, q[1] + dy) for q in p[1]], dxfattribs=a)
        x0, y0, x1, y1 = v["b"][0] + dx, v["b"][1] + dy, v["b"][2] + dx, v["b"][3] + dy
        msp.add_linear_dim(base=(x0, y1 + 8), p1=(x0, y1), p2=(x1, y1), dimstyle="EZDXF", dxfattribs={"layer": "COTES"}).render()
        msp.add_linear_dim(base=(x0 - 8, y0), p1=(x0, y0), p2=(x0, y1), angle=90, dimstyle="EZDXF", dxfattribs={"layer": "COTES"}).render()
        for x, y, r in cercles_vue(v["vis"]):
            msp.add_line((x + dx - r - 1.5, y + dy), (x + dx + r + 1.5, y + dy), dxfattribs={"layer": "AXES"})
            msp.add_line((x + dx, y + dy - r - 1.5), (x + dx, y + dy + r + 1.5), dxfattribs={"layer": "AXES"})
            if r >= 0.4:
                msp.add_diameter_dim(center=(x + dx, y + dy), radius=r, angle=45, dimstyle="EZDXF", dxfattribs={"layer": "COTES"}).render()
        msp.add_text({"face": "VUE DE FACE", "dessus": "VUE DE DESSUS", "gauche": "VUE DE GAUCHE"}[k], height=3,
                     dxfattribs={"layer": "TEXTE"}).set_placement((x0, y1 + 14))
    msp.add_text(f"PULPY - {nom} - {dims[0]:.1f} x {dims[1]:.1f} x {dims[2]:.1f} mm - echelle 1:1 - mm", height=3.5,
                 dxfattribs={"layer": "TEXTE"}).set_placement((0, -25))
    doc.saveas(chemin)


def sommaire(pdf, liste):
    F = Feuille()
    cadre(F, "PULPY-BA-000", "Nomenclature des plans", "dossier de plans", "—", "—", "—", 0, (0, 0, 0), "")
    F.texte(20, 275, "PULPY · BRAS ARTICULÉ · DOSSIER DE PLANS", h=6, ha="left", gras=True)
    F.texte(20, 265, "Un plan A3 par pièce : 3 vues en projection européenne à l'échelle, vue isométrique, cotation, cartouche. "
            "DXF 1:1 de chaque plan dans docs/plans/dxf/ (Fusion 360 : Insérer > Insérer un DXF).", h=2.6, ha="left")
    x, y = 20, 252
    def entete(x, y):
        F.texte(x, y, "N° de plan", h=2.6, ha="left", gras=True); F.texte(x + 28, y, "Pièce", h=2.6, ha="left", gras=True)
        F.texte(x + 112, y, "Groupe", h=2.6, ha="left", gras=True); F.texte(x + 168, y, "Échelle", h=2.6, ha="left", gras=True)
    entete(x, y); y -= 5
    for num, nom, grp, ech in liste:
        F.texte(x, y, num, h=2.3, ha="left"); F.texte(x + 28, y, nom, h=2.3, ha="left")
        F.texte(x + 112, y, grp, h=2.3, ha="left"); F.texte(x + 168, y, ech, h=2.3, ha="left")
        y -= 3.9
        if y < 70 and x < 100: x = 212; y = 252; entete(x, y); y -= 5
    pdf.savefig(F.fig); plt.close(F.fig)


def main():
    seul = sys.argv[1:]
    os.makedirs(OUT, exist_ok=True)
    liste, n = [], 0
    tmp = os.path.join(OUT, "_plans_tmp.pdf")
    with PdfPages(tmp) as pdf:
        for g, noms in GROUPES.items():
            os.makedirs(os.path.join(OUT, "dxf", g), exist_ok=True)
            for nom in noms:
                n += 1
                if seul and nom not in seul: continue
                num = f"PULPY-BA-{n:03d}"
                ech = plan(pdf, g, nom, num, os.path.join(OUT, "dxf", g, nom + ".dxf"))
                liste.append((num, nom, g.split("_", 1)[1].replace("_", " "), ech))
                print("ok", num, nom, ech, flush=True)
    # sommaire en tete
    from pypdf import PdfReader, PdfWriter
    som = os.path.join(OUT, "_som.pdf")
    with PdfPages(som) as pdf: sommaire(pdf, liste)
    w = PdfWriter()
    for f in (som, tmp):
        for pg in PdfReader(f).pages: w.add_page(pg)
    dest = os.path.join(OUT, "plans_2D_bras_PULPY.pdf" if not seul else "plans_essai.pdf")
    with open(dest, "wb") as fh: w.write(fh)
    os.remove(som); os.remove(tmp)
    print("PDF :", dest)


if __name__ == "__main__":
    main()
