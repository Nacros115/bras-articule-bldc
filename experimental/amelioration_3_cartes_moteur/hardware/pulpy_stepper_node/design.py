# PULPY Stepper Node - carte derriere un NEMA 17 : STM32G0B1 + TMC2209 + CAN + (option) AS5048A
# (ref, lib, symbole, empreinte, valeur, {broche: net}, (x, y, rot, face))   origine = axe du moteur, mm, y vers le bas
C = []
R06, C06, C08, C12 = "Resistor_SMD:R_0603_1608Metric", "Capacitor_SMD:C_0603_1608Metric", "Capacitor_SMD:C_0805_2012Metric", "Capacitor_SMD:C_1206_3216Metric"
def add(ref, lib, sym, fp, val, pins, pos): C.append((ref, lib, sym, fp, val, pins, pos))
def R(ref, val, a, b, x, y, r=0, fp=R06, s="F"): add(ref, "Device", "R", fp, val, {"1": a, "2": b}, (x, y, r, s))
def K(ref, val, a, b, x, y, r=0, fp=C06, s="F"): add(ref, "Device", "C", fp, val, {"1": a, "2": b}, (x, y, r, s))

# --- driver
add("U2", "PULPY", "TMC2209-LA", "Package_DFN_QFN:QFN-28-1EP_5x5mm_P0.5mm_EP3.75x3.75mm", "TMC2209-LA",
    {"1": "OB2", "2": "EN_N", "3": "GND", "4": "CPO", "5": "CPI", "6": "VCP", "7": "GND", "8": "5VOUT", "9": "+3V3", "10": "+3V3",
     "11": "DIAG", "13": "GND", "14": "PDN_UART", "15": "+3V3", "16": "STEP", "17": "VREF", "18": "GND", "19": "DIR",
     "20": "GND", "21": "OA2", "22": "+12V", "23": "BRA", "24": "OA1", "26": "OB1", "27": "BRB", "28": "+12V", "29": "GND"}, (0, -4, 0, "F"))
R("R1", "0R11 1%", "BRA", "GND", 3.55, -9.2, 0, "Resistor_SMD:R_1206_3216Metric")
R("R2", "0R11 1%", "BRB", "GND", -3.55, -9.2, 180, "Resistor_SMD:R_1206_3216Metric")
K("C1", "100nF 50V", "+12V", "GND", 4.7, -6.95); K("C2", "100nF 50V", "+12V", "GND", -4.7, -6.95, 180)
K("C3", "22nF 50V", "CPO", "CPI", -5.2, -3.9, 90); K("C4", "100nF 50V", "VCP", "+12V", -7.2, -3.4, 90)
K("C5", "4.7uF 10V", "5VOUT", "GND", -4.6, -0.5, 180); K("C6", "100nF", "+3V3", "GND", 4.6, -1.2)
add("C7", "Device", "C_Polarized", "Capacitor_SMD:CP_Elec_6.3x7.7", "100uF 35V", {"1": "+12V", "2": "GND"}, (9.8, -10.0, 270, "F"))
R("R3", "27k 1%", "5VOUT", "VREF", 6.7, 1.1, 90); R("R4", "10k 1%", "VREF", "GND", 6.4, -3.6, 90)
R("R5", "10k", "EN_N", "+3V3", -5.2, 1.6, 0)
R("R6", "1k", "TMC_TX", "PDN_UART", 3.8, 1.6, 90)
R("R7", "1k", "MCU_STEP", "STEP", 2.2, 1.6, 90); R("R8", "1k", "MCU_DIR", "DIR", 0.6, 1.6, 90); R("R9", "1k", "MCU_EN", "EN_N", -1.0, 1.6, 90)
# --- microcontroleur (tourne de 180 : broches 13-24 vers le driver, 25-36 vers le CAN)
add("U1", "MCU_ST_STM32G0", "STM32G0B1CBTx", "Package_QFP:LQFP-48_7x7mm_P0.5mm", "STM32G0B1CBT6",
    {"4": "+3V3", "5": "+3V3", "6": "+3V3", "7": "GND", "8": "OSC_IN", "9": "OSC_OUT", "10": "NRST", "11": "VSENSE",
     "15": "ENC_CS", "16": "ENC_SCK", "17": "ENC_MISO", "18": "ENC_MOSI",
     "19": "MCU_STEP", "20": "MCU_DIR", "21": "MCU_EN", "13": "TMC_TX", "14": "PDN_UART", "24": "DIAG",
     "25": "ID0", "26": "ID1", "30": "LED", "33": "CAN_RX", "34": "CAN_TX", "35": "SWDIO", "36": "SWCLK"}, (0, 8.6, 180, "F"))
K("C8", "100nF", "+3V3", "GND", 6.8, 11.9, 90); K("C9", "4.7uF 10V", "+3V3", "GND", 8.8, 11.9, 90)
K("C10", "100nF", "NRST", "GND", 6.4, 4.3, 90)
add("Y1", "Device", "Crystal_GND24", "Crystal:Crystal_SMD_3225-4Pin_3.2x2.5mm", "8MHz 12pF", {"1": "OSC_IN", "2": "GND", "3": "OSC_OUT", "4": "GND"}, (8.7, 7.9, 90, "F"))
K("C11", "15pF", "OSC_IN", "GND", 12.0, 9.0, 0); K("C12", "15pF", "OSC_OUT", "GND", 12.0, 6.2, 0)
R("R10", "100k", "+12V", "VSENSE", 9.0, 3.6, 0); R("R11", "10k", "VSENSE", "GND", 9.0, 2.0, 0)
R("R12", "1k", "LED", "LED_A", -6.0, 14.6, 0); add("D2", "Device", "LED", "LED_SMD:LED_0603_1608Metric", "vert", {"1": "GND", "2": "LED_A"}, (-9.6, 14.6, 0, "F"))
for i, y in ((0, 12.4), (1, 9.8)):
    add(f"JP{2+i}", "Jumper", "SolderJumper_2_Open", "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm", f"ID{i}", {"1": "GND", "2": f"ID{i}"}, (-7.6 if i else -7.6, y, 0, "F"))
# --- CAN
add("U3", "Interface_CAN_LIN", "SN65HVD230", "Package_SO:SOIC-8_3.9x4.9mm_P1.27mm", "SN65HVD230DR",
    {"1": "CAN_TX", "2": "GND", "3": "+3V3", "4": "CAN_RX", "6": "CANL", "7": "CANH", "8": "GND"}, (-9.6, 5.6, 180, "F"))
K("C13", "100nF", "+3V3", "GND", -9.6, 1.7, 180)
R("R13", "120R", "CANH", "TERM", -11.4, -0.3, 0); add("JP1", "Jumper", "SolderJumper_2_Open", "Jumper:SolderJumper-2_P1.3mm_Open_RoundedPad1.0x1.5mm", "120R", {"1": "TERM", "2": "CANL"}, (-11.4, -2.4, 0, "F"))
# --- alimentation 3,3 V
add("U4", "Regulator_Switching", "AP63203WU", "Package_TO_SOT_SMD:TSOT-23-6", "AP63203WU-7", {"1": "+3V3", "2": "+12V", "3": "+12V", "4": "GND", "5": "SW", "6": "BST"}, (10.4, -3.2, 0, "F"))
K("C14", "10uF 35V", "+12V", "GND", 9.2, -2.4, 0, C12, "B"); K("C15", "100nF", "BST", "SW", 10.4, -0.75, 0)
add("L1", "Device", "L", "Inductor_SMD:L_Changjiang_FNR4030S", "4.7uH 2A", {"1": "SW", "2": "+3V3"}, (11.0, 3.0, 90, "B"))
K("C16", "22uF 10V", "+3V3", "GND", 11.0, 7.0, 0, C08, "B"); K("C17", "22uF 10V", "+3V3", "GND", 11.0, 9.2, 0, C08, "B")
add("D1", "Device", "D_TVS", "Diode_SMD:D_SMA", "SMAJ15A", {"1": "+12V", "2": "GND"}, (-11.0, -9.0, 0, "F"))
# --- encodeur optionnel, face moteur, puce sur l'axe
add("U5", "Sensor_Magnetic", "AS5048A", "Package_SO:TSSOP-14_4.4x5mm_P0.65mm", "AS5048A (option)",
    {"1": "ENC_CS", "2": "ENC_SCK", "3": "ENC_MISO", "4": "ENC_MOSI", "11": "+3V3", "12": "+3V3", "13": "GND"}, (0, 0, 180, "B"))
K("C18", "100nF", "+3V3", "GND", 0, 4.4, 0, C06, "B")
# --- connecteurs
XH = "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical"
add("J1", "Connector_Generic", "Conn_01x04", XH, "MOTEUR", {"1": "OB2", "2": "OB1", "3": "OA1", "4": "OA2"}, (-3.75, -17.2, 0, "F"))
for r, x, rot, n in (("J2", -17.4, 90, "BUS 1"), ("J3", 17.4, 270, "BUS 2")):
    add(r, "Connector_Generic", "Conn_01x04", XH, n, {"1": "+12V", "2": "GND", "3": "CANH", "4": "CANL"},
        (x, 3.75 if r == "J2" else -3.75, rot, "F"))
add("J4", "Connector_Generic", "Conn_01x05", "Connector_PinHeader_2.54mm:PinHeader_1x05_P2.54mm_Vertical", "STEP/DIR secours",
    {"1": "STEP", "2": "DIR", "3": "EN_N", "4": "GND", "5": "+3V3"}, (0.2, 18.9, 90, "F"))
add("J5", "Connector_Generic", "Conn_01x05", "Connector_PinHeader_1.27mm:PinHeader_1x05_P1.27mm_Vertical", "SWD",
    {"1": "+3V3", "2": "SWDIO", "3": "SWCLK", "4": "NRST", "5": "GND"}, (-8.6, 18.9, 90, "F"))
TMC_PINS = ["OB2","~{EN}","GND","CPO","CPI","VCP","SPREAD","5VOUT","MS1_AD0","MS2_AD1","DIAG","INDEX","CLK","PDN_UART","VCC_IO","STEP","VREF","GND","DIR","STDBY","OA2","VS","BRA","OA1","NC","OB1","BRB","VS","EP"]
H = 42.3

# cuivre large pose a la main (face composants) : net -> rectangles (x0, y0, x1, y1)
COPPER = {
 "OA2": [(2.2, -5.62, 7.3, -5.38), (3.2, -6.15, 7.3, -5.35), (5.95, -14.2, 7.3, -5.35), (3.2, -17.6, 7.3, -13.0)],
 "OB2": [(-7.3, -5.62, -2.2, -5.38), (-7.3, -6.15, -3.2, -5.35), (-7.3, -14.2, -5.95, -5.35), (-7.3, -17.6, -3.2, -13.0)],
 "OA1": [(0.38, -10.6, 0.62, -6.2), (0.25, -10.6, 0.62, -7.0), (0.25, -17.6, 1.9, -10.4)],
 "OB1": [(-0.62, -10.6, -0.38, -6.2), (-0.62, -10.6, -0.25, -7.0), (-1.9, -17.6, -0.25, -10.4)],
 "BRA": [(0.88, -7.7, 1.12, -6.2), (0.85, -9.9, 2.6, -7.55)],
 "BRB": [(-1.12, -7.7, -0.88, -6.2), (-2.6, -9.9, -0.85, -7.55)],
}
WIDTH = {"SW": 0.6, "+3V3": 0.3, "+12V": 0.3, "GND": 0.3, "5VOUT": 0.25, "VCP": 0.25}
PLANES = ("GND", "+12V")
