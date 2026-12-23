from early import checked,stock,root,H
import json
data=json.loads((root/'startup-results.json').read_text())
for n in (32,33,34,35):
    im=checked(n)
    assert data[str(n)]['distinct_boot_addresses']>=2
    assert not data[str(n)]['decoded']['code45_latched']
    assert data[str(n)]['decoded']['polls']==[0,0,0]
    for start,end in [(0x9004,0x900b),(0x900e,0x9016),(0x91bb,0x91c1),(0x2d4c,0x2d58),(0x2c9c,0x2d03)]:
        assert im[512+start:512+end]==stock[start:end]
assert stock[0x8ffd:0x9016]==H('e4752801112d4e7d987c3e1191bb112d4c7d987c3eff112c9c')
a,b,c,d=[int(v,16) for v in data['32']['decoded']['pulse_stages']]
assert a==c==d and a^b==0x01010000
assert data['33']['decoded']['pulse_stages']==['00000001']*4
assert data['34']['decoded']['reg98']==['00000000','00000001','00000000']
assert int(data['34']['decoded']['status10_between'],16)^b==12
print('Pulse hardware and instruction regression checks passed')
d=data['35']['decoded']
assert d['count']==6
assert [x['mask'] for x in d['samples']]==[10,16,10,16,2,3]
assert all(x['mask'] in x['bits'] for x in d['samples'])
assert [16 in x['bits'] for x in d['samples']]==[False,True,False,True,True,True]
assert all(24 in x['bits'] for x in d['samples'])
print('D35 native read ordering verified')
