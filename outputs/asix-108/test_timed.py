from early import make
def execute(values,clock):
 b=make(47)[512:]
 m={};r=[0]*8;pc=0x4079;reads=0
 for _ in range(2000000):
    op=b[pc];pc+=1
    if op in (1,17):
        dest=int.from_bytes(b[pc:pc+2],'big');pc+=2
        if op==1:
            if dest==0x2d4c:assert a==0;break
            pc=dest
        elif dest==0x2531:
            assert r[7]==6;r[7]=clock(reads)&255
        else:
            assert dest==0x31aa and r[4:6]==[0x25,0x34]
            r[7]=values(reads);reads+=1
    elif op==0x90:d=int.from_bytes(b[pc:pc+3],'big');pc+=3
    elif op==0xe0:a=m[d]
    elif op==0xf0:assert 0x14a5<=d<=0x14bf;m[d]=a
    elif op==0xa3:d+=1
    elif op==0x15:assert b[pc]==0x82;d-=1;pc+=1
    elif op==0xcf:a,r[7]=r[7],a
    elif op==0xc3:cy=0
    elif op in (0x94,0x9f):
        v=b[pc] if op==0x94 else r[7];pc+=int(op==0x94)
        a-=v+cy;cy=int(a<0);a&=255
    elif op in (0xb4,0xbe):
        v=a if op==0xb4 else r[6];cy=int(v<b[pc]);pc+=2+(b[pc+1] if v!=b[pc] else 0)
    elif op in (0x40,0x50,0x70):
        pc+=1+(b[pc] if {0x40:cy,0x50:not cy,0x70:a}[op] else 0)
    elif op==0x20:assert b[pc]==0xe7;pc+=2+(b[pc+1] if a&128 else 0)
    elif op==0x24:a+=b[pc];pc+=1
    elif op==0xf5:assert b[pc]==0x82;pc+=1;d=(d&0xff00)+a
    elif op==0x04:a=(a+1)&255
    elif op==0x14:a-=1
    elif op==0x44:a|=b[pc];pc+=1
    elif op==0x54:a&=b[pc];pc+=1
    elif op==0x6e:a^=r[6]
    elif op==0xe4:a=0
    elif 0xe8<=op<=0xef:a=r[op-0xe8]
    elif 0xf8<=op<=0xff:r[op-0xf8]=a
    elif op==0x74:a=b[pc];pc+=1
    elif 0x78<=op<=0x7f:r[op-0x78]=b[pc];pc+=1
    else:raise ValueError(hex(pc),hex(op))
 else:raise ValueError('loop overflow')
 return reads,m[0x14ba],m[0x14bd],[m[0x14a5+k] for k in range(m[0x14bb])]
def check():
 assert execute(lambda i:6,lambda i:0)==(32768,6,0,[128])
 assert execute(lambda i:5,lambda i:200+i)==(110,5,110,[1])
 assert execute(lambda i:5+i%2,lambda i:0)[0]==21
 assert execute(lambda i: [5,5,6,6,5,6,1][i],lambda i:250+i)==(7,1,7,[1,131,5,134])
 for x in [0,1,7,15,255]:assert execute(lambda i:x,lambda i:0)[0]==1
 print('Timed state logger passed stop, rollover, full buffer and stalled clock cases')
if __name__=='__main__':check()
