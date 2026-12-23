"""Offline USB transport failure-injection tests. No real device calls."""
import tempfile, unittest, json
from unittest.mock import patch
from pathlib import Path
from contextlib import ExitStack,redirect_stdout
from io import StringIO
import r4_reconnect as r
class Session:
    bcdDevice=512
    bus=1
    port_numbers=(1,)
    address=25
    def __init__(self,folder):
        self.hs=folder/'hs'
        self.hs.mkdir()
        for n,s in [('serial','synthetic'),('devnum','25'),('speed','480'),('bConfigurationValue','2')]:
            (self.hs/n).write_text(s)
        net=self.hs/'interface/net/test'
        net.mkdir(parents=True)
        (net/'carrier').write_text('0')
        p=folder/'usb2/power';p.mkdir(parents=True)
        (p/'runtime_status').write_text('active')
        self.driver=True;self.commands=[];self.configs=[];self.time=0
        self.words={k:int(v,16) for k,v in r.ref.items()}
        self.fail=False
    def is_kernel_driver_active(self,_):return self.driver
    def attach_kernel_driver(self,_):self.driver=True
    def detach_kernel_driver(self,_):self.driver=False
    def set_configuration(self,n):
        self.configs.append(n)
        (self.hs/'bConfigurationValue').write_text(str(n))
        self.driver=n==2
    def sleep(self,t):self.time+=int(t*1e9)
    def ctrl_transfer(self,typ,request,addr,bank,data,timeout):
        self.time+=11_000_000
        if typ==0xc0 and request==0x2a:
            return bytes([{253:1,254:0,255:7,252:0x84}[addr]])
        assert request==0x81
        k=bank,addr
        if typ==0xc0:return self.words[r.key(k)].to_bytes(4,'little')
        val=int.from_bytes(data,'little')
        assert typ==0x40 and k in r.base and val in (r.base[k],r.alt[k])
        self.words[r.key(k)]=val
        self.commands.append((k,val))
        if self.fail and k==r.D and val==r.alt[k]:raise RuntimeError('test lost completion')
        return 4
class Test(unittest.TestCase):
    def setUp(self):
        st=ExitStack();self.addCleanup(st.close)
        temp=Path(st.enter_context(tempfile.TemporaryDirectory()))
        dev=self.dev=Session(temp)
        for k,v in dict(hs=dev.hs,ss=temp/'ss',out=temp,now=lambda:dev.time).items():
            st.enter_context(patch.object(r,k,v))
        st.enter_context(patch.object(r.usb.core,'find',return_value=[dev]))
        st.enter_context(patch.object(r.usb.util,'dispose_resources'))
        st.enter_context(patch.object(r.time,'sleep',dev.sleep))
        st.enter_context(redirect_stdout(StringIO()))
    def test_all(self):
        r.run(r.order)
        self.assertEqual(self.dev.configs,[1,2])
        self.assertEqual(self.dev.commands.count((r.G,1)),4)
        self.assertEqual(self.dev.commands.count((r.D,r.alt[r.D])),2)
        self.assertEqual(self.dev.commands.count((r.B,r.alt[r.B])),2)
        self.assertTrue(self.dev.driver)
        self.assertEqual(self.dev.words,{k:int(v,16) for k,v in r.ref.items()})
        self.assertTrue(all(t['match'] and t['hold_ms']==50 for t in json.loads(next(r.out.glob('bounded-*')).read_text())['tests']))
    def test_rollback(self):
        self.dev.fail=True
        with self.assertRaisesRegex(RuntimeError,'test lost completion'):r.run([r.order[-1]])
        self.assertEqual(self.dev.configs,[1,2])
        self.assertEqual(self.dev.words,{k:int(v,16) for k,v in r.ref.items()})
        self.assertTrue(self.dev.driver)
        self.assertFalse(any(k==r.G for k,v in self.dev.commands))
    def test_delayed_read(self):
        r.run([r.order[0]],delayed=True)
        a=json.loads(next(r.out.glob("bounded-*")).read_text())["tests"][0]
        self.assertEqual([x[0] for x in a["reads"]],[40000000,51000000,62000000])
        self.assertEqual(self.dev.commands,[(r.G,0),(r.G,1)])
        self.assertTrue(a["match"])
    def test_delayed_guard(self):
        with self.assertRaisesRegex(RuntimeError,'only for stock'):r.run(r.order,delayed=True)
        self.assertFalse(self.dev.commands or self.dev.configs)
    def test_carrier(self):
        (self.dev.hs/'interface/net/test/carrier').write_text('1')
        with self.assertRaisesRegex(RuntimeError,'not idle'):r.run(r.order)
        self.assertFalse(self.dev.commands or self.dev.configs)
    def test_ss(self):
        r.ss.mkdir()
        with self.assertRaisesRegex(RuntimeError,'no HS unit'):r.run(r.order)
        self.assertFalse(self.dev.commands or self.dev.configs)
if __name__=='__main__':unittest.main()
