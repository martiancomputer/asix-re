"""Local R4 and SS9 CPU transactions. Observe submissions, never model a destination for opcode 81."""
import csv,hashlib,struct,sys
from copy import deepcopy
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'core'))
from controller import Usb
from chip import capture,root,stock
fw=Path(sys.argv[1]);o=root/'outputs/rom-interface/block'
def table(file):return list(csv.DictReader((fw/'research/r4'/file).open()))
listing={s.split()[0]:s for p in [o/'decode.tsv',o.parent/'map/supplement.tsv'] for s in p.read_text().splitlines()}
raw={r['pc']:bytes.fromhex(r['bytes']) for r in table('instructions.csv')}
for k,line in listing.items():
 a=int(k,16);data=raw[k];assert int(line.split()[1])==len(data) and stock[a:a+len(data)]==data
(o/'verified.tsv').write_text('\n'.join(listing.values())+'\n')
for dst,sites in [('0d44c',{'0d360','0d3b0','0d42b'}),('0d2d2',{'1112a','11176'})]:
 assert {e['source'] for e in table('edges.csv') if e['target']==dst}==sites
eps=[bytes.fromhex(r['hex']) for r in table('descriptors.csv') if r['type']=='05']
irq=[d for d in eps if d[3]&3==3]
assert len(irq)==6 and set(irq)=={bytes.fromhex('0705810310000b')}
ss=(fw/'build/ss-v9/ss9.offline.bin').read_bytes()
assert hashlib.sha256(ss).hexdigest()=='9b079129e08458f2afae6581d701ad775eda37f638646ba077e108c5d9363e96'
class Trace(Usb):
 def put(self,i,v):
    if hasattr(self,'sub') and i in (0xa6,0xa7):self.addr_writes.append((self.last,i,v))
    if i==0xa5 and v==129 and self.last==0xd50a:
        ptr=int.from_bytes(self.sfr[0xae:0xb0],'big')
        assert ptr==0x898 and self.sfr[0xa4]==1
        self.sub.append((self.sfr[0xa3],self.x[ptr:ptr+4][::-1].hex(),self.sfr[0xa6:0xa8].hex()))
        self.sfr[i]=v
        if not self.stall:self.sfr[0xa4]=0
        return
    super().put(i,v)
def invoke(m,entry,stop,sentinel=None,stall=False):
 m.sub=[];m.addr_writes=[];m.stall=stall
 if sentinel is not None:m.sfr[0xa6:0xa8]=sentinel.to_bytes(2,'big')
 m.pc=0x3f84;m.call(entry);m.until({stop},50000)
 assert not m.addr_writes
 n=len(m.sub)*4;msg=bytes.fromhex(''.join(v for _,v,_ in m.sub))
 assert msg==m.x[0x742:0x742+n]
 if not stall:assert all(ct==n//4 for ct,v,unused in m.sub)
 return msg
rows=[];sent=[];fuse=capture()
for name,code in [('R4',stock),('SS9',ss[512:512+len(stock)])]:
 b=Trace(code=code,fuse=fuse);b.until({0x3f84})
 for sp in (3,4):
    t=deepcopy(b);t.speed(sp)
    for cfg in [1,2,3]:
        q=deepcopy(t);q.ep0(f'00090{cfg}0000000000')
        assert q.x[0x1497]==cfg and q.x[0x1546]==(cfg!=1)
        for link in (0,1):
            for rate in (1,2,3):
                m=deepcopy(q);m.x[0x73f]=link;m.x[0x735]=rate
                for j in [0,1]:
                    msg=invoke(m,0x11116,0x1112d)
                    if cfg==1:assert len(msg)==8 and msg[2]==8+link
                    elif not j:assert msg==struct.pack('<BBHHH',161,0,link,1,0)
                    else:
                        bps={1:10000000,2:100000000,3:1000000000}[rate]*link
                        assert msg==struct.pack('<BBHHHII',161,42,0,1,8,bps,bps)
                    rows.append([name,sp,cfg,link,rate,j,msg.hex(),len(m.sub),m.sub[0][2]])
        if cfg==2:
            for token in (0,1,0x440,0xabcd,0xffff):
                m=deepcopy(q);m.x[0x73f]=1;m.x[0x735]=3;m.x[0x142d]=1;m.x[0x149c]=1
                msg=invoke(m,0x1113c,0x3f84,token)
                assert msg.hex()=='a12a00000100080000ca9a3b00ca9a3b' and all(int(s,16)==token for _,_,s in m.sub)
                sent.append([name,sp,hex(token),msg.hex(),len(m.addr_writes)])
            for enabled in (0,1):
                for stall in (False,True):
                    m=deepcopy(q);m.sfr[168]=enabled*128+1;m.ram[1:6]=bytes([66,7,1,0,16])
                    invoke(m,0xd44c,0x3f84,stall=stall)
                    assert m.sfr[0x81]==80 and m.sfr[168]==enabled*128+1 and m.ram[7]==stall
                    assert len(m.sub)==(1 if stall else 4)
for file,h,r in [('notifications','image usb_code cfg link rate pass message words prior_a6a7',rows),('sentinel','image usb_code sentinel message address_writes',sent)]:
 with (o/(file+'.csv')).open('w') as f:
    w=csv.writer(f);w.writerow(h.split());w.writerows(r)
print('PASS',len(listing),'instructions',len(irq),'interrupt descriptors',len(rows),'messages',len(sent),'sentinels, 16 completion/timeout tests')
