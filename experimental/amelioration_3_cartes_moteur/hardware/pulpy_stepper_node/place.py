import pcbnew, design
from pcbnew import VECTOR2I, FromMM as M
B = pcbnew.BOARD(); B.SetCopperLayerCount(4); ds = B.GetDesignSettings(); ds.SetCopperLayerCount(4)
B.SetLayerType(pcbnew.In1_Cu, pcbnew.LT_POWER); B.SetLayerType(pcbnew.In2_Cu, pcbnew.LT_POWER)
nc = ds.m_NetSettings.m_DefaultNetClass
nc.SetClearance(M(0.15)); nc.SetTrackWidth(M(0.2)); nc.SetViaDiameter(M(0.6)); nc.SetViaDrill(M(0.3))
ds.m_MinThroughDrill = M(0.25); ds.m_ViasMinSize = M(0.5); ds.m_MinClearance = M(0.13); ds.m_TrackMinWidth = M(0.15); ds.m_CopperEdgeClearance = M(0.3); ds.m_ViasMinAnnularWidth = M(0.1)
nets = {}
def net(n):
    if n not in nets: nets[n] = pcbnew.NETINFO_ITEM(B, n); B.Add(nets[n])
    return nets[n]
for ref, lib, sym, fp, val, pm, (x, y, r, side) in design.C:
    l, n = fp.split(":"); m = pcbnew.FootprintLoad(f"/usr/share/kicad/footprints/{l}.pretty", n); assert m, fp
    m.SetFPID(pcbnew.LIB_ID(l, n)); m.SetReference(ref); m.SetValue(val); m.SetPosition(VECTOR2I(M(x), M(y))); B.Add(m)
    if side == "B": m.Flip(m.GetPosition(), False)
    m.SetOrientationDegrees(r)
    m.Reference().SetTextSize(VECTOR2I(M(0.8), M(0.8))); m.Reference().SetTextThickness(M(0.12)); m.Value().SetVisible(False)
    m.Reference().SetVisible(False)
    if ref == "U1": m.FindPadByNumber("7").SetZoneConnection(pcbnew.ZONE_CONNECTION_FULL)
    nums = {p.GetNumber() for p in m.Pads()}
    assert set(pm) <= nums, (ref, set(pm) - nums)
    for p in m.Pads():
        if p.GetNumber() in pm: p.SetNet(net(pm[p.GetNumber()]))
for i, (x, y) in enumerate([(-15.5, -15.5), (15.5, -15.5), (-15.5, 15.5), (15.5, 15.5)]):
    m = pcbnew.FootprintLoad("/usr/share/kicad/footprints/MountingHole.pretty", "MountingHole_3.2mm_M3"); m.SetFPID(pcbnew.LIB_ID("MountingHole", "MountingHole_3.2mm_M3"))
    m.SetReference(f"H{i+1}"); m.Reference().SetVisible(False); m.Value().SetVisible(False); m.SetPosition(VECTOR2I(M(x), M(y))); B.Add(m)
h = design.H / 2; r = 3
def seg(a, b):
    s = pcbnew.PCB_SHAPE(B); s.SetShape(pcbnew.SHAPE_T_SEGMENT); s.SetLayer(pcbnew.Edge_Cuts); s.SetStart(VECTOR2I(M(a[0]), M(a[1]))); s.SetEnd(VECTOR2I(M(b[0]), M(b[1]))); s.SetWidth(M(0.1)); B.Add(s)
for a, b in (((-h+r,-h),(h-r,-h)),((h,-h+r),(h,h-r)),((h-r,h),(-h+r,h)),((-h,h-r),(-h,-h+r))): seg(a, b)
import math
for cx, cy, a0 in ((h-r,-h+r,-90),(h-r,h-r,0),(-h+r,h-r,90),(-h+r,-h+r,180)):
    P = [(cx + r*math.cos(math.radians(a0+15*k)), cy + r*math.sin(math.radians(a0+15*k))) for k in range(7)]
    for a, b in zip(P, P[1:]): seg(a, b)
pcbnew.SaveBoard("placed.kicad_pcb", B)
# chevauchements de courtyards
import itertools
F = [f for f in B.GetFootprints()]
for a, b in itertools.combinations(F, 2):
    for L in (pcbnew.F_CrtYd, pcbnew.B_CrtYd):
        A, Z = a.GetCourtyard(L), b.GetCourtyard(L)
        if A.OutlineCount() and Z.OutlineCount():
            I = pcbnew.SHAPE_POLY_SET(A); I.BooleanIntersection(Z, pcbnew.SHAPE_POLY_SET.PM_FAST)
            if I.OutlineCount() and I.Area() > 1e10: print("CHEVAUCHE", a.GetReference(), b.GetReference(), round(I.Area()/1e12, 2))
