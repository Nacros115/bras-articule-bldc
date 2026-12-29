"""Plans 2D de toutes les pieces actuelles du bras PULPY, pour Autodesk Fusion 360 (et tout logiciel de CAO).

Pour chaque piece (STEP de cad/out/step) :
  - 3 vues orthogonales calculees par elimination des parties cachees (OpenCascade HLR) :
    face (XZ), dessus (XY), droite (YZ) ;
  - un DXF (mm, R2010) : calques VISIBLE, CACHE, COTES, TEXTE. Les cercles et arcs restent de vrais cercles / arcs
    (pas des polylignes), pour qu'ils soient exploitables dans une esquisse Fusion 360 ;
  - une planche dans le PDF recapitulatif (encombrements et diametres des percages).
Sorties : docs/plans/dxf/<groupe>/<piece>.dxf et docs/plans/plans_2D_bras_PULPY.pdf

    python cad/plans_2d.py            (depuis la racine du depot)
"""
import math, os, sys, datetime
import numpy as np
import cadquery as cq
import ezdxf
from ezdxf import units
from OCP.HLRBRep import HLRBRep_Algo, HLRBRep_HLRToShape
from OCP.HLRAlgo import HLRAlgo_Projector
from OCP.gp import gp_Ax2, gp_Pnt, gp_Dir
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages

STEP = "cad/out/step"
OUT = "docs/plans"
GROUPES = {
    "1_structure": ["base", "socle_large_240_patins", "equerre_epaule", "bras", "avant_bras_J3_J4_v2_trous_oblongs",
                    "console_poignet"],
    "2_actionneurs_J1_J3_NEMA17": ["carter_nema17_42x23", "carter_nema17_42x40", "flasque_nema17_42x23_vis_chc",
                                   "flasque_nema17_42x40_vis_chc", "solaire_nema17_42x23", "solaire_nema17_42x40",
                                   "satellite", "couronne_1etage", "couronne_2etages", "porte_sat_inter",
                                   "porte_sat_sortie", "flasque_porte_sat", "couvercle", "bride_sortie",
                                   "entretoise_1mm_reducteur_O64", "entretoise_1mm_reducteur_O67"],
    "3_poignet_J4_J5": ["carter_moteur_2805_poignet", "adaptateur_rotor_2805_poignet_v2_jeu", "solaire_entree_poignet",
                        "satellite_poignet", "couronne_1etage_poignet", "couronne_2etages_poignet",
                        "porte_sat_inter_poignet", "porte_sat_sortie_poignet", "flasque_porte_sat_poignet",
                        "couvercle_poignet", "bride_sortie_poignet", "support_encodeur_2805_poignet",
                        "porte_aimant_alesage_5.4_2805_poignet"],
    "4_pince": ["carter_moteur_2804_poignet", "adaptateur_rotor_2804_poignet", "support_encodeur_2804",
                "pince_adaptateur_vis_M3_2804", "pince_socle", "pince_plaque", "pince_fourche_M3", "pince_chariot_M3",
                "pince_doigt_x2", "pince_patin_TPU_x2", "pince_bielle_x2", "pince_biellette_basse_x2",
                "pince_biellette_haute_x2"],
    "5_electronique": ["plaque_FPB_3xMini"],
}
# vue : (nom, direction vers l'observateur, axe x de la vue)
VUES = [("Vue de face", (0, -1, 0), (1, 0, 0)), ("Vue de dessus", (0, 0, 1), (1, 0, 0)),
        ("Vue de droite", (1, 0, 0), (0, 1, 0))]


def hlr(shape, n, x):
    algo = HLRBRep_Algo(); algo.Add(shape.wrapped)
    algo.Projector(HLRAlgo_Projector(gp_Ax2(gp_Pnt(0, 0, 0), gp_Dir(*n), gp_Dir(*x))))
    algo.Update(); algo.Hide()
    h = HLRBRep_HLRToShape(algo)
    res = {}
    for cle, comps in (("vis", (h.VCompound(), h.OutLineVCompound(), h.Rg1LineVCompound())),
                       ("cach", (h.HCompound(), h.OutLineHCompound()))):
        ed = []
        for c in comps:
            if c is not None and not c.IsNull():
                ed += cq.Shape.cast(c).Edges()
        res[cle] = ed
    return res


def geom(edges):
    """Edges -> primitives 2D : ('L', p0, p1) | ('C', c, r) | ('A', c, r, a0, a1) | ('P', pts)."""
    out = []
    for e in edges:
        try:
            t = e.geomType()
            if t == "LINE":
                a, b = e.startPoint(), e.endPoint()
                if (a - b).Length > 1e-4: out.append(("L", (a.x, a.y), (b.x, b.y)))
            elif t == "CIRCLE":
                c = e.arcCenter(); r = e.radius()
                if abs(e.Length() - 2 * math.pi * r) < 1e-3:
                    out.append(("C", (c.x, c.y), r))
                else:
                    p0, pm, p1 = e.positionAt(0), e.positionAt(0.5), e.positionAt(1)
                    a0 = math.degrees(math.atan2(p0.y - c.y, p0.x - c.x)); a1 = math.degrees(math.atan2(p1.y - c.y, p1.x - c.x))
                    am = math.degrees(math.atan2(pm.y - c.y, pm.x - c.x))
                    # sens trigonometrique pour le DXF : si le milieu n'est pas entre a0 et a1 (ccw), on inverse
                    if (am - a0) % 360 > (a1 - a0) % 360: a0, a1 = a1, a0
                    out.append(("A", (c.x, c.y), r, a0, a1))
            else:
                pts = [e.positionAt(u) for u in np.linspace(0, 1, 40)]
                out.append(("P", [(p.x, p.y) for p in pts]))
        except Exception:
            pass
    return out


def bornes(prims):
    xs, ys = [], []
    for p in prims:
        if p[0] == "L": xs += [p[1][0], p[2][0]]; ys += [p[1][1], p[2][1]]
        elif p[0] in "CA": xs += [p[1][0] - p[2], p[1][0] + p[2]]; ys += [p[1][1] - p[2], p[1][1] + p[2]]
        else: xs += [q[0] for q in p[1]]; ys += [q[1] for q in p[1]]
    return (min(xs), min(ys), max(xs), max(ys)) if xs else (0, 0, 0, 0)


def coords(prims, tol=0.25):
    """Abscisses / ordonnees caracteristiques d'une vue : extremites des segments, centres des cercles et arcs,
    extremites des arcs. Dedoublonnees a tol pres. Renvoie (xs, ys) tries."""
    X, Y = [], []
    for p in prims:
        if p[0] == "L":
            (a, b), (c, d) = p[1], p[2]
            if abs(a - c) < 1e-3: X.append(a)           # segment vertical : position en x
            if abs(b - d) < 1e-3: Y.append(b)           # segment horizontal : position en y
            if abs(a - c) >= 1e-3 and abs(b - d) >= 1e-3: X += [a, c]; Y += [b, d]
        elif p[0] in "CA":
            X.append(p[1][0]); Y.append(p[1][1])
    def ded(v):
        out = []
        for x in sorted(v):
            if not out or x - out[-1] > tol: out.append(x)
        return out
    return ded(X), ded(Y)


def cercles(prims, rmin=0.4):
    """{(diametre, 'O'|'R'): [centres]} pour les cercles complets (O) et les arcs (R)."""
    g = {}
    for p in prims:
        if p[0] == "C" and p[2] >= rmin: g.setdefault((round(2 * p[2], 2), "O"), []).append(p[1])
        elif p[0] == "A" and p[2] >= rmin: g.setdefault((round(p[2], 2), "R"), []).append(p[1])
    # meme centre et meme diametre : un seul (cercle vu deux fois)
    for k, v in g.items():
        u = []
        for c in v:
            if not any(abs(c[0] - a) < 0.05 and abs(c[1] - b) < 0.05 for a, b in u): u.append(c)
        g[k] = u
    return g


def diametres(prims, n=6):
    ds = sorted({round(2 * p[2], 2) for p in prims if p[0] == "C"}, reverse=True)
    return ds[:n]


def traiter(nom):
    sh = cq.importers.importStep(os.path.join(STEP, nom + ".step")).val()
    bb = sh.BoundingBox()
    sh = sh.translate(cq.Vector(-bb.xmin, -bb.ymin, -bb.zmin))   # piece dans le coin (0,0,0)
    vues = []
    for titre, n, x in VUES:
        r = hlr(sh, n, x)
        vis, cach = geom(r["vis"]), geom(r["cach"])
        vues.append((titre, vis, cach, bornes(vis + cach)))
    return vues, (bb.xlen, bb.ylen, bb.zlen)


def placer(vues, gap=45):
    """Disposition : face en haut a gauche, dessus en dessous, droite a droite de la face."""
    (_, _, _, bf), (_, _, _, bd), (_, _, _, br) = vues
    wf, hf = bf[2] - bf[0], bf[3] - bf[1]
    hd = bd[3] - bd[1]
    off = [(-bf[0], hd + gap - bf[1]), (-bd[0], -bd[1]), (wf + gap - br[0], hd + gap - br[1])]
    return off


def ecrire_dxf(nom, vues, dims, chemin):
    doc = ezdxf.new("R2010", setup=True); doc.units = units.MM
    doc.header["$INSUNITS"] = 4
    for cal, col, lt in (("VISIBLE", 7, "CONTINUOUS"), ("CACHE", 8, "DASHED"), ("COTES", 1, "CONTINUOUS"), ("TEXTE", 3, "CONTINUOUS")):
        doc.layers.add(cal, color=col, linetype=lt)
    msp = doc.modelspace()
    off = placer(vues)
    for (titre, vis, cach, b), (dx, dy) in zip(vues, off):
        for prims, cal in ((vis, "VISIBLE"), (cach, "CACHE")):
            for p in prims:
                a = {"layer": cal}
                if p[0] == "L": msp.add_line((p[1][0] + dx, p[1][1] + dy), (p[2][0] + dx, p[2][1] + dy), dxfattribs=a)
                elif p[0] == "C": msp.add_circle((p[1][0] + dx, p[1][1] + dy), p[2], dxfattribs=a)
                elif p[0] == "A": msp.add_arc((p[1][0] + dx, p[1][1] + dy), p[2], p[3], p[4], dxfattribs=a)
                else: msp.add_lwpolyline([(q[0] + dx, q[1] + dy) for q in p[1]], dxfattribs=a)
        x0, y0, x1, y1 = b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy
        if x1 - x0 > 0.5:
            msp.add_linear_dim(base=(x0, y0 - 8), p1=(x0, y0), p2=(x1, y0), dimstyle="EZDXF", dxfattribs={"layer": "COTES"}).render()
        if y1 - y0 > 0.5:
            msp.add_linear_dim(base=(x0 - 8, y0), p1=(x0, y0), p2=(x0, y1), angle=90, dimstyle="EZDXF", dxfattribs={"layer": "COTES"}).render()
        xs, ys = coords(vis)
        for x in xs:          # cotes ordonnees en x, origine = coin bas gauche de la vue
            msp.add_ordinate_x_dim(feature_location=(x + dx, y0), offset=(0, -14), origin=(x0, y0),
                                   dimstyle="EZDXF", dxfattribs={"layer": "COTES"}).render()
        for y in ys:
            msp.add_ordinate_y_dim(feature_location=(x0, y + dy), offset=(-14, 0), origin=(x0, y0),
                                   dimstyle="EZDXF", dxfattribs={"layer": "COTES"}).render()
        for (d, t), cs in cercles(vis).items():
            c = cs[0]; r = d / 2 if t == "O" else d
            txt = (f"{len(cs)}x " if len(cs) > 1 else "") + (f"%%c{d:g}" if t == "O" else f"R{d:g}")
            msp.add_text(txt, height=2, dxfattribs={"layer": "COTES"}).set_placement((c[0] + dx + r * 0.75, c[1] + dy + r * 0.75))
        msp.add_text(titre, height=3, dxfattribs={"layer": "TEXTE"}).set_placement((x0, y1 + 4))
    msp.add_text(f"PULPY - bras articule - {nom} - encombrement {dims[0]:.1f} x {dims[1]:.1f} x {dims[2]:.1f} mm - unite mm",
                 height=3.5, dxfattribs={"layer": "TEXTE"}).set_placement((0, -20))
    doc.saveas(chemin)


def tracer(ax, prims, dx, dy, **kw):
    for p in prims:
        if p[0] == "L": ax.plot([p[1][0] + dx, p[2][0] + dx], [p[1][1] + dy, p[2][1] + dy], **kw)
        elif p[0] == "C":
            t = np.linspace(0, 2 * math.pi, 64); ax.plot(p[1][0] + dx + p[2] * np.cos(t), p[1][1] + dy + p[2] * np.sin(t), **kw)
        elif p[0] == "A":
            a0, a1 = math.radians(p[3]), math.radians(p[4])
            if a1 < a0: a1 += 2 * math.pi
            t = np.linspace(a0, a1, 48); ax.plot(p[1][0] + dx + p[2] * np.cos(t), p[1][1] + dy + p[2] * np.sin(t), **kw)
        else:
            q = np.array(p[1]); ax.plot(q[:, 0] + dx, q[:, 1] + dy, **kw)


def cote(ax, a, b, txt, vertical=False, col="#b03000"):
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="<|-|>", color=col, lw=0.7, shrinkA=0, shrinkB=0, mutation_scale=6))
    m = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
    ax.text(m[0], m[1], txt, color=col, fontsize=7, ha="center", va="center", rotation=90 if vertical else 0,
            bbox=dict(fc="white", ec="none", pad=0.4))


def planche(pdf, groupe, nom, vues, dims):
    fig = plt.figure(figsize=(16.54, 11.69))
    ax = fig.add_axes([0.03, 0.05, 0.94, 0.86]); ax.set_aspect("equal"); ax.axis("off")
    off = placer(vues)
    tout = []
    for (titre, vis, cach, b), (dx, dy) in zip(vues, off):
        tracer(ax, cach, dx, dy, color="#9aa", lw=0.5, ls=(0, (3, 2)))
        tracer(ax, vis, dx, dy, color="#111", lw=0.9)
        x0, y0, x1, y1 = b[0] + dx, b[1] + dy, b[2] + dx, b[3] + dy
        S = max(x1 - x0, y1 - y0, 20)
        e = 0.05 * S                                   # ecart des lignes de cote
        fs = 5.2 if S < 80 else 5.8
        xs, ys = coords(vis)
        C = "#b03000"
        # cotes ordonnees : origine (0) au coin bas gauche, une valeur par arete / centre
        ax.plot([x0, x1], [y0 - e, y0 - e], color=C, lw=0.4)
        for i, x in enumerate(xs):
            X = x + dx
            ax.plot([X, X], [y0 - 0.25 * e, y0 - e], color=C, lw=0.35)
            ax.text(X, y0 - 1.1 * e - (i % 2) * 0.75 * e, f"{X - x0:.1f}", color=C, fontsize=fs, rotation=90,
                    ha="center", va="top")
        ax.plot([x0 - e, x0 - e], [y0, y1], color=C, lw=0.4)
        for i, y in enumerate(ys):
            Y = y + dy
            ax.plot([x0 - 0.25 * e, x0 - e], [Y, Y], color=C, lw=0.35)
            ax.text(x0 - 1.1 * e - (i % 2) * 0.75 * e, Y, f"{Y - y0:.1f}", color=C, fontsize=fs, ha="right", va="center")
        # encombrement
        cote(ax, (x0, y1 + 0.9 * e), (x1, y1 + 0.9 * e), f"{x1 - x0:.1f}")
        cote(ax, (x1 + 0.9 * e, y0), (x1 + 0.9 * e, y1), f"{y1 - y0:.1f}", vertical=True)
        # diametres et rayons, avec le nombre d'occurrences
        for (d, t), cs in cercles(vis).items():
            c = cs[0]; r = d / 2 if t == "O" else d
            txt = (f"{len(cs)}× " if len(cs) > 1 else "") + (f"Ø{d:g}" if t == "O" else f"R{d:g}")
            ax.annotate(txt, xy=(c[0] + dx + r * 0.707, c[1] + dy + r * 0.707),
                        xytext=(c[0] + dx + r * 0.707 + 0.06 * S, c[1] + dy + r * 0.707 + 0.04 * S),
                        fontsize=fs, color="#1b4f8a", arrowprops=dict(arrowstyle="-", color="#1b4f8a", lw=0.4),
                        bbox=dict(fc="white", ec="none", pad=0.2))
        ax.text(x0, y1 + 1.8 * e, titre, fontsize=9, fontweight="bold", color="#333")
        tout.append((x0 - 3.2 * e, y0 - 3.2 * e, x1 + 2.2 * e, y1 + 2.6 * e))
    X0 = min(t[0] for t in tout); Y0 = min(t[1] for t in tout); X1 = max(t[2] for t in tout); Y1 = max(t[3] for t in tout)
    ax.set_xlim(X0, X1); ax.set_ylim(Y0, Y1)
    fig.text(0.02, 0.955, nom, fontsize=15, fontweight="bold")
    fig.text(0.02, 0.925, f"{groupe.split('_', 1)[1].replace('_', ' ')}  ·  encombrement {dims[0]:.1f} × {dims[1]:.1f} × {dims[2]:.1f} mm"
             f"  ·  DXF : dxf/{groupe}/{nom}.dxf", fontsize=9, color="#444")
    fig.text(0.98, 0.015, f"PULPY · bras articulé · Nayel KHOUATRA · cotes en mm · trait plein = visible, pointillé = caché · cotes ordonnées depuis le coin bas gauche de chaque vue · "
             f"généré depuis cad/out/step ({datetime.date.today():%d/%m/%Y})", fontsize=7, ha="right", color="#666")
    pdf.savefig(fig); plt.close(fig)


def sommaire(pdf):
    fig = plt.figure(figsize=(16.54, 11.69))
    fig.text(0.04, 0.93, "PULPY · bras articulé · plans 2D des pièces", fontsize=20, fontweight="bold")
    fig.text(0.04, 0.895, "Une planche par pièce (vues de face, de dessus, de droite). Les mêmes vues existent en DXF "
             "(docs/plans/dxf/…) à importer dans Fusion 360 : Insérer > Insérer un DXF.\nPour une mise en plan "
             "complète dans Fusion 360 : importer le STEP de la pièce (cad/out/step), puis espace Dessin > À partir de la conception.",
             fontsize=9.5, color="#333", va="top")
    x, y = 0.04, 0.80
    for g, noms in GROUPES.items():
        fig.text(x, y, g.split("_", 1)[1].replace("_", " "), fontsize=11, fontweight="bold", color="#245"); y -= 0.028
        for n in noms:
            fig.text(x + 0.01, y, "• " + n, fontsize=8.5); y -= 0.021
            if y < 0.06: x += 0.32; y = 0.80
        y -= 0.012
        if y < 0.1: x += 0.32; y = 0.80
    pdf.savefig(fig); plt.close(fig)


def main():
    seul = sys.argv[1:]
    os.makedirs(OUT, exist_ok=True)
    pdfp = os.path.join(OUT, "plans_2D_bras_PULPY.pdf")
    with PdfPages(pdfp) as pdf:
        if not seul: sommaire(pdf)
        for g, noms in GROUPES.items():
            os.makedirs(os.path.join(OUT, "dxf", g), exist_ok=True)
            for nom in noms:
                if seul and nom not in seul: continue
                if not os.path.exists(os.path.join(STEP, nom + ".step")):
                    print("absent :", nom); continue
                vues, dims = traiter(nom)
                ecrire_dxf(nom, vues, dims, os.path.join(OUT, "dxf", g, nom + ".dxf"))
                planche(pdf, g, nom, vues, dims)
                print("ok", g, nom, " ".join(f"{d:.1f}" for d in dims), flush=True)
    print("PDF :", pdfp)


if __name__ == "__main__":
    main()
