"""Check saved observations against locally captured references. File I/O only."""
from pathlib import Path
import json,csv,hashlib
assert __debug__
p=Path(__file__).resolve().parent
rx=p.parents[1]
def js(f):return json.loads(f.read_text())
folders={name:next(p.glob(name+'-*')) for name in ['warm','awake','matched']}
a,b,c=[js(folders[k]/'test.json') for k in folders]
original=js(next((rx.parent/'asix-108').glob('flashless-*.json')))
settled=js(folders['matched']/'final-verification.json')
ss8=next((rx/'refitted/ss8').glob('observe-*/verified.bin'))
digest=hashlib.sha256(ss8.read_bytes()).hexdigest()
assert digest==a['spi_sha256']==b['final_spi_sha256']==c['matched_spi']==c['restored_spi']==settled['verified']
assert a['after']==b['initial_rom']==b['rom0']==b['rom1']==c['restored']==settled['final']
for k in ['warm','awake','matched']:
    states=[json.loads(l)[1] for l in (folders[k]/'ports.jsonl').read_text().splitlines()]
    assert set(v[1][0] for v in states)=={'not attached'}
    assert set(v[1][3] for v in states)==({'suspended'} if k=='warm' else {'active'})
    assert all(v[0][1] in ('','480') for v in states)
reports=[('ordinary',a['after'],a['repeat']),('awake-1',b['rom0'],[b['rom0_repeat']]),('awake-2',b['rom1'],[b['rom1_repeat']]),('matched',c['matched'],[c['matched_repeat']]),('restored',c['restored'],[c['restored_repeat']])]
for s in (a['before'],b['control0'],b['control1']):
    assert s['version']==['01','00','07','84'] and s['marker']=='observe'
    assert a['before']['regs']==s['regs']
r=a['after']['regs'];m=c['matched']['regs'];key='1:09dc'
assert {k for k in r if r[k]!=m[k]}=={key}
assert r[key]=='03000080' and m[key]=='00000080'
assert c['staged']=={**a['before']['regs'],key:'00000080'}
hs={};ss={}
for row in csv.DictReader((rx/'speed-comparison.csv').open()):
    k=row['bank']+':'+row['register']
    if row['HS_480']:hs[k]=row['HS_480']
    if row['SS_5000']:ss[k]=row['SS_5000']
assert len(hs)==23 and len(ss)==25
assert all(m[k]==v for k,v in hs.items()) and {k for k in hs if hs[k]!=r[k]}=={key}
assert len(r)==len(m)==27
# Independent flashless snapshot and all captured 5000M calibration readings.
for snap in original['samples']:
    assert all(r['0:'+k[2:]]==v for k,v in snap['controller'].items())
    assert original['bos']==a['after']['bos'] and snap['mac_link']==a['after']['mac_link'] and snap['pbus18c8']==a['after']['pbus18c8']
refs=[row for f in sorted(rx.glob('ss-*.json')) for row in js(f)['reads']]
assert len(refs)==12
for row in refs:
    assert int(row['0:1800'],16)&7==4 and int(row['0:2534'],16)&63==13
    assert all(m[k]==v for k,v in row.items() if k.startswith('1:'))
with (p/'comparison.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['bank_and_address','SS8_cfg1','ROM_default_cfg2','ROM_matched_cfg2','flashless_480_reference','flashless_5000_reference'])
    for k in sorted(r):
        w.writerow([k,a['before']['regs'][k],r[k],m[k],hs.get(k,''),ss.get(k,'')])
with (p/'trials.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['warm_boot','host_SS_hub','usb_mbps','speed_code','reg_09dc','reg_0b1c','flashless_480_matches_of_23','flashless_5000_matches_of_25','stable_registers','version_pipe_errors'])
    for label,x,repeats in reports:
        t=x['regs']
        assert all(z==t for z in repeats)
        assert x['version']==['errno 32']*4 and x['marker']=='R4 default'
        assert x['state']['speed']=='480' and x['state']['config']=='2'
        w.writerow([label,'suspended' if label=='ordinary' else 'active',x['state']['speed'],int(t['0:1800'],16)&7,t[key],t['1:0b1c'],sum(t[k]==v for k,v in hs.items()),sum(t[k]==v for k,v in ss.items()),len(t),4])
print('All five ROM launches verified, 27 stable words per condition. SPI image matches the two prior SS8 readbacks.')
assert ss8.read_bytes()==ss8.with_name('second.bin').read_bytes()
