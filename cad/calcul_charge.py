"""Charge utile du bras PULPY : couple disponible en sortie de chaque reducteur, couple de gravite du bras tendu
a l'horizontale (pire cas), et charge maximale au bout de la pince. Limite moteur ET limite des dents imprimees.

    cd cad && python calcul_charge.py      ->  docs/conception/charge_utile.json + docs/conception/img/charge_utile.png

Toutes les valeurs marquees HYP sont des hypotheses (voir docs/conception/02_reducteurs_et_charge_utile.md).
"""
import json, math, os, sys
import cadquery as cq
from params import P, JOINTS, WRIST_JOINTS, wrist_params
import arm, gripper as grp

G = 9.81
RHO = 1.27            # PETG (g/cm3)
FILL = 0.55           # HYP : parois + remplissage 20-30 % -> 55 % de matiere
ETA = 0.85            # HYP : rendement d'un etage planetaire imprime (dentures PETG, satellites sur 623ZZ)
K_DYN = 0.7           # HYP : part du couple de maintien disponible en mouvement (pas a pas, basse vitesse)
SIGMA = {"prudent (fatigue)": 15e6, "statique": 30e6}   # HYP : contrainte admissible en pied de dent PETG (Pa)
N_EFF = 2.0           # HYP : 3 satellites, mais le partage de charge n'est pas parfait -> 2 satellites utiles
BEARING = {"6806": 19.0, "6805": 13.0}

p = P(); pw = wrist_params()
g = arm.geometry(p); H = g["H"]; wg = arm.wrist_geometry(p)
Z_J = {"J2": H, "J3": H + p.L1, "J4": wg["z4"]}
Z_OUTIL = wg["z4"] + wg["tool"]

# --------------------------------------------------------------------------- masses et centres de gravite
def items():
    st = arm.structure(p)
    for n in ("bras", "avant_bras", "console_poignet"):
        yield n, st[n].val(), None
    locs = arm.placements(p)
    allj = JOINTS + WRIST_JOINTS
    for j in range(1, 5):
        parts, _, _ = arm.actuator_dims(p, j)
        mo = allj[j][0]
        for n, s, _ in parts:
            yield f"J{j+1}_{n}", s.val().moved(locs[j]), (mo.mass_g or 40.0) if n == "moteur" else None
        zb = {1: H, 2: H + p.L1, 3: wg["z4"], 4: wg["z_shelf"]}[j]
        yield f"J{j+1}_roulement", zb, BEARING["6806" if j < 3 else "6805"]
    gl = arm.gripper_location(p)
    for n, s, _ in grp.parts():
        m = grp.mo.mass_g if n.startswith("moteur") else (0.3 if n.startswith("film") else None)
        yield f"pince_{n}", s.val().moved(gl), m
    yield "capteurs_cables_vis", wg["z4"] + 60, 25.0


masses = []
for n, s, m in items():
    if isinstance(s, (int, float)):
        z = s
    else:
        z = s.Center().z
        if m is None:
            m = s.Volume() / 1000.0 * RHO * FILL
    if n.startswith("J2_"):
        continue                                  # actionneur d'epaule : porte par l'equerre, ne charge pas J2
    masses.append((n, m, z))


def couple_gravite(axe, charge_g=0.0):
    z0 = Z_J[axe]
    t = sum(m * G * 1e-3 * (z - z0) * 1e-3 for n, m, z in masses if z > z0 and not (axe == "J4" and n.startswith("J4_")))
    return t + charge_g * G * 1e-3 * (Z_OUTIL - z0) * 1e-3


# --------------------------------------------------------------------------- couple disponible
def lewis_y(z):                     # facteur de forme de Lewis (20 deg, denture normale), interpole
    tab = [(12, 0.245), (14, 0.277), (17, 0.303), (18, 0.309), (20, 0.322), (24, 0.337), (30, 0.359), (48, 0.393)]
    for (a, ya), (b, yb) in zip(tab, tab[1:]):
        if a <= z <= b: return ya + (yb - ya) * (z - a) / (b - a)
    return tab[-1][1]


def limite_dents(pp, etages, sigma):
    """Couple de sortie maxi avant rupture du pied de dent du solaire du DERNIER etage (le plus charge)."""
    y = lewis_y(pp.zs)
    ft = sigma * pp.face * 1e-3 * pp.m * 1e-3 * y            # effort tangentiel admissible par dent (N)
    t_sol = ft * N_EFF * (pp.m * pp.zs / 2) * 1e-3          # couple admissible sur le solaire du dernier etage
    return t_sol * 5.0 * ETA, ft


# moteur : (nom, couple de maintien nominal N.m, courant nominal A, courant regle A) -- HYP / fiches vendeurs
MOT = {
    "J1": ("NEMA 17 pancake 42x23", 0.13, 1.0, 0.78),       # Vref 1,1 V -> Irms ~ 0,71 x Vref
    "J2": ("NEMA 17 42x40 (42 N.cm)", 0.42, 1.5, 0.99),     # Vref 1,4 V
    "J3": ("NEMA 17 pancake 42x23", 0.13, 1.0, 0.78),
}
R_2805, KV_2805 = 10.0, 140.0       # HYP : 2805 gimbal 140 KV, resistance de phase ~10 ohm (A MESURER)
U_EFF = 7.5                         # V : fondamental maxi avec 12 V d'alimentation et sinus ecrete (voir 03_asservissement)
KT_2805 = 60.0 / (2 * math.pi * KV_2805)
I_2805 = U_EFF / R_2805
T_2805 = KT_2805 * I_2805

ETAGES = {"J1": 1, "J2": 2, "J3": 2, "J4": 2, "J5": 1}
res = {"hypotheses": dict(rho_PETG=RHO, remplissage=FILL, rendement_etage=ETA, k_dyn=K_DYN,
                          sigma_Pa=SIGMA, satellites_utiles=N_EFF, R_2805_ohm=R_2805, KV_2805=KV_2805, U_eff_V=U_EFF),
       "geometrie_mm": dict(z_J2=Z_J["J2"], z_J3=Z_J["J3"], z_J4=Z_J["J4"], z_outil=Z_OUTIL,
                            bras_levier_J2=Z_OUTIL - Z_J["J2"], bras_levier_J3=Z_OUTIL - Z_J["J3"],
                            bras_levier_J4=Z_OUTIL - Z_J["J4"]),
       "masse_bras_portee_g": round(sum(m for _, m, z in masses if z > H), 1),
       "axes": {}}
for axe in ("J1", "J2", "J3", "J4", "J5"):
    n_et = ETAGES[axe]; R = 5.0 ** n_et; eta = ETA ** n_et
    pp = pw if axe in ("J4", "J5") else p
    if axe in MOT:
        nom, t0, inom, ireg = MOT[axe]
        t_mot = t0 * min(1.0, ireg / inom) * K_DYN
    else:
        nom, t_mot = "gimbal 2805 140 KV (SimpleFOC Mini, boucle ouverte)", T_2805
    t_out = t_mot * R * eta
    lim = {k: limite_dents(pp, n_et, s)[0] for k, s in SIGMA.items()}
    t_util = min(t_out, lim["prudent (fatigue)"])
    d = dict(moteur=nom, couple_moteur_Nm=round(t_mot, 4), rapport=R, rendement=round(eta, 3),
             couple_sortie_moteur_Nm=round(t_out, 3), limite_dents_Nm={k: round(v, 2) for k, v in lim.items()},
             couple_utilisable_Nm=round(t_util, 3))
    if axe in Z_J:
        tg = couple_gravite(axe)
        lev = (Z_OUTIL - Z_J[axe]) * 1e-3
        t_stat = min(t_out, lim["statique"])
        d.update(couple_gravite_bras_tendu_Nm=round(tg, 3), marge_Nm=round(t_util - tg, 3),
                 charge_max_g=round(max(0.0, (t_util - tg) / (G * lev)) * 1000, 0),
                 charge_max_statique_g=round(max(0.0, (t_stat - tg) / (G * lev)) * 1000, 0))
    res["axes"][axe] = d

lim_axe = min((a for a in res["axes"].values() if "charge_max_g" in a), key=lambda a: a["charge_max_g"])
res["charge_max_bras_tendu_g"] = lim_axe["charge_max_g"]
res["axe_limitant"] = [k for k, v in res["axes"].items() if v is lim_axe][0]
lim_s = min((a for a in res["axes"].values() if "charge_max_g" in a), key=lambda a: a["charge_max_statique_g"])
res["charge_max_bras_tendu_statique_g"] = lim_s["charge_max_statique_g"]
res["axe_limitant_statique"] = [k for k, v in res["axes"].items() if v is lim_s][0]
res["moteur_2805"] = dict(Kt_Nm_par_A=round(KT_2805, 4), courant_A=round(I_2805, 3), couple_Nm=round(T_2805, 4))
res["vitesses_sortie_deg_s"] = {"J1": 90, "J2": 45, "J3": 45}

os.makedirs("../docs/conception/img", exist_ok=True)
json.dump(res, open("../docs/conception/charge_utile.json", "w"), indent=1, ensure_ascii=False)
print(json.dumps(res, indent=1, ensure_ascii=False))

# --------------------------------------------------------------------------- graphique
import matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt
fig, axs = plt.subplots(1, 3, figsize=(15, 4.6))
for ax, axe in zip(axs, ("J2", "J3", "J4")):
    d = res["axes"][axe]
    ch = [i * 10 for i in range(0, 101)]
    req = [couple_gravite(axe, c) for c in ch]
    ax.plot(ch, req, color="#c0392b", lw=2, label="couple demandé (bras tendu)")
    ax.axhline(d["couple_sortie_moteur_Nm"], color="#2471a3", lw=2, label="couple moteur × réducteur")
    ax.axhline(d["limite_dents_Nm"]["prudent (fatigue)"], color="#7d3c98", ls="--", label="limite dents PETG (prudent)")
    ax.axhline(d["limite_dents_Nm"]["statique"], color="#7d3c98", ls=":", label="limite dents PETG (statique)")
    if d["charge_max_g"] > 0: ax.axvline(d["charge_max_g"], color="#27ae60", ls="--", lw=1)
    ax.set_title(f"{axe} : charge maxi ≈ {d['charge_max_g']:.0f} g (prudent) / {d['charge_max_statique_g']:.0f} g (statique)", fontsize=10)
    ax.set_xlabel("charge dans la pince (g)"); ax.set_ylabel("couple (N·m)"); ax.grid(alpha=.3)
axs[0].legend(fontsize=7.5, loc="upper left")
fig.suptitle("PULPY · charge utile bras tendu à l'horizontale (pire cas) — estimations, hypothèses dans 02_reducteurs_et_charge_utile.md", fontsize=10)
fig.tight_layout(); fig.savefig("../docs/conception/img/charge_utile.png", dpi=130)
