import uuid, copy
from sx import *
import design
U = lambda: str(uuid.uuid4())
PROJ = "pulpy_arm_shield"
root_uuid = U()
libsyms_out, seen = [], set()
items = []
# placement grid (mm, schematic A3 landscape 420x297)
pos = {"A1": (60, 100)}
x0 = 150
for i in range(3):
    n = i + 1; X = x0 + i * 85
    pos[f"U{n}"] = (X, 70); pos[f"J{n}"] = (X + 45, 70); pos[f"C{n}"] = (X - 10, 120); pos[f"C{n+3}"] = (X + 5, 120)
    pos[f"JP{2*n-1}"] = (X + 25, 120); pos[f"JP{2*n}"] = (X + 40, 120)
    pos[f"J{10+n}"] = (X, 175); pos[f"J{20+n}"] = (X + 40, 175)
pos.update({"J10": (40, 230), "F1": (70, 230), "D1": (110, 230), "R1": (130, 230), "R2": (150, 230),
            "J14": (200, 230), "J15": (240, 230), "J16": (280, 230)})
def q(s): return '"%s"' % s
for ref, lib, sym, fp, val, pm in design.C:
    lid = f"{lib}:{sym}"
    s = symbol(lib, sym)
    if lid not in seen:
        seen.add(lid); s2 = copy.deepcopy(s); s2[1] = q(lid); libsyms_out.append(dump(s2))
    X, Y = pos[ref]
    P = pins(s)
    u = U()
    props = [f'(property "Reference" {q(ref)} (at {X} {Y-3} 0) (effects (font (size 1.27 1.27))))',
             f'(property "Value" {q(val)} (at {X} {Y+3} 0) (effects (font (size 1.27 1.27))))',
             f'(property "Footprint" {q(fp)} (at {X} {Y} 0) (effects (font (size 1.27 1.27)) hide))',
             f'(property "Datasheet" "" (at {X} {Y} 0) (effects (font (size 1.27 1.27)) hide))']
    pinu = " ".join(f'(pin {q(p["num"])} (uuid {U()}))' for p in P)
    items.append(f'(symbol (lib_id {q(lid)}) (at {X} {Y} 0) (unit 1) (in_bom yes) (on_board yes) (dnp no) (uuid {u}) {" ".join(props)} {pinu} '
                 f'(instances (project {q(PROJ)} (path {q("/"+root_uuid)} (reference {q(ref)}) (unit 1)))))')
    for p in P:
        # end point of pin = its (at) position (connection point); schematic Y inverted
        ex, ey = round(X + p["x"], 2), round(Y - p["y"], 2)
        net = pm.get(p["num"])
        if net:
            ang = {0: 180, 90: 270, 180: 0, 270: 90}[int(p["a"]) % 360]   # label points away from body
            items.append(f'(label {q(net)} (at {ex} {ey} {ang}) (fields_autoplaced) (effects (font (size 1.0 1.0)) (justify {"right" if ang==180 else "left"})) (uuid {U()}))')
        elif p["etype"] != "no_connect" and p["name"] not in ("NC",):
            items.append(f'(no_connect (at {ex} {ey}) (uuid {U()}))')
txt = (f'(kicad_sch (version 20230121) (generator eeschema) (uuid {root_uuid}) (paper "A3") '
       f'(title_block (title "PULPY Arm Controller Shield") (rev "1.0") (company "PULPY") (comment 1 "github.com/Nacros115/bras-articule-bldc")) '
       f'(lib_symbols {" ".join(libsyms_out)}) {" ".join(items)} '
       f'(sheet_instances (path "/" (page "1"))))')
open(f"{PROJ}.kicad_sch", "w").write(txt)
open(f"{PROJ}.kicad_pro", "w").write('{"meta": {"filename": "%s.kicad_pro", "version": 1}}' % PROJ)
print("ok", len(items))
