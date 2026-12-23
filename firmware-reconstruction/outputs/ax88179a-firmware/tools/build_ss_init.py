"""Offline AX88179A flat-80390 section assembler and R4 container builder."""
from pathlib import Path
import binascii,hashlib,json,re,struct
root=Path(__file__).resolve().parents[1]
dest=root/'build/ss-init'
stock=root/'build/ax88179a-r4.bin'
if not stock.exists():stock=root/'build/reassembled-r4.bin'
hashof=lambda b:hashlib.sha256(b).hexdigest()
base_hash='aae3ae10bb1193c02ca4215c19c4ca0fa59416666b160785688eab07aa63dac7'
profiles={'control':(0xe9,15),'tag':(0xe9,15),'b1c':(0xe1,15),'9dc':(0xe9,0),'both':(0xe1,0)}
def require(x,msg):
    if not x:raise ValueError(msg)
def encode(line,pc,labels,first):
    def val(t):
        t=t.removeprefix('#')
        if t in labels:return labels[t]
        if first and t.isidentifier():return 0
        return int(t,0)
    def reg(t):
        require(re.fullmatch('r[0-7]',t),'invalid register')
        return int(t[1])
    one={'ret':0x22,'clr a':0xe4,'movx a,@dptr':0xe0,'inc dptr':0xa3}
    if line in one:return bytes([one[line]])
    op,rest=line.split(' ',1)
    args=rest.split(',')
    if op=='mov':
        x,y=args
        if x=='dptr':return bytes([0x90])+val(y).to_bytes(3,'big')
        if x=='a':return bytes([0xe8+reg(y)])
        if y=='a':return bytes([0xf8+reg(x)])
        if x.startswith('r'):return bytes([0x78+reg(x),val(y)])
        return bytes([0x75,val(x),val(y)])
    if op=='anl' and args[0]=='a':return bytes([0x54,val(args[1])])
    if op in ('push','pop'):return bytes([0xc0 if op=='push' else 0xd0,val(args[0])])
    addr=val(args[-1])
    if op in ('ajmp','acall'):
        require(0<=addr<0x80000,'outside flat short call range')
        return bytes([(0x11 if op=='acall' else 1)|((addr>>16)<<5)])+(addr&65535).to_bytes(2,'big')
    if op=='jnb':prefix=bytes([0x30,val(args[0])])
    elif op=='cjne' and args[0]=='a':prefix=bytes([0xb4,val(args[1])])
    elif op in ('jz','sjmp'):prefix=bytes([0x60 if op=='jz' else 0x80])
    else:raise ValueError(line)
    return prefix+(0 if first else addr-pc-len(prefix)-1).to_bytes(1,'big',signed=True)
def assemble(profile):
    params=profiles[profile]
    labels=dict(word_b1c_byte1=params[0],field_mask=params[1])
    lines=[]
    for f in sorted((root/'src/ss-init').glob('*.asm')):
        lines.extend(l.split(';')[0].strip().lower() for l in f.read_text().splitlines())
    for first in (True,False):
        pc=None;sections={};listing=[];occupied=set()
        for line in lines:
            if not line:continue
            if line.startswith('.org '):
                require(pc is None,'unterminated section')
                pc=start=int(line.split()[1],0);sections[start]=bytearray()
                continue
            require(pc is not None,'outside section')
            if line.endswith(':'):
                if first:
                    require(line[:-1] not in labels,'duplicate label')
                    labels[line[:-1]]=pc
                continue
            if line.startswith('.end '):
                require(pc==int(line.split()[1],0),f'end mismatch {pc:x} vs {line}')
                pc=None;continue
            b=encode(line,pc,labels,first)
            where=set(range(pc,pc+len(b)))
            require(not occupied.intersection(where),'overlap')
            occupied.update(where)
            listing.append(f'{pc:06x} {b.hex():<10} {line}')
            sections[start].extend(b);pc+=len(b)
        require(pc is None and len(sections)==11,'section count')
    return sections,listing
def build(name):
    raw=stock.read_bytes()
    require(hashof(raw)==base_hash,'wrong R4 input')
    b=bytearray(raw);start,n=struct.unpack_from('>II',b,4)
    parts,listing=assemble(name)
    for a,blob in parts.items():
        require(a+len(blob)<=n,'out of range')
        b[start+a:start+a+len(blob)]=blob
    delta=[i for i in range(n) if b[start+i]!=raw[start+i]]
    expected=([0x7456] if name in ('b1c','both') else [])+([0x13361] if name in ('9dc','both') else [])
    require(delta==expected,'unexpected code delta '+str(delta[:16]))
    # Keep the header sum carry-free. Use the existing fixed-length USB
    # interface string for build identification. Do not change its length.
    require(raw[0x33f:0x363]==bytes([36,3])+'Network_Interface'.encode('utf-16le'),'descriptor')
    tag='Network_Interface'
    for serial in range(1,100):
        if name!='control':
            tag=f'R4-SS-{name.upper():X<4}-TEST{serial:02}'
            require(len(tag)==17,'label length')
            b[0x341:0x363]=tag.encode('utf-16le')
        crc=binascii.crc_hqx(b[start:start+n],0)
        struct.pack_into('>H',b,12,crc)
        total=sum(struct.unpack_from('>9H',b))
        if total<=65535:break
    else:raise ValueError('no carry-free checksum')
    struct.pack_into('>H',b,18,65535-total)
    require(sum(struct.unpack_from('>10H',b))==65535 and len(b)==79872,'bad container')
    require(name!='control' or b==raw,'control rebuild differs')
    dest.mkdir(exist_ok=True,parents=True)
    (dest/(name+'.lst')).write_text('\n'.join(listing)+'\n')
    (dest/(name+'.bin')).write_bytes(b)
    return dict(profile=name,interface_string=tag,sha256=hashof(b),crc16=f'{crc:04x}',instructions=len(listing),assembled=sum(map(len,parts.values())),sections={f'{a:05x}':len(blob) for a,blob in parts.items()},offsets=[f'0x{i:05x}' for i in delta])
if __name__=='__main__':
    report=[build(name) for name in profiles]
    (dest/'manifest.json').write_text(json.dumps(report,indent=2)+'\n')
    for r in report:print(r['profile'],r['crc16'],r['instructions'],r['assembled'],r['offsets'],r['sha256'])
