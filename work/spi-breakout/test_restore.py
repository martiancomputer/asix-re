from restore_stock import *
class Fake:
    def __init__(self,data):
        self.v=bytearray(data);self.ops=[]
    def cmd(self,n):return {2:ID,3:b'\0'}[n]
    def read(self,a,n):return self.v[a:a+n]
    def write_op(self,op,a,data=b''):
        self.ops.append((op,a))
        if op==9:
            assert not a%SECTOR
            self.v[a:a+SECTOR]=b'\xff'*SECTOR
        else:
            assert op==8 and len(data)==PAGE and not a%PAGE
            assert all((x&y)==y for x,y in zip(self.v[a:a+PAGE],data))
            self.v[a:a+PAGE]=data
s=stock()
x=(root/'outputs/asix-108/diag108-d47.bin').read_bytes()+s[END:]
o=plan(x,x,s)
assert len(o)==10 and o[-1]==0 and not plan(s,s,s)
fake=Fake(x)
program(fake,x,s,o)
assert fake.v==s and fake.ops[-1]==(8,0)
print('offline verified',len(fake.ops),'operations',sum(op==9 for op,_ in fake.ops),'erases')
for a,b,c in [(x,s,s),(x[:-1],x[:-1],s),(x[:-1]+b'0',x[:-1]+b'0',s),(x,x,x),(bytes(CAP),bytes(CAP),s),(b'\xff'*CAP,b'\xff'*CAP,s)]:
    try:plan(a,b,c)
    except RuntimeError:continue
    raise AssertionError
print('six unsafe cases refused')
