"""Cross-check offline firmware behavior from the initial vector. No hardware or network access."""
from wake import Sleep
from explore import image
from chip import out,capture,root
from copy import deepcopy
import json,csv
def summary(c):
 return dict(steps=c.steps,unique=len(c.visited),peak_sp=hex(c.peak),stack_used=c.peak-0x50,sp=hex(c.sfr[129]),pc=hex(c.pc),timer=c.now(),park=c.count[0x9233],resume=c.count[0xa324],gate=c.count[0x9139],clock_reads=c.count[0x48d4],marker=chr(c.x[0x14bf]))
def csvout(name,rows):
 with (out/name).open('w') as f:
    w=csv.DictWriter(f,list(rows[0]));w.writeheader();w.writerows(rows)
def expect(m):
    assert m.sfr[129]==0x50 and m.interrupts==0
    assert m.x[0x1193:0x11e3]==b''.join(m.fuse[i*20+j:i*20+j+4][::-1]for i in range(5) for j in range(0,16,4))
    assert m.x[0x1650:0x1662]==m.fuse[141:159]
    assert m.x[0x1670]==0 and m.x[0x1675]==1 and m.x[0x1677]==0x81 and m.x[212]==1
    assert [v for _,_,kind,k,v in m.events if kind=='CW0' and k==0x3e98]==[1,0]
    assert [v for _,_,kind,k,v in m.events if kind=='CW0' and k==0x241c]==[1]
    z=json.loads((root/'outputs/asix-108/startup-results.json').read_text())
    seq=[k for _,_,kind,k,v in m.events if kind=='CW0']
    assert [f'{k:04x}'for k in seq[seq.index(0x3404):][:29]]==sum([z[str(i)]['decoded']['writes'] for i in (36,37,38)],[])[:29]
def speedtest(s,c):
    c.speed(s)
    assert c.x[0x772]=={1:3,3:2,4:1,5:1}.get(s,0)
    assert c.mac[2]&7=={1:1,3:2,4:4,5:4}.get(s,0)
    assert not c.x[0x15] and c.sfr[0xa8]&1
    return dict(input=s,speed_class=c.x[0x772],mac_02=c.mac[2],r3e50=hex(c.ctrl[0][0x3e50]),r3e30=hex(c.ctrl[0][0x3e30]))
def suite():
 raw=capture();profiles=[];packets=[];stages=[];booted={};vectors=[]
 for name in ('stock','delay','park'):
    m=Sleep(code=image(name),fuse=raw)
    for goal in (0x3e9e,0x7c23,0x845c,0x7451,0x854f,0x3f03,0x3f20,0x9139,0x3f23,0x3f84):
        m.until({goal});stages.append(dict(image=name,**summary(m)))
    expect(m)
    if name!='stock':assert m.x[0x14bf]==ord('D')
    assert m.count[0x9233]==m.count[0xa324]==int(name=='park')
    profiles.append(dict(image=name,**summary(m)));print(profiles[-1],flush=True)
    booted[name]=m
    # Only report selected non-identifying bus operations; no eFuse or address data.
    allowed={0x3e00,0x3e08,0x3e30,0x3e50,0x3e98,0x241c,0x2410,0x260c,0x2610,0x3404,0x3444,0x1800,0x3418,0x253c,0x1920,0x300,0x318}
    selected=[dict(step=n,pc=f'{p:05x}',kind=t,address=f'{k:04x}',word=f'{v:08x}') for n,p,t,k,v in m.events if t in ('CW0','CW1','PBUS-W') and k in allowed]
    csvout(name+'-writes.csv',selected)
    for vec,ret in [(3,0x109be),(19,0xc05e),(35,0x84f4),(43,0x1227a),(67,0x3d01),(83,0x3e81)]:
        q=deepcopy(m);q.peak=80;q.interrupt(vec);q.until({0x3f84},20000)
        assert q.last==ret and q.sfr[129]==80 and not q.interrupts
        vectors.append(dict(profile=name,vector=hex(vec),reti=hex(ret),extra_stack=q.peak-80,steps=q.steps-m.steps,ie_in=hex(m.sfr[168]),ie_out=hex(q.sfr[168])))
    for speed in (3,4):
        c=deepcopy(m);speedtest(speed,c)
        for setup,alt,phy,first in [('0009020000000000',0,0,0),('010b010001000000',1,2,1),('010b000001000000',0,2,0),('010b010001000000',1,2,0)]:
            start=c.steps;was=c.count[0x217e];c.ep0(setup)
            assert int.from_bytes(c.x[0x1496:0x1498],'big')==2
            assert c.x[0x1493]==alt and c.x[0x740]==phy and c.count[0x217e]-was==first
            assert c.x[0x14bf]==m.x[0x14bf]
            packets.append(dict(image=name,speed_code=speed,setup=setup,steps=c.steps-start,configuration=2,alt=alt,phy_state=phy,entered_217e=first,peak_sp=hex(c.peak),marker=chr(c.x[0x14bf])))
    print('PASS vectors, SET_CONFIGURATION 2, alternate 1/0/1 at speed 3 and 4',flush=True)
 samples=[speedtest(s,deepcopy(booted['stock'])) for s in range(8)]
 csvout('speed.csv',samples);csvout('vectors.csv',vectors);csvout('ep0.csv',packets);csvout('startup.csv',stages)
 csvout('profiles.csv',profiles)
 # Simulated counter halt after native park and independent release by model input.
 pre=Sleep(fuse=raw);pre.until({0x3f03});pre.x[0x1675]|=2;pre.pbus[0x1a04]=0
 rows=[]
 for frozen in (False,True):
    c=deepcopy(pre);c.freeze=frozen;c.until({0x3f84})
    assert c.x[0x76f]==c.x[0xae]==1 and c.count[0x9139]==0
    c.pbus[0x1a04]=512
    end=c.steps+120000
    while c.pc!=0x9139 and c.steps<end:c.step()
    observed=c.pc==0x9139
    assert observed!=frozen
    rows.append(dict(frozen=frozen,deadline_checks=c.count[0x4189],wake_checks=c.count[0x41a8],resume_calls=c.count[0xa324],gate_reached=observed))
    print('wake',rows[-1])
 csvout('wake.csv',rows)
if __name__=='__main__':suite()
