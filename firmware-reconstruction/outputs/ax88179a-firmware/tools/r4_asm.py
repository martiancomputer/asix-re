"""Assemble recovered fixed-address source without a vendor image or a disassembler."""
from pathlib import Path
import struct,binascii,hashlib,json,re,sys
root=Path(__file__).resolve().parents[1]
src=root/'src/recovered'
def need(ok,reason):
    if not ok:raise ValueError(reason)
def form(s):
    return re.sub(r'0x[0-9a-fA-F]+','%',s)
def encode(pc,text,isa):
    if text.startswith('.hex '):return bytes.fromhex(text[5:])
    if text.startswith('.fill '):
        n,v=text[6:].split(',')
        return bytes([int(v,0)])*int(n)
    vals=[int(a,16) for a in re.findall('0x([0-9a-fA-F]+)',text)]
    op,layout=isa[form(text)]
    if layout=='jump19':
        t=vals[0];need(t<0x80000,'19 bit overflow')
        return bytes([op|((t>>16)<<5)])+(t&65535).to_bytes(2,'big')
    if layout in ('abs16','abs24'):return bytes([op])+vals[0].to_bytes(2 if layout=='abs16' else 3,'big')
    if layout=='rel8':
        rel=vals[-1]-pc-1-len(vals)
        return bytes([op,*vals[:-1]])+rel.to_bytes(1,'big',signed=True)
    if layout=='swap':vals.reverse()
    return bytes([op,*vals])
def build():
    isa=json.loads((src/'isa.json').read_text())
    payload=bytearray();starts=set();dest=set();n=0
    for l in (src/'r4.asm').read_text().splitlines():
        l=l.partition(';')[0].strip()
        if not l:continue
        a,text=l.split(None,1);pc=int(a,16)
        need(pc==len(payload),f'address drift at {a}')
        b=encode(pc,text,isa)
        if not text.startswith('.'):
            starts.add(pc);n+=1
            op,kind=isa[form(text)]
            if kind in ('jump19','rel8','abs16','abs24') and op!=0x90:
                dest.add(int(text.split('0x')[-1],16))
        payload.extend(b)
    need(not dest-starts,'branch outside recovered instruction boundaries')
    h=bytearray.fromhex((src/'header.hex').read_text())
    tail=bytes.fromhex((src/'padding.hex').read_text())
    need(len(h)==512 and len(payload)==78955 and len(tail)==405,'layout')
    struct.pack_into('>IIH',h,4,len(h),len(payload),binascii.crc_hqx(payload,0))
    total=sum(struct.unpack_from('>9H',h))
    need(total<=65535,'ambiguous header carry')
    struct.pack_into('>H',h,18,65535-total)
    return bytes(h+payload+tail),n,len(dest)
if __name__=='__main__':
    data,n,m=build()
    digest=hashlib.sha256(data).hexdigest()
    need(digest=='aae3ae10bb1193c02ca4215c19c4ca0fa59416666b160785688eab07aa63dac7','not a stock-equivalent rebuild')
    (root/'build').mkdir(exist_ok=True)
    (root/'build/reassembled-r4.bin').write_bytes(data)
    print(n,'instructions,',m,'direct destinations,',len(data),'bytes',digest)
