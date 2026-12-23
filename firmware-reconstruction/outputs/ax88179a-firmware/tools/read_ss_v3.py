"""Read SS3 via a raw USB string request, never a configuration switch."""
import sys,json
from pathlib import Path
def decode(raw):
    if len(raw)!=36 or bytes(raw[:6])!=b'\x24\x03S\0' + b'3\0':raise ValueError('SS3 descriptor not present')
    m=json.loads((Path(__file__).resolve().parents[1]/'build/ss-v3/manifest.json').read_text())[0]
    def byte(k):return raw[k-0x9d]
    def word(k,n=2):return int.from_bytes(raw[k-0x9d:k-0x9d+n],'big')
    ph=chr(byte(0xbf))
    meanings=dict(C='cold',A='armed',P='one match',L='locked',X='expired',T='qualification timeout',
                  H='holding',M='reasserted',N='middle sampled',R='trace complete',F='post timer stalled')
    if ph not in meanings or byte(0xc0)!=bytes.fromhex(m['tag'])[-1]:raise ValueError('unexpected SS3 tag')
    d=dict(profile='SS3',phase=ph,meaning=meanings[ph],first_speed_code=byte(0xb4))
    if ph not in 'HMNRF':return d
    d.update(gate_before=byte(0xa3),gate_low=byte(0xa4),state_low=byte(0xa5)&63,count_low=word(0xa6),
             ready_3e10=f'{word(0xac,4):08x}',ready_3e14=f'{word(0xb0,4):08x}')
    if ph=='H':return d
    d.update(hold_ticks=byte(0xb5),watchdog_release=byte(0xb5)==0,gate_high=byte(0xa8),
             history=[[0,word(0xaa),byte(0xa9)&63]])
    if ph in 'NR':d['history'].append([byte(0xbb),word(0xb8),byte(0xba)&63])
    if ph=='R':d['history'].append([byte(0xbd),word(0xb6),byte(0xbc)&63])
    return d
if __name__=='__main__':
    if sys.argv[1:]==['--read']:
        import usb.core,usb.util
        dev,=usb.core.find(find_all=True,idVendor=0x0b95,idProduct=0x1790)
        try:raw=bytes(dev.ctrl_transfer(128,6,772,1033,36,timeout=1200))
        finally:usb.util.dispose_resources(dev)
    else:raw=bytes.fromhex(sys.argv[1])
    print(json.dumps(decode(raw)))
