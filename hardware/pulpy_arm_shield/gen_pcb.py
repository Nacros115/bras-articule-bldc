import pcbnew, design
from pcbnew import VECTOR2I, FromMM as M
B = pcbnew.BOARD()
B.SetCopperLayerCount(2)
ds = B.GetDesignSettings()
ds.SetCopperLayerCount(2)
nets = {}
def net(n):
    if n not in nets:
        ni = pcbnew.NETINFO_ITEM(B, n); B.Add(ni); nets[n] = ni
    return nets[n]
pos = {"A1": (0, 0, 0)}
for i in range(3):
    n = i + 1; X = -14 + 28 * i
    pos.update({f"U{n}": (X, 11, 0), f"J{n}": (X, -8.5, 0), f"C{n}": (X + 17.5, 8, 0), f"C{n+3}": (X + 17, 17, 0),
                f"JP{2*n-1}": (X + 17, 25, 0), f"JP{2*n}": (X + 21, 25, 0),
                f"J{10+n}": (X - 1 + 0, 56, 90) if False else (-14 + 18 * i, 57, 90),
                f"J{20+n}": (-10 + 13 * i, 38, 0)})
pos.update({"J10": (69.7, -5, 0), "F1": (68.5, 3, 0), "D1": (74, 9, 0), "R1": (66.5, 14, 0), "R2": (66.5, 19.5, 0),
            "J14": (43, 57, 0), "J15": (59, 57, 0), "J16": (30, 38, 0)})
fps = {}
for ref, lib, sym, fp, val, pm in design.C:
    l, n = fp.split(":")
    m = pcbnew.FootprintLoad(f"/usr/share/kicad/footprints/{l}.pretty", n)
    m.SetReference(ref); m.SetValue(val)
    x, y, r = pos[ref]
    m.SetPosition(VECTOR2I(M(x), M(y))); m.SetOrientationDegrees(r)
    B.Add(m); fps[ref] = m
    for p in m.Pads():
        nn = pm.get(p.GetNumber())
        if nn: p.SetNet(net(nn))
# mounting holes
for i, (x, y) in enumerate([(-24.3, -10.3), (74.3, 58.3), (-24.3, 58.3), (31.5, -10.3)]):
    m = pcbnew.FootprintLoad("/usr/share/kicad/footprints/MountingHole.pretty", "MountingHole_3.2mm_M3")
    m.SetReference(f"H{i+1}"); m.SetPosition(VECTOR2I(M(x), M(y))); B.Add(m)
# outline
x0, y0, x1, y1 = -28, -14, 78, 62
pts = [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]
for a, b in zip(pts, pts[1:] + pts[:1]):
    s = pcbnew.PCB_SHAPE(B); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts)
    s.SetStart(VECTOR2I(M(a[0]), M(a[1]))); s.SetEnd(VECTOR2I(M(b[0]), M(b[1]))); s.SetWidth(M(0.1)); B.Add(s)
# texts
for txt, x, y, sz in [("PULPY ARM CONTROLLER v1.0", 25, 33, 1.5), ("github.com/Nacros115/bras-articule-bldc", 25, 35.5, 1.0),
                      ("J1 BASE", -11.5, -12.8, 1.0), ("J2 SHOULDER", 16.5, -12.8, 1.0), ("J3 ELBOW", 44.5, -12.8, 1.0),
                      ("ENC1  ENC2  ENC3 (AS5048A SPI)", 6, 60.5, 1.0), ("TACTILE I2C", 55, 60.5, 1.0),
                      ("BLDC UART", 33, 44.5, 1.0), ("FANS 5V", 3, 44.5, 1.0), ("MS1+MS2 jumpers = 1/16 step", 25, 30.6, 0.8)]:
    t = pcbnew.PCB_TEXT(B); t.SetText(txt); t.SetLayer(pcbnew.F_SilkS); t.SetPosition(VECTOR2I(M(x), M(y)))
    t.SetTextSize(VECTOR2I(M(sz), M(sz))); t.SetTextThickness(M(sz * 0.15)); B.Add(t)
# net classes
nsets = ds.m_NetSettings
dflt = nsets.m_DefaultNetClass
dflt.SetTrackWidth(M(0.4)); dflt.SetClearance(M(0.25)); dflt.SetViaDiameter(M(0.8)); dflt.SetViaDrill(M(0.4))
pw = pcbnew.NETCLASS("Power"); pw.SetTrackWidth(M(1.2)); pw.SetClearance(M(0.3)); pw.SetViaDiameter(M(1.2)); pw.SetViaDrill(M(0.6))
mo = pcbnew.NETCLASS("Motor"); mo.SetTrackWidth(M(0.8)); mo.SetClearance(M(0.3)); mo.SetViaDiameter(M(1.0)); mo.SetViaDrill(M(0.5))
nsets.m_NetClasses["Power"] = pw; nsets.m_NetClasses["Motor"] = mo
for n, ni in nets.items():
    if n in ("VMOT", "VMOT_IN", "GND"): nsets.m_NetClassPatternAssignments.append(pcbnew.NETCLASS_PATTERN(n, "Power")) if hasattr(pcbnew, "NETCLASS_PATTERN") else None
B.BuildConnectivity()
pcbnew.SaveBoard("pulpy_arm_shield.kicad_pcb", B)
print("placed", len(fps))
