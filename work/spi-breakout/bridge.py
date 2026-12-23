"""Native F401 SPI programmer host. No external mutations without the restore subcommand."""
import hashlib, struct, time, zlib, os
from pathlib import Path
import usb.core, usb.util

root=Path(__file__).resolve().parent
def check(ok,msg):
    if not ok:raise RuntimeError(msg)
def sha(data):return hashlib.sha256(data).hexdigest()
def crc(data):return struct.pack('<I',zlib.crc32(data))
class Bridge:
    def __init__(self):
        devs=[d for d in usb.core.find(find_all=True,idVendor=0x1209,idProduct=1) if d.product=='F401 SPI NOR Programmer']
        check(len(devs)==1,'Connect exactly one F401 SPI NOR Programmer')
        self.dev=devs[0]
        check(self.dev.get_active_configuration().bConfigurationValue==1,'USB not configured')
        usb.util.claim_interface(self.dev,0)
        self.seq=0
        check(self.cmd(0)[:10]==b'F401-NOR/1','bad programmer version')
    def cmd(self,op,addr=0,data=b'',size=None):
        self.seq=(self.seq+1)&65535
        if size is None:size=len(data)
        check(0<=size<=48 and len(data)<=48,'invalid size')
        q=struct.pack('<4sIHBB48s',b'NOR1',addr,self.seq,op,size,data)
        check(self.dev.write(1,q+crc(q),timeout=2000)==64,'short USB write')
        r=bytes(self.dev.read(129,64,timeout=5500))
        check(len(r)==64 and crc(r[:60])==r[60:] and r[:10]==q[:10] and r[11]<=48,'bad reply')
        if r[10]:
            codes='ok frame argument inactive IO chip locked busy protected verify needs-erase'.split()
            raise RuntimeError('Bridge error '+(codes[r[10]] if r[10]<len(codes) else str(r[10])))
        return r[12:12+r[11]]
    def close(self):
        try:self.cmd(5)
        finally:usb.util.dispose_resources(self.dev)
    def probe(self,route):
        self.cmd(1,route)
        ids=[self.cmd(2) for _ in range(4)]
        check(len(set(ids))==1,'unstable JEDEC ID')
        return ids[0]
    def read(self,offset,length):
        data=bytearray()
        while len(data)<length:
            n=min(48,length-len(data))
            b=self.cmd(4,offset+len(data),size=n)
            check(len(b)==n,'short SPI read')
            data.extend(b)
        return bytes(data)
    def write_op(self,op,a,data=b''):
        if op==8:
            check(len(data)==256 and not a%256,'page alignment')
            for i in range(0,256,32):self.cmd(6,a+i,data[i:i+32])
        else:check(op==9 and not a%4096 and not data,'sector alignment')
        self.cmd(7,a,b'WRITE-1!'+bytes([op]))
        self.cmd(op,a,crc(data) if data else b'')
