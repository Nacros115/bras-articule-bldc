"""Parametres du reducteur planetaire et du bras. Tout est en mm. Modifier ici puis relancer build.py."""
from dataclasses import dataclass, field


@dataclass
class P:
    # --- denture ---
    m: float = 1.0            # module
    alpha: float = 25.0       # angle de pression (25 deg : pas d'interference de taille a 12 dents, dents plus robustes en FDM)
    zs: int = 12              # solaire
    zp: int = 18              # satellites
    zr: int = 48              # couronne  (zr = zs + 2*zp)
    n_planets: int = 3
    face: float = 8.0         # largeur de denture = 2 roulements 623
    backlash: float = 0.15    # jeu d'impression par flanc de roue (a ajuster a l'imprimante)
    # --- carter ---
    ring_od: float = 67.0     # 18/12 : 64 -> 67 pour noyer les tetes des tirants M3 dans le couvercle
    bolt_circle: float = 57.0
    n_bolts: int = 6
    # --- porte-satellites ---
    plate_t: float = 2.0      # flasque inferieur
    boss_h: float = 0.5       # bossage d'appui sur bague interieure des 623
    carrier_t: float = 5.0
    carrier_d: float = 40.0
    gap: float = 0.5
    planet_bore: float = 10.1  # logement 623ZZ (3x10x4)
    # --- sortie : roulement 6806-2RS (30x42x7) ---
    ob_d: float = 30.0
    ob_D: float = 42.0
    ob_B: float = 7.0
    ob_seat: float = 42.15
    hub_d: float = 29.95
    flange_d: float = 48.0
    flange_t: float = 5.0
    link_bc: float = 40.0     # 4 x M3 (inserts) pour fixer le bras sur la sortie
    # --- entrainement du solaire / carter moteur / encodeur ---
    hex_af: float = 6.0       # doigt hexagonal (sur plats) de l'adaptateur rotor
    floor_t: float = 4.0      # plancher du carter sur lequel se visse le stator
    enc_h: float = 9.0        # hauteur de la chambre encodeur sous le plancher
    enc_d: float = 36.0       # diametre de la chambre encodeur (carte AS5048A jusqu'a 25 mm de large)
    # carte AS5048A ronde 15 x 17 mm, 2 trous a 12 mm d'entraxe, puce au centre
    enc_hole_pitch: float = 12.0
    enc_pin_d: float = 1.8    # picots de centrage (trous de la carte ~2 mm), a ecraser au fer pour bloquer la carte
    enc_board_t: float = 1.0  # epaisseur du circuit (a mesurer)
    enc_chip_h: float = 1.1   # hauteur de la puce TSSOP-14 au-dessus du circuit
    enc_boss: float = 1.0     # la carte repose sur 2 bossages : degage les soudures du dessous
    enc_gap: float = 1.0      # entrefer vise entre l'aimant et la puce (0,5 a 2 mm)
    mag_drop: float = 0.8     # face basse de l'aimant sous le plancher : disque du porte-aimant (arbres creux MiToot)
    holder_disc: float = 0.8  # epaisseur du disque du porte-aimant
    mount_bc: float = 52.0    # 4 x M3 (inserts) sous le carter moteur
    # --- bras ---
    L1: float = 100.0         # epaule -> coude
    L2: float = 100.0         # coude -> outil
    link_t: float = 6.0
    cbore_d: float = 6.4      # lamage tete de vis M3 (CHC O5,5 / bouton O5,7)
    cbore_h: float = 3.3      # profondeur de lamage (tete CHC 3 mm) : toutes les tetes de vis sont noyees


def mag_drop(p: P, mo=None) -> float:
    """De combien la face basse de l'aimant depasse sous le plancher."""
    if mo is not None and mo.shaft_below > 0:      # capuchon sur arbre plein : bout d'arbre + voile + aimant 4 mm
        return (mo.shaft_below - p.floor_t) + CAP_WEB + 4.0
    return p.mag_drop if (mo is None or mo.mag_drop is None) else mo.mag_drop


def enc_standoff(p: P, mo=None) -> float:
    """Hauteur des colonnettes : plancher -> dessus du disque support."""
    return mag_drop(p, mo) + p.enc_gap + p.enc_chip_h + p.enc_board_t + p.enc_boss


ENC_POST_STD = 4.9   # colonnettes standard du support encodeur ; au-dela, bossages pendants sous le plancher


def enc_drop(p: P, mo=None) -> float:
    """Longueur des bossages qui pendent sous le plancher (vis M2x10 du support inchangees)."""
    return max(0.0, round(enc_standoff(p, mo) - ENC_POST_STD, 2))


def enc_chamber(p: P, mo=None) -> float:
    """Hauteur de la chambre encodeur sous le plancher."""
    return max(p.enc_h, enc_standoff(p, mo) + 2.0 + 1.0)


def ratio(p: P) -> float:
    return 1.0 + p.zr / p.zs


@dataclass
class Motor:
    """Cotes d'un moteur gimbal. VALEURS TYPIQUES : A MESURER AU PIED A COULISSE SUR VOS MOTEURS."""
    name: str
    od: float                 # diametre exterieur
    h: float                  # hauteur du corps (base du stator -> dessus du rotor)
    rotor_bc: float           # entraxe des trous filetes du rotor
    rotor_n: int
    rotor_d: float            # trou de passage des vis du rotor
    stator_holes: list        # [(entraxe, nombre, angle de depart en deg), ...]
    stator_d: float = 3.4     # trou de passage des vis du stator
    shaft_d: float = 3.0
    pole_pairs: int = 7       # 12N14P
    boss_d: float = 0.0       # bossage d'arbre qui depasse SOUS la face du stator (0 = aucun)
    boss_h: float = 0.0
    mag_drop: float = None    # None : valeur de P ; sinon depassement de l'aimant sous le plancher
    enc_shim: float = 0.0     # colonnettes du support raccourcies de enc_shim : rondelles M2 de reglage
    stator_csk: bool = True   # vis du stator a tete fraisee sous le plancher
    mass_g: float = 0.0
    hex_plus: float = 0.0     # doigt hexagonal de l'adaptateur allonge (mm)
    shaft_below: float = 0.0  # arbre PLEIN qui depasse sous la face du stator (5010) : aimant sur un capuchon


CAP_WEB = 0.6     # capuchon porte-aimant (arbre plein) : voile entre le bout de l'arbre et l'aimant
CAP_GAP = 0.3     # jeu entre le haut du capuchon et le dessous du plancher


# Moteurs du kit cardan 3 axes Storm32 : 2 x 2206 (tangage, roulis) + 1 x 2805 (lacet)
# od et h MESURES (21/11) : 2206 = 27,7 x 14,0 mm ; 2805 = 34,5 x 13,2 mm. Entraxes encore a verifier.
M2206 = Motor("2206", od=27.7, h=14.0, rotor_bc=12.0, rotor_n=4, rotor_d=2.4,
              stator_holes=[(16.0, 2, 0.0), (19.0, 2, 90.0)])
# 21/12 : plan vendeur du 2805-140KV (Nayel en a 2) : O34,2 x 14,2 ; stator 4 x M2,5 sur O19 ; rotor 4 x M2 sur O12 ;
#   arbre creux (trou O4,8 cote rotor, ~O5,4). Pas de bossage ni d'aimant fournis -> aimant diametral colle au bout
#   de l'arbre creux (porte-aimant). Disposition des trous du stator supposee comme le 2804 (en X a 45 deg).
M2805 = Motor("2805", od=34.5, h=14.2, rotor_bc=12.0, rotor_n=4, rotor_d=2.4,
              stator_holes=[(19.0, 4, 45.0)], stator_d=2.9, shaft_d=7.0, mass_g=41.0)

# FlyCat i-Rotor 5010 750 KV (12N14P, stator 4007, ~90 g) - fiche rotorama.com :
#   base 4 x M3 en croix 19 x 16 ; rotor « T-Mount » 2 vis a 12 mm d'entraxe (trous O3,4 : M3 ou M2).
#   Corps base -> dessus du rotor 12,25 et arbre PLEIN O4 depassant de 7,75 sous la base : cotes du plan
#   generique 5010 (A VERIFIER). L'aimant se colle dans un capuchon emmanche sur le bout de l'arbre.
#   Le support helice filete 6 mm n'est PAS utilise : l'adaptateur rotor se visse a sa place.
M5010 = Motor("5010", od=50.0, h=12.25, rotor_bc=12.0, rotor_n=2, rotor_d=3.4,
              stator_holes=[(16.0, 2, 0.0), (19.0, 2, 90.0)], stator_d=3.4, shaft_d=4.0,
              shaft_below=7.75, mass_g=90.0, stator_csk=False, hex_plus=2.0)
# 15/12 : le vrai FlyCat est plus haut que 12,25 mm (de ~6 a 12 mm selon la mesure) -> soit une entretoise
# entre carter et couronne (entretoise_carter_5010_Xmm), soit un carter allonge (carter_moteur_5010_plusXmm).

# (moteur, nombre d'etages) pour : base, epaule, coude
# 10/12 : 2805 casse -> J1 et J2 en 5010 750 KV (driver PWM plus costaud), J3 reste en 2206
# 17/12 : le driver du 5010 a grille -> pas a pas NEMA 17 + TMC2209 (pieces dans nema17.py) :
#   J1 base et J3 coude : pancake iMetrx 42x23 (13 Ncm) ; J2 epaule : NEMA 17 de 40 mm (40-45 Ncm).
#   Moteurs simple arbre : pas d'encodeur pour l'instant (homing StallGuard), mais la place du clip encodeur
#   est prevue dans les carters pour une future version double arbre.
M17_23 = Motor("NEMA17_42x23", od=42.3, h=23.5, rotor_bc=0.0, rotor_n=0, rotor_d=0.0, stator_holes=[], shaft_d=5.0,
               mass_g=150.0)
M17_40 = Motor("NEMA17_42x40", od=42.3, h=39.0, rotor_bc=0.0, rotor_n=0, rotor_d=0.0, stator_holes=[], shaft_d=5.0,
               mass_g=280.0)
M17_48 = Motor("NEMA17_42x48", od=42.3, h=48.0, rotor_bc=0.0, rotor_n=0, rotor_d=0.0, stator_holes=[], shaft_d=5.0,
               mass_g=400.0)
JOINTS = [(M17_23, 1), (M17_40, 2), (M17_23, 2)]   # J2 : STEPPERONLINE 42 Ncm 42x42x39 (lot de 3)
JOINTS_BLDC = [(M5010, 1), (M5010, 2), (M2206, 2)]   # ancienne configuration


# ============================================================================ poignet + pince
# Moteurs gimbal 2204 (12N14P) a acheter. VALEURS TYPIQUES : diametre et hauteur a mesurer a reception.
M2204 = Motor("2204", od=27.7, h=12.0, rotor_bc=12.0, rotor_n=4, rotor_d=2.4,
              stator_holes=[(16.0, 2, 0.0), (19.0, 2, 90.0)])


def wrist_params() -> P:
    """Actionneur compact du poignet : memes nombres de dents (5:1 par etage) en module 0,8,
    carter O54, roulement de sortie 6805-2RS (25x37x7)."""
    return P(m=0.8, ring_od=57.5, bolt_circle=47.5, carrier_d=34.0,
             ob_d=25.0, ob_D=37.0, ob_B=7.0, ob_seat=37.15, hub_d=24.95, flange_d=40.0, flange_t=5.0,
             link_bc=32.0, mount_bc=42.0, hex_af=4.5)


# Kit AliExpress « 2804 Outer Rotor BLDC Motor Kit with AS5600 » (M Creative Workshop), cotes du plan vendeur :
# corps O34,5 x 15 ; bossage d'arbre O12 qui depasse de 4,5 mm cote stator (19,5 au total) avec aimant diametral
# deja monte ; stator 4 x M2,5 sur O19 (vissage <= 4 mm) ; rotor 4 x M2,5 sur O16 (vissage <= 3 mm) ;
# arbre creux O5,5. On remplace la carte AS5600 par notre AS5048A.
# HYPOTHESE A VERIFIER : face de l'aimant au ras du bossage -> elle depasse de 4,5 - 4 = 0,5 mm sous le plancher.
# Les colonnettes du support encodeur sont 1 mm plus courtes : 2 rondelles M2 de 0,5 mm a enlever / ajouter pour regler.
M2804 = Motor("2804", od=34.5, h=15.0, rotor_bc=16.0, rotor_n=4, rotor_d=2.9,
              stator_holes=[(19.0, 4, 45.0)], stator_d=2.9, shaft_d=8.5,
              boss_d=12.0, boss_h=4.5, mag_drop=0.5, enc_shim=1.0, mass_g=45.0)

# (moteur, etages) : J4 = tangage du poignet, J5 = rotation de la pince
WRIST_JOINTS = [(M2805, 2), (M2805, 1)]   # 21/12 : 2 x 2805 au poignet, le 2804 va a la pince
GRIPPER_MOTOR = M2804


@dataclass
class G:
    """Pince parallele : vis M4 (gauche/droite inversee par pignon + 2 cremailleres)."""
    stroke: float = 18.0      # course par doigt (ouverture max 2 x 18 + 4 = 40 mm)
    s_min: float = 2.0        # demi-ecart mini entre les patins (doigts fermes)
    rod_y: float = -8.0       # axe de la tige M4 / du moteur
    rod_z: float = 22.0
    floor_z: float = 16.0     # fond du canal des coulisseaux
    shoe_top: float = 28.0
    lip_top: float = 31.0     # levres qui empechent les coulisseaux de se soulever
    finger_z0: float = 32.0   # bas des doigts
    finger_h: float = 45.0
    finger_t: float = 6.0
    finger_y: tuple = (-20.0, 24.0)
    rack_len: float = 36.0
    m: float = 1.0            # module pignon / cremailleres
    pinion_z: int = 12
    # capteur DFRobot SEN0705 (4x8), cotes mesurees sur la photo du fabricant (echelle : 50 mm de long) : partie large
    # 12 mm sur ~29 mm (zone sensible 20 x 10 de 1,7 a 21,7 mm du bout), col de ~3,5 mm, puis queue de ~6,7 mm de large
    # dont les ~4 derniers mm (contacts) entrent dans le connecteur FPC de la carte 20 x 12.
    # Trajet dans le doigt : 25,5 (fente du patin) + 9,1 (traversee) + 6 (remontee) + 1,6 = 42,2 mm -> 7,8 mm pour
    # l'insertion (~4) et ~4 mm de mou. La partie large passe encore les fentes (13 mm) : le pli se fait dedans.
    film_w: float = 12.0      # suivant y
    film_h: float = 24.5      # tete suivant z
    film_t: float = 0.5
    pad_w: float = 18.0
    pad_h: float = 36.0
    pad_t: float = 4.0        # patin TPU 95A visse (2 x M2), meme piece qu'avant
    # fente interne ouverte en haut ou l'on glisse le film ; la queue ressort par une fente au dos du patin
    pad_skin: float = 1.0     # TPU devant le film
    pad_gap: float = 0.8      # epaisseur de la fente (film 0,5 + jeu)
    adapter_w: float = 12.6   # carte adaptatrice 12 x 20 debout (logement suivant y)
    adapter_h: float = 20.6   # (suivant z), connecteur FPC en bas
