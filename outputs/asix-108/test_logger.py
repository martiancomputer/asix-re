from early import checked
b=checked(35)[512:]
def execute(addr,mask,status,count):
 pc=0x427f
 r=list(bytes(4)+status.to_bytes(4,'big'))
 m=dict(enumerate(addr.to_bytes(2,'big')+mask.to_bytes(4,'big'),0x8aa))
 m[0x14bd]=count
 for _ in range(100):
    if pc==0xa9e5:break
    op=b[pc];pc+=1
    if op==0x90:d=int.from_bytes(b[pc:pc+3],'big');pc+=3
    elif op==0x01:pc=int.from_bytes(b[pc:pc+2],'big')
    elif op==0xe0:a=m[d]
    elif op==0xf0:m[d]=a
    elif op==0xa3:d+=1
    elif op==0x64:a^=b[pc];pc+=1
    elif op==0x54:a&=b[pc];pc+=1
    elif op==0x24:a+=b[pc];pc+=1
    elif op==0x04:a+=1
    elif op==0x23:a=(a*2+a//128)%256
    elif op==0x03:a=a//2+(a%2)*128
    elif op==0xc4:a=(a*16+a//16)%256
    elif op in (0x60,0x70):pc+=1+(b[pc] if bool(a)==(op==0x70) else 0)
    elif op==0xf5:assert b[pc]==0x82;pc+=1;d=(d&0xff00)+a
    elif 0xe8<=op<=0xef:a=r[op-0xe8]
    elif 0xf8<=op<=0xff:r[op-0xf8]=a
    elif 0x48<=op<=0x4f:a|=r[op-0x48]
    else:raise ValueError(hex(op))
 assert pc==0xa9e5 and d==0x8ac and bytes(r[4:])==status.to_bytes(4,'big')
 written={k:v for k,v in m.items() if k>=0x1400}
 expected={0x14bd:count}
 if addr==0x3e10 and count<8:
    expected[0x14bd]+=1
    if count<6:
        expected[0x14a5+2*count]={1024:32,65536:16,4:4,8:8}[mask]
        expected[0x14a6+2*count]=((status>>24&1)<<7)|((status>>16&1)<<6)|((status>>10&1)<<5)|(status&15)
 assert expected==written
for i in range(256):
 for a in (0x3e10,0x3e14,0x1810):
    for mask in (1024,65536,4,8):
        for v in (0x01013f0f,0xc0003f0e,0x00003f03,0xffffffff):execute(a,mask,v,i)
print('12288 logger cases passed')
