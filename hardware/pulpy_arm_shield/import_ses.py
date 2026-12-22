import pcbnew, re
from pcbnew import VECTOR2I, FromMM as M
from sx import parse, find
B = pcbnew.LoadBoard('pulpy_arm_shield.kicad_pcb')
ses = parse(open('board.ses').read())[0]
def walk(x, key, out):
    if isinstance(x, list):
        if x and x[0] == key: out.append(x)
        for e in x: walk(e, key, out)
nets = []; walk(ses, 'net', nets)
k = 1 / 10000.0  # 0.1 um -> mm
L = {'F.Cu': pcbnew.F_Cu, 'B.Cu': pcbnew.B_Cu}
nt = nv = 0
for n in nets:
    name = n[1].strip('"'); ni = B.FindNet(name)
    if ni is None: continue
    for w in find(n, 'wire'):
        p = find(w, 'path')[0]; lay = L[p[1]]; wd = float(p[2]) * k
        c = [float(v) * k for v in p[3:]]
        pts = list(zip(c[0::2], c[1::2]))
        for a, b in zip(pts, pts[1:]):
            t = pcbnew.PCB_TRACK(B); t.SetStart(VECTOR2I(M(a[0]), M(-a[1]))); t.SetEnd(VECTOR2I(M(b[0]), M(-b[1])))
            t.SetWidth(M(wd)); t.SetLayer(lay); t.SetNet(ni); B.Add(t); nt += 1
    for v in find(n, 'via'):
        m = re.search(r'_(\d+):(\d+)_um', v[1]); dia, drl = int(m.group(1)) / 1000, int(m.group(2)) / 1000
        x, y = float(v[2]) * k, float(v[3]) * k
        vi = pcbnew.PCB_VIA(B); vi.SetPosition(VECTOR2I(M(x), M(-y))); vi.SetWidth(M(dia)); vi.SetDrill(M(drl))
        vi.SetLayerPair(pcbnew.F_Cu, pcbnew.B_Cu); vi.SetNet(ni); B.Add(vi); nv += 1
print('tracks', nt, 'vias', nv)
gnd = B.FindNet('GND')
for layer in (pcbnew.F_Cu, pcbnew.B_Cu):
    z = pcbnew.ZONE(B); z.SetLayer(layer); z.SetNet(gnd)
    ol = z.Outline(); ol.NewOutline()
    for x, y in [(-27.6, -13.6), (77.6, -13.6), (77.6, 61.6), (-27.6, 61.6)]: ol.Append(M(x), M(y))
    z.SetLocalClearance(M(0.35)); z.SetMinThickness(M(0.25)); z.SetPadConnection(pcbnew.ZONE_CONNECTION_THERMAL)
    z.SetThermalReliefGap(M(0.4)); z.SetThermalReliefSpokeWidth(M(0.6)); B.Add(z)
B.BuildConnectivity()
pcbnew.ZONE_FILLER(B).Fill(B.Zones())
pcbnew.SaveBoard('pulpy_arm_shield.kicad_pcb', B)
B = pcbnew.LoadBoard('pulpy_arm_shield.kicad_pcb')
print('drc', pcbnew.WriteDRCReport(B, 'drc.rpt', pcbnew.EDA_UNITS_MILLIMETRES, True))
