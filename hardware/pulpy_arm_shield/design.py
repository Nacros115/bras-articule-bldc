# PULPY Arm Controller Shield - netlist definition
# Arduino UNO R3 / FPB-RA6T3 (Arduino header) shield: 3 x StepStick TMC2209 (CNC-shield pinout X/Y/Z),
# encoders AS5048A (SPI), tactile sensors (I2C), UART bus to the BLDC wrist/gripper controller, fans.
C = []  # (ref, lib, sym, footprint, value, {pin: net})
def add(ref, lib, sym, fp, val, pins): C.append((ref, lib, sym, fp, val, pins))

add("A1", "MCU_Module", "Arduino_UNO_R3", "Module:Arduino_UNO_R3", "Arduino_UNO_R3 / FPB-RA6T3",
    {"5": "+5V", "6": "GND", "7": "GND", "29": "GND", "4": "+3V3",
     "15": "RX0", "16": "TX1",
     "17": "X_STEP", "18": "Y_STEP", "19": "Z_STEP", "20": "X_DIR", "21": "Y_DIR", "22": "Z_DIR", "23": "~EN",
     "24": "CS2", "25": "CS1", "26": "MOSI", "27": "MISO", "28": "SCK",
     "9": "CS3", "13": "SDA", "14": "SCL", "31": "SDA", "32": "SCL"})
for i, ax in enumerate("XYZ"):
    n = i + 1
    add(f"U{n}", "Driver_Motor", "Pololu_Breakout_A4988", "Module:Pololu_Breakout-16_15.2x20.3mm",
        f"TMC2209 J{n} ({ax})",
        {"1": "GND", "7": "GND", "2": "+5V", "8": "VMOT", "9": "~EN", "15": f"{ax}_STEP", "16": f"{ax}_DIR",
         "10": f"{ax}_MS1", "11": f"{ax}_MS2", "13": f"{ax}_RST", "14": f"{ax}_RST",
         "3": f"{ax}_1B", "4": f"{ax}_1A", "5": f"{ax}_2A", "6": f"{ax}_2B"})
    add(f"J{n}", "Connector_Generic", "Conn_01x04", "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical",
        f"MOTOR J{n}", {"1": f"{ax}_1A", "2": f"{ax}_1B", "3": f"{ax}_2A", "4": f"{ax}_2B"})
    add(f"C{n}", "Device", "C_Polarized", "Capacitor_THT:CP_Radial_D8.0mm_P3.50mm", "100uF 35V", {"1": "VMOT", "2": "GND"})
    add(f"C{n+3}", "Device", "C", "Capacitor_THT:C_Disc_D5.0mm_W2.5mm_P5.00mm", "100nF", {"1": "+5V", "2": "GND"})
    add(f"JP{2*n-1}", "Connector_Generic", "Conn_01x02", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
        f"{ax} MS1", {"1": "+5V", "2": f"{ax}_MS1"})
    add(f"JP{2*n}", "Connector_Generic", "Conn_01x02", "Connector_PinHeader_2.54mm:PinHeader_1x02_P2.54mm_Vertical",
        f"{ax} MS2", {"1": "+5V", "2": f"{ax}_MS2"})
    add(f"J{10+n}", "Connector_Generic", "Conn_01x06", "Connector_PinHeader_2.54mm:PinHeader_1x06_P2.54mm_Vertical",
        f"ENC{n} AS5048A", {"1": "+5V", "2": "GND", "3": "SCK", "4": "MISO", "5": "MOSI", "6": f"CS{n}"})
    add(f"J{20+n}", "Connector_Generic", "Conn_01x02", "Connector_JST:JST_XH_B2B-XH-A_1x02_P2.50mm_Vertical",
        f"FAN{n} 5V", {"1": "+5V", "2": "GND"})
add("J10", "Connector", "Screw_Terminal_01x02", "TerminalBlock_Phoenix:TerminalBlock_Phoenix_MKDS-1,5-2-5.08_1x02_P5.08mm_Horizontal",
    "VMOT 12-24V", {"1": "VMOT_IN", "2": "GND"})
add("F1", "Device", "Fuse", "Fuse:Fuse_Littelfuse_395Series", "3A TR5", {"1": "VMOT_IN", "2": "VMOT"})
add("D1", "Device", "LED", "LED_THT:LED_D3.0mm", "VMOT", {"1": "GND", "2": "LED_K"})
add("R1", "Device", "R", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "10k", {"1": "VMOT", "2": "LED_K"})
add("R2", "Device", "R", "Resistor_THT:R_Axial_DIN0207_L6.3mm_D2.5mm_P10.16mm_Horizontal", "10k", {"1": "+5V", "2": "~EN"})
add("J14", "Connector_Generic", "Conn_01x04", "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "TACTILE A (I2C)",
    {"1": "+5V", "2": "GND", "3": "SDA", "4": "SCL"})
add("J15", "Connector_Generic", "Conn_01x04", "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "TACTILE B (I2C)",
    {"1": "+5V", "2": "GND", "3": "SDA", "4": "SCL"})
add("J16", "Connector_Generic", "Conn_01x04", "Connector_JST:JST_XH_B4B-XH-A_1x04_P2.50mm_Vertical", "BLDC BUS (UART)",
    {"1": "+5V", "2": "GND", "3": "TX1", "4": "RX0"})
