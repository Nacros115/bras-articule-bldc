src = open("/home/claude/render_main.py").read().split("GHOST =")[0]
exec(src)
from params import P
import nema17 as n, gearbox as gb, cadquery as cq
p = P(); p.ring_od = 64.0; p.cbore_d = 5.9
n.AB_R = 27.0
M = n.PANCAKE
def build(st):
    parts, _, _ = n.actuator(p, st, mo=M)
    out = []
    for nm, s, c in parts:
        if nm.startswith(("porte_aimant", "support_encodeur", "carte_as", "entretoise")): continue
        if nm.startswith("couronne"):
            s = gb.ring_housing(p, st).translate((0, 0, n.GB_LIFT)).union(n.spacer(p)); nm = "couronne_entretoise_integree"; c = "whitesmoke"
        out.append((nm, s, c))
    return out
def half(s): return s.intersect(cq.Workplane("XY").box(300, 150, 400, centered=(True, False, True)).translate((0, -150, 0)))
HL = {"couronne_entretoise_integree": "#f2f2f2"}
F = {}
for st in (1, 2):
    parts = build(st)
    bb = [s.val().BoundingBox() for _, s, _ in parts]; z0 = min(b.zmin for b in bb); z1 = max(b.zmax for b in bb); zl = (z0 - 4, z1 + 4)
    it = [(f"{st}{nm}", s, c, (0, 0, 0)) for nm, s, c in parts]
    F[st] = [render(it, f"/tmp/b{st}_0.png", 22, -50, zl),
             render([(f"{st}h{nm}", half(s), c, (0, 0, 0)) for nm, s, c in parts], f"/tmp/b{st}_1.png", 0, 90, zl)]
    dz = {"carter": -70, "moteur": -70, "ventilo": -70, "flasque_nema17": -40, "solaire": -15, "couronne": 15}
    ex = []
    for nm, s, c in parts:
        k = next((k for k in dz if nm.startswith(k)), None)
        o = (0, 0, dz[k]) if k else (0, 0, 45)
        if nm.startswith(("couvercle", "bride")): o = (0, 0, 75)
        if nm.startswith("ventilo"): o = (25, 0, -70)
        ex.append((f"{st}e{nm}", s, c, o))
    F[st].append(render(ex, f"/tmp/b{st}_2.png", 18, -55, (z0 - 75, z1 + 80), size=(900, 1500)))
fig = plt.figure(figsize=(27, 16), dpi=85)
fig.suptitle("Actionneur NEMA 42×23 avec TES pièces : couronne Ø64 à entretoise intégrée (blanche), flasque/couvercle Ø64, solaire +1 mm",
             fontsize=17, fontweight="bold")
ttl = ["vue 3/4", "coupe", "vue éclatée"]
for r, st in enumerate((1, 2)):
    nm = "J1 · 1 étage (base)" if st == 1 else "J3 · 2 étages (coude)"
    for i in range(2):
        ax = fig.add_axes([0.005 + i * 0.16, 0.5 - r * 0.47, 0.155, 0.42]); ax.imshow(mpimg.imread(F[st][i])); ax.set_axis_off()
        ax.set_title(f"{nm} — {ttl[i]}", fontsize=13, fontweight="bold")
    ax = fig.add_axes([0.33 + r * 0.16, 0.03, 0.155, 0.89]); ax.imshow(mpimg.imread(F[st][2])); ax.set_axis_off()
    ax.set_title(f"{nm} — éclatée", fontsize=13, fontweight="bold")
tx = fig.add_axes([0.66, 0.03, 0.33, 0.89]); tx.axis("off")
tx.text(0, 1, "Ordre de montage (de bas en haut)\n\n"
 "1. Carter 42x23 : 4 inserts dessous, 2 en haut ; ventilo 30×30 côté +X.\n"
 "2. Moteur pancake vissé SOUS la flasque Ø64 : 4 × M3×8 (têtes noyées).\n"
 "3. Moteur + flasque descendus dans le carter, connecteur dans la rainure −X ;\n"
 "    flasque → carter : 2 × M3×12.\n"
 "4. Solaire (+1 mm) sur l'arbre en D, vis sans tête M3 par le trou à 30°.\n"
 "    Couper la languette du méplat à ras des dents.\n"
 "5. Couronne BLANCHE à entretoise intégrée posée sur la flasque, rebord en bas\n"
 "    (le rebord = l'entretoise : il laisse 1,5 mm sous le porte-satellites).\n"
 "6. Flasque inférieur + satellites + porte-satellites (inter puis sortie pour J3),\n"
 "    vis fraisées par dessous.\n"
 "7. Couvercle Ø64 avec roulement 6806, puis bride de sortie.\n"
 "8. 6 tirants à têtes noyées, serrés en croix, juste au contact puis ¼ de tour :\n"
 "    M3×30 (J1, 1 étage) · M3×45 (J3, 2 étages).\n\n"
 "Test : tourner la sortie à la main AVANT de brancher → ça doit tourner\n"
 "régulièrement, sans point dur. Puis test moteur VMAX = 0.5.", fontsize=13.5, va="top")
fig.savefig("/home/claude/maj5010/assemblage_actionneur_42x23_couronne_integree.png", dpi=85); print("ok")
