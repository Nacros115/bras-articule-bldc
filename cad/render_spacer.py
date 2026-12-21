src = open("/home/claude/render_main.py").read().split("GHOST =")[0]
exec(src)
from params import P
import nema17 as n, cadquery as cq
p = P(); M = n.PANCAKE
parts, _, _ = n.actuator(p, 2, mo=M)
parts = [x for x in parts if not x[0].startswith(("porte_aimant", "support_encodeur", "carte_as"))]
HL = {"entretoise_1mm": "red", "solaire_nema17_42x23": "orange"}
def col(nm, c): return HL.get(nm, c)
bb = [s.val().BoundingBox() for _, s, _ in parts]; z0 = min(b.zmin for b in bb); z1 = max(b.zmax for b in bb)
def half(s): return s.intersect(cq.Workplane("XY").box(300, 150, 400, centered=(True, False, True)).translate((0, -150, 0)))
cut = [("c" + nm, half(s), col(nm, c), (0, 0, 0)) for nm, s, c in parts]
f1 = render(cut, "/tmp/sp_cut.png", 0, 90, (z0 - 3, z1 + 3), size=(900, 1100))
# zoom coupe sur la zone flasque / entretoise / porte-sat
f2 = render(cut, "/tmp/sp_zoom.png", 0, 90, (-8, 16), size=(1000, 700))
# éclaté
order = ["carter", "moteur", "ventilo", "flasque_nema17", "solaire", "entretoise", "couronne", "flasque_0", "satellite_0",
         "porte_sat_inter", "flasque_1", "satellite_1", "porte_sat_sortie", "couvercle", "bride"]
def rank(nm):
    for i, k in enumerate(order):
        if nm.startswith(k): return i
    return 99
dz = {"carter": -60, "moteur": -60, "ventilo": -60, "flasque_nema17": -30, "solaire": -10, "entretoise": 12, "couronne": 70}
ex = []
for nm, s, c in parts:
    k = next((k for k in dz if nm.startswith(k)), None)
    off = (0, 0, dz[k]) if k else (0, 0, 70)
    if nm.startswith("ventilo"): off = (25, 0, -60)
    ex.append((nm, s, col(nm, c), off))
f3 = render(ex, "/tmp/sp_ex.png", 18, -55, (z0 - 65, z1 + 75), size=(900, 1500))
fig = plt.figure(figsize=(26, 15), dpi=85)
fig.suptitle("Entretoise de 1 mm (rouge) entre la flasque et la couronne + solaire allongé de 1 mm (orange) — J3, NEMA 42×23",
             fontsize=18, fontweight="bold")
for x, w, f, t in ((0.0, 0.25, f3, "Vue éclatée : ordre d'empilement"), (0.26, 0.27, f1, "Coupe de l'actionneur monté"),
                   (0.54, 0.45, f2, "Zoom coupe : flasque / entretoise / porte-satellites inter")):
    ax = fig.add_axes([x, 0.05 if x < 0.5 else 0.35, w, 0.85 if x < 0.5 else 0.55]); ax.imshow(mpimg.imread(f)); ax.set_axis_off()
    ax.set_title(t, fontsize=14, fontweight="bold")
fig.text(0.55, 0.30,
 "Empilement : flasque (gris) → ENTRETOISE 1 mm (rouge) → couronne → flasque inférieur + vis du porte-satellites\n"
 "→ satellites → porte_sat_inter → 2e étage → couvercle → bride.\n\n"
 "• L'entretoise est un anneau : seul le bord (avec les 6 trous des tirants) est pris entre flasque et couronne ;\n"
 "  le centre est évidé (Ø42) → les têtes des vis du porte-satellites tournent librement au-dessus de la flasque.\n"
 "• Le solaire orange monte 1 mm plus haut pour rester en face des satellites → à réimprimer.\n"
 "• Tirants inchangés : M3×30 (J1) / M3×45 (J2, J3).",
 fontsize=13.5, va="top")
fig.savefig("/home/claude/maj5010/entretoise_1mm_montage.png", dpi=85)
print("ok")
