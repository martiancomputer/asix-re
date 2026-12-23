"""SS5 fixed-page descriptor decoder. All USB transfers are standard IN."""
from pathlib import Path
import sys,json
def decode(raw):
    if len(raw)!=36 or bytes(raw[:6])!=b'\x24\x03S\0' + b'5\0':raise ValueError('missing SS5')
    m=json.loads((Path(__file__).resolve().parents[1]/'build/ss-v5/manifest.json').read_text())[0]
    def byte(k):return raw[k-0x9d]
    def word(k,n=2):return int.from_bytes(raw[k-0x9d:k-0x9d+n],'big')
    ph=chr(byte(0xbf))
    meanings=dict(C='cold, bypassed or no table space',A='armed',P='one match',L='locked',X='expired',T='qualification timeout',
                  H='holding',M='sampling',R='window finished',F='timer stalled')
    if ph not in meanings or byte(0xc0)!=bytes.fromhex(m['tag'])[-1]:raise ValueError('unknown SS5 tag')
    d=dict(profile='SS5',phase=ph,meaning=meanings[ph],first_speed_code=byte(0xb4))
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
        raise ValueError('incomplete SS5 trace pages')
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
    d['initial_regs']['3e30']=meta[115:119].hex()
    d['last_regs']['3e30']=meta[119:123].hex()
    d['first_class']=meta[123] or None
    d['hs_mask_skipped']=bool(meta[158])
    d['write_overflow']=bool(meta[159])
    extra=('hs_entry','clear30_return','before_12f04','before_8fb4','after_8fb4','after_12f04')
    for i,key in enumerate(extra):
        t,h,l,s,g=meta[124+5*i:129+5*i]
        if g&128:d['brackets'][key]=[delta(t),h*256+l,s&63,g&1]
    if d['hs_mask_skipped']:
        for prefix in ('before','after'):
            key=prefix+'_2414_mask'
            if key in d['brackets']:d['brackets'][key+'_skip']=d['brackets'].pop(key)
    d['3e30_low']={extra[i]:meta[154+j] for j,i in enumerate((0,1,3,4)) if extra[i] in d['brackets']}
    length=pairs[125]
    if length>48 or length%6:raise ValueError('bad gate journal length')
    d['gate_writes']=[]
    for i in range(126,126+length,6):
        phase,ts=pairs[i:i+2]
        if chr(phase) not in 'APHM':raise ValueError('bad write phase')
        dt=(ts-d['origin'])&255
        if chr(phase) in 'APH' and dt:dt-=256
        d['gate_writes'].append(dict(phase=chr(phase),clock=ts,tick_mod256=dt,value=pairs[i+2:i+6].hex()))
    samples=[];missing=[];previous=None;changes=[]
    for i in range(41):
        f=meta[74+i]
        if not f&128:missing.append(40+4*i);continue
        lo,v=pairs[2+2*i:4+2*i]
        val=[lo+((v>>6)<<8),v&63,(f>>6)&1]
        tick=pairs[84+i]
        if not 40+4*i<=tick<=min(43+4*i,200):raise ValueError('wrong timestamp slot')
        row=[tick,*val,f&63]
        samples.append(row)
        if val!=previous or f&63:changes.append(row)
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
