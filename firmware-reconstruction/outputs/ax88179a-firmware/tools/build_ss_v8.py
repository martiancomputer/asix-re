"""Build offline-only R4 state-machine candidates from the recovered source."""
from pathlib import Path
import binascii,csv,json,struct,hashlib,re
import r4_asm as asm
root=asm.root
out=root/'build/ss-v8'
isa=json.loads((asm.src/'isa.json').read_text())
source=root/'src/ss-v8/controller.asm'
def sha(b):return hashlib.sha256(b).hexdigest()
def require(ok,msg):
    if not ok:raise ValueError(msg)
def sections(profile):
    require(profile in ('observe','skip'),'profile')
    labels={}
    for first in (True,False):
        use=True;parts={};pc=None;lines=[];targets=set();starts=set()
        for line in (source.read_text()+'\n'+source.with_name('recovery.asm').read_text()+'\n'+source.with_name('window.asm').read_text()+'\n'+source.with_name('gate.asm').read_text()+'\n'+source.with_name('late.asm').read_text()+'\n'+source.with_name('startup.asm').read_text()+'\n'+source.with_name('uses.asm').read_text()+'\n'+source.with_name('event.asm').read_text()).splitlines():
            s=line.partition(';')[0].strip()
            if not s:continue
            if s=='.if observe':use=profile=='observe';continue
            if s=='.else':use=not use;continue
            if s=='.endif':use=True;continue
            if not use:continue
            if s.startswith(('.org ','.slot ')):
                require(pc is None,'open region')
                pc,limit=map(lambda x:int(x,0),s.split()[1:])
                require(pc not in parts,'duplicate region')
                parts[pc]=part=bytearray()
                if s.startswith('.slot'):
                    target=f'SJMP 0x{limit:06x}'
                    starts.add(pc);targets.add(limit)
                    lines.append(f'{pc:05x}  {target}')
                    part.extend(asm.encode(pc,target,isa));pc+=2
                continue
            require(pc is not None,'instruction outside region')
            if s.endswith(':'):
                if first:require(s[:-1] not in labels,'duplicate label')
                labels[s[:-1]]=pc
                continue
            if s=='.end':
                require(pc<=limit,'overrun')
                while pc<limit:
                    starts.add(pc);part.append(0);lines.append(f'{pc:05x}  NOP');pc+=1
                pc=None;continue
            op=s.split()[0]
            if op in ('JC','JNC','JZ','JNZ','SJMP','ACALL','AJMP'):
                name=s.split()[1]
                target=int(name,0) if name.startswith('0x') else (pc if first else labels[name])
                targets.add(target);s=f'{op} 0x{target:06x}'
            try:b=asm.encode(pc,s,isa)
            except Exception as err:raise ValueError(f'{pc:x} {s}') from err
            starts.add(pc);lines.append(f'{pc:05x}  {s}')
            part.extend(b);pc+=len(b)
            require(pc<=limit,f'overrun at {pc:x}')
        require(pc is None and len(parts)>=47,'missing region')
    return parts,lines,labels,starts,targets
def build(profile):
    raw,_,_=asm.build()
    require(sha(raw)=='aae3ae10bb1193c02ca4215c19c4ca0fa59416666b160785688eab07aa63dac7','wrong stock')
    parts,lines,labels,starts,targets=sections(profile)
    b=bytearray(raw)
    allowed={12,13,18,19}|set(range(0x341,0x363))
    touched=set()
    with (root/'research/r4/instructions.csv').open() as f:
        original={int(row['pc'],16) for row in csv.DictReader(f)}
    for a,block in parts.items():
        z=a+len(block)
        require(a in original and (z in original or z in (0x102c,0x1073,0x128f,0x1362,0x13b6)),'split instruction')
        region=set(range(a,z))
        require(not touched & region and z<=78955,'bad code region')
        touched|=region;allowed.update(p+512 for p in region)
        b[512+a:512+z]=block
    require(targets<=((original-touched)|starts),'invalid new branch')
    with (root/'research/r4/edges.csv').open() as f:
        for row in csv.DictReader(f):
            p,t=[int(row[k],16) for k in ('source','target')]
            if p not in touched and t in touched:
                require(t in parts,f'edge {p:x} to {t:x}')
    require(raw[0x33f:0x363]==bytes((36,3))+'Network_Interface'.encode('utf-16le'),'descriptor')
    for salt in range(1,128):
        label=bytearray(34)
        label[:4]=('S8' if profile=='observe' else 'X8').encode('utf-16le')
        for a,v in ((0x14bb,97),(0x14bd,65),(0x14bf,67),(0x14c0,salt)):
            label[a-0x149f]=v
        b[0x341:0x363]=label
        struct.pack_into('>H',b,12,binascii.crc_hqx(b[512:512+78955],0))
        total=sum(struct.unpack_from('>9H',b))
        if total<=65535:break
    else:raise ValueError('carry-free checksum unavailable')
    struct.pack_into('>H',b,18,65535-total)
    require(len(b)==len(raw) and all(x==y or i in allowed for i,(x,y) in enumerate(zip(b,raw))),'container drift')
    out.mkdir(parents=True,exist_ok=True)
    (out/f'{profile}.lst').write_text('\n'.join(lines)+'\n')
    (out/f'{profile}.offline.bin').write_bytes(b)
    return dict(profile=profile,tag=label.hex(),sha256=sha(b),crc16=b[12:14].hex(),regions={f'{a:05x}':len(v) for a,v in parts.items()},labels={k:f'{v:05x}' for k,v in labels.items()},instructions=len(starts))
if __name__=='__main__':
    cases=[build(p) for p in ('observe','skip')]
    (out/'manifest.json').write_text(json.dumps(cases,indent=2)+'\n')
    for e in cases:print(e['profile'],e['sha256'],e['tag'],e['crc16'])
