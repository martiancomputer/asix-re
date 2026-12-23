"""Sample only addresses seen in controller initialization and status reads."""
from startup import *
def sample_regs(d):
    # Existing register read targets from 90e6, 108e5, 2d58, 92a7, 4894.
    targets=(0x1800,0x3404,0x3444,0x3e10,0x3e14,0x3e50,0x1030,0x1034,0x260c,0x2610,0x241c,0x3414,0x2410,0x180c,0x1c84,0x2534,0x253c,0x3418,0x1088)
    u.idle(d)
    orig=u.cfg(d)
    try:
        u.configure(d,1)
        prev={}
        for i in range(10):
            s={}
            for a in targets:
                v=bytes(d.ctrl_transfer(192,129,a,0,4,timeout=800))
                if len(v)!=4:raise ValueError('short transfer')
                s[f'{a:04x}']=v[::-1].hex()
            if not any(int(x,16) for x in s.values()):raise RuntimeError('empty bank')
            if prev!=s:event('registers',sample=i,delta={k:v for k,v in s.items() if prev.get(k)!=v})
            prev=s
            time.sleep(.04)
    finally:u.configure(d,orig)
if __name__=='__main__':
    u.start=time.monotonic()
    with (root/'.auto-d16.lock').open('a') as lock,(root/f'after-{time.time_ns()}.jsonl').open('x') as u.log:
        fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
        print(u.log.name)
        d=u.device();trace(d);sample_regs(d)
