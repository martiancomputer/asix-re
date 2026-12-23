"""Generate editable, fixed-address R4 source from the checked SpiClone export."""
from r4_asm import *
import csv
dir=root/'research/r4'
def rows(name):
    with (dir/(name+'.csv')).open() as f:return list(csv.DictReader(f))
def parse(i):return int(i,16)
def lit(n):return f'0x{n:02x}'
isa={}
def emit(pc,b,asm):
    op=b[0];kind='bytes';mn=asm.split()[0];args=asm[len(mn):].strip().split(',')
    if len(b)==1:pass
    elif op in (1,17,33,49):
        kind='jump19';op&=31
    elif op in (2,18,0x90):
        kind='abs16' if len(b)==3 else 'abs24'
    elif op in (0x10,0x20,0x30,0x40,0x50,0x60,0x70,0x80,0xd5) or 0xb4<=op<=0xbf or 0xd8<=op<=0xdf:
        kind='rel8'
        if op in (0x10,0x20,0x30,0xd5):args[0]=lit(b[1])
        if op==0xb5:args[1]=lit(b[1])
    elif op==0x85:
        kind='swap';args=[lit(b[2]),lit(b[1])]
    elif op in (0x43,0x53,0x75):args[0]=lit(b[1])
    elif op in (0x05,0x15,0x42,0x92,0xb2,0xc0,0xc2,0xd0,0xd2,0xf5) or 0x86<=op<=0x8f:args[0]=lit(b[1])
    elif op in (0x25,0x35,0x45,0x55,0x65,0x72,0x82,0x95,0xa2,0xc5,0xe5) or 0xa6<=op<=0xaf:args[-1]=lit(b[1])
    text=(mn+' '+','.join(args)).strip()
    k=form(text)
    need(isa.setdefault(k,[op,kind])==[op,kind],f'conflicting instruction form {k} {pc:x}')
    need(encode(pc,text,isa)==b,f'bad encoding {pc:x} {text} {b.hex()}')
    return text
raw=(root/'build/ax88179a-r4.bin').read_bytes()
code=raw[512:512+78955]
ins={parse(r['pc']):r for r in rows('instructions')}
names={int(l.split()[0],16):l.split()[-1] for l in (dir/'bodies.tsv').read_text().splitlines()}
categories={parse(r['start']):r['category'] for r in rows('regions')}
stop={parse(r['start']):parse(r['end_exclusive']) for r in rows('regions')}
lines=['; Fixed payload offsets in hex. Unclassified bytes and tables are preserved literally.']
p=0
while p<len(code):
    if p in names:lines.append('; '+names[p])
    if p in ins:
        r=ins[p];b=bytes.fromhex(r['bytes'])
        text=emit(p,b,r['instruction'])
        lines.append(f'{p:05x}  {text}')
        p+=len(b)
    else:
        end=stop[p]
        lines.append('; '+categories[p]+' through '+hex(end-1))
        if len(set(code[p:end]))==1 and end-p>8:
            lines.append(f'{p:05x}  .fill {end-p},{lit(code[p])}')
            p=end
        while p<end:
            b=code[p:min(p+16,end)]
            lines.append(f'{p:05x}  .hex {b.hex()}')
            p+=len(b)
src.mkdir(parents=True,exist_ok=True)
(src/'r4.asm').write_text('\n'.join(lines)+'\n')
(src/'isa.json').write_text(json.dumps(isa,indent=1,sort_keys=True)+'\n')
(src/'header.hex').write_text(raw[:512].hex()+'\n')
(src/'padding.hex').write_text(raw[512+78955:].hex()+'\n')
print(len(isa),'instruction forms')
