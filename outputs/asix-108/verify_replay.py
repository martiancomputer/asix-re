from early import *
def test(b,index,spaced=False):
    pc=0x913c
    stack=[]
    mem={0x14bd:index}
    ops=[];raw=[]
    # Model stock 31aa, 4534, 4d69, 90bb, 2d4c calls at their traced boundaries.
    mask=None
    loops=0;delay_counts=[]
    for _ in range(140000):
        op=b[pc];pc+=1
        if op in [1,17]:
            t=int.from_bytes(b[pc:pc+2],'big');pc+=2
            if op==17:stack.append(pc)
            if t==0x31aa:
                assert (r4,r5)==(0x25,0x34)
                delay_counts.append(loops);loops=0;r7=len(raw)+1;raw.append(r7);ops.append('sample')
            elif t==0x4534:mask=1
            elif t in [0x4d69,0x90bb]:
                assert mask==1;mask=None
                ops.append('clear' if t==0x4d69 else 'set')
            elif t==0x2d4c:assert a==0;ops.append('stage-zero')
            else:pc=t;continue
            pc=stack.pop()
        elif op==0x7a:r2=b[pc];pc+=1
        elif op==0x7b:r3=b[pc];pc+=1
        elif op in (0xda,0xdb):
            if op==0xdb:loops+=1;r3=(r3-1)&255;v=r3
            else:r2=(r2-1)&255;v=r2
            pc+=1+(b[pc]-256 if v else 0)
        elif op==0x22:pc=stack.pop()
        elif op==0x90:d=int.from_bytes(b[pc:pc+3],'big');pc+=3
        elif op==0x7d:r5=b[pc];pc+=1
        elif op==0x7c:r4=b[pc];pc+=1
        elif op==0xe0:a=mem[d]
        elif op==0xf0:mem[d]=a
        elif op==0xb4:carry=a<b[pc];assert b[pc+1]==0;pc+=2
        elif op==0x50:pc+=1+(0 if carry else b[pc])
        elif op==0x24:a+=b[pc];pc+=1
        elif op==0xf5:assert b[pc]==0x82;pc+=1;d=(d&0xff00)+a
        elif op==0xef:a=r7
        elif op==0xe4:a=0
        elif op==4:a+=1
        elif op==0:pass
        else:raise ValueError(hex(pc))
        if pc==0x9140:break
    assert not stack and pc==0x9140
    if spaced:
        assert delay_counts==[0]*4+[256*(2**i) for i in range(1,9)]
        assert ops==['sample']*12+['stage-zero']
    else:assert ops==['sample']*4+['clear']+['sample']*4+['set']+['sample']*4+['stage-zero']
    assert mem=={0x14bd:max(index,12),**{0x14a5+i:i-index+1 for i in range(index,12)}}
if __name__=='__main__':
    b=make(45)[512:]
    for i in range(256):test(b,i)
    print('256 bounded replay paths verified')
    for i in [0,1,10,11,12,13,255]:test(make(46)[512:],i,True)
    print('7 spaced paths verified')
