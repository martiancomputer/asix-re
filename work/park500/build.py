"""Build separate offline candidates. Only read the supplied R4 checkout."""
from pathlib import Path
import hashlib,csv,struct,binascii,sys,json
here=Path(__file__).resolve().parent
base=here.parents[1]
out=base/'outputs/park500'
def require(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(x):return hashlib.sha256(x).hexdigest()
def assemble(asm,isa,profile):
    labels={}
    for first in (True,False):
        pc=None;enabled=True;parts={};ops={};branches={}
        for line in (here/'src/hold.asm').read_text().splitlines():
            op=line.partition(';')[0].strip()
            if not op:continue
            if op=='.if park':enabled=profile=='park';continue
            if op=='.else':enabled=not enabled;continue
            if op=='.endif':enabled=True;continue
            if not enabled:continue
            if op.startswith(('.slot ','.org ')):
                require(pc==None,'unclosed')
                pc,end=[int(a,0) for a in op.split()[1:]]
                parts[pc]=block=bytearray()
                if op.startswith('.org'):continue
                op=f'SJMP 0x{end:06x}'
            if op.endswith(':'):
                if first:
                    require(op[:-1] not in labels,op)
                    labels[op[:-1]]=pc
                continue
            if op=='.end':
                while pc<end:
                    ops[pc]=(b'\x00','NOP')
                    block.append(0);pc+=1
                pc=None;continue
            inst=op.split()[0]
            if inst in 'ACALL AJMP JZ JNZ JC SJMP DJNZ'.split():
                key=op.split(',')[-1] if inst=='DJNZ' else op.split()[1]
                v=int(key,0) if key.startswith('0x') else (pc if first else labels[key])
                op=op[:-len(key)]+f'0x{v:06x}'
                branches[pc]=v
            data=asm.encode(pc,op,isa)
            require(pc not in ops and pc+len(data)<=end,f'collision {pc:x} {op}')
            ops[pc]=(data,op);block.extend(data);pc+=len(data)
        require(pc==None,'unfinished')
    return parts,ops,branches,labels
def main(fw):
    sys.path.insert(0,str(fw/'tools'))
    import r4_asm as asm
    src,_,_=asm.build()
    require(sha(src)=='aae3ae10bb1193c02ca4215c19c4ca0fa59416666b160785688eab07aa63dac7','stock mismatch')
    require(src[512:512+78955]==(base/'work/compare/v7.bin').read_bytes(),'payload mismatch')
    isa=json.loads((asm.src/'isa.json').read_text())
    starts={int(r['pc'],16) for r in csv.DictReader((fw/'research/r4/instructions.csv').open())}
    edges=[(int(r['source'],16),int(r['target'],16)) for r in csv.DictReader((fw/'research/r4/edges.csv').open())]
    edges.extend((int(r[0],16),int(r[4],16))for r in list(csv.reader((fw/'research/r4/switches.csv').open()))[1:])
    require(src[0x341:0x363]=='Network_Interface'.encode('utf-16le'),'tag')
    assert src[512+0x3f20:512+0x3f23]==bytes.fromhex('11c342')
    out.mkdir(exist_ok=True,parents=True)
    manifest={}
    for name in ('park','delay'):
        parts,ops,branches,labels=assemble(asm,isa,name)
        touched=set();b=bytearray(src)
        for a,blob in parts.items():
            end=a+len(blob)
            require(a in starts and end in starts and not touched.intersection(range(a,end)),'section')
            if a!=0x3f20:
                require(src[512+a:512+a+5]==bytes.fromhex('900000bfe0') and src[512+end-3:512+end]==bytes.fromhex('111079'),'unexpected diagnostic site')
            touched.update(range(a,end))
            b[512+a:512+end]=blob
        for a,z in edges:
            if a not in touched and z in touched:require(z in parts,f'incoming at {z:05x}')
        require(set(branches.values())<=(starts-touched)|set(ops),'branch has no aligned target')
        for salt in range(256):
            tag=f'R4-{name[0].upper()}500-TEST-{salt:02X}-X'
            require(len(tag)==17,'tag length')
            b[0x341:0x363]=tag.encode('utf-16le')
            crc=binascii.crc_hqx(b[512:512+78955],0)
            struct.pack_into('>H',b,12,crc)
            total=sum(struct.unpack_from('>9H',b))
            if total<=65535:break
        else:raise ValueError('no checksum')
        struct.pack_into('>H',b,18,65535-total)
        allowed={12,13,18,19}|set(range(0x341,0x363))|{512+i for i in touched}
        delta={i for i,(x,y) in enumerate(zip(src,b)) if x!=y}
        require(delta<=allowed and len(b)==79872 and sum(struct.unpack_from('>10H',b))==65535,'integrity')
        (out/f'{name}500.offline.bin').write_bytes(b)
        (out/f'{name}.lst').write_text(''.join(f'{p:05x} {d.hex():10s} {op}\n' for p,(d,op) in ops.items()))
        manifest[name]=dict(tag=tag,sha256=sha(b),payload_sha256=sha(b[512:512+78955]),crc16=f'{crc:04x}',header_checksum=b[18:20].hex(),labels=labels,sections={f'{p:05x}':len(d) for p,d in parts.items()},bytes_changed=len(delta),instructions=len(ops),branches=len(branches))
        print(name,manifest[name]['sha256'])
    (out/'manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
if __name__=='__main__':main(Path(sys.argv[1]).resolve())
