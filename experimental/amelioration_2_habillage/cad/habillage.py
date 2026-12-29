"""Amelioration 2 (EXPERIMENTAL, jamais imprimee) : habillage du bras. On ne voit plus ni cartes, ni moteurs J1-J3, ni cables
jusqu'au bout de l'avant-bras. Les pieces du bras ne changent pas : seules 10 vis M3 sont plus longues.

  capot_socle       cloche ventilee sur le socle 240, enferme la carte FPB, les drivers et J1
  capot_epaule      cape glissee par l'arriere sur J2
  manchon_coude     tube autour de J3
  coque_bras        couvercle de la face exterieure du bras
  coque_avant_bras  couvercle de la face exterieure de l'avant-bras

Les cables passent dans l'espace annulaire (7,5 mm) entre le carter de J2 / J3 et son manchon : l'articulation les vrille
au lieu de les tirer.      python3 habillage.py  -> STL / STEP + controles (15 min) ; option « export » : sans les controles
"""
import math, os, sys
ICI = os.path.dirname(os.path.abspath(__file__)); CAD = os.path.join(ICI, "..", "..", "..", "cad"); sys.path.insert(0, CAD)
import cadquery as cq
import arm
from params import P
p = P(); G = arm.geometry(p); W = arm.wrist_geometry(p)
H, L1, L2, T = G["H"], p.L1, p.L2, p.link_t
Z3, Z4 = H + L1, H + L1 + L2
E = 1.2                       # paroi des coques (3 perimetres de 0,4)
RI, RO = 41.0, 42.2           # manchons : rayon interieur / exterieur
YB0, YB1 = G["yl"], G["yl"] + T        # plaque du bras (Y)
S45 = math.sqrt(0.5)


def box(x0, x1, y0, y1, z0, z1): return cq.Workplane("XY").box(x1-x0, y1-y0, z1-z0, centered=False).translate((x0, y0, z0))
def ycyl(r, y0, y1, x, z): return cq.Workplane("XZ").center(x, z).circle(r).extrude(-(y1-y0)).translate((0, y0, 0))
def zcyl(r, z0, z1, x=0, y=0): return cq.Workplane("XY").center(x, y).circle(r).extrude(z1-z0).translate((0, 0, z0))
def grille(x, y, z, n=5, pas=6.5, d=4.5):
    """Trous d'aeration traversant une paroi perpendiculaire a X, centres en (y, z)."""
    pts = [(y+(i-(n-1)/2)*pas, z+(j-(n-1)/2)*pas) for i in range(n) for j in range(n)]
    return cq.Workplane("YZ").pushPoints(pts).circle(d/2).extrude(24).translate((x-12, 0, 0))


# ------------------------------------------------------------------ socle
ZS, HV = 97.0, 48.0           # dessus du capot (la tourelle tourne a 99,3) ; hauteur de la partie droite
D_OUV = 88.0                  # jeu de 10 mm autour de J1 pour les cables ; laisse aussi passer la tourelle de la base J1 creuse
def capot_socle(d_ouv=D_OUV, HV=HV, haut=98.0):
    e = 1.6; a = 240.6 + 2*e
    def forme(m, z0, zt):     # m = retrait de paroi
        s = cq.Workplane("XY").rect(a-2*m, a-2*m).extrude(HV-z0).translate((0, 0, z0)).edges("|Z").fillet(15+e-m)
        t = (cq.Workplane("XY").workplane(offset=HV).sketch().rect(a-2*m, a-2*m).vertices().fillet(15+e-m).finalize().placeSketch(
             cq.Sketch().rect(a-2*m, a-2*m).vertices().fillet(15+e-m), cq.Sketch().rect(haut-2*m, haut-2*m).vertices().fillet(42-m).moved(cq.Location(cq.Vector(0, 0, zt-HV)))).loft())
        return s.union(t)
    c = forme(0, -6.0, ZS).cut(forme(e, -7.0, ZS-e))
    c = c.cut(zcyl(d_ouv/2, ZS-10, ZS+5))
    # 4 colonnes : vissees par dessous a travers les trous de table (+-105) du socle
    for sx in (-1, 1):
        for sy in (-1, 1):
            q = zcyl(5.0, 0.2, 30, sx*105, sy*105)
            q = q.union(box(0, 16, -1.2, 1.2, 0.2, 30).rotate((0, 0, 0), (0, 0, 1), math.degrees(math.atan2(sy, sx))).translate((sx*105, sy*105, 0)))
            c = c.union(q.intersect(forme(0.2, -7.0, ZS))).cut(zcyl(1.3, 0, 22, sx*105, sy*105))
    # ouies : bas des 4 faces (entree) et toit (sortie), + sortie des cables cote -X
    for k in range(-6, 7):
        if abs(k) >= 2:
            for s in (-1, 1): c = c.cut(box(s*(a/2)-6, s*(a/2)+6, k*13-2, k*13+2, 14, 36))
        for s in (-1, 1): c = c.cut(box(k*13-2, k*13+2, s*(a/2)-6, s*(a/2)+6, 14, 36))
    for k in range(-3, 4):
        for ang in (0, 90, 180, 270):
            c = c.cut(box(80, 106, k*11-1.8, k*11+1.8, 50, 100).rotate((0, 0, 0), (0, 0, 1), ang))
    c = c.cut(box(-a/2-3, -a/2+5, -13, 13, -7, 10))                    # alimentation + USB
    return c


def capot_socle_j1_creuse():
    """Variante plus haute pour la base J1 creuse de l'amelioration 1 (moteur deporte cote +Y)."""
    return capot_socle(HV=60.0, haut=126.0).cut(zcyl(12.5, ZS-10, ZS+5, 0, 48.1))    # le bout du pignon affleure le toit


# ------------------------------------------------------------------ epaule (tourne avec J1)
YA = -36.0
def capot_epaule():
    def arche(r, y0, y1, zb):          # profil d'un seul tenant : demi-cercle + 2 joues droites
        return cq.Workplane("XZ").moveTo(-r, zb).lineTo(-r, H).threePointArc((0, H+r), (r, H)).lineTo(r, zb).close().extrude(-(y1-y0)).translate((0, y0, 0))
    c = arche(RO, YA-E, YB0-2.8, 99.8).cut(arche(RI, YA, YB0, 99)).cut(box(-50, 50, 30, 130, 90, H-15))
    for sx, sz in ((-1, 1), (1, 1), (-1, -1), (1, -1)):                # 2 vis de J2 rallongees : bossages d'appui sur l'equerre
        if sx*sz > 0: continue
        x, z = sx*26*S45, H+sz*26*S45
        c = c.union(ycyl(5.0, YA-E, arm.YP-0.0, x, z)).cut(ycyl(1.7, YA-5, 0, x, z)).cut(ycyl(3.2, YA-5, YA+2.0, x, z))
    for k in range(-2, 3):                                             # ouies arriere
        c = c.cut(box(k*9-2, k*9+2, YA-3, YA+0.5, 108, 122))
    return c.cut(grille(RI, 30.7, H))                                   # ventilateur de J2


# ------------------------------------------------------------------ coude (solidaire du bras)
YM0, YM1 = 6.5, YB0-2.3
ANGL = (90, 0, 180)           # pattes de liaison manchon / coque du bras
def manchon_coude():
    c = ycyl(RO, YM0, YM1, 0, Z3).cut(ycyl(RI, YM0-1, YM1+1, 0, Z3)).cut(grille(RI, 76.1, Z3))
    for a in ANGL: c = c.cut(ycyl_rad(1.1, 30, 50, a, YM1-4.5))
    return c

def ycyl_rad(r, r0, r1, ang, y):
    return cq.Workplane("YZ").workplane(offset=r0).center(y, 0).circle(r).extrude(r1-r0).rotate((0, 0, 0), (0, 1, 0), -ang).translate((0, 0, Z3))


def silh(y0, y1, zone, m=0.0):
    """Silhouette d'une coque (disques + tige) entre y0 et y1 ; m = retrait."""
    za, ra, zb, rb, xa, xb = zone
    return ycyl(ra-m, y0, y1, 0, za).union(ycyl(rb-m, y0, y1, 0, zb)).union(box(xa+m, xb-m, y0, y1, za, zb))

ZB = (H, RO, Z3, RO, -34.0, 26.0)
YC = YB1 + 11.0               # fond interieur de la coque du bras
def coque_bras():
    c = silh(YB0-2.0, YC+E, ZB).cut(silh(YB0-3, YC, ZB, E))
    # au coude, 3 pattes entrent dans le manchon (vis M2 x 5 radiales)
    for a in ANGL:
        s = ycyl(RI-0.2, YB0-14, YC, 0, Z3).cut(ycyl(RI-2.6, YB0-15, YC+1, 0, Z3))
        s = s.intersect(box(30, 45, YB0-14, YC+0.5, -6, 6).rotate((0, 0, 0), (0, 1, 0), -a).translate((0, 0, Z3)))
        c = c.union(s).cut(ycyl_rad(0.8, 30, RI+0.1, a, YM1-4.5))
    for z0, bc, coins in ((Z3, 26, ((1, 1), (-1, -1))), (H, 20, ((1, 1), (-1, -1)))):     # 2 vis de J3 + 2 vis de J2 rallongees
        for sx, sz in coins:
            x, z = sx*bc*S45, z0+sz*bc*S45
            c = c.union(ycyl(4.6, YB1, YC+E, x, z)).cut(ycyl(1.7, YB1-1, YC+5, x, z)).cut(ycyl(3.2, YC-2.0, YC+5, x, z))
    return c


# ------------------------------------------------------------------ avant-bras
YF1 = W["y_fa"]; YF0 = YF1 - T; YD = YF0 - 10.0
R4 = 29.2                     # la console du poignet balaie a partir de 30 mm autour de J4
def coque_avant_bras():
    def vol(m, y0, ytige, yj3):
        zt = Z4 - 38.0        # au-dela, la coque reste dans l'epaisseur de la plaque
        s = ycyl(RO-m, y0, yj3, 0, Z3).union(box(-32+m, 24-m, y0, ytige, Z3, zt-m))
        return s.union(ycyl(R4-m, y0, min(YF0, yj3), 0, Z4)).union(box(-20+m, 20-m, y0, min(YF0, yj3), Z3, Z4))
    c = vol(0, YD-E, YF1+2, YM0-1.2).cut(vol(E, YD, YF1+3, YM0))
    c = c.cut(box(-27, 22.5, YF1+1, YM0, Z3+30, Z3+45))    # la tige de l'avant-bras passe pendant le montage
    c = c.cut(box(-27, 27, YF0-0.02, YF1+4, Z4-41, Z4-30)) # la tige se referme sans toucher la plaque
    for z0, bc, coins in ((Z4, 21, ((1, 1), (-1, -1))), (Z3, 20, ((1, -1), (-1, 1)))):
        for sx, sz in coins:
            x, z = sx*bc*S45, z0+sz*bc*S45
            c = c.union(ycyl(4.6, YD-E, YF0, x, z)).cut(ycyl(1.7, YD-5, YF0+1, x, z)).cut(ycyl(3.2, YD-5, YD+2.0, x, z))
    return c.cut(box(-40, -20, YD, YF0+0.1, Z4-9, Z4+9))    # sortie des cables du poignet


PIECES = {"capot_socle": capot_socle, "capot_epaule": capot_epaule, "manchon_coude": manchon_coude, "coque_bras": coque_bras, "coque_avant_bras": coque_avant_bras}


def bras_pieces():
    """Pieces du bras (pose zero) par segment mobile."""
    S = arm.structure(p); loc = arm.placements(p); R = {"fixe": [], "tourelle": [], "bras": [], "avant": [], "poignet": []}
    porteur = ["fixe", "tourelle", "bras", "avant", "poignet"]
    mobile = ("bride_sortie",)
    for j in range(5):
        for n, s, _ in arm.actuator_dims(p, j)[0]:
            if n.startswith(("satellite", "flasque_0", "flasque_1", "solaire", "porte_sat", "carte_as", "porte_aimant", "adaptateur")): continue   # internes
            seg = j + (0 if n not in mobile else 1)
            sh = (s.val() if hasattr(s, "val") else s).moved(loc[j])
            R[porteur[min(seg, 4)]].append((f"J{j+1}_{n}", sh))
    for n, seg in (("equerre_epaule", "tourelle"), ("bras", "bras"), ("avant_bras", "avant"), ("console_poignet", "poignet")): R[seg].append((n, S[n].val()))
    return R


def vol_commun(a, b):
    A, B = a.BoundingBox(), b.BoundingBox()
    if A.xmin > B.xmax or B.xmin > A.xmax or A.ymin > B.ymax or B.ymin > A.ymax or A.zmin > B.zmax or B.zmin > A.zmax: return 0.0
    return a.intersect(b).Volume()


if __name__ == "__main__":
    from cadquery import exporters, importers
    C = {n: f() for n, f in PIECES.items()}; V = {n: s.val() for n, s in C.items()}
    print("--- pieces"); tot = 0
    for n, s in C.items():
        b = V[n].BoundingBox(); m = V[n].Volume()/1000*1.27; tot += m
        print(f"{n:18s} valide {V[n].isValid()}  corps {len(s.solids().vals())}  {b.xlen:.0f} x {b.ylen:.0f} x {b.zlen:.0f} mm  {m:.0f} g (PETG plein)")
    ROTI = {"capot_socle": ((1, 0, 0), 180), "capot_epaule": ((1, 0, 0), 90), "manchon_coude": ((1, 0, 0), 90), "coque_bras": ((1, 0, 0), -90), "coque_avant_bras": ((1, 0, 0), 90)}
    ROTI["capot_socle_j1_creuse"] = ROTI["capot_socle"]
    for n, s in list(C.items())+[("capot_socle_j1_creuse", capot_socle_j1_creuse())]:
        ax, a = ROTI[n]; q = s.rotate((0, 0, 0), ax, a); q = q.translate((0, 0, -q.val().BoundingBox().zmin))
        exporters.export(q, os.path.join(ICI, "..", "stl", n+".stl"), tolerance=0.05, angularTolerance=0.15); exporters.export(s, os.path.join(ICI, "..", "step", n+".step"))
    if "export" in sys.argv: sys.exit()
    B = bras_pieces(); ko = 0
    def test(txt, a, lst):
        global ko
        r = [(n, round(v, 1)) for n, s in lst for v in [vol_commun(a, s)] if v > 0.5]; ko += bool(r); print("KO" if r else "OK", txt, r if r else "")
    D = {"capot_epaule": "tourelle", "manchon_coude": "bras", "coque_bras": "bras", "coque_avant_bras": "avant"}
    print("--- pose zero : chaque coque contre tout le bras")
    tout = [x for l in B.values() for x in l]
    for n in V: test(n, V[n], tout)
    N = list(V)
    for i in range(5):
        for k in range(i+1, 5): test(f"{N[i]} / {N[k]}", V[N[i]], [(N[k], V[N[k]])])
    import support_cartes as SC
    soc = importers.importStep(os.path.join(CAD, "out", "step", "socle_large_240_patins.step")).val()
    pla = SC.plaque_unique_3mini().translate((0, 0, SC.T)).val(); vol_cartes = [("carte_FPB+cables", box(88-27, 88+27, -43, 43, 10, 42).val())]+[("Mini", box(105-13, 118, y-13, y+13, 9, 34).val()) for y in (62.4, -62.4)]
    test("capot_socle contre socle 240, plaque et volume des cartes", V["capot_socle"], [("socle", soc), ("plaque", pla)]+vol_cartes)
    print("--- montage : chaque coque glisse jusqu'a sa place")
    for n, ay, contre in (("capot_epaule", -1, B["tourelle"]), ("manchon_coude", -1, [x for x in B["bras"]]), ("coque_bras", 1, B["bras"]+[("manchon", V["manchon_coude"])]), ("coque_avant_bras", -1, B["avant"])):
        r = set()
        for d in (2, 6, 12, 25, 45, 70, 100, 140): r |= {m for m, s in contre if vol_commun(V[n].moved(cq.Location(cq.Vector(0, ay*d, 0))), s) > 0.5}
        ko += bool(r); print("KO" if r else "OK", n, sorted(r) if r else "")
    print("--- debattements"); rot = lambda s, z, a: s.rotate(cq.Vector(0, 0, z), cq.Vector(0, 1, z), a)
    socle = [("capot_socle", V["capot_socle"])]+B["fixe"]
    g_bras = B["bras"]+[(n, V[n]) for n in ("manchon_coude", "coque_bras")]
    g_av = B["avant"]+[("coque_avant_bras", V["coque_avant_bras"])]; g_poi = B["poignet"]
    g_tour = B["tourelle"]+[("capot_epaule", V["capot_epaule"])]
    def libre(g, z, contre, pas, lim):
        res = []
        for sg in (1, -1):
            a = 0
            while a < lim:
                t = min(a+pas, lim)
                if any(vol_commun(rot(s, z, sg*t), c) > 0.5 for _, s in g for _, c in contre): break
                a = t
            res.append(sg*a)
        return res
    nu = [("socle_240", importers.importStep(os.path.join(CAD, "out", "step", "socle_large_240_patins.step")).val())]+B["fixe"]
    print("J2 sans habillage :", libre(B["bras"], H, nu+B["tourelle"], 5, 110))
    print("J2 (bras contre socle + epaule), firmware +-110 :", libre(g_bras, H, socle+g_tour, 5, 110))
    print("J3 (avant-bras contre bras + epaule), firmware +-135 :", libre(g_av, Z3, g_bras+g_tour, 5, 135))
    print("J3 sans habillage :", libre(B["avant"], Z3, B["bras"]+B["tourelle"], 5, 135))
    print("J4 (poignet contre avant-bras + manchon), firmware +-120 :", libre(g_poi, Z4, g_av, 5, 120)); print("J4 sans habillage :", libre(g_poi, Z4, B["avant"], 5, 120))
    print("total", round(tot), "g ;", ko, "controle(s) KO")
