"""Decode descriptor 4 for the offline recovery prototypes. No vendor commands."""
from pathlib import Path
import json,sys
def decode(b):
    if len(b)!=36 or b[:2]!=bytes([36,3]):raise ValueError('invalid interface descriptor')
    s=b[2:].decode('utf-16le')
    profiles=json.loads((Path(__file__).resolve().parents[1]/'build/ss-recovery/manifest.json').read_text())
    r=next((e for e in profiles if e['tag'][:-1]==s[:-1]),None)
    if not r:raise ValueError('not an SS recovery build')
    marker=s[-1]
    states={'C':'initial descriptor','A':'armed','L':'speed assigned','O':'eligible, no pulse','R':'retry consumed'}
    if marker not in states or (marker in 'OR' and marker!={'observe':'O','once':'R'}[r['profile']]):
        raise ValueError('unexpected state')
    return dict(profile=r['profile'],marker=marker,state=states[marker])
def read():
    import usb.core,usb.util
    d,=usb.core.find(find_all=True,idVendor=0xb95,idProduct=0x1790)
    if d.bcdDevice!=0x0200 or d.bus not in (1,2) or d.port_numbers!=(1,):raise ValueError('unexpected target')
    try:return decode(bytes(d.ctrl_transfer(0x80,6,0x304,0x409,255,timeout=1200)))
    finally:usb.util.dispose_resources(d)
if __name__=='__main__':
    if sys.argv[1:]!=['--read']:raise SystemExit('explicit --read required')
    print(json.dumps(read()))
