"""Execute setup conversion with two mock bus reads at the actual 1300 access."""
from replay_core import CPU
from pathlib import Path
import struct,random
root=Path(__file__).resolve().parents[1]
code=(root/'build/reassembled-r4.bin').read_bytes()[512:512+78955]
class Rx:
    def __init__(self,packet):self.words=list(struct.unpack('<II',packet))
    def __getitem__(self,addr):
        assert addr==0x1300
        return self.words.pop(0)
def check(raw):
    m=CPU();m.bind(code,0x7b3c,0x2c9c,-1)
    m.expected_bank=0;m.bus=Rx(raw)
    end=m.run(0x6fe7,stop=(0x70ba,))
    assert end==0x70ba and not m.bus.words and not m.io
    t,r,v,i,n=struct.unpack('<BBHHH',raw)
    expected=struct.pack('>BBBBHHH',t&128,t&96,t&31,r,v,i,n)
    assert m.mem[0x153c:0x1546]==expected,(raw.hex(),m.mem[0x153c:0x1546].hex(),expected.hex())
    assert m.mem[0x89d]==t
    assert set(m.writes)<=set(range(0x89d,0x8a6))|set(range(0x153c,0x1546))
    return m
if __name__=='__main__':
    assert __debug__
    for i in range(256):check(struct.pack('<BBHHH',i,255-i,0x1234,0xabcd,0x5678))
    r=random.Random(0x179)
    for _ in range(1024):check(r.randbytes(8))
    print('1280 setup packets verified at 0x06FE7..0x070BA including all request type bytes')
    for reg,v in ((0xfd,1),(0xfe,0),(0xff,7),(0xfc,0x84)):
        m=check(struct.pack('<BBHHH',0xc0,0x2a,reg,1,1))
        assert m.run(0x10843,stop=(0xb4ba,))==0xb4ba
        assert all(a in m.trace for a in (0x1084a,0x10033,0x104ee,0x107eb,0x1082a,0x10834))
        assert m.mem[0x8a8]==v
        assert m.mem[9:18]==bytes.fromhex('0108a8 0000 0001 0001')
    print('EP0 version response bytes 01 00 07 84 verified through response staging')
    for bank in (0,1):
        for addr in (0x2414,0x2534,0x9dc,0xb1c):
            for val in (0xabcdeffe,0,0x03000080,0x3fff0101):
                m=check(struct.pack('<BBHHH',0xc0,0x81,addr,bank,4))
                m.expected_bank=bank*64
                m.bus={addr:val}
                assert m.run(0x10843,stop=(0xb4ba,))==0xb4ba
                assert m.mem[0x8a8:0x8ac]==val.to_bytes(4,'little')
                assert m.mem[9:18]==bytes.fromhex('0108a8 0000 0004 0004')
                assert not m.io
    print('32 USB_DC read responses verified in both register banks')
    for reg,v in ((0xfd,1),(0xfe,0),(0xff,7),(0xfc,0x84)):
        m=CPU();m.bind(code,0x7b3c,0x2c9c,-1)
        m.mem[0x1674]=0x61
        m.expected_bank=0
        class PacketBus(Rx):
            def __getitem__(self,addr):
                if addr in (0x1080,0x1100):return 0
                return super().__getitem__(addr)
        m.bus=PacketBus(struct.pack('<BBHHH',0xc0,0x2a,reg,1,1))
        assert m.run(0x6fe7,stop=(0xb4ba,))==0xb4ba
        assert not m.io and not m.bus.words and m.mem[0x8a8]==v
        assert all(i in m.trace for i in [0x7094,0x7175,0x725a,0x10843,0x10033,0x104ee,0x107eb,0x1082a,0x10834])
    print('All four version bytes also passed continuous replay from setup fetch to staging')
    for bank in (0,1):
        for val in [0,1,0x3000080,0x7245e900,0x80000000,0xffeeddcc]:
            addr=(0x241c,0xb1c)[bank]
            m=check(struct.pack('<BBHHH',0x40,0x81,addr,bank,4))
            m.mem[0x8a8:0x8ac]=val.to_bytes(4,'little')
            m.mem[0xaa8:0xaaa]=bytes([0,4])
            m.expected_bank=bank*64
            m.bus={}
            assert m.run(0xf41e,stop=(0xf5d8,))==0xf5d8
            assert m.io==[addr] and m.bus=={addr:val}
    print('12 vendor OUT requests replayed against RAM-only register storage')
