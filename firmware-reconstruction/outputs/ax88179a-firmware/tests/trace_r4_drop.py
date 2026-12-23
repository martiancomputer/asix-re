"""R4 control-flow replay, no USB device opened. Explicit mock bus and delay."""
from pathlib import Path
import json,hashlib,struct
from replay_core import CPU
root=Path(__file__).resolve().parents[1]
code=(root/'build/reassembled-r4.bin').read_bytes()[512:512+78955]
assert __debug__ and hashlib.sha256(code).hexdigest()=='9738dff048958df09d61d3dfc6cb373ec3ce037e9ea39cf514547811e1abb176'
class Bus(dict):
    def __init__(self,log):self.log=log
    def __getitem__(self,k):return self.get(k,0)
    def __setitem__(self,k,v):
        self.log.append(['write',hex(k),hex(v)])
        super().__setitem__(k,v)
def model():
    m=CPU();m.expected_bank=0;m.bind(code,0x7b3c,0x2c9c,0x203b)
    log=[];m.bus=Bus(log);m.mem[0x14c3]=3
    m.mem[0x1671]=0x48;m.mem[0x17]=0x48;m.mem[0x1677]=0x81;m.mem[0xd4]=1
    def selread(r):
        log.append(['mac_read',hex(r[7])]);r[7]=0
    def watch(pc,r,a,c):
        if pc==0x203b:log.append(['mac_write',hex(r[7]),hex(r[5])])
        if pc in (0x528d,0x529b,0x4b54):log.append(['SFR A1 pulse',hex(code[pc+2])])
    m.stubs={0x2531:selread,0x115f6:lambda r:log.append(['delay',2])}
    m.observer=watch
    return m,log
def setup(m,typ,cmd,value,index=0,length=0):
    m.mem[0x153c:0x1546]=struct.pack('>BBBBHHH',typ&128,typ&96,typ&31,cmd,value,index,length)
def config(m,prior,new,flag,stop):
    m.mem[0x1496:0x1498]=prior.to_bytes(2,'big');m.mem[0x17]=flag
    setup(m,0,9,new)
    return m.run(0xcbd3,stop=stop)
def verify():
    report={}
    for prior in range(4):
        for new in (1,2,3):
            for flag in range(256):
                m,log=model()
                end=config(m,prior,new,flag,(0x4c10,0x4c16))
                assert end==(0x4c10 if prior!=0 and new!=prior and flag&128 else 0x4c16)
    report['switch_cases']=3072
    m,log=model()
    m.run(0x12ef3);assert m.mem[0x17]==0x48
    config(m,2,1,0x48,())
    assert m.mem[0x1496:0x1498]==b'\0\1'
    assert 0x4c10 not in m.trace and 0x2313 not in m.trace
    assert 0x241c not in m.io
    report['2to1_default']=log
    m,log=model()
    assert config(m,2,1,0x80,(0x2313,))==0x2313
    assert 0x4c10 in m.trace and 0x12a2b in m.trace
    report['2to1_bit7']=list(map(hex,m.trace))
    m,log=model()
    setup(m,0x80,8,0,0,1);m.mem[0x17]=0xc8
    assert m.run(0xcbd3,stop=(0xba35,))==0xba35 and m.mem[0x17]==0x48
    for cfg in (1,2,3):
        for cmd in (0x2a,0x81):
            m,log=model();m.mem[0x1497]=cfg
            setup(m,0xc0,cmd,0xfd if cmd==42 else 0x2414,1 if cmd==42 else 0,1 if cmd==42 else 4)
            end=m.run(0x7215,stop=(0x10000,0x4d83))
            assert end==(0x10000 if cfg==1 else 0x4d83)
            report[f'config{cfg}_{cmd:02x}']=hex(end)
    for val in (0,1):
        m,log=model()
        setup(m,0x40,0x81,0x241c,0,4)
        m.mem[0x8a8:0x8ac]=val.to_bytes(4,'little')
        m.mem[0xaa8:0xaac]=bytes.fromhex('00040004')
        m.bus.update({0x1100:0x41})
        m.run(0xde6b)
        assert m.io==[0x241c,0x1100] and m.bus[0x241c]==val and m.bus[0x1100]==0x80041
        assert not {0x4b2b,0x4b4e,0x2313,0x12a2b,0xf899,0x545e}.intersection(m.trace)
        report[f'gate{val}']=log
    for state in (0,1,2,3):
        for mask in range(256):
            m,log=model();m.mem[0x1670]=mask;m.mem[0x772]=state
            end=m.run(0x8d4d,stop=(0x8d6a,0x8d81))
            assert end==(0x8d6a if (mask&128 and state==3) or (mask&64 and state==2) else 0x8d81)
    report['gate_policy_cases']=1024
    m,log=model();m.mem[0x772]=2
    m.bus.update({0x1800:0x02000003,0x3e50:0x48})
    assert m.run(0x8d4d,stop=(0x2313,))==0x2313
    report['event_after_skip']=log
    # Re-enter the event path at the register test, using an injected event.
    # The event itself was not captured on the live device.
    for event in (0,4):
        m,log=model()
        m.mem[0x89d:0x8a1]=event.to_bytes(4,'big')
        m.mem[0x772]=2
        m.mem[0x1497]=1
        m.mem[0x1675]=1
        m.mem[0x1670]=0
        m.bus.update({0x1800:0x02000003,0x3e08:0,0x3e30:0x208,0x3e50:0x48})
        end=m.run(0x8d24,stop=(0x8dc5,0x2342))
        assert end==(0x2342 if event else 0x8dc5)
        assert (0x4b4e in m.trace)==bool(event) and (0x2313 in m.trace)==bool(event)
        assert (m.mem[0x772],m.mem[0x1497])==((0,0) if event else (2,1))
        assert 0x241c not in m.io
        assert [row[1] for row in log if row[0]=='SFR A1 pulse']==(['0x1','0x2','0x4'] if event else [])
        if event:assert m.bus[0x1800]==3
        report[f'event_{event}']=dict(path=log,speed_class=m.mem[0x772],configuration=m.mem[0x1497],gate_writes=m.io.count(0x241c))
    # Configuration selection and event cleanup both execute the same code.
    assert [l for l in report['2to1_default'] if l[0]=='SFR A1 pulse']==[l for l in report['event_4']['path'] if l[0]=='SFR A1 pulse']
    assert report['gate0'][0]==['write','0x241c','0x0']
    assert report['gate1'][0]==['write','0x241c','0x1']
    # Reproduce the D11/D14 event signature through mask, dispatch and speed write.
    paths=[]
    for mask in (0x3b7,0x3b3):
        for latch in (0,4):
            for inhibit in (0,1):
                m,log=model()
                m.mem[0xae]=inhibit;m.mem[0x772]=2;m.mem[0x1497]=1;m.mem[0x1675]=1
                m.bus.update({0x3418:mask,0x341c:latch,0x3404:0x61f1,0x1800:0x02000003,0x3e08:0,0x3e30:0x208,0x3e50:0x48})
                assert m.run(0x31f5,stop=(0x322b,))==0x322b
                masked=int.from_bytes(m.mem[0x885:0x889],'big')
                assert masked==(mask&latch)
                end=m.run(0x34e3,stop=(0x34f9,0x2342))
                taken=bool(masked) and not inhibit
                assert (end==0x2342)==taken
                assert (0x2313 in m.trace)==taken and (0x4b4e in m.trace)==taken
                assert 0x241c not in m.io
                if taken:
                    assert 0x8d4d in m.trace and 0x8d6a not in m.trace
                    assert not m.mem[0x772] and not m.mem[0x1497]
                    assert m.run(0x8d92,stop=(0x8dad,))==0x8dad
                    assert m.mem[0x772]==2 and m.mem[0x1497]==0 and m.bus[0x1800]==3
                paths.append(dict(mask=hex(mask),latch=latch,inhibit=inhibit,cleanup=taken))
    report['dispatch']=paths
    return report
if __name__=='__main__':
    result=verify()
    print('config branches',result['switch_cases'],'retry branches',result['gate_policy_cases'])
    print(result['2to1_default'])
    print(result['gate1'],result['event_after_skip'])
    (root/'build/ss-recovery/drop-trace.json').write_text(json.dumps(result,indent=2)+'\n')
