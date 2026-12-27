"""Supports pour FPB-RA6T3 (clips, pas de trous) + 2 x SimpleFOC Mini v2 (4 trous O2, vis M2 auto-taraudeuses).
Mini v2 : trous O2,0 en rectangle 20,955 x 19,939 mm (fichier de percage officiel), carte ~25 x 24 mm."""
import cadquery as cq

BW, BL, BT = 53.0, 85.0, 1.6      # FPB-RA6T3
J = 0.4                           # jeu autour de la carte
H_FPB = 7.0                       # hauteur des rebords d'appui (place pour les broches sous la carte)
MINI_DX, MINI_DY = 20.955, 19.939
MINI_W, MINI_L = 25.0, 24.0
H_MINI = 6.0
PILOT_M2 = 1.7                    # avant-trou M2 auto-taraudeuse
T = 3.0                           # epaisseur de plaque

def box(x0, x1, y0, y1, z0, z1):
    return cq.Workplane("XY").box(x1 - x0, y1 - y0, z1 - z0, centered=False).translate((x0, y0, z0))

def fpb_cradle(cx, cy):
    """Berceau a clips centre en (cx, cy) sur une plaque dont le dessus est z = 0. Carte : 85 selon Y, 53 selon X."""
    hx, hy = BW / 2 + J, BL / 2 + J
    b = cq.Workplane("XY")
    # rebords d'appui (2 mm sous le bord de la carte) sur les 4 cotes, avec coins ouverts
    for sx in (-1, 1):
        b = b.union(box(cx + sx * hx - (2.0 if sx > 0 else 0), cx + sx * hx + (0 if sx > 0 else 2.0), cy - hy + 8, cy + hy - 8, 0, H_FPB).edges("|Z").fillet(0.8))
    for sy in (-1, 1):
        b = b.union(box(cx - hx + 8, cx + hx - 8, cy + sy * hy - (2.0 if sy > 0 else 0), cy + sy * hy + (0 if sy > 0 else 2.0), 0, H_FPB).edges("|Z").fillet(0.8))
    # 4 clips (2 par grand cote) : lame flexible 1,6 mm + crochet chanfreine
    for sx in (-1, 1):
        for yy in (-BL / 4, BL / 4):
            x_in = cx + sx * hx                     # face interieure de la lame
            lame = box(min(x_in, x_in + sx * 1.6), max(x_in, x_in + sx * 1.6), cy + yy - 5, cy + yy + 5, 0, H_FPB + BT + 0.3 + 2.2)
            zc = H_FPB + BT + 0.3
            pts = [(x_in, zc), (x_in - sx * 1.2, zc), (x_in, zc + 2.2)]   # crochet vers l'interieur, rampe d'entree
            hook = cq.Workplane("XZ").polyline(pts).close().extrude(5, both=True).translate((0, cy + yy, 0))
            gus = (cq.Workplane("XZ").polyline([(x_in + sx * 1.6, 0), (x_in + sx * 4.0, 0), (x_in + sx * 1.6, 3.0)]).close()
                   .extrude(4, both=True).translate((0, cy + yy, 0)))                              # contrefort / conge
            b = b.union(lame).union(hook).union(gus)
    return b

def mini_bosses(cx, cy, h=None):
    h = H_MINI if h is None else h
    b = cq.Workplane("XY"); holes = []
    for sx in (-1, 1):
        for sy in (-1, 1):
            x, y = cx + sx * MINI_DX / 2, cy + sy * MINI_DY / 2
            b = b.union(cq.Workplane("XY").circle(2.6).extrude(h).translate((x, y, 0)))
            b = b.union(cq.Workplane("XY").add(cq.Solid.makeCone(4.4, 2.6, 1.8, cq.Vector(x, y, 0), cq.Vector(0, 0, 1))))   # conge a la base
            holes.append((x, y))
    return b, holes

def drill(b, pts, d, z0, h):
    for x, y in pts:
        b = b.cut(cq.Workplane("XY").circle(d / 2).extrude(h).translate((x, y, z0)))
    return b

def tab_holes(b, pts):  # pattes pour vis M3 auto-taraudeuses dans le socle
    return drill(b, pts, 3.4, -T - 1, T + 2).cut(
        cq.Workplane("XY").pushPoints(pts).circle(3.2).extrude(3).translate((0, 0, -0.01)))

# ---------------------------------------------------------------- A1 : FPB a plat (quart +X du socle)
def plateau_fpb():
    W, L = BW + 2 * J + 8, BL + 2 * J + 8
    p = box(-W / 2, W / 2, -L / 2, L / 2, -T, 0).edges("|Z").fillet(4)
    p = p.union(fpb_cradle(0, 0))
    for sy in (-1, 1):   # 2 pattes
        p = p.union(box(-8, 8, sy * L / 2 - (0 if sy < 0 else 0), sy * (L / 2 + 10), -T, 0) if sy > 0 else box(-8, 8, -L / 2 - 10, -L / 2, -T, 0))
    p = tab_holes(p, [(0, L / 2 + 5), (0, -L / 2 - 5)])
    p = p.cut(box(-15, 15, -30, 30, -T - 1, 1))      # allegement / passage d'air sous la carte
    return p

# ---------------------------------------------------------------- A2 : 2 x Mini v2 a plat (quart +Y du socle)
def plateau_minis():
    W, L = 2 * MINI_W + 14, MINI_L + 10
    p = box(-W / 2, W / 2, -L / 2, L / 2, -T, 0).edges("|Z").fillet(3)
    pts = []
    for cx in (-(MINI_W / 2 + 3.5), MINI_W / 2 + 3.5):
        bo, h = mini_bosses(cx, 0); p = p.union(bo); pts += h
    p = drill(p, pts, PILOT_M2, -T + 1.0, T + H_MINI)
    for sx in (-1, 1):
        p = p.union(box(sx * W / 2 - (0 if sx > 0 else 10), sx * W / 2 + (10 if sx > 0 else 0), -7, 7, -T, 0))
    p = tab_holes(p, [(W / 2 + 5, 0), (-W / 2 - 5, 0)])
    return p

# ---------------------------------------------------------------- C : support vertical a cote de J1 (les 3 cartes)
def support_vertical():
    W = BW + 2 * J + 8 + MINI_W + 12          # largeur (X)
    Hh = BL + 2 * J + 14                      # hauteur de la plaque (Y du plan avant rotation)
    # plaque dessinee a plat dans XY (dessus z=0), puis redressee
    p = box(0, W, 0, Hh, -T, 0)
    fx = (BW + 2 * J + 8) / 2
    p = p.union(fpb_cradle(fx, Hh / 2 + 2))
    pts = []
    for cy in (Hh * 0.72, Hh * 0.30):
        bo, h = mini_bosses(BW + 2 * J + 8 + MINI_W / 2 + 4, cy); p = p.union(bo); pts += h
    p = drill(p, pts, PILOT_M2, -T + 1.0, T + H_MINI)
    p = p.cut(box(fx - 14, fx + 14, Hh / 2 - 25, Hh / 2 + 25, -T - 1, 1))   # ajour sous la FPB
    # redresse : la plaque devient verticale (plan XZ), le dessus (cartes) vers -Y
    p = p.rotate((0, 0, 0), (1, 0, 0), 90)
    # pied horizontal + 2 goussets
    D = 34.0
    foot = box(0, W, -T, D, 0, T)
    p = p.union(foot)
    for xg in (6, W - 6):
        g = (cq.Workplane("YZ").polyline([(0, T), (D - 4, T), (0, 40)]).close().extrude(4).translate((xg - 2, 0, 0)))
        p = p.union(g)
    p = tab_holes(p.translate((0, 0, T)), [(14, D - 9), (W - 14, D - 9), (W / 2, D - 9)]).translate((0, 0, -T))
    return p

# ---------------------------------------------------------------- PLAQUE UNIQUE v2 : FPB + 3 Mini v2
MINI3 = (47.0, 0.0)          # 3e Mini (J4) entre le carter de J1 et la FPB
H_MINI3 = 8.0               # carte a 8 mm : au-dessus du rebord du berceau FPB (7 mm), sous le ventilateur de J1


def plaque_unique_3mini():
    """Comme plaque_unique, + un 3e Mini au centre, cote J1 (x 35..59). La patte centrale (51, 0) est remplacee
    par deux pattes (46, +-21) ; toujours entre les nervures a 45 deg (x > |y| + 6)."""
    CX = 88.0
    hy = BL / 2 + J
    def rb(b, r=3): return b.edges("|Z").fillet(r)
    p = rb(box(56, 118, -hy - 4, hy + 4, -T, 0))
    for w in (box(92, 118, hy + 2, 82, -T, 0), box(92, 118, -82, -hy - 2, -T, 0),
              box(34.5, 60, -14, 14, -T, 0),                                   # avancee pour le Mini 3
              box(40, 58, 16, 26, -T, 0), box(40, 58, -26, -16, -T, 0),         # pattes centrales
              box(101, 115, 80, 90, -T, 0), box(101, 115, -90, -80, -T, 0)):
        p = p.union(rb(w, 2.5))
    p = p.union(fpb_cradle(CX, 0))
    p = p.cut(box(CX - 14, CX + 14, -28, 28, -T - 1, 1))
    pts = []
    for cx, cy in ((105, hy + 4 + 15.5), (105, -(hy + 4 + 15.5))):
        bo, h = mini_bosses(cx, cy); p = p.union(bo); pts += h
    bo, h3 = mini_bosses(*MINI3, h=H_MINI3); p = p.union(bo)              # Mini 3 un peu plus haut : passe au-dessus du rebord du berceau
    p = drill(p, pts, PILOT_M2, -T + 1.0, T + H_MINI)
    p = drill(p, h3, PILOT_M2, -T + 1.0, T + H_MINI3)
    p = tab_holes(p, [(47, 21), (47, -21), (108, 86), (108, -86)])
    return p


if __name__ == "__main__":
    from cadquery import exporters
    out = "out/stl/"
    for nm, f in (("A1_support_FPB_RA6T3_clips_socle", plateau_fpb), ("A2_support_2x_SimpleFOC_Mini_v2_socle", plateau_minis),
                  ("C_support_vertical_FPB_2xMini_cote_J1", support_vertical)):
        s = f(); v = s.val()
        bb = v.BoundingBox()
        print(nm, v.isValid(), [round(x, 1) for x in (bb.xlen, bb.ylen, bb.zlen)])
        exporters.export(s, out + nm + ".stl", tolerance=0.02, angularTolerance=0.1)
        exporters.export(s, "out/step/" + nm + ".step")

# ---------------------------------------------------------------- PLAQUE UNIQUE : FPB + 2 Mini v2, quart +X du socle 240
def plaque_unique():
    """Coordonnees du socle (centre de J1 = origine). FPB au milieu (85 selon Y), un Mini v2 a chaque bout,
    cote exterieur, en restant entre les nervures a 45 deg (x > |y| + 6)."""
    CX = 88.0
    hy = BL / 2 + J
    body = box(56, 118, -hy - 4, hy + 4, -T, 0)
    wings = box(92, 118, hy + 4, 82, -T, 0).union(box(92, 118, -82, -hy - 4, -T, 0))
    tabs = box(46, 56, -8, 8, -T, 0).union(box(101, 115, 82, 90, -T, 0)).union(box(101, 115, -90, -82, -T, 0))
    def rb(b, r=3): return b.edges("|Z").fillet(r)
    p = rb(body)
    for w in (box(92, 118, hy + 2, 82, -T, 0), box(92, 118, -82, -hy - 2, -T, 0),
              box(46, 60, -8, 8, -T, 0), box(101, 115, 80, 90, -T, 0), box(101, 115, -90, -80, -T, 0)):
        p = p.union(rb(w, 2.5))
    p = p.union(fpb_cradle(CX, 0))
    p = p.cut(box(CX - 14, CX + 14, -28, 28, -T - 1, 1))            # ajour sous la FPB
    pts = []
    for cy in (hy + 4 + 15.5, -(hy + 4 + 15.5)):
        bo, h = mini_bosses(105, cy); p = p.union(bo); pts += h
    p = drill(p, pts, PILOT_M2, -T + 1.0, T + H_MINI)
    p = tab_holes(p, [(51, 0), (108, 86), (108, -86)])
    return p

if __name__ == "__main__":
    from cadquery import exporters
    s = plaque_unique(); v = s.val(); bb = v.BoundingBox()
    print("plaque_unique", v.isValid(), [round(x, 1) for x in (bb.xmin, bb.xmax, bb.ymin, bb.ymax, bb.zlen)])
    exporters.export(s, "out/stl/support_electronique_plaque_unique_FPB_2xMini.stl", tolerance=0.02, angularTolerance=0.1)
    s3 = plaque_unique_3mini(); print("plaque_unique_3mini", s3.val().isValid())
    exporters.export(s3, "out/stl/support_electronique_plaque_FPB_3xMini.stl", tolerance=0.02, angularTolerance=0.1)
    exporters.export(s3, "out/step/plaque_FPB_3xMini.step")
    exporters.export(s, "out/step/plaque_unique.step")
