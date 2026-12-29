"""Finitions sur la carte deja routee : noms d'empreintes, serigraphie des connecteurs, DRC. Relancable."""
import pcbnew, design, re, collections, os
from pcbnew import VECTOR2I, FromMM as M, ToMM as T
F = "pulpy_stepper_node.kicad_pcb"; B = pcbnew.LoadBoard(F)
FP = {c[0]: c[3].split(":") for c in design.C}
for f in B.GetFootprints():
    r = f.GetReference(); l, n = FP.get(r, ("MountingHole", "MountingHole_3.2mm_M3")); f.SetFPID(pcbnew.LIB_ID(l, n)); f.Reference().SetVisible(False)
    if r == "U1": f.FindPadByNumber("7").SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
for d in list(B.GetDrawings()):
    if isinstance(d, pcbnew.PCB_TEXT): B.Delete(d)
# contour : coins R4,5 (la carte tient dans les carters J1, J2, J3)
import math
for d in list(B.GetDrawings()):
    if d.GetLayer() == pcbnew.Edge_Cuts: B.Delete(d)
def trait(a, b):
    s = pcbnew.PCB_SHAPE(B); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetStart(VECTOR2I(M(a[0]), M(a[1]))); s.SetEnd(VECTOR2I(M(b[0]), M(b[1]))); s.SetWidth(M(0.1)); B.Add(s)
h, rc = design.H / 2, 4.5; Q = [(round(cx + rc*math.cos(math.radians(a0+10*k)), 4), round(cy + rc*math.sin(math.radians(a0+10*k)), 4)) for cx, cy, a0 in ((h-rc, -h+rc, -90), (h-rc, h-rc, 0), (-h+rc, h-rc, 90), (-h+rc, -h+rc, 180)) for k in range(10)]
for a, b in zip(Q, Q[1:]+Q[:1]): trait(a, b)
def txt(s, x, y, sz=0.8, layer=pcbnew.F_SilkS, rot=0):
    t = pcbnew.PCB_TEXT(B); t.SetText(s); t.SetLayer(layer); t.SetPosition(VECTOR2I(M(x), M(y))); t.SetTextSize(VECTOR2I(M(sz), M(sz))); t.SetTextThickness(M(sz*0.15)); t.SetTextAngleDegrees(rot); t.SetMirrored(layer == pcbnew.B_SilkS); B.Add(t)
K = pcbnew.B_SilkS
txt("PULPY STEPPER NODE v0.1", 0, -10.5, 1, K); txt("PROTOTYPE - NON TESTE", 0, -12.3, 1, K); txt("FACE MOTEUR", 0, 8, 1, K)
# noms des broches, au dos (cote soudures)
for x, s in zip((-3.75, -1.25, 1.25, 3.75), ("B2", "B1", "A1", "A2")): txt(s, x, -14.9, 0.9, K)
for y, s in zip((3.75, 1.25, -1.25, -3.75), ("12V", "GND", "H", "L")): txt(s, -14.7, y, 0.9, K)
for y, s in zip((-3.75, -1.25, 1.25, 3.75), ("12V", "GND", "H", "L")): txt(s, 14.9, y, 0.9, K)
for i, s in enumerate(("STEP", "DIR", "EN", "GND", "3V3")): txt(s, 0.2 + 2.54*i, 16.2, 0.9, K, 90)
txt("SWD", -6.1, 16.6, 0.9, K)
# vias supplementaires sur les noeuds de puissance (condensateur, TVS, resistances de mesure)
def libre(x, y, n, rv=0.3, c=0.2):
    for t in B.GetTracks():
        if isinstance(t, pcbnew.PCB_VIA):
            if (T(t.GetPosition().x)-x)**2 + (T(t.GetPosition().y)-y)**2 < (rv*2 + c)**2: return False
        elif t.GetNetname() != n and t.GetEffectiveShape().Collide(VECTOR2I(M(x), M(y)), M(rv + c)): return False
    for p in B.GetPads():
        for l in (pcbnew.F_Cu, pcbnew.B_Cu):
            if p.IsOnLayer(l) and (p.GetNetname() != n or not p.GetNetname()) and p.GetEffectiveShape(l).Collide(VECTOR2I(M(x), M(y)), M(rv + c)): return False
        if p.IsOnLayer(pcbnew.F_Cu) and p.GetNetname() == n and p.HitTest(VECTOR2I(M(x), M(y)), M(rv + 0.05)): return False
    for z in design.COPPER.values():
        for x0, y0, x1, y1 in z:
            if x0-rv-c < x < x1+rv+c and y0-rv-c < y < y1+rv+c: return False
    return True
if sum(isinstance(t, pcbnew.PCB_TRACK) and not isinstance(t, pcbnew.PCB_VIA) and t.GetWidth() == M(0.5) for t in B.GetTracks()) == 0:   # une seule fois
    add = collections.Counter()
    for (ref, num), n in {("C7", "1"): "+12V", ("D1", "1"): "+12V", ("C7", "2"): "GND", ("D1", "2"): "GND", ("R1", "2"): "GND", ("R2", "2"): "GND"}.items():
        bb = B.FindFootprintByReference(ref).FindPadByNumber(num).GetBoundingBox(); L, R_, U, D = map(T, (bb.GetLeft(), bb.GetRight(), bb.GetTop(), bb.GetBottom())); cx, cy = (L+R_)/2, (U+D)/2
        cand = [(x, y, min(max(x, L+.3), R_-.3), min(max(y, U+.3), D-.3)) for g in (0.5,) for k in range(-4, 5) for x, y in ((cx+k*0.4, U-g), (cx+k*0.4, D+g), (L-g, cy+k*0.4), (R_+g, cy+k*0.4)) if L-g-.01 <= x <= R_+g+.01 and U-g-.01 <= y <= D+g+.01]
        for x, y, px, py in cand:
            if add[ref+num] >= 3: break
            if not libre(x, y, n): continue
            v = pcbnew.PCB_VIA(B); v.SetPosition(VECTOR2I(M(x), M(y))); v.SetWidth(M(0.6)); v.SetDrill(M(0.3)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(B.FindNet(n)); B.Add(v)
            t = pcbnew.PCB_TRACK(B); t.SetStart(VECTOR2I(M(x), M(y))); t.SetEnd(VECTOR2I(M(px), M(py))); t.SetWidth(M(0.5)); t.SetLayer(pcbnew.F_Cu); t.SetNet(B.FindNet(n)); B.Add(t); add[ref+num] += 1
    print("vias ajoutes", dict(add))
B.BuildConnectivity(); pcbnew.ZONE_FILLER(B).Fill(B.Zones()); B.BuildConnectivity(); pcbnew.SaveBoard(F, B)
pcbnew.WriteDRCReport(B, "/tmp/drc.rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
s = open("/tmp/drc.rpt").read(); print(collections.Counter(re.findall(r"^\[(\w+)\]", s, re.M)), re.findall(r"\*\* Found.*", s))
