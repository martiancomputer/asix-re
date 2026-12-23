from pathlib import Path
import csv,json,hashlib,struct
root=Path(__file__).resolve().parents[1]
r=root/'research/r4'
def rows(name):
    with (r/f'{name}.csv').open() as fd:return list(csv.DictReader(fd))
im=(root/'build/reassembled-r4.bin').read_bytes()
assert __debug__ and len(im)==79872
code=im[512:512+78955]
assert hashlib.sha256(code).hexdigest()=='9738dff048958df09d61d3dfc6cb373ec3ce037e9ea39cf514547811e1abb176'
used=bytearray(len(code));starts=set()
for entry in rows('instructions'):
    pos=int(entry['pc'],16);data=bytes.fromhex(entry['bytes'])
    assert code[pos:pos+len(data)]==data and not any(used[pos:pos+len(data)])
    used[pos:pos+len(data)]=bytes([1])*len(data)
    starts.add(pos)
assert len(starts)==35032 and sum(used)==73053
for e in rows('edges'):
    assert int(e['source'],16) in starts and int(e['target'],16) in starts
for e in rows('switches'):
    a,b=int(e['start'],16),int(e['end_exclusive'],16)
    assert not any(used[a:b]) and int(e['target'],16) in starts
assert len(rows('switches'))==231 and len(rows('requests'))==59
xram={}
for e in rows('init'):
    a,d,n=int(e['data_pc'],16),int(e['xram'],16),int(e['length'])
    assert code[a:a+n].hex()==e['hex']
    for off,v in enumerate(code[a:a+n]):
        assert d+off not in xram
        xram[d+off]=v
assert len(xram)==1590
for e in rows('descriptors'):
    a,d,n=int(e['code'],16),int(e['xram'],16),int(e['length'])
    assert n==code[a] and bytes(xram[k] for k in range(d,d+n))==code[a:a+n]
assert len(rows('descriptors'))==71
for e in rows('vectors'):
    assert int(e['target'],16) in starts
assert len([v for v in rows('instructions') if v['instruction']=='RETI'])==6
assert code[0xf998:0x10000]==bytes([255])*1640
print('Byte coverage, flow targets, inline tables, initializer records, descriptors, vectors and FF range verified')
