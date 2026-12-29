"""Gerbers + percage + BOM + placement au format JLCPCB, et images de la carte."""
import pcbnew, design, subprocess, os, csv, zipfile, glob, shutil, collections
N = "pulpy_stepper_node"; P = N + ".kicad_pcb"; g = "/tmp/gerb"; shutil.rmtree(g, ignore_errors=True); os.makedirs(g); os.makedirs("fabrication", exist_ok=True)
run = lambda *a: subprocess.run(["kicad-cli", *a], check=True, capture_output=True)
run("pcb", "export", "gerbers", P, "-o", g + "/", "-l", "F.Cu,In1.Cu,In2.Cu,B.Cu,F.Paste,B.Paste,F.SilkS,B.SilkS,F.Mask,B.Mask,Edge.Cuts", "--subtract-soldermask")
run("pcb", "export", "drill", P, "-o", g + "/", "--format", "excellon", "--excellon-separate-th")
with zipfile.ZipFile(f"fabrication/{N}_gerbers_JLCPCB.zip", "w", zipfile.ZIP_DEFLATED) as z:
    for f in sorted(glob.glob(g + "/*")): z.write(f, os.path.basename(f))
SKIP = ("JP",); G = collections.OrderedDict()
for ref, lib, sym, fp, val, pm, pos in design.C:
    if ref.startswith(SKIP): continue
    G.setdefault((val, fp.split(":")[1]), []).append(ref)
with open("fabrication/BOM_JLCPCB.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Comment", "Designator", "Footprint", "Quantity", "Remarque"])
    for (v, fp), r in G.items(): w.writerow([v, ",".join(r), fp, len(r), "ne pas monter sans moteur double arbre" if "U5" in r or r == ["C18"] else ("a souder a la main" if r[0][0] == "J" else "")])
B = pcbnew.LoadBoard(P)
with open("fabrication/CPL_JLCPCB.csv", "w", newline="") as f:
    w = csv.writer(f); w.writerow(["Designator", "Mid X", "Mid Y", "Layer", "Rotation"])
    for c in design.C:
        if c[0].startswith(("JP", "J")): continue
        m = B.FindFootprintByReference(c[0]); w.writerow([c[0], f"{pcbnew.ToMM(m.GetPosition().x):.3f}mm", f"{-pcbnew.ToMM(m.GetPosition().y):.3f}mm", "Bottom" if m.IsFlipped() else "Top", f"{m.GetOrientationDegrees():.0f}"])
W = 1200
def img(layers, out, mir): 
    run("pcb", "export", "svg", P, "-o", "/tmp/l.svg", "-l", layers + ",Edge.Cuts", "--page-size-mode", "2", "--exclude-drawing-sheet", "--black-and-white"); subprocess.run(["rsvg-convert", "-w", str(W), "-b", "white", "/tmp/l.svg", "-o", out], check=True)
from PIL import Image, ImageOps, ImageChops
ims = []
for s in "FB":
    L = {}
    for k in ("Cu", "Mask", "SilkS"): img(f"{s}.{k}", f"/tmp/{k}.png", 0); L[k] = ImageOps.invert(Image.open(f"/tmp/{k}.png").convert("L"))
    img("Edge.Cuts", "/tmp/e.png", 0); E = ImageOps.invert(Image.open("/tmp/e.png").convert("L"))
    I = Image.new("RGB", E.size, (14, 74, 52)); I.paste((26, 112, 78), mask=L["Cu"]); pad = ImageChops.multiply(L["Cu"], L["Mask"]); I.paste((206, 178, 106), mask=pad)
    I.paste((245, 245, 240), mask=ImageChops.multiply(L["SilkS"], ImageOps.invert(L["Mask"]))); I.paste((240, 240, 240), mask=E)
    ims.append(I if s == "F" else ImageOps.mirror(I))
O = Image.new("RGB", (ims[0].width*2 + 60, ims[0].height), (255, 255, 255)); O.paste(ims[0], (0, 0)); O.paste(ims[1], (ims[0].width + 60, 0)); O.save("pcb_recto_verso.png")
