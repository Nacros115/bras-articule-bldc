import pcbnew, design, subprocess, math
from pcbnew import VECTOR2I, FromMM as M, ToMM as T
B = pcbnew.LoadBoard("placed.kicad_pcb")
names = sorted({p.GetNetname() for p in B.GetPads() if p.GetNetname()}); idx = {n: i for i, n in enumerate(names)}
L = [f"net {n} {design.WIDTH.get(n, 0.2)} {int(n in design.PLANES)}" for n in names]
for p in B.GetPads():
    c, bb = p.GetPosition(), p.GetBoundingBox()
    if p.GetAttribute() == pcbnew.PAD_ATTRIB_NPTH: L.append(f"hole {T(c.x)} {T(c.y)} {T(p.GetDrillSize().x)/2}"); continue
    th = p.GetAttribute() == pcbnew.PAD_ATTRIB_PTH
    mask = 3 if th else (1 if p.IsOnLayer(pcbnew.F_Cu) else 2)
    if not th and not (p.IsOnLayer(pcbnew.F_Cu) or p.IsOnLayer(pcbnew.B_Cu)): continue
    bc = bb.Centre(); L.append(f"pad {idx.get(p.GetNetname(), -1)} {mask} {T(bc.x)} {T(bc.y)} {T(bb.GetWidth())/2} {T(bb.GetHeight())/2} {int(th)}")
for n, rr in design.COPPER.items():
    for x0, y0, x1, y1 in rr: L.append(f"pad {idx[n]} 1 {(x0+x1)/2} {(y0+y1)/2} {(x1-x0)/2} {(y1-y0)/2} 0")
EP = [(x, -4 + y) for x in (-1.2, 0, 1.2) for y in (-1.2, 0, 1.2)]
L += [f"via {x} {y}" for x, y in EP]
import concurrent.futures as cf, os
if os.path.exists("graine.txt"): seeds = [int(open("graine.txt").read())]
else: seeds = range(4, 40)
r = None; t0 = __import__("time").time()
def go(k):
    if r is not None or __import__("time").time() - t0 > 480: return None
    p = subprocess.run(["./router", str(k)], input="\n".join(L), text=True, capture_output=True); print("graine", k, p.stderr.split("\n")[-2], flush=True); return k, p
with cf.ThreadPoolExecutor(2) as ex:
    for f in cf.as_completed([ex.submit(go, k) for k in seeds]):
        if f.result() and f.result()[1].returncode == 0 and r is None: k, r = f.result(); open("graine.txt", "w").write(str(k))
assert r is not None, "aucune graine ne converge"
def via(n, x, y, d=0.6, h=0.3):
    v = pcbnew.PCB_VIA(B); v.SetPosition(VECTOR2I(M(x), M(y))); v.SetWidth(M(d)); v.SetDrill(M(h)); v.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); v.SetNet(B.FindNet(n)); B.Add(v)
for x, y in EP: via("GND", x, y, 0.5, 0.25)
for ln in r.stdout.splitlines():
    n, v, x0, y0, x1, y1, l, w = ln.split(); x0, y0, x1, y1, w = map(float, (x0, y0, x1, y1, w))
    if v == "1": via(n, x0, y0)
    else:
        t = pcbnew.PCB_TRACK(B); t.SetStart(VECTOR2I(M(x0), M(y0))); t.SetEnd(VECTOR2I(M(x1), M(y1))); t.SetWidth(M(w)); t.SetLayer(pcbnew.B_Cu if l == "1" else pcbnew.F_Cu); t.SetNet(B.FindNet(n)); B.Add(t)
def zone(n, layer, polys, prio=0, clr=0.2, solid=False):
    z = pcbnew.ZONE(B); z.SetLayer(layer); z.SetNet(B.FindNet(n)); ps = pcbnew.SHAPE_POLY_SET()
    for P in polys:
        q = pcbnew.SHAPE_POLY_SET(); q.NewOutline(); [q.Append(M(x), M(y)) for x, y in P]; ps.BooleanAdd(q, pcbnew.SHAPE_POLY_SET.PM_FAST)
    ps.Simplify(pcbnew.SHAPE_POLY_SET.PM_FAST); z.SetOutline(ps); ps.thisown = False
    z.SetLocalClearance(M(clr)); z.SetMinThickness(M(0.2)); z.SetAssignedPriority(prio)
    z.SetPadConnection(pcbnew.ZONE_CONNECTION_FULL if solid else pcbnew.ZONE_CONNECTION_THERMAL); z.SetThermalReliefGap(M(0.25)); z.SetThermalReliefSpokeWidth(M(0.35)); B.Add(z)
for n, rr in design.COPPER.items(): zone(n, pcbnew.F_Cu, [[(x0, y0), (x1, y0), (x1, y1), (x0, y1)] for x0, y0, x1, y1 in rr], 5, 0.16, True)
h = design.H / 2 - 0.4; full = [[(-h+3, -h), (h-3, -h), (h, -h+3), (h, h-3), (h-3, h), (-h+3, h), (-h, h-3), (-h, -h+3)]]
for n, l in (("GND", pcbnew.F_Cu), ("GND", pcbnew.In1_Cu), ("+12V", pcbnew.In2_Cu), ("GND", pcbnew.B_Cu)): zone(n, l, full)
def txt(s, x, y, sz=0.9, layer=pcbnew.F_SilkS, rot=0):
    t = pcbnew.PCB_TEXT(B); t.SetText(s); t.SetLayer(layer); t.SetPosition(VECTOR2I(M(x), M(y))); t.SetTextSize(VECTOR2I(M(sz), M(sz))); t.SetTextThickness(M(sz*0.15)); t.SetTextAngleDegrees(rot); t.SetMirrored(layer == pcbnew.B_SilkS); B.Add(t)
txt("PULPY STEPPER NODE v0.1", 0, -10.5, 1.0, pcbnew.B_SilkS); txt("PROTOTYPE - NON TESTE", 0, -12.3, 1.0, pcbnew.B_SilkS); txt("face moteur", 0, 8, 1.0, pcbnew.B_SilkS)
txt("MOTEUR", -10.4, -19.0, 0.8); txt("B2 B1 A1 A2", 0, -13.6, 0.8) if False else None
for x, r in ((-13.3, 90), (13.3, 270)): txt("BUS", x, 0 if False else (-6.2 if x < 0 else 6.4), 0.8)
for i, n in enumerate(("12V", "GND", "H", "L")): txt(n, -13.6, 3.75 - 2.5*i, 0.8) if False else None
B.BuildConnectivity(); pcbnew.ZONE_FILLER(B).Fill(B.Zones()); B.BuildConnectivity()
pcbnew.SaveBoard("pulpy_stepper_node.kicad_pcb", B)
pcbnew.WriteDRCReport(B, "drc.rpt", pcbnew.EDA_UNITS_MILLIMETRES, True)
import re, collections
s = open("drc.rpt").read(); print(collections.Counter(re.findall(r"^\[(\w+)\]", s, re.M)), re.findall(r"\*\* Found.*", s))
