"""Record ordered writes via the stock controller transport. No changes to register data."""
from pathlib import Path
from variants import H,sha,root
def patch_post(n,b,stock,put,hook):
    assert n in (36,37,38)
    off=(n-36)*13
    # Retire poll and speed-state slots, keep sticky speed hooks.
    for a,l in [(0x3563,3),(0x3595,3),(0x35cb,3),(0x3586,3),(0x8d99,20)]:
        put(a,l,stock[a:a+l])
    # Start at 907D. 14BF holds 0x80 + number of staged writes, saturated.
    hook(0x907d,0x343a)
    put(0x343a,17,H('900014bf 7480 f0 0190e6'))
    # At 2CB1 the stock transport has saved PSW, excluded interrupts and
    # loaded R2:R3=target and R4:R7=data. Restore PSW before resuming.
    assert b[0x2cb1:0x2cb5]==H('90000dff')
    put(0x2cb1,4,H('014079'))
    put(0x4079,28,H('c0d0 900014bf e0 30e710 c3 94')+bytes([128+off])+H('4008 b40d00 5006 01427f 01414f 8056'))
    # Store address as low then high, no carry into DPH, index strictly below 13.
    put(0x427f,22,H('23 24a5 f582 eb f0 a3 ea f0 01414f'))
    put(0x414f,23,H('900014bf e0 04 f0 0140eb'))
    put(0x40eb,23,H('d0d0 90000dff 012cb5'))
    # Keep first position of 92AE. A is overwritten by 7483 and DPTR by 92FD.
    assert b[0x92ae:0x92b1]==H('117483')
    put(0x92ae,3,H('113eca'))
    put(0x3eca,24,H('900014c0 e0 7005 1582 e0 a3 f0 017483'))
    put(0x33fb,17,b'')
    put(0x8daf,22,b'')
def decode_post(n,v):
    off=(n-36)*13
    return dict(offset=off,count=v[34]-128,first_speed_after=v[35]-128,
        writes=[f'{v[i+1]:02x}{v[i]:02x}' for i in range(8,8+2*max(0,min(v[34]-128-off,13)),2)])
def check_post(n,b,listing):
    for op in ('004080 JNB 0xe7,0x004093','004086 JC 0x004090','00408b JNC 0x004093','004093 SJMP 0x0040eb','0040eb POP PSW','002cb1 AJMP 0x004079','00907d ACALL 0x00343a','0092ae ACALL 0x003eca'):
        assert op in listing,op
    for i in range(256):
        for c in (0,1):
            emulate(n,b,i,c)
def emulate(n,b,i,c):
    m={0x14bf:i}
    pc=0x2cb1; stack=[]
    carry=c
    for _ in range(48):
        if pc==0x2cb5:break
        op=b[pc];pc+=1
        if op==1:pc=int.from_bytes(b[pc:pc+2],'big')
        elif op==0x90:d=int.from_bytes(b[pc:pc+3],'big');pc+=3
        elif op==0xc0:assert b[pc]==0xd0;pc+=1;stack.append(carry)
        elif op==0xd0:assert b[pc]==0xd0;pc+=1;carry=stack.pop()
        elif op==0xe0:a=m[d]
        elif op==0xf0:m[d]=a
        elif op==0xeb:a=0x54
        elif op==0xea:a=0x25
        elif op==0x30:assert b[pc]==0xe7;pc+=2+(b[pc+1] if a<128 else 0)
        elif op==0xc3:carry=0
        elif op==0x94:a-=b[pc]+carry;pc+=1;carry=int(a<0);a&=255
        elif op==0xb4:carry=int(a<b[pc]);assert b[pc+1]==0;pc+=2
        elif op in (0x40,0x50,0x80):pc+=1+(b[pc] if op==0x80 or carry==(op==0x40) else 0)
        elif op==0x23:a=(a*2+a//128)%256
        elif op==0x24:a+=b[pc];pc+=1;carry=int(a>255);a&=255
        elif op==0xf5:assert b[pc]==0x82;pc+=1;d=(d&0xff00)+a
        elif op==0xa3:d+=1
        elif op==4:a+=1
        else:raise ValueError(hex(pc))
    assert pc==0x2cb5 and d==0xdff and carry==c and not stack
    offset=13*(n-36)
    expected={0x14bf:i+int(128<=i<141+offset)}
    if 128+offset<=i<141+offset:
        slot=0x14a5+2*(i-128-offset)
        expected.update({slot:0x54,slot+1:0x25})
    assert m==expected
def stage(n,b,stock,put,hook):
    assert n in (39,40)
    reg={39:0x1800,40:0x2534}[n]
    for a,t,size,dst,old,tail in [
        (0x913c,0x414f,23,0xa5,'e4112d4c','e4012d4c'),
        (0x916e,0x427f,22,0xa9,'1191b2','0191b2'),
        (0x90a3,0x40eb,23,0xad,'3109bf','2109bf'),
        (0x90a6,0x3eca,24,0xbd,'11929f','01929f')]:
        assert b[a:a+len(H(old))]==stock[a:a+len(H(old))]==H(old)
        put(a,len(H(old)),bytes([17,t>>8,t&255]))
        put(t,size,bytes([125,reg&255,124,reg>>8])+H('1131aa900014')+bytes([dst])+H('110ba8')+H(tail))
    put(0x343a,17,b'')
def transitions(n,b,stock,put,hook):
    def sample(dst):
        return H('7d347c251131aa900014')+bytes([dst])+H('110ba8')
    assert n==41
    hook(0x9136,0x414f)
    put(0x414f,23,sample(0xa5)+H('014534'))
    assert b[0x913c:0x9140]==H('e4112d4c')
    put(0x913c,4,H('11427f'))
    put(0x427f,22,sample(0xa9)+H('0140eb'))
    put(0x40eb,23,sample(0xad)+H('e4012d4c'))
    hook(0x916e,0x3eca)
    put(0x3eca,24,sample(0xbd)+H('0191b2'))
    put(0x343a,17,b'')
def speed_samples(b,stock,put):
    # Sample 2534 at the entry to each stock address setup, then restore
    # R5:R4. Each is immediately followed by 31AA which overwrites A,R4:R7.
    put(0x343a,17,H('7d347c250131aa 7d007c1822 7d047c3422'))
    for a,t,size,dst in [(0x92a7,0x414f,23,0xa5),(0x109db,0x427f,22,0xa9),(0x33a8,0x40eb,23,0xad),(0x8d92,0x3eca,24,0xbd)]:
        assert b[a:a+7]==H('7d047c341131aa' if a==0x8d92 else '7d007c181131aa')
        put(a,4,bytes([17,t>>8,t&255]))
        code=H('11343a900014')+bytes([dst])+H('e0047002eff0 a3eff0')
        if size>=23:code+=H('a3e004f0')
        put(t,size,code+H('013446' if a==0x8d92 else '013441'))
def burst(b,stock,put,hook):
    # No loop. Eight reads while the original zero write is delayed. Masked index
    # cannot reach past 14AC. 2D4C clears all four data bytes at exit.
    hook(0x9136,0x427f)
    put(0x427f,22,H('7d347c251131aa900014ad eff0 014534'))
    assert b[0x913c:0x9140]==H('e4112d4c')
    put(0x913c,4,H('11414f'))
    # Save old and staged 241C low bytes before the first extra read.
    put(0x414f,23,H('90000bf3 e0 900014af f0 a3 e528 f0')+H('11343a')*2+H('0140eb'))
    put(0x40eb,23,H('11343a')*6+H('e4012d4c'))
    put(0x343a,17,H('7d347c251131aa 900014bd e0 5407 013eca'))
    put(0x3eca,24,H('24a5 f582 ef f0 900014bd e0 04 f0 22'))
def split(b,stock,put,hook):
    hook(0x9136,0x427f)
    put(0x427f,22,H('11343a')*4+H('014534'))
    assert b[0x913c:0x9140]==H('e4112d4c')
    put(0x913c,4,H('11414f'))
    put(0x414f,23,H('11343a')*4+H('e4012d4c'))
    # Record native branch configuration 1670 and preceding state 772.
    assert b[0x8d4d:0x8d52]==H('90001670e0')
    put(0x8d4d,5,H('1140eb'))
    put(0x40eb,23,H('90000772 e0 900014ad f0 90001670 e0 900014af f0 22'))
    put(0x343a,17,H('7d347c251131aa 900014bd e0 5407 013eca'))
    put(0x3eca,24,H('24a5 f582 ef f0 900014bd e0 04 f0 22'))
def replay(b,stock,put,hook):
    # One clear and set, same helpers as 8D6A/8D7B. No loop or delay routine.
    assert stock[0x8d6a:0x8d70]==H('114534114d69')
    assert stock[0x8d7b:0x8d81]==H('1145341190bb')
    assert stock[0x4d69:0x4d70]==H('7f1c7e24014a4d')
    assert b[0x913c:0x9140]==H('e4112d4c')
    put(0x913c,4,H('11414f'))
    samples=H('11343a')*4
    put(0x414f,23,samples+stock[0x8d6a:0x8d70]+H('01427f'))
    put(0x427f,22,samples+stock[0x8d7b:0x8d81]+H('0140eb'))
    put(0x40eb,23,samples+H('e4012d4c'))
    put(0x343a,17,H('7d347c251131aa 900014bd e0 013eca'))
    put(0x3eca,24,H('b40c00 500d 24a5 f582 ef f0 900014bd e0 04 f0 22'))
def spaced(b,stock,put,hook):
    # Four consecutive reads, then 8 reads after exponentially spaced bounded delays.
    # R2 and R3 are overwritten by the original following controller transaction.
    assert b[0x913c:0x9140]==H('e4112d4c')
    put(0x913c,4,H('11414f'))
    def delay(k):return bytes([0x7a,k])+H('11343a')
    put(0x414f,23,H('113440')*4+delay(2)+H('0140eb'))
    put(0x40eb,23,b''.join(delay(k) for k in (4,8,16,32))+H('01427f'))
    put(0x427f,22,b''.join(delay(k) for k in (64,128,0))+H('e4012d4c'))
    put(0x343a,17,H('7b00 dbfe dafc 7d347c251131aa 013eca'))
    put(0x3eca,24,H('900014bd e0 b40c00 500d 24a5 f582 ef f0 900014bd e0 04 f0 22'))
def timed(b,stock,put):
    # R6=low six bits of 2534. R5=elapsed selector-06 ticks (modulo 256).
    # BA=last state, BB=length, BC=start, BD=elapsed, BE:BF=loop watchdog.
    for a,l in [(0x3563,3),(0x3595,3),(0x35cb,3),(0x3586,3),(0x8d99,20)]:
        put(a,l,stock[a:a+l])
    assert b[0x913c:0x9140]==H('e4112d4c')
    put(0x913c,4,H('114079'))
    # Start and zero all counters without relying on the descriptor initializer.
    put(0x4079,28,H('7f06 112531 900014ba 74ff f0 a3 e4 f0 a3 ef f0 a3 e4 f0 a3 f0 a3 f0 01427f'))
    put(0x427f,22,H('7d347c25 1131aa ef543f fe 7f06 112531 018daf'))
    put(0x8daf,22,H('900014bc e0 cf c3 9f a3 f0 fd c3 946e 4003 01343a 0140eb'))
    put(0x40eb,23,H('900014ba e0 6e 7003 01414f ee f0 be0504 ed 013eca 0133fb'))
    put(0x33fb,17,H('be0606 ed4480 013eca 01343a'))
    put(0x3eca,24,H('fc a3 e0 b41400 500d 04 f0 14 24a5 f582 ec f0 01414f 00 01343a'))
    # Limit to 32768 reads even if the timer stalls.
    put(0x414f,23,H('900014bf e0 04 f0 70'+'08 1582 e0 04 f0 20e703 01427f 01343a'))
    put(0x343a,17,H('e4012d4c'))
