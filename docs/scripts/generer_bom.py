"""BOM de la derniere version du bras : genere docs/BOM_bras_PULPY.xlsx et le tableau du README (entre les balises BOM).
Lancer depuis la racine du depot : python3 docs/scripts/generer_bom.py"""
import re, struct
from urllib.parse import quote_plus, quote
import numpy as np
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter as L

def A(q): return ("recherche", "https://www.amazon.fr/s?k=" + quote_plus(q))
def E(q): return ("recherche", "https://fr.aliexpress.com/w/wholesale-" + quote(q.replace(" ", "-")) + ".html")
def F(u): return ("fiche", u)
N = None
# categorie, designation, reference / cotes, qte, qte conseillee, ou, amazon, aliexpress, autre, remarque
B = [
("Moteurs", "Moteur pas à pas NEMA 17 pancake", "iMetrx 42×23, 13 N·cm, 1 A, arbre Ø5 en D", 2, 2, "J1 (base), J3 (coude)", F("https://www.amazon.fr/iMetrx-Moteurs-dimprimante-3D-Nema/dp/B0CCF663Z1"), E("nema 17 42x23 17HS4023"), N, "Existe aussi en 1,5 A : prendre la version 1 A, ou refaire le réglage Vref"),
("Moteurs", "Moteur pas à pas NEMA 17", "STEPPERONLINE 42×42×39, 42 N·cm, 1,5 A", 1, 1, "J2 (épaule)", F("https://www.amazon.fr/STEPPERONLINE-bipolaire-connecteur-imprimante-fraiseuse/dp/B0B38GX54H"), E("stepperonline nema 17 42x42x39 1.5A"), N, "Existe aussi en lot de 3"),
("Moteurs", "Moteur gimbal 2805 140 KV", "Ø34,2 × 14,2, arbre creux Ø5,4", 2, 2, "J4, J5 (poignet)", A("moteur gimbal brushless 2805 140KV"), E("2805 140kv brushless gimbal motor"), N, "Vérifier le Ø5,4 de l'arbre creux (porte-aimant)"),
("Moteurs", "Kit moteur gimbal 2804 + AS5600", "Ø34,5 × 15, aimant déjà monté", 1, 1, "Pince", A("2804 gimbal motor AS5600 SimpleFOC"), E("2804 outer rotor BLDC motor kit with AS5600"), N, "La carte AS5600 du kit ne sert pas"),
("Électronique", "Carte Renesas FPB-RA6T3", "RTK7FPA6T3S00001BE", 1, 1, "Commande", N, N, ("DigiKey", "https://www.digikey.be/en/products/detail/renesas-electronics-corporation/RTK7FPA6T3S00001BE/26848567"), "Pas trouvée sur Amazon ni AliExpress"),
("Électronique", "Shield CNC V3", "Format Arduino UNO, 4 emplacements StepStick", 1, 1, "Sur la FPB", A("CNC Shield V3"), E("cnc shield v3"), N, "Shield nu : les A4988 des kits ne servent pas"),
("Électronique", "Driver TMC2209", "BIGTREETECH V1.3, format StepStick, avec dissipateur", 3, 4, "J1, J2, J3", A("BIGTREETECH TMC2209 V1.3"), E("bigtreetech tmc2209 v1.3"), N, "1 de rechange"),
("Électronique", "SimpleFOC Mini v2", "DRV8316, 24 × 25 mm", 3, 3, "Pince, J5, J4", A("SimpleFOC Mini DRV8316"), E("simplefoc mini v2 drv8316"), ("Doc", "https://docs.simplefoc.com/simplefocmini"), "Beaucoup d'annonces vendent la v1 (DRV8313, 20 × 26 mm) : les trous de la plaque sont faits pour la v2"),
("Électronique", "Capteur magnétique AS5048A", "Carte ronde, sortie PWM", 3, 3, "Pince, J4, J5", A("AS5048A encodeur magnétique"), F("https://www.aliexpress.com/i/32963790982.html"), N, "2 trous à 12 mm d'entraxe ; comparer à la carte avant d'imprimer le support"),
("Électronique", "Aimant diamétral Ø6 × 4", "Aimantation diamétrale (pas axiale)", 2, 4, "J4, J5", A("aimant diamétral 6x4 mm encodeur"), E("diametrically magnetized magnet 6x4"), N, "2 de rechange. Hauteur totale de 4 mm maximum par axe : au-delà, l'aimant touche la puce"),
("Électronique", "Capteur tactile DFRobot SEN0705", "Matrice 4 × 8, UART", 2, 2, "Doigts de la pince", A("DFRobot SEN0705"), E("DFRobot SEN0705"), ("DFRobot", "https://www.dfrobot.com/product-3117.html"), ""),
("Électronique", "Ventilateur 30 × 30 × 10", "12 V (ou 5 V)", 3, 3, "Carters J1, J2, J3", A("ventilateur 30x30x10 12V"), E("fan 30x30x10 12v"), N, "Brancher sur la tension du modèle acheté"),
("Électronique", "Alimentation 12 V", "10 à 20 A, de préférence une alimentation de serveur d'occasion", 1, 1, "Moteurs", A("alimentation serveur 12V"), E("server power supply 12v"), N, "Prévoir un fusible sur la sortie 12 V : une alimentation de serveur peut débiter bien plus que ce que les fils supportent"),
("Électronique", "Carte d'adaptation pour alimentation de serveur", "Sorties 12 V", 1, 1, "Sur l'alimentation de serveur", N, F("https://fr.aliexpress.com/item/1005006882827967.html"), N, "Vérifier que le connecteur correspond à l'alimentation avant d'acheter"),
("Câblage", "Gaine fendue Alex Tech (split sleeving)", "Tressée, auto-refermable, noire, 7,7 m", 1, 1, "Tous les faisceaux", F("https://www.amazon.fr/Gaine-Blackred-Alex-Tech-8inblack25ft/dp/B07FWFB9H6"), E("split braided cable sleeve self closing"), N, "Le lien ouvre le Ø3 mm : choisir le diamètre selon le faisceau (6 à 13 mm). Se pose sans débrancher les câbles"),
("Câblage", "Colliers de serrage 2,5 mm", "Largeur 2,5 mm", 20, 100, "Pontets", A("colliers de serrage 2,5 mm"), E("cable ties 2.5mm"), N, ""),
("Câblage", "Fil silicone 18 AWG", "Rouge + noir, longueur selon l'installation", 1, 1, "12 V et GND", A("fil silicone 18 AWG rouge noir"), E("18 awg silicone wire"), N, "Quantité en lots"),
("Câblage", "Fil silicone 24–26 AWG", "Assortiment de couleurs", 1, 1, "Signaux, capteurs", A("fil silicone 26 AWG assortiment"), E("26 awg silicone wire kit"), N, "Quantité en lots"),
("Câblage", "Fils Dupont femelle", "Assortiment", 1, 1, "Shield, Pmod, Mini", A("fils dupont femelle femelle"), E("dupont wire female"), N, "Quantité en lots"),
("Câblage", "Barrette de broches 2,54 mm", "À souder sur J3-9 et J3-10", 1, 1, "FPB-RA6T3", A("barrette broches 2,54 mm"), E("2.54mm pin header"), N, "2 broches utilisées"),
("Câblage", "Gaine thermorétractable", "Assortiment", 1, 1, "Soudures", A("gaine thermorétractable assortiment"), E("heat shrink tube kit"), N, "Quantité en lots"),
("Câblage", "Câble micro-USB (données)", "USB-A vers micro-USB", 1, 1, "FPB vers PC", A("câble micro USB données"), E("micro usb data cable"), N, "Pas un câble de charge seule"),
("Câblage", "Isolateur USB", "USB-A, avec assez de courant en 5 V pour la FPB", 1, 1, "Entre le PC et la FPB", A("isolateur USB"), E("usb isolator"), N, "Recommandé : protège le port USB du PC pendant le montage et les essais"),
("Roulements", "Roulement 623ZZ", "3 × 10 × 4", 48, 53, "2 par satellite (24 satellites)", A("roulement 623ZZ 3x10x4"), E("623zz bearing"), N, "5 de rechange"),
("Roulements", "Roulement 6806-2RS", "30 × 42 × 7", 3, 4, "Sortie J1, J2, J3", F("https://www.amazon.fr/BAFAFA-roulements-6806-2RS-%C3%A9tanch%C3%A9it%C3%A9-inf%C3%A9rieur/dp/B0D92RF9CL"), E("6806 2rs bearing"), N, "Lot de 4"),
("Roulements", "Roulement 6805-2RS", "25 × 37 × 7", 2, 2, "Sortie J4, J5", F("https://www.amazon.fr/6806-2RS-Bearings-RUAJOGYNVM-6805-2RS-25x37x7mm/dp/B0DN9G2ML4"), E("6805 2rs bearing"), N, "Lot de 2 : choisir la taille 6805-2RS sur la fiche"),
("Visserie", "Insert M3 à chaud", "Longueur 4, Ø ext. 5", 84, 100, "Carters, flasques, brides, pince", A("insert fileté M3 x4 x5 laiton"), E("m3 x4 x5 heat set insert"), N, "J1–J3 : 48 ; J4–J5 : 28 ; pince : 8"),
("Visserie", "Vis M3×16 fraisée", "Axes des satellites", 24, 30, "8 étages × 3", A("vis M3x16 tête fraisée"), E("m3x16 countersunk screw"), N, ""),
("Visserie", "Vis M3×10 fraisée", "", 4, 10, "Plaque de pince sur J5", A("vis M3x10 tête fraisée"), E("m3x10 countersunk screw"), N, ""),
("Visserie", "Vis M3×8 CHC", "", 16, 20, "Moteurs NEMA (12), socle de pince (4)", A("vis M3x8 CHC"), E("m3x8 socket head screw"), N, "Pince : préférer la tête bouton ISO 7380"),
("Visserie", "Vis M3×10 CHC", "", 60, 70, "Brides (20), structure (36), fourche (4)", A("vis M3x10 CHC"), E("m3x10 socket head screw"), N, "Fourche : préférer la tête bouton ISO 7380"),
("Visserie", "Vis M3×12 CHC", "", 6, 10, "Flasque sur carter, J1 à J3", A("vis M3x12 CHC"), E("m3x12 socket head screw"), N, ""),
("Visserie", "Vis M3×30 CHC", "Tirants, 1 étage", 12, 15, "J1, J5", A("vis M3x30 CHC"), E("m3x30 socket head screw"), N, "J1 avec la couronne +3 mm : M3×35"),
("Visserie", "Vis M3×45 CHC", "Tirants, 2 étages", 18, 20, "J2, J3, J4", A("vis M3x45 CHC"), E("m3x45 socket head screw"), N, ""),
("Visserie", "Vis sans tête M3×6", "Clé de 1,5", 3, 5, "Solaires NEMA", A("vis sans tête M3x6"), E("m3x6 set screw"), N, ""),
("Visserie", "Vis M3×35", "Tête en bas, sert de vis de translation", 1, 2, "Mécanisme de la pince", A("vis M3x35 CHC"), E("m3x35 socket head screw"), N, "Variante M3 de la pince ; 30 à 45 mm acceptés par la CAO"),
("Visserie", "Écrou M3", "", 2, 10, "Adaptateur et chariot de la pince", A("écrou M3"), E("m3 hex nut"), N, ""),
("Visserie", "Vis M2,5×8 fraisée", "", 12, 15, "Stators : 2 × 2805, 1 × 2804", A("vis M2.5x8 tête fraisée"), E("m2.5x8 countersunk screw"), N, "4 mm maxi dans le 2804 ; sur le 2805, vérifier avant de serrer"),
("Visserie", "Vis M2,5×5", "", 4, 10, "Rotor du 2804", A("vis M2.5x5"), E("m2.5x5 screw"), N, "3 mm maxi dans le moteur"),
("Visserie", "Vis M2×5", "", 8, 10, "Rotors des 2805", A("vis M2x5"), E("m2x5 screw"), N, "Ne doit pas toucher le bobinage"),
("Visserie", "Vis M2×8", "", 4, 10, "Patins des doigts", A("vis M2x8"), E("m2x8 screw"), N, ""),
("Visserie", "Vis M2×10 autotaraudeuse", "", 6, 10, "Supports des 3 AS5048A", A("vis M2x10 autotaraudeuse"), E("m2x10 self tapping screw"), N, ""),
("Visserie", "Vis M2×6 autotaraudeuse", "", 12, 15, "3 SimpleFOC Mini", A("vis M2x6 autotaraudeuse"), E("m2x6 self tapping screw"), N, "Longueur conseillée d'après les perçages de la CAO"),
("Visserie", "Vis M3×10 autotaraudeuse", "", 4, 10, "Plaque électronique sur le socle", A("vis M3x10 autotaraudeuse"), E("m3x10 self tapping screw"), N, "Longueur conseillée d'après la CAO"),
("Visserie", "Vis autotaraudeuse pour ventilateur", "Ø3 × 14 environ (avant-trou Ø2,6)", 12, 15, "3 ventilateurs", A("vis autotaraudeuse 3x14"), E("m3x14 self tapping screw"), N, "Longueur conseillée"),
("Visserie", "Rondelle M2, épaisseur 0,5", "", 6, 10, "Réglage de l'entrefer AS5048A", A("rondelle M2"), E("m2 washer"), N, "Selon la mesure"),
("Visserie", "Goupille cylindrique acier 3 × 8", "", 12, 15, "Pivots de la pince", A("goupille cylindrique 3x8 acier"), E("dowel pin 3x8"), N, ""),
("Consommables", "Filament PETG", "Bobine 1 kg", 1, 2, "Pièces imprimées", A("filament PETG 1.75 1kg"), E("petg filament 1.75 1kg"), N, "Masse calculée dans l'onglet « Pièces imprimées »"),
("Consommables", "Filament TPU 95A", "Environ 5 g utilisés", 1, 1, "2 patins de la pince", A("filament TPU 95A"), E("tpu 95a filament"), N, ""),
("Consommables", "Patins adhésifs Ø20", "Logements Ø21 du socle", 7, 8, "Socle 240 × 240", A("patins adhésifs caoutchouc 20 mm"), E("rubber feet 20mm adhesive"), N, ""),
("Consommables", "Graisse PTFE ou lithium", "", 1, 1, "Engrenages, tige, goupilles", A("graisse PTFE"), E("ptfe grease"), N, ""),
("Consommables", "Frein-filet", "", 1, 1, "Vis de translation de la pince", A("frein filet fort"), E("threadlocker"), N, ""),
("Consommables", "Colle cyanoacrylate ou époxy", "", 1, 1, "Aimants", A("colle epoxy 5 minutes"), E("epoxy glue 5 minutes"), N, ""),
]
# fichier STL, qte, ou, matiere
P = [
("socle_large_240_patins",1,"Base","PETG"),("equerre_epaule",1,"J1 vers J2","PETG"),("bras",1,"J2 vers J3","PETG"),
("avant_bras_J3_J4_v2_trous_oblongs",1,"J3 vers J4","PETG"),("console_poignet",1,"J4 vers J5","PETG"),
("carter_nema17_42x23",2,"J1, J3","PETG"),("carter_nema17_42x40",1,"J2","PETG"),
("flasque_nema17_42x23_vis_chc",2,"J1, J3","PETG"),("flasque_nema17_42x40_vis_chc",1,"J2","PETG"),
("solaire_nema17_42x23",2,"J1, J3","PETG"),("solaire_nema17_42x40",1,"J2","PETG"),
("entretoise_1mm_reducteur_O67",3,"J1, J2, J3","PETG"),("couronne_1etage",1,"J1","PETG"),("couronne_2etages",2,"J2, J3","PETG"),
("satellite",15,"J1 (3), J2 (6), J3 (6)","PETG"),("flasque_porte_sat",5,"1 par étage","PETG"),("porte_sat_inter",2,"J2, J3","PETG"),
("porte_sat_sortie",3,"J1, J2, J3","PETG"),("couvercle",3,"J1, J2, J3","PETG"),("bride_sortie",3,"J1, J2, J3","PETG"),
("carter_moteur_2805_poignet",2,"J4, J5","PETG"),("adaptateur_rotor_2805_poignet_v2_jeu",2,"J4, J5","PETG"),
("porte_aimant_2805_plat_L8_teton_5.10",2,"J4, J5","PETG"),("support_encodeur_2805_poignet",2,"J4, J5","PETG"),
("solaire_entree_poignet",2,"J4, J5","PETG"),("couronne_1etage_poignet",1,"J5","PETG"),("couronne_2etages_poignet",1,"J4","PETG"),
("satellite_poignet",9,"J4 (6), J5 (3)","PETG"),("flasque_porte_sat_poignet",3,"1 par étage","PETG"),("porte_sat_inter_poignet",1,"J4","PETG"),
("porte_sat_sortie_poignet",2,"J4, J5","PETG"),("couvercle_poignet",2,"J4, J5","PETG"),("bride_sortie_poignet",2,"J4, J5","PETG"),
("pince_plaque",1,"Pince","PETG"),("pince_socle",1,"Pince","PETG"),("support_encodeur_2804",1,"Pince","PETG"),
("pince_adaptateur_vis_M3_2804",1,"Pince","PETG"),("pince_chariot_M3",1,"Pince","PETG"),("pince_fourche_M3",1,"Pince","PETG"),
("pince_biellette_basse_x2",2,"Pince","PETG"),("pince_biellette_haute_x2",2,"Pince","PETG"),("pince_bielle_x2",2,"Pince","PETG"),
("pince_doigt_x2",2,"Pince","PETG"),("pince_patin_TPU_x2",2,"Pince","TPU 95A"),
("support_electronique_plaque_FPB_3xMini",1,"Électronique","PETG"),("gabarit_aimant",1,"Outil de collage des aimants","PETG"),
]
def volume(f):
    d = open(f, "rb").read(); n = struct.unpack("<I", d[80:84])[0]
    assert len(d) == 84 + 50 * n, f
    t = np.frombuffer(d[84:], dtype=np.dtype([("n","<3f4"),("v","<9f4"),("a","<u2")]))["v"].reshape(-1,3,3).astype(float)
    return abs(np.einsum("ij,ij->i", t[:,0], np.cross(t[:,1], t[:,2])).sum()) / 6000

wb = Workbook(); ft = "Arial"
HF, HP = Font(name=ft, bold=True, color="FFFFFF", size=10), PatternFill("solid", fgColor="1F2937")
line = Border(bottom=Side(style="thin", color="D1D5DB")); LK = Font(name=ft, size=10, color="0563C1", underline="single")
def head(ws, r, H, W):
    for c, (h, w) in enumerate(zip(H, W), 1):
        x = ws.cell(r, c, h); x.font = HF; x.fill = HP; x.alignment = Alignment(vertical="center", wrap_text=True); ws.column_dimensions[L(c)].width = w
    ws.row_dimensions[r].height = 32
def titre(ws, t, s):
    ws["A1"] = t; ws["A1"].font = Font(name=ft, bold=True, size=15); ws["A2"] = s; ws["A2"].font = Font(name=ft, size=10, color="4B5563")
    ws.sheet_view.showGridLines = False
def style(ws, r, n, wrap, center):
    for c in range(1, n + 1):
        x = ws.cell(r, c); x.border = line
        if not x.hyperlink: x.font = Font(name=ft, size=10)
        x.alignment = Alignment(vertical="center", wrap_text=c in wrap, horizontal="center" if c in center else None)
def page(ws, r):
    ws.page_setup.orientation = "landscape"; ws.page_setup.paperSize = 9; ws.page_setup.fitToWidth = 1; ws.page_setup.fitToHeight = 0
    ws.sheet_properties.pageSetUpPr.fitToPage = True; ws.print_title_rows = f"{r}:{r}"
ws = wb.active; ws.title = "Achats"
titre(ws, "BOM du bras articulé PULPY : pièces à acheter", "Dernière version (29/12/2026) : J1–J3 en NEMA 17 + TMC2209, J4–J5 en 2805, pince 2804, carte FPB-RA6T3")
ws["A3"] = "« fiche » = page d'un produit ; « recherche » = liste de résultats, à comparer aux cotes. Prix et stocks non vérifiés. Case jaune = prix payé, à remplir."
ws["A3"].font = Font(name=ft, size=10, color="4B5563")
R0 = 5
head(ws, R0, ["N°","Catégorie","Désignation","Référence / cotes","Qté montée","Qté à acheter","Où","Amazon","AliExpress","Autre","Remarque","Prix payé (€)"], [5,14,34,38,9,10,31,12,12,11,58,11])
for i, (cat, d, ref, q, qa, ou, am, al, au, rem) in enumerate(B, 1):
    r = R0 + i
    for c, v in enumerate([i, cat, d, ref, q, qa, ou], 1): ws.cell(r, c, v)
    for c, k in ((8, am), (9, al), (10, au)):
        x = ws.cell(r, c, k[0] if k else "–")
        if k: x.hyperlink = k[1]; x.font = LK
    ws.cell(r, 11, rem); style(ws, r, 12, {3,4,7,11}, {1,5,6,8,9,10})
    p = ws.cell(r, 12); p.fill = PatternFill("solid", fgColor="FFF9C4"); p.number_format = '#,##0.00'; p.font = Font(name=ft, size=10, color="0000FF")
    ws.row_dimensions[r].height = 30 if max(len(rem)/60, len(ref)/40, len(ou)/32, len(d)/35) > 1 else 18
R1 = R0 + len(B)
ws.cell(R1+1, 11, "Total payé (€)"); ws.cell(R1+1, 12, f"=SUM(L{R0+1}:L{R1})").number_format = '#,##0.00'
for c in (11, 12): ws.cell(R1+1, c).font = Font(name=ft, bold=True, size=10)
ws.cell(R1+1, 11).alignment = Alignment(horizontal="right")
ws.freeze_panes = ws.cell(R0+1, 4); ws.auto_filter.ref = f"A{R0}:L{R1}"; page(ws, R0)
w2 = wb.create_sheet("Pièces imprimées")
titre(w2, "BOM du bras articulé PULPY : pièces à imprimer", "Fichiers dans cad/out/stl. Famille Ø67, couronnes standard + entretoise séparée ; variantes Ø64 non comptées, à ne pas mélanger.")
w2["A3"] = "Masse au remplissage 100 % (volume du STL × densité) : c'est un maximum, l'imprimé pèse moins."; w2["A3"].font = Font(name=ft, size=10, color="4B5563")
for r, (t, v) in enumerate((("Densité PETG (g/cm³)", 1.27), ("Densité TPU 95A (g/cm³)", 1.21)), 4):
    w2.cell(r, 2, t).font = Font(name=ft, size=10); x = w2.cell(r, 3, v); x.font = Font(name=ft, size=10, color="0000FF"); x.number_format = "0.00"
w2["D4"] = "Valeurs courantes, à remplacer par celles de la bobine"; w2["D4"].font = Font(name=ft, size=10, color="4B5563")
Q0 = 7; head(w2, Q0, ["N°","Fichier STL","Qté","Où","Matière","Volume unitaire (cm³)","Masse totale à 100 % (g)"], [5,46,10,52,12,16,18])
for i, (f, q, ou, m) in enumerate(P, 1):
    r = Q0 + i
    for c, v in enumerate([i, f + ".stl", q, ou, m, round(volume(f"cad/out/stl/{f}.stl"), 2), f'=C{r}*F{r}*IF(E{r}="PETG",$C$4,$C$5)'], 1): w2.cell(r, c, v)
    style(w2, r, 7, set(), {1,3,5}); w2.cell(r, 6).number_format = "0.0"; w2.cell(r, 7).number_format = "0"
Q1 = Q0 + len(P)
for c, v in ((2, "Total"), (3, f"=SUM(C{Q0+1}:C{Q1})"), (7, f"=SUM(G{Q0+1}:G{Q1})")):
    x = w2.cell(Q1+1, c, v); x.font = Font(name=ft, bold=True, size=10); x.number_format = "0"
w2.cell(Q1+1, 3).alignment = Alignment(horizontal="center")
w2.freeze_panes = w2.cell(Q0+1, 3); w2.auto_filter.ref = f"A{Q0}:G{Q1}"; page(w2, Q0)
wb.properties.creator = "Nayel KHOUATRA"; wb.properties.title = "BOM bras articulé PULPY"
wb.save("docs/BOM_bras_PULPY.xlsx")

md = []; cat = None
for (c, d, ref, q, qa, ou, am, al, au, rem) in B:
    if c != cat: md += ["", f"**{c}**", "", "| Pièce | Référence / cotes | Qté | Où | Liens |", "|---|---|---|---|---|"]; cat = c
    k = " · ".join(f"[{n}]({x[1]})" + ("" if x[0] != "fiche" else " ✔") for n, x in (("Amazon", am), ("AliExpress", al), (au[0] if au else "", au)) if x)
    md.append(f"| {d} | {ref} | {q} | {ou} | {k} |")
s = open("README.md", encoding="utf-8").read()
s, n = re.subn(r"(<!-- BOM:debut -->).*?(<!-- BOM:fin -->)", lambda m: m[1] + "\n" + "\n".join(md) + "\n\n" + m[2], s, flags=re.S)
assert n == 1; open("README.md", "w", encoding="utf-8").write(s)
print(len(B), "lignes d'achat,", sum(p[1] for p in P), "pieces imprimees")
