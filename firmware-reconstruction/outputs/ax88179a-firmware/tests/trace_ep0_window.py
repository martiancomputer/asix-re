"""Replay R4's control-IN completion loop on synthetic status words.
The branch inputs are test vectors. They were not sampled during a disconnect.
"""
import itertools,json
from trace_r4_drop import model,root

def replay(speed, status, mask, hsevent, ssevent, timeout):
    m,ops=model()
    m.mem[0x772]=speed
    m.mem[0x1497]=1
    m.mem[0xbce]=0
    m.mem[0xc:0x10]=bytes.fromhex('00100004')
    m.bus.update({0x1080:status,0x1084:mask,0x341c:hsevent,0x2540:ssevent})
    # Only the clock copy and time comparison use substitutes here.
    m.stubs[0x42b1]=lambda r:None
    m.stubs[0x42b8]=lambda r:r.__setitem__(7,int(timeout))
    # Stop at the next data chunk, debug print after the abort, or
    # the error handler. The poll-back edge is intercepted on its second visit.
    class Stop:
        def __contains__(self,pc):
            return pc in (0xb4fa,0xb605,0xb6b9,0xb69a) or (pc==0xb5c3 and pc in m.trace)
    end=m.run(0xb5c3,stop=Stop())
    path={0xb4fa:'advance',0xb605:'clear_transfer',0xb6b9:'event_exit',0xb69a:'timeout',0xb5c3:'wait'}[end]
    masked=status&mask
    event=(ssevent&0x10000) if speed==1 else (hsevent&0x20)
    expected=('clear_transfer' if masked&0x10000 else 'advance' if masked&1 else
            'event_exit' if event else 'timeout' if timeout else 'wait')
    assert path==expected,(path,expected,ops)
    assert m.mem[0x772]==speed and m.mem[0x1497]==1
    assert not any(x in m.trace for x in (0x2313,0x4b4e,0x8d8f))
    assert m.io==[0x1080]
    ack=0x10000 if masked&0x10000 else masked&1
    assert m.bus[0x1080]==ack
    if path=='clear_transfer':
        assert 0x1799 in m.trace and not any(m.mem[0xc:0x10])
    assert m.mem[0xbce]==(path=='event_exit')
    return path
def check_gate():
    cases=0
    for addr in [0x2414,0x2534,0x241c]:
        for val in (1,4,6,0x100,0x3fff0101):
            m,_=model()
            m.mem[0x1497]=1
            m.mem[0x153c:0x1546]=bytes([128,64,0,129])+addr.to_bytes(2,'big')+bytes.fromhex('00000004')
            m.bus.update({addr:val,0x1100:0x41})
            assert m.run(0x7215,stop=(0xb4cf,))==0xb4cf
            assert m.mem[0x8a8:0x8ac]==val.to_bytes(4,'little')
            assert m.mem[0xbce]==0 and m.io==[0x1100] and m.bus[0x1100]==0x120041
            assert m.mem[0x1497]==1
            cases+=1
    return cases
if __name__=='__main__':
    assert __debug__
    count=check_gate()
    paths={}
    for case in itertools.product((0,1,2,3),(0,1,4,0x10000,0x10001,0xffffffff),
                                  (0,1,0x10000,0x10001,0xffffffff),(0,4,0x20,0x24),
                                  (0,2,0x10000,0x10002),(0,1)):
        key=replay(*case)
        paths[key]=paths.get(key,0)+1
    print('Read command paths',count,'completion paths',sum(paths.values()),paths)
    print('HS 341C bit 2 alone',replay(2,0,0x10001,4,0,False))
    print('HS 341C bit 5 alone',replay(2,0,0x10001,32,0,False))
    (root/'build/ss-recovery/ep0-window.json').write_text(json.dumps(dict(read_cases=count,completion_cases=sum(paths.values()),branches=paths),indent=2)+'\n')
