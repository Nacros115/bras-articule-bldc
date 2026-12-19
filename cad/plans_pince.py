"""Plans cotes de la pince (PDF A4 paysage) : ensemble + une planche par piece imprimee."""
import sys, math
sys.path.insert(0, "/home/claude/bras-articule-bldc/cad")
import numpy as np, cadquery as cq
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
from matplotlib.backends.backend_pdf import PdfPages
import gripper as G

TH = G.theta_default()          # ouverture 10 mm
PARTS = {n: s for n, s, c in G.parts()}
A4 = (11.69, 8.27)


def section(shape, plane):
    """plane : ('y', c) -> coupe XZ ; ('z', c) -> coupe XY. Renvoie [(pts Nx2, edge)]."""
    ax, c = plane
    if ax == "y":
        f = cq.Face.makePlane(600, 600, basePnt=cq.Vector(0, c, 0), dir=cq.Vector(0, 1, 0))
        uv = lambda v: (v.x, v.z)
    else:
        f = cq.Face.makePlane(600, 600, basePnt=cq.Vector(0, 0, c), dir=cq.Vector(0, 0, 1))
        uv = lambda v: (v.x, v.y)
    sec = shape.val().intersect(f)
    out = []
    for e in sec.Edges():
        n = 60 if e.geomType() != "LINE" else 2
        pts = np.array([uv(e.positionAt(t)) for t in np.linspace(0, 1, n)])
        circ = None
        if e.geomType() == "CIRCLE":
            cen = e.arcCenter(); r = e.radius()
            if abs(e.Length() - 2 * math.pi * r) < 0.05:
                circ = (uv(cen), r)
        out.append((pts, circ))
    return out


def draw_sec(ax, secs, col="k", lw=1.2, fill=None):
    for pts, circ in secs:
        ax.plot(pts[:, 0], pts[:, 1], color=col, lw=lw, solid_capstyle="round")


def holes_of(secs):
    hs = []
    for _, circ in secs:
        if circ:
            (x, y), r = circ
            if not any(abs(x - a) < 0.05 and abs(y - b) < 0.05 and abs(r - c) < 0.05 for a, b, c in hs):
                hs.append((x, y, r))
    return hs


def dim(ax, p0, p1, off, txt=None, col="#b03000"):
    """Cote entre p0 et p1, decalee de off (vecteur)."""
    p0, p1, off = np.array(p0), np.array(p1), np.array(off)
    a, b = p0 + off, p1 + off
    ax.plot([p0[0], a[0]], [p0[1], a[1]], color=col, lw=0.5)
    ax.plot([p1[0], b[0]], [p1[1], b[1]], color=col, lw=0.5)
    ax.annotate("", xy=b, xytext=a, arrowprops=dict(arrowstyle="<|-|>", color=col, lw=0.8, shrinkA=0, shrinkB=0, mutation_scale=7))
    L = np.linalg.norm(p1 - p0)
    m = (a + b) / 2
    ang = math.degrees(math.atan2(b[1] - a[1], b[0] - a[0]))
    if ang > 90: ang -= 180
    if ang < -90: ang += 180
    ax.text(m[0], m[1], txt or f"{L:.1f}", color=col, fontsize=8, ha="center", va="bottom", rotation=ang,
            rotation_mode="anchor", bbox=dict(fc="white", ec="none", pad=0.5))


def frame(fig, title, sub=""):
    fig.text(0.02, 0.965, title, fontsize=16, fontweight="bold")
    if sub:
        fig.text(0.02, 0.935, sub, fontsize=9.5, color="#444")
    fig.text(0.98, 0.015, "Pince à biellettes · bras PULPY_GEMINI_ELRS · cotes en mm · générées depuis cad/gripper.py (18/12/2026)",
             fontsize=7.5, ha="right", color="#666")


def setup(ax, title):
    ax.set_aspect("equal"); ax.set_title(title, fontsize=10.5, loc="left")
    ax.grid(True, lw=0.3, color="#ddd"); ax.tick_params(labelsize=7)


def link_sheet(pdf, name, label, layer, note):
    s = PARTS[name]; y0, y1 = layer; c = (y0 + y1) / 2
    secs = section(s, ("y", c)); hs = holes_of(secs)
    fig = plt.figure(figsize=A4); frame(fig, label, note)
    ax = fig.add_axes([0.05, 0.08, 0.55, 0.82]); setup(ax, f"Vue de face (plan XZ) · épaisseur {y1 - y0:.1f} mm (y = {y0:+.1f} … {y1:+.1f})")
    draw_sec(ax, secs)
    hs = sorted(hs, key=lambda h: (h[1], h[0]))
    for i, (x, z, r) in enumerate(hs):
        ax.plot([x - r * 1.6, x + r * 1.6], [z, z], color="#3060c0", lw=0.5, ls="-.")
        ax.plot([x, x], [z - r * 1.6, z + r * 1.6], color="#3060c0", lw=0.5, ls="-.")
        ax.text(x + r + 0.8, z + r + 0.4, f"T{i + 1}  Ø{2 * r:.1f}", fontsize=8.5, color="#3060c0", fontweight="bold")
    for i in range(len(hs) - 1):
        p0, p1 = np.array(hs[i][:2]), np.array(hs[i + 1][:2])
        d = p1 - p0; nrm = np.array([-d[1], d[0]]) / np.linalg.norm(d)
        dim(ax, p0, p1, nrm * 7)
    if len(hs) == 3:
        dim(ax, hs[0][:2], hs[2][:2], np.array([-1, 0]) * 0 + (np.array([-(hs[2][1] - hs[0][1]), hs[2][0] - hs[0][0]]) /
            np.linalg.norm(np.array(hs[2][:2]) - np.array(hs[0][:2]))) * -7)
    bb = s.val().BoundingBox()
    ax.set_xlim(bb.xmin - 14, bb.xmax + 14); ax.set_ylim(bb.zmin - 10, bb.zmax + 10)
    tx = fig.add_axes([0.63, 0.08, 0.35, 0.82]); tx.axis("off")
    rows = [["Trou", "Ø", "x", "z", "rôle"]]
    for i, (x, z, r) in enumerate(hs):
        role = "goupille serrée (Ø2,9)" if abs(2 * r - G.PIN_PRESS) < 0.05 else "pivot libre (Ø3,2)"
        rows.append([f"T{i + 1}", f"{2 * r:.1f}", f"{x - hs[0][0]:+.2f}", f"{z - hs[0][1]:+.2f}", role])
    t = tx.table(cellText=rows[1:], colLabels=rows[0], loc="upper left", cellLoc="center", colWidths=[.12, .12, .17, .17, .42])
    t.auto_set_font_size(False); t.set_fontsize(9); t.scale(1, 1.5)
    txt = (f"Coordonnées relatives à T1.\n\nEncombrement : {bb.xlen:.1f} × {bb.zlen:.1f} mm, épaisseur {bb.ylen:.1f} mm.\n"
           f"Rayon des bouts : voir contour (largeur constante).\n\nQuantité : 2 (A = gauche, B = droite, symétriques).\n"
           f"Impression : à plat, 100 % de remplissage, PETG.\nGoupilles acier Ø3 × 8 mm.")
    tx.text(0, 0.55, txt, fontsize=9.5, va="top")
    pdf.savefig(fig); plt.close(fig)


def generic_sheet(pdf, name, label, cuts, note, qty="1"):
    s = PARTS[name]; bb = s.val().BoundingBox()
    fig = plt.figure(figsize=A4); frame(fig, label, note)
    n = len(cuts)
    allh = []
    for k, (plane, ttl) in enumerate(cuts):
        ax = fig.add_axes([0.04 + k * (0.62 / n), 0.10, 0.60 / n - 0.01, 0.80])
        secs = section(s, plane)
        setup(ax, ttl)
        draw_sec(ax, secs)
        hs = holes_of(secs)
        for (x, y, r) in hs:
            ax.text(x, y, f"Ø{2 * r:.1f}", fontsize=7, color="#3060c0", ha="center", va="center",
                    bbox=dict(fc="white", ec="none", pad=0.2, alpha=.8))
            allh.append((plane[0], plane[1], x, y, r))
        if plane[0] == "y":
            u0, u1, v0, v1 = bb.xmin, bb.xmax, bb.zmin, bb.zmax
        else:
            u0, u1, v0, v1 = bb.xmin, bb.xmax, bb.ymin, bb.ymax
        dim(ax, (u0, v0), (u1, v0), (0, -4))
        dim(ax, (u1, v0), (u1, v1), (4, 0))
        ax.set_xlim(u0 - 9, u1 + 12); ax.set_ylim(v0 - 9, v1 + 6)
    tx = fig.add_axes([0.68, 0.10, 0.30, 0.80]); tx.axis("off")
    seen, rows = set(), []
    for pl, c, x, y, r in allh:
        key = (round(x, 1), round(y, 1), round(r, 2), pl)
        if key in seen: continue
        seen.add(key)
        rows.append([f"{'XZ' if pl == 'y' else 'XY'} @{pl}={c:+.1f}", f"{2 * r:.1f}", f"{x:+.1f}", f"{y:+.1f}"])
    rows = rows[:22]
    if rows:
        t = tx.table(cellText=rows, colLabels=["coupe", "Ø", "x / u", "z / y"], loc="upper left", cellLoc="center",
                     colWidths=[.36, .18, .23, .23])
        t.auto_set_font_size(False); t.set_fontsize(8); t.scale(1, 1.25)
    tx.text(0, 0.0, f"Encombrement : {bb.xlen:.1f} (x) × {bb.ylen:.1f} (y) × {bb.zlen:.1f} (z) mm\n"
                    f"Coordonnées dans le repère de la pince (origine : centre du dessus de la bride J5).\nQuantité : {qty}",
            fontsize=9, va="bottom")
    pdf.savefig(fig); plt.close(fig)


def assembly_sheet(pdf):
    fig = plt.figure(figsize=A4)
    frame(fig, "Pince : plan d'ensemble et cinématique (ouverture 10 mm)",
          "Vue de face (plan XZ), toutes les couches superposées. Repère : origine au centre du dessus de la bride de J5, z vers les doigts, x = ouverture.")
    ax = fig.add_axes([0.03, 0.07, 0.55, 0.85]); setup(ax, "")
    cols = {"biellette_basse": "#2f6fb0", "biellette_haute": "#5aa0e0", "bielle": "#c9a000", "doigt": "#2f8f55",
            "chariot": "#e07010", "fourche": "#888", "socle": "#aaa", "patin": "#555", "adaptateur": "#b03030"}
    for nm, s in PARTS.items():
        key = next((k for k in cols if nm.startswith(k)), None)
        if not key: continue
        bb = s.val().BoundingBox(); c = (bb.ymin + bb.ymax) / 2
        if key in ("fourche", "socle"): c = G.Y_CHEEK[0] + 1.5 if key == "fourche" else 0.0
        try:
            draw_sec(ax, section(s, ("y", c)), col=cols[key], lw=1.0)
        except Exception:
            pass
    pts = {}
    for sx, n in ((-1, "A"), (1, "B")):
        a, cpt, f, e = G._pts(TH, sx)
        pts.update({f"A{n}": a, f"B{n}": (a[0], G.B_Z), f"C{n}": cpt, f"D{n}": (cpt[0], cpt[1] + G.H_PAR), f"E{n}": e, f"F{n}": f})
    for k, (x, z) in pts.items():
        ax.plot(x, z, "o", ms=5, mfc="white", mec="#c00000", mew=1.5)
        ax.text(x + (1.2 if x > 0 else -1.2), z + 1.0, k[0], color="#c00000", fontsize=10, fontweight="bold",
                ha="left" if x > 0 else "right")
    ax.set_xlim(-45, 45); ax.set_ylim(G.Z_ROTOR - 5, G.A_Z + 85)
    tx = fig.add_axes([0.60, 0.07, 0.38, 0.85]); tx.axis("off")
    rows = []
    for n in ("A", "B", "C", "D", "E", "F"):
        x, z = pts[n + "B"]
        rows.append([n, f"±{abs(x):.2f}", f"{z:.2f}"])
    t = tx.table(cellText=rows, colLabels=["pivot", "x (doigt A : −, B : +)", "z"], loc="upper left", cellLoc="center",
                 colWidths=[.15, .5, .3])
    t.auto_set_font_size(False); t.set_fontsize(9.5); t.scale(1, 1.45)
    lay = [["doigts", f"{G.Y_FINGER[0]:+.1f} … {G.Y_FINGER[1]:+.1f}"], ["biellettes basses + manivelles", f"{G.Y_LOW[0]:+.1f} … {G.Y_LOW[1]:+.1f}"],
           ["biellettes hautes", f"{G.Y_UP[0]:+.1f} … {G.Y_UP[1]:+.1f}"], ["bielles", f"{G.Y_ROD[0]:+.1f} … {G.Y_ROD[1]:+.1f}"],
           ["tenons du chariot", f"{G.Y_BOSS[0]:+.1f} … {G.Y_BOSS[1]:+.1f}"], ["flasques fixes (fourche)", f"±{G.Y_CHEEK[0]:.1f} … ±{G.Y_CHEEK[1]:.1f}"]]
    t2 = tx.table(cellText=lay, colLabels=["couche (épaisseur en y)", "y (mm)"], bbox=[0, 0.30, 1, 0.33], cellLoc="center")
    t2.auto_set_font_size(False); t2.set_fontsize(9)
    tx.text(0, 0.27,
            f"Liaisons : A–C biellette basse (L = {G.L:.0f}), B–D biellette haute (L = {G.L:.0f}, parallèle),\n"
            f"A–F manivelle (R = {G.CR:.0f}, calée {math.degrees(G.DELTA):.0f}° sur A–C), E–F bielle (L = {G.ROD:.0f}),\n"
            f"E = tenon du chariot (x = ±{G.EX}). A–B = C–D = {G.H_PAR:.0f} mm (parallélogramme : le doigt reste vertical).\n\n"
            f"Goupilles acier Ø3 × 8 : trou Ø{G.PIN_FREE} = pivot libre, Ø{G.PIN_PRESS} = serrage.\n"
            f"Ouverture 1 à 60 mm entre patins ; course du chariot ≈ 8,9 mm (tige M4).", fontsize=9, va="top")
    pdf.savefig(fig); plt.close(fig)


with PdfPages("/home/claude/maj5010/plans_pince_cotes.pdf") as pdf:
    assembly_sheet(pdf)
    link_sheet(pdf, "biellette_basse_B", "Biellette basse + manivelle (×2)", G.Y_LOW,
               "Trous : F (manivelle, goupille serrée), A (pivot fixe sur la fourche), C (doigt).")
    link_sheet(pdf, "biellette_haute_B", "Biellette haute (×2)", G.Y_UP, "Trous : B (pivot fixe sur la fourche), D (doigt).")
    link_sheet(pdf, "bielle_B", "Bielle chariot → manivelle (×2)", G.Y_ROD, "Trous : E (tenon du chariot), F (manivelle).")
    generic_sheet(pdf, "doigt_B", "Doigt (×2, A et B symétriques)",
                  [(("y", 0.0), "Coupe XZ à y = 0"), (("y", 8.0), "Coupe XZ à y = +8 (zone du patin)")],
                  "Le doigt A est le symétrique de B par rapport au plan x = 0 (bout recourbé de l'autre côté).", "2")
    generic_sheet(pdf, "chariot", "Chariot (écrou M4 captif)",
                  [(("y", 0.0), "Coupe XZ à y = 0"), (("z", (lambda b: (b.zmin + b.zmax) / 2)(PARTS['chariot'].val().BoundingBox())), "Coupe XY à mi-hauteur")],
                  "Écrou M4 introduit par le côté, tenons E avec goupilles serrées.")
    fb = PARTS["fourche_pince"].val().BoundingBox()
    generic_sheet(pdf, "fourche_pince", "Fourche (flasques fixes des pivots A et B)",
                  [(("y", G.Y_CHEEK[0] + 1.5), f"Coupe XZ à y = {G.Y_CHEEK[0] + 1.5:.1f} (flasque)"), (("z", fb.zmin + 1.0), "Coupe XY à la base")],
                  "Vis M3 à tête bouton noyées dans les bossages.")
    sb = PARTS["socle_pince"].val().BoundingBox()
    generic_sheet(pdf, "socle_pince", "Socle moteur 2804",
                  [(("y", 0.0), "Coupe XZ à y = 0"), (("z", sb.zmin + 2.0), "Coupe XY à la collerette")],
                  "4 × M3×8 tête bouton (noyées) dans les inserts de la plaque.")
    pb = PARTS["plaque_pince"].val().BoundingBox()
    generic_sheet(pdf, "plaque_pince", "Plaque de pince (sur la bride de J5)",
                  [(("z", (pb.zmin + pb.zmax) / 2), "Coupe XY à mi-épaisseur"), (("y", 0.0), "Coupe XZ à y = 0")],
                  "Vis fraisées vers la bride J5 + inserts M3 pour le socle.")
    ab = PARTS["adaptateur_tige"].val().BoundingBox()
    generic_sheet(pdf, "adaptateur_tige", "Adaptateur rotor 2804 → tige M4",
                  [(("y", 0.0), "Coupe XZ à y = 0"), (("z", ab.zmin + 1.0), "Coupe XY près de la base")],
                  "Tige M4 freinée au frein-filet fort.")
    generic_sheet(pdf, "patin_B", "Patin TPU 95A (×2)",
                  [(("x", 0) if False else ("y", 0.0), "Coupe XZ à y = 0"), (("z", PARTS['patin_B'].val().BoundingBox().zmin + 2.0), "Coupe XY")],
                  "Imprimé en TPU 95A. Capteur DFRobot SEN0705 collé dessous.", "2")
print("ok")
