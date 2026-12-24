"""Replay captured diagnostic images and R4 entirely in memory."""
from chip import capture, root, stock
from controller import Usb
from copy import deepcopy
import csv,struct,binascii
out=root/'outputs/cleanup-trace'
gh={int(pc,16):op for pc,n,op in (l.split('\t',2) for l in (out/'decode.tsv').read_text().splitlines())}
for pc,op in [(0x31ee,'#0x10'),(0x3204,'#0x1c'),(0x3216,'#0x885'),(0x34f6,'008c2e'),(0x8d28,'#0x4'),(0x8d8f,'002313'),(0x231a,'MOVX'),(0x8da7,'MOVX'),(0x1093e,'MOVX')]:assert op in gh[pc]
class Model(Usb):
 def xput(self,i,v):
    if i in (0x772,0x888,0x8a0) and hasattr(self,'trace'):
        self.trace.append(f'{self.last:x}:{i:x}={v:x}')
    super().xput(i,v)
def run(m,signal=0,speed=4,event=0,src=None):
 m.dispatch({0x1000:(signal|16 if event else signal) if src is None else src,0x1854:int(bool(signal)),0x341c:event,0x1800:speed,0x2534:0x3fff010d if speed==4 else 0x3fff0101})
def mark(m,d):
 return '-' if not d else m.x[0x149f+2*{7:10,8:13,10:15,11:15}[d]]
raw=capture()
def boot(d):
 code=stock
 if d:
    img=(root/f'outputs/asix-108/diag108-d{d}.bin').read_bytes()
    code=img[512:512+len(stock)]
    assert binascii.crc_hqx(code,0)==int.from_bytes(img[12:14],'big')
 m=Model(code=code,fuse=raw)
 m.until({0x3f84})
 m.trace=[]
 return m
def test():
 with (out/'latches.csv').open('w') as f:
    w=csv.writer(f);w.writerow('build scenario class marker SS_count MAC02 trace'.split())
    for d in (0,7,8,10,11):
        b=boot(d)
        for label,cases in [('hs',[(0,0,4),(32,3,0)]),('ss',[(32,4,0)]),('both',[(32,4,4)]),('late',[(32,4,0),(0,4,4)]),('early',[(0,0,4),(32,4,0)]),('late_then_hs',[(32,4,0),(0,4,4),(32,3,0)]),('both_then_setup',[(32,4,4)])]:
            m=deepcopy(b)
            for case in cases:run(m,*case)
            if label=='both_then_setup':m.ep0('0009020000000000')
            row=[d,label,m.x[0x772],mark(m,d),m.x[0x14b7] if d==7 else '-',m.mac[2]&7,' '.join(m.trace)]
            assert row[2]==(1 if label in ("ss","early") else 2),row
            if d:assert row[3]==int(label!="hs"),row
            w.writerow(row)
if __name__=='__main__':test()
def sweep():
 b=boot(0)
 with (out/'trigger.csv').open('w') as f:
    w=csv.writer(f);w.writerow('source mask raw ae flag4 cleanup class selector02'.split())
    from itertools import product
    for src,mask,event,ae,flag in product([0,16],[0,0x3b3,0x3b7],[0,4,0x80000000,0x80000004],[0,1],[0,16]):
        m=deepcopy(b);m.ctrl[0][0x3418]=mask;m.ctrl[0][0x3404]=(m.ctrl[0][0x3404]&~16)|flag;m.x[0xae]=ae
        run(m,32,4,event,32|src)
        trigger=bool(m.count[0x8d32])
        w.writerow([hex(src|32),hex(mask),hex(event),ae,flag,int(trigger),m.x[0x772],m.mac[2]&7])
        assert trigger==bool(src and mask&event&4 and not ae),(src,mask,event,ae,m.trace)
        if not ae:assert m.x[0x772]==(1 if not trigger else 2 if flag else 3)
 # Switch the modeled mask at precise program counters. The original bytes are intact.
 with (out/'mask-window.csv').open('w') as f:
    w=csv.writer(f);w.writerow('clear_before latched class selector02 writes'.split())
    for pc in (0x31e5,0x31f9,0x31fc,0x3208,0x3213,0x33ac,0x1093e,0x34f6,0x8d28):
        m=deepcopy(b)
        m.ctrl[0].update({0x1000:0x30,0x341c:4,0x1854:1,0x1800:4,0x2534:0x3fff010d,0x2540:0,0x1080:0})
        m.interrupt(3);m.until({pc});m.ctrl[0][0x3418]=0;m.until({0x3f9d})
        assert m.x[0x772]==(1 if pc in (0x31e5,0x31f9) else 2)
        w.writerow([hex(pc),m.x[0x888],m.x[0x772],m.mac[2]&7,' '.join(m.trace)])
if __name__=='__main__':sweep()
