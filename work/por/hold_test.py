"""Host-only scheduler with R4 instruction replay at its two action boundaries."""
from replay import Model,out
import csv,ctypes as C,tempfile,subprocess
from pathlib import Path
u=C.c_uint
class Hold(C.Structure):
    _fields_=[('start',C.c_uint16),('budget',C.c_uint32),('state',C.c_uint8)]
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'hold.so'
    subprocess.run(['cc','-std=c11','-Wall','-Wextra','-Werror','-shared','-fPIC',str(Path(__file__).with_name('hold.c')),'-o',str(path)],check=True)
    step=C.CDLL(str(path)).step
    step.argtypes=[C.POINTER(Hold),u,C.c_uint16,C.c_uint16,u,u,u];step.restype=u
    with open(out/'hold-results.csv','w') as f:
        w=csv.writer(f);w.writerow(['policy','requested_ticks','initial_clock','park_calls','init_at_tick','3E98_model_writes','241C_model_writes'])
        for mode in range(3):
            for duration in (0,100,250,500,750,1000):
                for start in (0,65300):
                    c=Model();h=Hold();actions=[]
                    for t in range(duration+10):
                        act=step(h,mode,start+t,duration,1,0,1)
                        if not act:continue
                        actions.append((t,act))
                        if act==1:
                            c.go(0x9233)
                            assert c.mem[0x76f]==1 and c.bus[0,0x241c]==0
                        elif act==2:c.go(0xc342,0xc345,arg=1)
                        elif act==3:
                            c.go(0xa324)
                            assert c.mem[0x76f]==0
                        else:raise AssertionError(act)
                    writes=lambda address:[v for k,a,v in c.events if k=='controller-write' and a==address]
                    assert writes(0x241c)==[1] and writes(0x3e98)==[1,0]
                    assert actions==([(0,2)] if not (mode and duration) else [(duration,2)] if mode==1 else [(0,1),(duration,3)])
                    w.writerow([('stock','wait','park')[mode],duration,start,len(actions)-1,actions[-1][0],'1 then 0','1'])
    for mode in (1,2):
        h=Hold();step(h,mode,0,500,1,0,1)
        assert step(h,mode,1,500,1,1,1)==4 and step(h,mode,500,500,1,0,1)==0
        h=Hold();assert step(h,mode,0,500,0,0,1)==4
        h=Hold();assert step(h,mode,0,500,1,0,0)==2
        h=Hold();step(h,mode,0,500,1,0,1)
        for _ in range(65535):assert step(h,mode,0,500,1,0,1)==0
        assert step(h,mode,0,500,1,0,1)==mode+1
    print('PASS 36 combinations including clock wrap; active-link protection, stalled timebase and one-shot exit passed')
