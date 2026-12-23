"""Generate address evidence. Numeric coincidence across register spaces is insufficient."""
from pathlib import Path
import csv,json,re,hashlib,struct,binascii
from collections import defaultdict
root=Path(__file__).resolve().parents[1]
out=root/'research/r4'
hw=root/'hardware'
def read(name):
    with (out/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def table(name,headers,rows):
    with (hw/(name+'.csv')).open('w') as f:
        w=csv.writer(f);w.writerow(headers.split());w.writerows(rows)
def hx(a):return f'{a:05x}'
asm={int(r['pc'],16):r['instruction'] for r in read('instructions')}
by_end={int(r['pc'],16)+len(r['bytes'])//2:int(r['pc'],16) for r in read('instructions')}
index=[]
for i,t in asm.items():
    if not re.match(r'^(?:ACALL|LCALL|AJMP|LJMP) ',t):continue
    f=int(t.split()[1],16);a=by_end.get(i)
    if a is None:continue
    text=asm[a]
    if f in (0x2531,0x203b,0x545e,0xd90f) and text.startswith('MOV R7,#'):
        index.append([hx(i),'selector B6/B7' if f in (0x2531,0x203b) else 'selector E4/E5',hex(int(text.split('#')[1],16)),hx(f),'adjacent R7 literal'])
    if f in (0x31aa,0x2de4,0x90c5,0x4a4d,0x7b3c,0x2c9c):
        reg=7 if f in (0x90c5,0x4a4d) else 5
        seen={};bank=0 if f in (0x31aa,0x2de4,0x90c5,0x4a4d) else None
        for _ in range(5):
            if a is None:break
            m=re.fullmatch(r'MOV R([4567]),#0x([0-9a-f]+)',asm[a])
            if m:seen.setdefault(int(m[1]),int(m[2],16))
            elif asm[a]=='MOV R7,A' and by_end.get(a) in asm and asm[by_end[a]]=='CLR A':seen.setdefault(7,0)
            elif asm[a]!='CLR A':break
            a=by_end.get(a)
        if reg in seen and reg-1 in seen:
            if bank==None:bank={0:0,64:1}.get(seen.get(7),'?')
            index.append([hx(i),f'controller {bank}',f'0x{(seen[reg-1]<<8)|seen[reg]:04x}',hx(f),'local R-pair literal'])
    if f in (0x90bd,0x7ab1,0x4d52,0x45b0,0x91b4,0x91e8,0x7b38):
        reg=5 if f in (0x7ab1,0x7b38) else 7
        hi={0x90bd:0x24,0x7ab1:9,0x4d52:0x3e,0x45b0:0x3e,0x91b4:0x34,0x91e8:0x18,0x7b38:0x26}[f]
        if text.startswith(f'MOV R{reg},#'):
            index.append([hx(i),'controller 1' if f==0x7ab1 else 'controller 0',f'0x{hi*256+int(text.split("#")[1],16):04x}',hx(f),'page helper + preceding literal'])
table('bus-sites','caller space value callee evidence',index)
vdir=root.parents[2]/'linux-2026/vendor/ax_usb_nic-4.1.0'
if vdir.exists():
    defs=[]
    for name in ('ax88179a_772d.h','ax88179_178a.h','ax_main.h','ax_ioctl.h'):
        for n,line in enumerate((vdir/name).read_text(errors='replace').splitlines(),1):
            m=re.match(r'^\s*#define\s+(\w+)\s+(0[xX][0-9A-Fa-f]+)\b',line)
            if m and '88279' not in m[1]:defs.append((name,n,m[1],m[2]))
    table('host-literals','header line symbol literal',defs)
decoded=read('init')
memory={};overlap=[]
for row in decoded:
    i=int(row['xram'],16)
    for off,v in enumerate(bytes.fromhex(row['hex'])):
        if i+off in memory:overlap.append(i+off)
        memory[i+off]=v
assert not overlap
regions=read('regions')
unclassified=[]
code=(root/'build/reassembled-r4.bin').read_bytes()[512:512+78955]
for row in regions:
    if row['category']!='unclassified':continue
    a=int(row['start'],16);b=int(row['end_exclusive'],16);blob=code[a:b]
    hint='all FF' if set(blob)=={255} else 'no direct path'
    if a==0xe7f:hint='bit mask sequence'
    if a==0xfff:hint='contains version bytes'
    unclassified.append((hx(a),hx(b),b-a,hint,hashlib.sha256(blob).hexdigest()))
table('literal-ranges','start end_exclusive length observation sha256',unclassified)
strings=[]
for a,b,_,hint,_ in unclassified:
    p=int(a,16)
    for m in re.finditer(rb'[ -~]{3,}',code[p:int(b,16)]):
        text=m[0].decode()
        if text.startswith(('=','-','+','@')):text="'"+text
        strings.append((hx(p+m.start()),text))
table('literal-strings','pc text',strings)
table('interrupts','vector target reti',[(hx(i),hx(int(asm[i].split()[1],16)),hx(next(j for j in sorted(asm) if j>=int(asm[i].split()[1],16) and asm[j]=='RETI'))) for i in (3,0x13,0x23,0x2b,0x43,0x53)])
print('Bus sites',len(index),'literal ranges',len(unclassified),'string candidates',len(strings),'init bytes',len(memory))
