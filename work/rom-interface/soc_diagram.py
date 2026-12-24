"""Generate an editable, offline SVG of the reconstructed logical interfaces."""
from html import escape
import sys
from pathlib import Path
parts=['''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 1800 1490" width="1800" height="1490" role="img" aria-labelledby="title desc">
<title id="title">AX88179A logical system map</title>
<desc id="desc">R4 control and data paths reconstructed from disassembly, CPU emulation, USB descriptors and the 40-pin datasheet. The ROM loader and physical code mapping remain unknown.</desc>
<style>text{font-family:'DejaVu Sans',sans-serif;fill:#142f45}.mono{font-family:'DejaVu Sans Mono',monospace}.bold{font-weight:700}.white{fill:white}.muted{fill:#486279}.accent{fill:#007564}.blue{fill:#1d579c}.warn{fill:#9b5010}</style>''']
def box(x,y,w,h,c,b='none',r=12,dash=''):
 parts.append(f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{r}" fill="{c}" stroke="{b}" stroke-width="2" stroke-dasharray="{dash or "none"}"/>')
def txt(x,y,s,n=18,c='',anchor='start'):
 parts.append(f'<text x="{x}" y="{y}" font-size="{n}" class="{c}" text-anchor="{anchor}">{escape(s)}</text>')
def line(x,y,X,Y,inf=False):
 parts.append(f'<path d="M{x} {y} L{X} {Y}" stroke="{("#bd7328" if inf else "#356c89")}" stroke-width="3" stroke-dasharray="{("8 6" if inf else "none")}"/>')
def card(x,y,name,cap,rows,kind='blue',height=204):
 border={'blue':'#a7bfd3','accent':'#88c4b9','warn':'#d59650'}[kind]
 box(x,y,390,height,'#fffbf4' if kind=='warn' else '#fff',border,12,'7 5' if kind=='warn' else '')
 txt(x+20,y+31,cap,15,'bold mono '+kind)
 txt(x+20,y+65,name,23,'bold')
 for i,s in enumerate(rows):txt(x+20,y+99+i*27,s,17,'mono' if s.startswith('0x') else 'muted')
def band(y,i,title):
 txt(64,y,i,17,'mono bold accent');txt(111,y,title,18,'bold muted')
box(0,0,1800,1490,'#f1f6f8',r=0)
box(0,0,1800,142,'#112f46',r=0)
txt(64,64,'AX88179A',48,'bold white');txt(392,63,'USB to Gigabit Ethernet',34,'white')
txt(66,108,'LOGICAL SYSTEM MAP   /   R4 1.0.7   /   40-PIN PACKAGE   /   SS9 RESEARCH',19,'mono white')
txt(1738,56,'ASIX–RE     /     01',22,'mono bold white','end')
txt(1738,104,'Addresses in hex  ·  pins in decimal',18,'white','end')
band(182,'01','BOOT, EXECUTION AND CONFIGURATION')
for x in [255,685,1115,1545]:
 line(x,416,x,447,x==255);line(x,514,x,546)
for x in [450,880,1310]:line(x,314,x+40,314,x==450)
card(60,208,'Boot source','UNRESOLVED   /   HANDOFF',['Internal ROM or external SPI','SPI pins 21, 23, 24','Instruction SRAM base unknown','USB image loader unverified'],'warn',208)
card(490,208,'8051-family CPU','EXECUTION   /   80390 MODEL',['0x00000 → 0x00E39  reset','0x9D = 02  flat-mode model','0x3F84  main event loop','SP 50  ·  24-bit DPTR'],'blue',208)
card(920,208,'CODE and XRAM','LOGICAL MEMORY SPACES',['CODE 00000–1346A, R4 image','MOVC reads  ·  MOVX data I/O','0x0056  initialization table','0x149D  interface string'],'blue',208)
card(1350,208,'Factory configuration','EFUSE   /   BOARD PROFILE',['32 blocks in saved capture','0x1670–1677  configuration','0x11B1, 11C5, 11C6','Fields feed PBUS 1880'],'blue',208)
box(60,447,1680,67,'#214e6d')
txt(85,488,'CONTROL INTERFACES',19,'bold white')
txt(370,488,'SFR A2–AF   /   USB controller   •   F1–F5   /   PBUS   •   B6–B7   /   MAC   •   E4–E5   /   alternate selectors',17,'mono white')
card(60,546,'Control endpoint','EP0   /   SETUP PACKETS',['0xDE6B  OUT dispatch','0x2A  selector and version','0x81  controller access','0x10  PBUS   ·   9F  ROM entry'])
card(490,546,'USB event controller','VECTOR 03   /   109A1',['0x1000  interrupt summary','0x1850 / 1854  speed','0x253C / 2540  peripheral','0x3418 / 341C  USB 2'])
card(920,546,'Link notifications','D2D2 → D44C → D50A',['0x0742  8 or 16 bytes','0x0898  word staging','SFR A3 count  ·  A5 command 81','Interrupt IN endpoint 81¹'],'accent')
card(1350,546,'MAC and packet buffers','ETHERNET   /   DATA PATH',['0x2531 / 203B  selector I/O','Selector 02  ·  speed class','Embedded packet SRAM','Buffer mapping unresolved'])
for x in [255,685,1115,1545]:line(x,750,x,791,x==1115);line(x,861,x,902)
box(60,791,1680,70,'#086b61')
txt(86,834,'USB DATA PATH',20,'bold white')
txt(362,834,'EP0 control      ·      EP1 IN status      ·      EP2 IN / EP3 OUT bulk      ·      EP5 OUT in vendor mode',19,'white')
card(60,902,'USB 2 PHY','HIGH-SPEED   /   480 Mb/s',['D+ and D−  ·  pins 2, 3','0x3404  class input, bit 4','0x8D32  cleanup handler','0x0772  HS class 2'],'accent')
card(490,902,'USB 3 PHY','SUPERSPEED   /   5 Gb/s',['TX pins 5, 6  ·  RX pins 8, 9','0x241C  gate  ·  2414 counter','0x2534  observed link state','0x1800  speed code, bits 2–0'],'accent')
card(920,902,'Power and clock','BOARD   /   SHARED RESOURCES',['20 MHz crystal  ·  pins 27, 28','VBUS sense 11  ·  reset 25','SS supplies  ·  pins 4, 7','Buck converter  ·  pins 16–18'])
card(1350,902,'Gigabit Ethernet PHY','COPPER   /   10, 100, 1000 Mb/s',['Four differential pairs','Pins 31, 32, 34–37, 39, 40','LED outputs  ·  pins 19, 20','External magnetics to RJ45'],'accent')
for x in [255,685]:line(x,1106,x,1132)
line(1545,1106,1545,1132)
box(60,1132,820,49,'#d8efeb');txt(470,1163,'USB HOST   /   USB 2 AND SUPERSPEED LANES',17,'bold accent','middle')
box(1350,1132,390,49,'#d8efeb');txt(1545,1163,'ETHERNET   /   RJ45',17,'bold accent','middle')
txt(1115,1162,'Shared supplies and clock',17,'muted','middle')
band(1230,'02','OBSERVED FAILURE WINDOW   /   SS8 REASSERTION')
box(60,1253,1680,126,'#ffffff','#cedde6')
line(149,1310,1638,1310)
for x,t,s in [(149,'0 ms','Gate raised'),(540,'46 ms','341C bit 2'),(885,'52 ms','HS assigned'),(1264,'89 ms','State 01'),(1638,'92 ms','Speed event')]:
 txt(x,1290,t,19,'mono bold blue','middle')
 box(x-7,1303,14,14,'#1d579c',r=7)
 txt(x,1351,s,17,'muted','middle')
txt(60,1420,'¹ Endpoint inferred from packet format, driver and descriptors. Physical FIFO address unknown. Timing markers are schematic.',17,'muted')
txt(60,1454,'Solid blocks show recovered or documented functions. Dashed links are inferred. Connections show logical roles rather than physical placement.',17,'muted')
parts.append('</svg>')
Path(sys.argv[1]).write_text('\n'.join(parts)+'\n')
