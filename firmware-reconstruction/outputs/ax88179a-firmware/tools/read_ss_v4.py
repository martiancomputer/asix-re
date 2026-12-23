"""SS4 fixed-page descriptor decoder. All USB transfers are standard IN."""
from pathlib import Path
import sys,json
def decode(raw):
    if len(raw)!=36 or bytes(raw[:6])!=b'\x24\x03S\0' + b'4\0':raise ValueError('missing SS4')
    m=json.loads((Path(__file__).resolve().parents[1]/'build/ss-v4/manifest.json').read_text())[0]
    def byte(k):return raw[k-0x9d]
    def word(k,n=2):return int.from_bytes(raw[k-0x9d:k-0x9d+n],'big')
    ph=chr(byte(0xbf))
    meanings=dict(C='cold, bypassed or no table space',A='armed',P='one match',L='locked',X='expired',T='qualification timeout',
                  H='holding',M='sampling',R='window finished',F='timer stalled')
    if ph not in meanings or byte(0xc0)!=bytes.fromhex(m['tag'])[-1]:raise ValueError('unknown SS4 tag')
    d=dict(profile='SS4',phase=ph,meaning=meanings[ph],first_speed_code=byte(0xb4))
    if ph not in 'HMRF':return d
    d.update(gate_before=byte(0xa3),gate_low=byte(0xa4),state_low=byte(0xa5)&63,count_low=word(0xa6),
             ready_3e10=f'{word(0xac,4):08x}',ready_3e14=f'{word(0xb0,4):08x}')
    if ph=='H':return d
    d.update(hold_ticks=byte(0xb5),watchdog_release=byte(0xb5)==0,gate_high=byte(0xa8),
             initial=[word(0xaa),byte(0xa9)&63],origin=byte(0xbe),sampled_bit8=bool(byte(0xbc)))
    if ph=='R':d['end_ticks']=byte(0xbb)
    return d
def window(raw,meta,pairs):
    d=decode(raw)
    if d['phase']!='R' or len(meta)!=160 or len(pairs)!=174 or meta[:2]!=b'\xa0\x03' or pairs[:2]!=b'\xae\x03':
        raise ValueError('incomplete SS4 trace pages')
    def delta(ts):
        dt=(ts-d['origin'])&255
        return dt-256 if dt>200 else dt
    def words(offset):return {name:meta[offset+i*4:offset+i*4+4].hex() for i,name in enumerate(('3e00','3e08','3e50'))}
    d.update(initial_regs=words(0x32),last_regs=words(0x22),last_reference=meta[0x2e:0x32].hex(),events={},brackets={})
    for i,key in enumerate(('first_speed','first_assignment','FS_branch','HS_branch','cleanup_entry','cleanup_exit')):
        valid,t=meta[62+2*i:64+2*i]
        if valid==1:d['events'][key]=delta(t)
    for i,key in enumerate(('before_3e50','after_3e50','after_c2dd','after_2313','before_2414_mask','after_2414_mask')):
        t,h,l,s,g=meta[2+i*5:7+i*5]
        if g&128:d['brackets'][key]=[delta(t),h*256+l,s&63,g&1]
    samples=[];missing=[];previous=None;changes=[]
    for i in range(86):
        f=meta[74+i]
        if not f&128:missing.append(i+40);continue
        lo,v=pairs[2+2*i:4+2*i]
        val=[lo+((v>>6)<<8),v&63,(f>>6)&1]
        row=[40+i,*val,f&63]
        samples.append(row)
        if val!=previous or f&31:changes.append(row)
        previous=val
    d.update(samples=samples,changes=changes,missing=missing,
        bit8_seen=d['sampled_bit8'] or any(x[1]&256 for x in d['brackets'].values()) or any(x[1]&256 for x in samples),
        zero_with_matching_reference=[x[0] for x in samples if x[1:3]==[0,0] and not x[4]&24 and d['ready_3e10']!='00000000'])
    return d
def read(dev):
    def get(n):return bytes(dev.ctrl_transfer(128,6,0x304,0x409,n,timeout=1500))
    b=get(36);d=decode(b)
    if d['phase']=='R':
        m=get(0x1a0);p=get(0x1ae)
        return dict(state=window(b,m,p),raw=b.hex(),metadata=m.hex(),pairs=p.hex())
    return dict(state=d,raw=b.hex())
if __name__=='__main__':
    if sys.argv[1:]!=['--read']:raise SystemExit('explicit --read required')
    import usb.core,usb.util
    dev,=usb.core.find(find_all=True,idVendor=0x0b95,idProduct=0x1790)
    try:print(json.dumps(read(dev)))
    finally:usb.util.dispose_resources(dev)
