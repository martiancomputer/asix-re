"""Execute generated flat-80390 payload, never open a USB handle."""
from pathlib import Path
import sys,hashlib,binascii,struct,json,csv
from copy import deepcopy
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'core'))
from event_latch import Latch,case,capture,root
from controller import Usb
from chip import stock
B=Path(sys.argv[1])
o=root/'outputs/ss-v9'
manifest=json.loads((B/'manifest.json').read_text())
labels=manifest['labels']
image=(B/'ss9.offline.bin').read_bytes()
assert hashlib.sha256(image).hexdigest()==manifest['sha256']
code=image[512:512+78955]
assert struct.unpack_from('>IIH',image,4)==(512,78955,binascii.crc_hqx(code,0))
assert len(image)==79872 and sum(struct.unpack_from('>10H',image))==65535
assert not any(x!=y and not 0x141<=i<0x163 and not any(int(a,16)<=i<int(a,16)+n for a,n in manifest['sections'].items()) for i,(x,y) in enumerate(zip(code,stock)))
raw=capture()
def base(pc=0x3f84):
 b=Latch(code=code,fuse=raw);b.until({pc});b.turn=0;b.origin_step=b.steps;b.log=[]
 return b
def loop(m):
 assert m.pc==0x3f84
 m.step();m.until({0x3f84},80000)
 assert m.sfr[129]==80 and m.bit(0xa8) and not m.interrupts
def valid(m):
 return m.x[0x772]==1 and m.mac[2]&7==4 and m.ctrl[0][0x3e50]&3==3 and not m.sources()
def settle(m):
 for n in range(5):
    if valid(m):return n
    loop(m)
 raise AssertionError((m.pc,m.x[0x772],m.mac[2],m.sources(),m.log[-15:]))
def save(file,header,rows):
 with (o/file).open('w') as f:
    w=csv.writer(f);w.writerow(header.split());w.writerows(rows)
def matrix():
 b=base();rows=[]
 for r in csv.DictReader((root/'outputs/event-latch/matrix.csv').open()):
    m,z=case(b,int(r['arrival'],16),int(r['extra'],16),bool(int(r['driven'])),r['refresh'],bool(int(r['redelivery'])),bool(int(r['prior'])))
    n=settle(m)
    rows.append([*z,n,m.x[0x772],m.mac[2]&7,hex(m.ctrl[0][0x3e50]),m.peak])
 assert len(rows)==97
 save('matrix.csv','arrival extra driven refresh redelivery prior pending1 low1 class1 pending2 low2 class2 r3e50 selector02 class_loop extra_loops final_class final_selector final50 peak',rows)
 print('PASS matrix',len(rows),'max extra loops',max(r[-5] for r in rows),'max stack pointer',hex(max(r[-1] for r in rows)),flush=True)
def startup():
 b=base(0x913c);rows=[]
 for pc in (0x913c,0x9146,0x2d1c,0x2d1f,0x2dc8,0x92ab):
    for extra in (0,2,1024):
        m=deepcopy(b);m.until({pc});m.arrive(extra);m.until({0x3f84})
        src=m.sources();assert src==(0x24 if extra else 0x20)
        assert m.ctrl[0][0x1800]&7==4
        n=settle(m);rows.append([hex(pc),hex(extra),hex(src),n,m.x[0x772],m.mac[2]&7,m.peak])
 for a,v in [(0x341c,4),(0x2540,2),(0x1854,1)]:
    m=deepcopy(b);m.ctrl[0][a]=v;m.until({0x3f84})
    assert m.ctrl[0][a]==v
    loop(m); assert not m.sources()
 save('startup.csv','pc extra pending loops class selector peak',rows)
 print('PASS startup',len(rows),'and all three banks',flush=True)
def refresh():
 b=base();rows=[]
 for extra in (0,2,1024):
    m,_=case(b,0xc30b,extra,redeliver=False)
    assert m.sources()
    # Simulate a delayed status update even when the patch prevented the stale store.
    m.ctrl[0][0x1800]=0
    m.turn=2;m.interrupt(3)
    for pc in [0x31e5,0x3303,0x3306,0x33ac,0x33af]+([0x108f5,0x108f8] if extra==1024 else [])+[0x3f93]:
        c=deepcopy(m);c.until({pc});c.ctrl[0][0x1800]=0x40004
        c.until({0x3f9d});assert not c.sources()
        c.until({0x3f84})
        rows.append([hex(extra),hex(pc),settle(c),c.x[0x772],c.mac[2]&7])
 save('refresh.csv','extra refresh_before loops class selector',rows)
 print('PASS refresh',len(rows))
 rows=[]
 for a,v in [(0x1854,1),(0x2540,2),(0x2540,1024),(0x341c,4)]:
    m=deepcopy(b);m.ctrl[0].update({0x1800:4,0x2534:0x3fff010d,a:v})
    m.start();m.until({0x3f84});rows.append([hex(a),hex(v),settle(m),m.x[0x772],m.mac[2]&7])
 save('retrigger.csv','bank value loops class selector',rows)
 print('PASS retrigger',len(rows))
def controls():
 b=base();rows=[]
 for k in range(8):
    for state in (1,5,6,13):
        c=deepcopy(b);c.ctrl[0].update({0x1800:k,0x2534:0x3fff0100|state})
        loop(c)
        assert (c.x[0x772]==1)==(state==13 and k in (4,5)),(k,state)
        rows.append([k,state,c.x[0x772],c.mac[2]&7])
 save('controls.csv','speed state class selector',rows)
 for k in (0,3,5):
    c=deepcopy(b);c.ctrl[0].update({0x1800:4,0x2534:13});c.until({labels['confirm']})
    c.ctrl[0][0x1800]=k;c.until({0x3f84})
    assert c.x[0x772]==0 and c.sfr[129]==80
 c=deepcopy(b)
 for _ in range(4):loop(c)
 assert c.x[0x14bf]==48
 c.log=[]
 for _ in range(20):loop(c)
 assert not any(x[3] in ('R0x1000','R0x1800','R0x2534') for x in c.log)
 for k in (0,1,3,4,5):
    c=deepcopy(b);c.ctrl[0].update({0x1854:1,0x1800:k,0x2534:13 if k in (4,5) else 1})
    c.start()
    assert c.x[0x772]=={0:0,1:3,3:2,4:1,5:1}[k]
 for spd in (3,4):
    m=Usb(code=code,fuse=raw);m.until({0x3f84});m.speed(spd)
    for setup,alt,phy in [('0009020000000000',0,0),('010b010001000000',1,2),('010b000001000000',0,2),('010b010001000000',1,2)]:
        m.ep0(setup)
        assert int.from_bytes(m.x[0x1496:0x1498],'big')==2 and m.x[0x1493]==alt and m.x[0x740]==phy
        assert m.x[0x772]==(1 if spd==4 else 2)
 print('PASS 32 status pairs, 3 unstable, idle bound, 5 native events, 8 EP0')
def stress():
 b=base()
 for new in [0,1,2,127]:
    for prev in [0,1,127]:
        for speed in [0,3,4,5]:
            c=deepcopy(b)
            c.ctrl[0][0x1800]=(prev<<24)|0x40000|speed
            c.ram[4:8]=new.to_bytes(4,'big')
            c.call(0xc2e2)
            c.until({0x3f84},10000)
            assert c.ctrl[0][0x1800]==((new<<24)|0x40000|speed),(new,prev,speed,c.log)
            assert c.sfr[129]==80
 print('PASS 48 address updates')
 for kind in ['class','selector','reg50','consistent']:
    c=deepcopy(b);c.x[0x772]=2 if kind=='class' else 1
    c.mac[2]=2 if kind=='selector' else 4
    c.ctrl[0].update({0x1800:0x40004,0x2534:0x3fff010d,0x3e50:0x49 if kind=='reg50' else 0x4b})
    for i in range(5):loop(c)
    assert valid(c) and c.count[labels['repair']]==int(kind!='consistent')
 print('PASS independent class, selector, 3E50 mismatches and idempotence')
 for i in [1,2,3,4,5]:
    c=deepcopy(b)
    for _ in range(i-1):loop(c)
    c.ctrl[0].update({0x1800:4,0x2534:13});loop(c)
    assert valid(c)==(i<=4)
 print('PASS delayed status, four-pass limit')
 peaks=[]
 for label in ['poll','pending','qualify','sample','confirm','check_class','repair']:
    c=deepcopy(b);c.ctrl[0].update({0x1800:4,0x2534:13})
    at=labels[label];c.until({at})
    def context():return bytes(c.ram[:8]),c.dptr(),c.sfr[224],c.sfr[208],c.sfr[129]
    saved=context();assert c.bit(0xa8)
    c.ctrl[0][0x1854]=1
    c.interrupt(3);c.until({at});assert context()==saved and c.x[0x15]
    c.until({0x3f84});loop(c)
    assert valid(c) and not c.interrupts and c.sfr[129]==80 and c.peak<128
    peaks.append(c.peak)
 print('PASS 7 interrupt contexts, peak SP',hex(max(peaks)))
def archive():
 import glob
 rows=[];b=base()
 for p in sorted((root/'outputs/rx-termination/refitted').glob('ss[5-8]/*/capture.jsonl')):
    armed=False;n=0
    for line in p.read_text().splitlines():
        j=json.loads(line)
        if j['event']=='fresh ASIX':armed=True;n+=1
        if not armed or j['event']!='window' or j['phase']!='R':continue
        armed=False
        c=deepcopy(b)
        c.ctrl[0].update({0x341c:4,0x2414:4,0x2534:0x3fff0106,0x1800:0})
        c.start();c.until({0x3f84})
        # One pass per selected observation, not calibrated physical time.
        for t,count,state,gate,flags in j['samples']:
            if j['events']['first_assignment']<t<j['events']['first_speed']:
                c.ctrl[0].update({0x2414:count,0x2534:0x3fff0100|state})
                loop(c)
                assert c.ctrl[0][0x241c]==1 and c.x[0x772]==2
        c.ctrl[0].update({0x1854:1,0x1800:j['first_speed_code'],0x2534:0x3fff0101})
        c.start()
        assert c.x[0x772]==2 and c.mac[2]&7==2 and not c.count[labels['repair']]
        rows.append([j['profile'],n,j['first_speed_code'],c.x[0x772],c.mac[2]&7,c.count[labels['repair']]])
 assert len(rows)==8
 save('negative.csv','build run input_speed class selector repairs',rows)
 print('PASS 8 capture-derived negative controls')
if __name__=='__main__':
 for task in sys.argv[2:]:globals()[task]()
