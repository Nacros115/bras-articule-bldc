W,H=1400,900
o=[]
def rect(x,y,w,h,fill,stroke='#333',rx=8,dash=None):
    d=f' stroke-dasharray="{dash}"' if dash else ''
    o.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" fill="{fill}" stroke="{stroke}" stroke-width="1.6"{d}/>')
def text(x,y,s,size=14,weight='normal',anchor='start',fill='#111'):
    s=s.replace('&','&amp;').replace('<','&lt;')
    o.append(f'<text x="{x}" y="{y}" font-family="DejaVu Sans, Arial" font-size="{size}" font-weight="{weight}" text-anchor="{anchor}" fill="{fill}">{s}</text>')
def line(pts,color='#333',w=2,dash=None):
    d=f' stroke-dasharray="{dash}"' if dash else ''
    o.append(f'<polyline points="{" ".join(f"{x},{y}" for x,y in pts)}" fill="none" stroke="{color}" stroke-width="{w}"{d}/>')
def dot(x,y,c): o.append(f'<circle cx="{x}" cy="{y}" r="3.5" fill="{c}"/>')
PWM='#d9480f'; SPI='#1971c2'; PWR='#c92a2a'; UART='#2f9e44'; MOT='#555'
text(W/2,34,'Bras articulé BLDC — schéma de câblage simplifié (3 axes, FPB-RA6T3)',22,'bold','middle')
rect(30,70,220,90,'#fff5f5',PWR); text(140,100,'Alimentation 12 V',16,'bold','middle'); text(140,124,'limitée à ~1 A pour les',12,anchor='middle'); text(140,140,'premiers essais',12,anchor='middle')
rect(470,180,330,500,'#f1f3f5'); text(635,210,'Renesas FPB-RA6T3',18,'bold','middle'); text(635,230,'firmware_ra6t3 (WITH_WRIST = 0)',12,anchor='middle')
pins=[('P409 GTIOC1A','D5',PWM),('P408 GTIOC1B','D3',PWM),('P113 GTIOC2A','D6',PWM),
      ('P102 GTIOC2B','J3/J4',PWM),('P403 GTIOC3A','D9',PWM),('P112 GTIOC3B','J3/J4',PWM),
      ('P302 GTIOC4A','J3/J4',PWM),('P301 GTIOC4B','D10',PWM),('P101 GTIOC5A','SDA',PWM),
      ('P105 EN drivers','D2',PWM),
      ('P111 SCK','D13',SPI),('P109 MOSI','D11',SPI),('P110 MISO','D12',SPI),('P008 CS J1','D7',SPI),('P006 CS J2','D8',SPI),('P500 CS J3','D4',SPI),
      ('P410 RXD0','D0',UART),('P411 TXD0','D1',UART)]
y=258; pin_y={}
for name,ard,c in pins:
    text(486,y,name,12,fill=c); text(784,y,ard,11,anchor='end',fill='#666'); pin_y[name]=y-4; y+=23
drv=[('J1 base','FlyCat 5010 750 KV','driver PWM 3 phases ≥10 A',['P409 GTIOC1A','P408 GTIOC1B','P113 GTIOC2A']),
     ('J2 épaule','FlyCat 5010 750 KV','driver PWM 3 phases ≥10 A',['P102 GTIOC2B','P403 GTIOC3A','P112 GTIOC3B']),
     ('J3 coude','MiToot 2206','SimpleFOC Mini (DRV8313)',['P302 GTIOC4A','P301 GTIOC4B','P101 GTIOC5A'])]
ENX=452
line([(470,pin_y['P105 EN drivers']),(ENX,pin_y['P105 EN drivers']),(ENX,190+2*170+100)],PWM,1.4,'5,3')
for i,(j,mo,d,ps) in enumerate(drv):
    y0=190+i*170
    rect(70,y0,250,110,'#fff4e6',PWM); text(195,y0+26,f'Driver {j}',15,'bold','middle'); text(195,y0+46,d,12,anchor='middle')
    text(195,y0+66,'IN1 · IN2 · IN3 · EN · GND',11,anchor='middle',fill='#666'); text(195,y0+86,'VM = 12 V',11,anchor='middle',fill=PWR)
    for k,p in enumerate(ps):
        xb=340+i*30+k*9
        line([(470,pin_y[p]),(xb,pin_y[p]),(xb,y0+30+k*14),(320,y0+30+k*14)],PWM,1.5)
    line([(ENX,y0+100),(320,y0+100)],PWM,1.4,'5,3'); dot(ENX,y0+100,PWM)
    rect(70,y0+118,250,34,'#e9ecef',MOT,6); text(195,y0+140,f'Moteur {mo} (3 phases)',12,anchor='middle')
    for x in (140,195,250): line([(x,y0+110),(x,y0+118)],MOT,3)
    line([(20,y0+80),(70,y0+80)],PWR,1.6); dot(20,y0+80,PWR) if i<2 else None
line([(30,115),(20,115),(20,190+2*170+80)],PWR,1.6)
for i,(j,cs) in enumerate([('J1','P008 CS J1'),('J2','P006 CS J2'),('J3','P500 CS J3')]):
    y0=200+i*130
    rect(950,y0,240,96,'#e7f5ff',SPI); text(1070,y0+26,f'AS5048A {j}',15,'bold','middle'); text(1070,y0+46,'SPI mode 1, 16 bits · 3,3 V',12,anchor='middle')
    text(1070,y0+66,"aimant diamétral 6×4 en bout d'arbre",11,anchor='middle',fill='#666'); text(1070,y0+84,'CS · SCK · MOSI · MISO · 3V3 · GND',11,anchor='middle',fill='#666')
    line([(800,pin_y[cs]),(900+i*14,pin_y[cs]),(900+i*14,y0+22),(950,y0+22)],SPI,1.6)
# shared SPI bus
for k,p in enumerate(['P111 SCK','P109 MOSI','P110 MISO']):
    bx=830+k*16
    line([(800,pin_y[p]),(bx,pin_y[p]),(bx,200+40+k*8)],SPI,1.2)
    for i in range(3):
        yy=200+i*130+40+k*8
        line([(bx,yy),(950,yy)],SPI,1.2); dot(bx,yy,SPI)
text(838,190,'bus SPI commun',11,fill=SPI)
rect(950,610,240,80,'#ebfbee',UART); text(1070,638,'Adaptateur USB-série 3,3 V',14,'bold','middle'); text(1070,660,'console 115200 bauds (PC)',12,anchor='middle'); text(1070,678,'RX ↔ TXD0, TX ↔ RXD0',11,anchor='middle',fill='#666')
for k,p in enumerate(['P410 RXD0','P411 TXD0']):
    line([(800,pin_y[p]),(920+k*10,pin_y[p]),(920+k*10,640+k*14),(950,640+k*14)],UART,1.6)
rect(470,730,330,130,'#f8f0fc','#862e9c'); text(635,756,'Pince tactile (à part)',15,'bold','middle')
text(635,778,'Arduino Mega : doigt A Serial1 (TX18/RX19)',12,anchor='middle'); text(635,796,'doigt B Serial2 (TX16/RX17) · capteurs en 5 V',12,anchor='middle')
text(635,816,'2 × DFRobot SEN0705 4×8 (Modbus, RX/TX croisés)',12,anchor='middle'); text(635,836,'USB 500000 bauds → Processing (COM5)',12,anchor='middle')
rect(950,730,410,130,'#fff','#999',8,'6,4'); text(1155,756,'Poignet J4/J5 + pince (2804)',14,'bold','middle')
text(1155,778,'même câblage par axe (driver 3PWM + AS5048A)',12,anchor='middle'); text(1155,796,'mais il faut 18 PWM : carte plus grande,',12,anchor='middle'); text(1155,814,'firmware compilé avec WITH_WRIST = 1',12,anchor='middle'); text(1155,834,'(voir firmware_ra6t3/FSP_CONFIG.md, §7)',11,anchor='middle',fill='#666')
lx=1210
for k,(c,l) in enumerate([(PWM,'PWM (EN en pointillé)'),(SPI,'SPI encodeurs'),(UART,'UART console'),(PWR,'12 V puissance')]):
    line([(lx,80+k*22),(lx+30,80+k*22)],c,3); text(lx+38,85+k*22,l,12)
text(1210,180,'GND communs partout',12,'bold',fill='#c92a2a')
svg=f'<svg xmlns="http://www.w3.org/2000/svg" width="{W}" height="{H}" viewBox="0 0 {W} {H}"><rect width="100%" height="100%" fill="white"/>'+''.join(o)+'</svg>'
open('schema_cablage.svg','w').write(svg)
