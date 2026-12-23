"""Recompute the successful transition using recorded IN samples and Ghidra export."""
from pathlib import Path
import csv,json
root=Path(__file__).resolve().parents[2]
d=root/'outputs/rx-termination'
def read(f):return json.loads(f.read_text())
def require(condition,message):
    if not condition:raise ValueError(message)

def collect():
    controls = sorted((d/'capture-yzhi8ah4').glob('*control*.json'))
    require(len(controls)==4,'missing HS groups')
    high={}
    for f in controls+[d/'capture-l2iryxbw/gate-control-0.json']:
        r=read(f)
        require(r['complete'] and not r['trigger'] and r['base']==r['final'],'invalid control')
        for phase,a,b,key,v in r['reads']:
            require(high.setdefault(key,v)==v,'unstable HS '+key)
    retry=read(d/'capture-l2iryxbw/gate-retry-0.json')
    require(retry['trigger'] and not retry.get('complete'),'wrong trial')
    require(50_000_000 <= retry['hold_ns'] < 52_000_000,'hold length')
    require(all(phase in ('before','low') for phase,*_ in retry['reads']),'unexpected window data')
    require([v for phase,a,b,k,v in retry['reads'] if k=='0:241c']==[1,0,0,0],'low readback')
    ss={}
    snaps=0
    for f in sorted(d.glob('ss-*.json')):
        r=read(f)
        if 'final' not in r:continue
        require(r['final']['speed']=='5000' and r['initial']['speed']=='5000','wrong port')
        require(r['descriptor_usb']=='0320','descriptor mismatch')
        for row in r['reads']:
            for k,v in row.items():
                require(ss.setdefault(k,int(v,16))==int(v,16),'unstable SS '+k)
            snaps+=1
    require(snaps>=6 and high.keys()<=ss.keys(),'missing SS reads')
    require({k for k in high if high[k]!=ss[k]}=={'0:2534','0:1800','0:3e10','0:3e14','0:3e50','0:3404','0:3414'},'unexpected changed set')
    require(len([k for k in high if k.startswith('1:')])==6,'trim count')
    code=(root/'work/compare/v7.bin').read_bytes()
    gh=(d/'term-v7.txt').read_text()
    for ins in ('009139 ACALL 0x0090bb','008d6d ACALL 0x004d69','008d7e ACALL 0x0090bb',
        '0109e3 ANL A,#0x7','0109fb MOV R7,#0x50','010a05 MOV R7,#0x30',
        '003458 ACALL 0x008f20','008fd2 ACALL 0x004d52','01093c MOV A,#0x1',
        '010944 MOV A,#0x2','00358c JNZ 0x0035b1'):
        require('CODE:'+ins in gh,'missing '+ins)
    for base,targets in [(0x10900,[0x1091c,0x1091e,0x10920,0x10920]),(0x33b7,[0x33d3,0x3412,0x3451,0x3451])]:
        for i,(key,addr) in enumerate(zip((1,3,4,5),targets)):
            rec=code[base+i*6:base+(i+1)*6]
            require(int.from_bytes(rec[:2],'big')==(addr&0xffff) and int.from_bytes(rec[2:],'big')==key,'switch table')
    with (d/'speed-comparison.csv').open('w') as f:
        w=csv.writer(f)
        w.writerow(['bank','register','HS_480','SS_5000','xor'])
        for k,v in sorted(ss.items()):
            w.writerow([*k.split(':'),f'{high[k]:08x}' if k in high else '',f'{v:08x}',f'{high[k]^v:08x}' if k in high else ''])
    print('verified',len(high),'shared words,',snaps,'SS snapshots, two R4 dispatch tables and gate sites')
if __name__=='__main__':collect()
