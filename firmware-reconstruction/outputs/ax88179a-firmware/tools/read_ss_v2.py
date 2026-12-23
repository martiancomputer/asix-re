"""Decode our interface descriptor. Live access requires explicit --read."""
from pathlib import Path
import sys,json
def decode(data):
    if len(data)!=36 or data[:2]!=b'\x24\x03':raise ValueError('bad descriptor')
    s=data[2:].decode('utf-16le')
    builds=json.loads((Path(__file__).resolve().parents[1]/'build/ss-v2/manifest.json').read_text())
    profile=next((b['profile'] for b in builds if b['tag'][:-3]==s[:-3]),None)
    phase=s[-1]
    states={'C':'cold or bypassed','T':'final qualification timeout','A':'armed',
            'P':'one qualifying sample','L':'locked out','X':'budget expired',
            'O':'would retry','R':'retry consumed'}
    remaining=ord(s[-3])-33
    divider=ord(s[-2])-65
    if (not profile or not 0<=remaining<=64 or not 0<=divider<=32 or
        phase not in states or (phase in 'OR' and phase!=dict(observe='O',once='R')[profile])):
        raise ValueError('unknown SS2 state or profile')
    return dict(profile=profile,phase=phase,meaning=states[phase],budget=remaining,divider=divider)
if __name__=='__main__':
    if sys.argv[1:]==['--read']:
        import usb.core,usb.util
        device,=usb.core.find(find_all=True,idVendor=0x0b95,idProduct=0x1790)
        try:
            if device.bcdDevice!=0x0200:raise ValueError('unexpected revision')
            raw=bytes(device.ctrl_transfer(0x80,6,0x304,0x409,36,timeout=1200))
        finally:usb.util.dispose_resources(device)
    elif len(sys.argv)==2:raw=bytes.fromhex(sys.argv[1])
    else:raise SystemExit('pass descriptor hex or --read')
    print(json.dumps(decode(raw)))
