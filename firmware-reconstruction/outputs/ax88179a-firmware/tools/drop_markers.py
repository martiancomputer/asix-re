"""Generate a trace-only R4 derivative. Original retry policy and gate timings retained."""
from pathlib import Path
from r4_asm import build,encode,src
import json,csv,struct,hashlib,binascii
root=Path(__file__).resolve().parents[1];out=root/'build/ss-recovery'
# site, existing callee, counter stub, meaning
sites=[(0x4c10,0x12a2b,0x343c,'config_changed_bit7'),
       (0x4cb8,0x4b2b,0x414f,'config_endpoints_begin'),
       (0x4cbb,0x5547,0x4159,'config_endpoints_return'),
       (0x8d8c,0xc2dd,0x8daf,'event_bit2_before_speed_clear'),
       (0x8d8f,0x2313,0x8db9,'event_bit2_cleanup_begin'),
       (0x8d96,0x31aa,0x40ed,'event_bit2_cleanup_return'),
       (0x4b4e,0x528d,0x40f7,'shared_path_begin')]
ranges={0x343a:0x344b,0x414d:0x4166,0x8dad:0x8dc5,0x40eb:0x4102}
def gen(sites=sites,prefix='drop',tag_code='DT'):
    assert (prefix,tag_code) in (('drop','DT'),('ep0','EP'))
    assert __debug__
    raw=build()[0]
    isa=json.loads((src/'isa.json').read_text())
    image=bytearray(raw)
    occupied=set();lines={};changes=set()
    def emit(p,s):
        b=encode(p,s,isa)
        assert not occupied.intersection(range(p,p+len(b)))
        occupied.update(range(p,p+len(b)));lines[p]=s
        image[p+512:p+512+len(b)]=b
        return p+len(b)
    for a,b in ranges.items():
        changes.update(range(a,b))
        emit(a,f'SJMP 0x{b:06x}')
    for i,(p,original,target,meaning) in enumerate(sites):
        assert raw[p+512:p+515]==encode(p,f'ACALL 0x{original:06x}',isa)
        changes.update(range(p,p+3))
        emit(p,f'ACALL 0x{target:06x}')
        q=emit(target,f'MOV DPTR,#0x{0x14b3+2*i:04x}')
        for op in ('MOVX A,@DPTR','INC A','MOVX @DPTR,A',f'AJMP 0x{original:06x}'):
            q=emit(q,op)
        assert q==target+10
    for p in sorted(changes-occupied):emit(p,'NOP')
    assert changes==occupied
    with (root/'research/r4/edges.csv').open() as f:
        for row in csv.DictReader(f):
            i,j=[int(row[k],16) for k in ('source','target')]
            if i not in changes and j in changes:assert j in ranges or j in {s[0] for s in sites}
    for n in range(100):
        tag=f'R4-{tag_code}-{n:02d}: 0000000'
        assert len(tag)==17
        image[0x341:0x363]=tag.encode('utf-16le')
        struct.pack_into('>H',image,12,binascii.crc_hqx(image[512:512+78955],0))
        total=sum(struct.unpack_from('>9H',image))
        if total<=65535:break
    else:raise ValueError('checksum')
    struct.pack_into('>H',image,18,65535-total)
    assert len(image)==len(raw) and sum(struct.unpack_from('>10H',image))==65535
    assert all(x==y or i in (12,13,18,19) or 0x341<=i<0x363 or i-512 in changes for i,(x,y) in enumerate(zip(raw,image)))
    for a,z in [(0x8d4d,0x8d81),(0x9136,0x913c),(0x4668,0x470c),(0xf41e,0xf4a7)]:
        assert raw[512+a:512+z]==image[512+a:512+z]
    out.mkdir(parents=True,exist_ok=True)
    (out/f'{prefix}-trace.offline.bin').write_bytes(image)
    (out/f'{prefix}-trace.lst').write_text(''.join(f'{p:05x}  {s}\n' for p,s in sorted(lines.items())))
    report=dict(tag=tag,sha256=hashlib.sha256(image).hexdigest(),sites=[dict(site=hex(a),callee=hex(b),stub=hex(c),name=d,xram=hex(0x14b3+i*2)) for i,(a,b,c,d) in enumerate(sites)])
    (out/f'{prefix}-markers.json').write_text(json.dumps(report,indent=2)+'\n')
    print(tag,report['sha256'])
def decode(data,sites=sites,prefix="drop"):
    if len(data)!=36 or data[:2]!=bytes((36,3)):raise ValueError('descriptor size')
    tag=json.loads((out/f'{prefix}-markers.json').read_text())['tag']
    if data[2:22]!=tag[:10].encode('utf-16le') or any(data[23::2]):raise ValueError('not the expected trace build')
    return {s[-1]:(data[22+2*i]-48)&255 for i,s in enumerate(sites)}
if __name__=='__main__':gen()
