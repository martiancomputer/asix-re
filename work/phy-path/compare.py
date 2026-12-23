import itertools
from replay import *
import ctypes as ct,random,subprocess,tempfile
R=ct.CFUNCTYPE(ct.c_uint,ct.c_uint)
W=ct.CFUNCTYPE(None,ct.c_uint,ct.c_uint)
P=ct.CFUNCTYPE(ct.c_int,ct.c_uint,ct.c_uint,ct.c_uint)
T=ct.CFUNCTYPE(None,ct.c_uint)
class B(ct.Structure):
 _fields_=[('read',R),('write',W),('wait',P),('timeout',T)]
here=Path(__file__).resolve().parent
rng=random.Random(9074)
with tempfile.TemporaryDirectory() as d:
 so=Path(d)/'test.so'
 subprocess.run(['cc','-std=c11','-fPIC','-shared','-Wall','-Wextra','-Werror',str(here/'r4_startup.c'),'-o',str(so)],check=True)
 lib=ct.CDLL(str(so));lib.startup.argtypes=[B,ct.POINTER(ct.c_ubyte)];lib.startup.restype=None
 for i in range(256):
    data={k:rng.getrandbits(32) for k in initial}
    data[-1]=i%8 # supply hardware speed independently of the 1800 store
    ctx=mem|{0x1674:i,0xa5:rng.randrange(256),0xa6:rng.randrange(256),0x1677:rng.randrange(256)}
    if i%3==0:ctx[0xa5]=0
    for k in range(0x167a,0x167d):ctx[k]=rng.randrange(256)
    z=execute(0x9074,(0x90b3,),data,ctx,1)
    x=(ct.c_ubyte*8192)()
    for k,v in ctx.items():x[k]=v
    bus=Bus(data);errors=[]
    funcs=B(R(bus.__getitem__),W(bus.__setitem__),P(lambda k,m,v:(bus[k]&m)==v),T(errors.append))
    lib.startup(funcs,x)
    for j,(a,b) in enumerate(itertools.zip_longest(bus.events,z.bus.events)):
        assert a==b,(i,j,a,b)
    assert len(errors)==z.trace.count(0x178c)
 print('PASS compiled C versus offline R4, all bus events, 256 seeded input sets')
