# PULPY Arm Controller Shield v1.0

Arduino UNO R3-format shield (also fits the Arduino header of the Renesas FPB-RA6T3) for the 5-axis arm.

- 3 x StepStick sockets (TMC2209 / A4988) for J1, J2, J3 — same pinout as a CNC Shield V3:
  STEP D2/D3/D4, DIR D5/D6/D7, common /EN D8 (10k pull-up = disabled at boot)
- MS1/MS2 jumpers per axis (both fitted = 1/16 step on TMC2209), RESET+SLEEP tied (A4988 compatible)
- 3 x JST-XH 4-pin motor connectors, 100 uF/35 V + 100 nF per driver
- VMOT 12-24 V screw terminal, 3 A TR5 fuse, power LED
- 3 x AS5048A encoder headers (SPI: SCK D13, MISO D12, MOSI D11, CS D10/D9/A0)
- 2 x I2C JST-XH (DFRobot tactile sensors), 1 x UART JST-XH (BLDC wrist/gripper controller), 3 x 5 V fan headers
- 106 x 76 mm, 2 layers, GND pour both sides, routed with Freerouting, DRC: 0 unconnected, no clearance errors

Files: KiCad 7 sources (`*.kicad_sch`, `*.kicad_pcb`), generator scripts, `pulpy_arm_shield_gerbers_JLCPCB.zip`, schematic PDF.
