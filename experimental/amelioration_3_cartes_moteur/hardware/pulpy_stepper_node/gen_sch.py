import uuid, copy
from sx import *
import design
U = lambda: str(uuid.uuid4()); PROJ = "pulpy_stepper_node"; q = lambda s: '"%s"' % s; root = U()
def tmc():
    P = design.TMC_PINS; left = [2,16,19,14,11,12,9,10,7,13,20,17]; right = [22,28,24,21,26,1,23,27,4,5,6,8,15,25]; bot = [3,18,29]; b = []
    E = {2:"input",16:"input",19:"input",14:"bidirectional",11:"output",12:"output",9:"input",10:"input",7:"input",13:"input",20:"input",17:"input",22:"power_in",28:"power_in",15:"power_in",8:"power_out",3:"power_in",18:"power_in",29:"power_in",25:"no_connect"}
    f = "(effects (font (size 1.27 1.27)))"
    def pin(n, x, y, a): b.append(f'(pin {E.get(n,"passive")} line (at {x} {y} {a}) (length 2.54) (name {q(P[n-1])} {f}) (number {q(n)} {f}))')
    for i, n in enumerate(left): pin(n, -15.24, 15.24 - 2.54*i, 0)
    for i, n in enumerate(right): pin(n, 15.24, 17.78 - 2.54*i, 180)
    for i, n in enumerate(bot): pin(n, -2.54 + 2.54*i, -22.86, 90)
    pr = "".join(f'(property {q(k)} {q(v)} (at 0 {y} 0) {f})' for k, v, y in (("Reference","U",24),("Value","TMC2209-LA",22),("Footprint","",0),("Datasheet","https://www.analog.com/media/en/technical-documentation/data-sheets/tmc2209_datasheet_rev1.09.pdf",0)))
    return parse(f'(symbol "TMC2209-LA" (in_bom yes) (on_board yes) {pr} (symbol "TMC2209-LA_0_1" (rectangle (start -12.7 20.32) (end 12.7 -20.32) (stroke (width 0.254) (type default)) (fill (type background)))) (symbol "TMC2209-LA_1_1" {" ".join(b)}))')[0]
POS = {"U1": (90, 85), "U2": (205, 75), "U3": (330, 60), "U4": (330, 115), "U5": (330, 165), "J1": (262, 72), "J2": (385, 50), "J3": (385, 80), "J4": (150, 235), "J5": (190, 235), "Y1": (40, 175)}
rest = [c[0] for c in design.C if c[0] not in POS]
for i, r in enumerate(rest): POS[r] = (25 + (i % 13) * 29, 205 + (i // 13) * 0 + (0 if i < 13 else 0)) if i < 0 else (30 + (i % 12) * 30, [160, 190, 260, 275][0] + (i // 12) * 32)
for r, p in {"J4": (380, 200), "J5": (380, 235), "Y1": (40, 135), "U5": (325, 130), "U4": (270, 125)}.items(): POS[r] = p
lib, seen, items = [], set(), []; snap = lambda v: round(round(v / 1.27) * 1.27, 2)
pw = {}
for ref, l, sy, fp, val, pm, _ in design.C:
    lid = f"{l}:{sy}"; s = tmc() if l == "PULPY" else symbol(l, sy)
    if lid not in seen: seen.add(lid); s2 = copy.deepcopy(s); s2[1] = q(lid); lib.append(dump(s2))
    X, Y = map(snap, POS[ref]); P = pins(s); big = ref[0] == "U"
    top = max([p["y"] for p in P] + [0]) + (4 if big else 5)
    props = "".join(f'(property {q(k)} {q(v)} (at {X} {round(yy,2)} 0) (effects (font (size 1.27 1.27)){h}))' for k, v, yy, h in (("Reference", ref, Y-top-2, ""), ("Value", val, Y-top, ""), ("Footprint", fp, Y, " hide"), ("Datasheet", "", Y, " hide")))
    items.append(f'(symbol (lib_id {q(lid)}) (at {X} {Y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp {"yes" if ref in ("U5","C18") else "no"}) (uuid {U()}) {props} {" ".join("(pin %s (uuid %s))" % (q(p["num"]), U()) for p in P)} (instances (project {q(PROJ)} (path {q("/"+root)} (reference {q(ref)}) (unit 1)))))')
    done = set()
    for p in P:
        ex, ey = round(X + p["x"], 2), round(Y - p["y"], 2); n = pm.get(p["num"])
        if (ex, ey) in done: continue
        done.add((ex, ey))
        if n:
            a = {0: 180, 90: 270, 180: 0, 270: 90}[int(p["a"]) % 360]
            items.append(f'(global_label {q(n)} (shape passive) (at {ex} {ey} {a}) (effects (font (size 1 1)) (justify {"right" if a in (180,270) else "left"})) (uuid {U()}))')
        elif p["etype"] != "no_connect": items.append(f'(no_connect (at {ex} {ey}) (uuid {U()}))')
open(PROJ + ".kicad_sch", "w").write(f'(kicad_sch (version 20230121) (generator eeschema) (uuid {root}) (paper "A3") (title_block (title "PULPY Stepper Node") (rev "0.1 - prototype") (company "PULPY") (comment 1 "github.com/Nacros115/bras-articule-bldc")) (lib_symbols {" ".join(lib)}) {" ".join(items)} (sheet_instances (path "/" (page "1"))))')
