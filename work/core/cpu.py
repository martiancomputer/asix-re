"""Offline byte interpreter for the ASIX R4 execution profile. No host/device I/O.
Models instruction behavior, not cycle timing. Unmapped operations fail closed.
"""
class Core:
 def __init__(self,code):
    self.code=code;self.pc=0;self.steps=0;self.peak=7;self.ram=bytearray(256)
    self.sfr=bytearray(256);self.sfr[0x81]=7;self.x=bytearray(65536)
    self.visited=set();self.reads=set();self.writes=set();self.xwrites=set()
    self.interrupts=0;self.last=0
 def width(self):return 3 if self.sfr[0x9d]&2 else 2
 def dptr(self):
    s=self.sfr
    return s[130]+256*s[131]+(65536*s[147] if self.width()==3 else 0)
 def setdp(self,v):
    self.sfr[130]=v&255;self.sfr[131]=(v>>8)&255
    if self.width()==3:self.sfr[147]=(v>>16)&255
 def read(self,i):
    if i<128:return self.ram[i]
    self.reads.add(i);return self.sfr[i]
 def put(self,i,v):
    if i<128:self.ram[i]=v&255
    else:self.sfr[i]=v&255;self.writes.add(i)
 def xread(self,i):return self.x[i]
 def xput(self,i,v):self.x[i]=v;self.xwrites.add(i)
 def bit(self,i):
    return (self.read(i&248 if i>=128 else 32+(i>>3))>>(i&7))&1
 def setbit(self,i,v):
    a=i&248 if i>=128 else 32+(i>>3);m=1<<(i&7)
    self.put(a,(self.read(a)&~m)|(m if v else 0))
 def push(self,v):
    sp=self.sfr[129]+1
    if sp>255:raise OverflowError('SP wrap')
    self.peak=max(sp,self.peak);self.sfr[129]=sp;self.ram[sp]=v&255
 def pop(self):
    sp=self.sfr[129]
    if sp==0:raise OverflowError('SP underflow')
    self.sfr[129]=sp-1;return self.ram[sp]
 def call(self,to):
    for n in range(self.width()):self.push(self.pc>>(8*n))
    self.pc=to
 def interrupt(self,vector):
    if not self.bit(0xaf):raise RuntimeError('EA clear')
    self.call(vector);self.interrupts+=1
 def fetch(self,n=1):
    p=self.pc;self.pc+=n
    if self.pc>len(self.code):raise IndexError(f'code at {p:x}')
    if n==1:return self.code[p]
    return int.from_bytes(self.code[p:p+n],'big')
 def branch(self,cond):
    delta=self.fetch()
    if cond:self.pc+=delta-256 if delta&128 else delta
 def step(self):
    self.steps+=1;self.last=self.pc;self.visited.add(self.pc)
    o=self.fetch();n=o&15;family=o>>4
    s=self.sfr;r=self.ram;a=s[224];psw=s[208];c=psw>>7;bank=psw&24
    idx=bank+(o&7);ri=r[bank+(o&1)]
    if o==0:pass
    elif o&31 in (1,17):
        wide=self.width()==3
        tgt=self.fetch(2 if wide else 1)|((o>>5)<<(16 if wide else 8))|(self.pc&~(0x7ffff if wide else 0x7ff))
        if o&16:self.call(tgt)
        else:self.pc=tgt
    elif o in (2,18):
        tgt=self.fetch(self.width())
        if o==2:self.pc=tgt
        else:self.call(tgt)
    elif o in (34,50):
        t=0
        for _ in range(self.width()):t=t*256+self.pop()
        self.pc=t
        if o==50:self.interrupts-=1
    elif o in (0x10,0x20,0x30):
        k=self.fetch();v=self.bit(k)
        if o==0x10 and v:self.setbit(k,0)
        self.branch(not v if o==0x30 else v)
    elif o in (0x40,0x50,0x60,0x70,0x80):self.branch({64:c,80:not c,96:not a,112:a,128:True}[o])
    elif o==0x73:self.pc=self.dptr()+a
    elif o==0x90:self.setdp(self.fetch(self.width()))
    elif o==0xa3:self.setdp(self.dptr()+1)
    elif o in (0x83,0x93):s[224]=self.code[(self.pc if o==0x83 else self.dptr())+a]
    elif o in (0xe0,0xf0,0xe2,0xe3,0xf2,0xf3):
        addr=self.dptr() if n==0 else (s[160]<<8)|ri
        if family==14:s[224]=self.xread(addr)
        else:self.xput(addr,a)
    elif o in (0xe4,0xf4):s[224]=0 if o==0xe4 else a^255
    elif o in (0x03,0x13,0x23,0x33):
        if o&32:s[224]=(a*2+(c if o&16 else a>>7))&255;carry=a>>7
        else:s[224]=(a>>1)|((c if o&16 else a&1)<<7);carry=a&1
        if o&16:self.setbit(215,carry)
    elif o==0xc4:s[224]=(a>>4)|((a&15)<<4)
    elif o in (0x84,0xa4):
        b=s[240]
        if o==0xa4:s[224]=a*b&255;s[240]=a*b>>8;overflow=a*b>255
        elif b:s[224],s[240]=divmod(a,b);overflow=False
        else:overflow=True
        self.setbit(215,0);self.setbit(210,overflow)
    elif o==0xd4:
        v=a+(6 if a&15>9 or psw&64 else 0)
        if v>159 or c:v+=96
        s[224]=v&255;self.setbit(215,c or v>255)
    elif o in (0xc0,0xd0):
        k=self.fetch()
        if o==0xc0:self.push(self.read(k))
        else:self.put(k,self.pop())
    elif o in (0x72,0x82,0xa0,0xb0):
        v=self.bit(self.fetch())^(o in (0xa0,0xb0))
        self.setbit(215,c|v if o in (0x72,0xa0) else c&v)
    elif o==0x92:self.setbit(self.fetch(),c)
    elif o==0xa2:self.setbit(215,self.bit(self.fetch()))
    elif o in (0xb2,0xc2,0xd2,0xb3,0xc3,0xd3):
        k=215 if n==3 else self.fetch()
        self.setbit(k,(1-self.bit(k)) if family==11 else family==13)
    elif family in (0,1) and n>=4:
        d=1 if family==0 else -1
        if n==4:s[224]=(a+d)&255
        elif n==5:k=self.fetch();self.put(k,self.read(k)+d)
        else:k=idx if n>=8 else ri;r[k]=(r[k]+d)&255
    elif family in (4,5,6) and n in (2,3):
        k=self.fetch();v=self.fetch() if n==3 else a;old=self.read(k)
        self.put(k,(old|v,old&v,old^v)[family-4])
    elif family in (2,3,4,5,6,9) and n>=4:
        v=self.fetch() if n==4 else self.read(self.fetch()) if n==5 else r[ri if n<8 else idx]
        if family in (4,5,6):s[224]=(a|v,a&v,a^v)[family-4]
        else:
            carry=c if family!=2 else 0
            sign=-1 if family==9 else 1
            val=a+sign*(v+carry)
            s[224]=val&255
            self.setbit(215,val<0 or val>255)
            nyb=(a&15)+sign*((v&15)+carry)
            self.setbit(214,nyb<0 or nyb>15)
            sv=(a if a<128 else a-256)+sign*((v if v<128 else v-256)+carry)
            self.setbit(210,sv< -128 or sv>127)
    elif family==7 and n>=4:
        if n==4:s[224]=self.fetch()
        elif n==5:self.put(self.fetch(),self.fetch())
        else:r[ri if n<8 else idx]=self.fetch()
    elif family==8 and n>=5:
        v=self.read(self.fetch()) if n==5 else r[ri if n<8 else idx]
        self.put(self.fetch(),v)
    elif family==10 and n>=6:r[ri if n<8 else idx]=self.read(self.fetch())
    elif family==11 and n>=4:
        x=a if n<6 else r[ri if n<8 else idx];y=self.read(self.fetch()) if n==5 else self.fetch()
        self.setbit(215,x<y);self.branch(x!=y)
    elif family==12 and n>=5:
        if n==5:k=self.fetch();s[224]=self.read(k);self.put(k,a)
        else:k=idx if n>=8 else ri;s[224],r[k]=r[k],a
    elif family==13 and n>=5:
        if n in (6,7):s[224],r[ri]=(a&240)|(r[ri]&15),(r[ri]&240)|(a&15)
        else:
            k=self.fetch() if n==5 else idx
            val=(self.read(k)-1)&255;self.put(k,val);self.branch(val!=0)
    elif family==14 and n>=5:s[224]=self.read(self.fetch()) if n==5 else r[ri if n<8 else idx]
    elif family==15 and n>=5:
        if n==5:self.put(self.fetch(),a)
        else:r[ri if n<8 else idx]=a
    else:raise ValueError(f'unsupported {o:02x} at {self.last:05x}')
    s[208]=(s[208]&254)|(s[224].bit_count()&1)
 def until(self,stops,budget=2000000):
    for _ in range(budget):
        if self.pc in stops:return self.pc
        self.step()
    raise TimeoutError(f'budget, pc={self.pc:05x}')
