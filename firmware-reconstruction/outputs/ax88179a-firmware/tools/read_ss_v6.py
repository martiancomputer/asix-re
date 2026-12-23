"""SS6 fixed-page descriptor decoder. All USB transfers are standard IN."""
from pathlib import Path
import sys,json
BINS=[*range(40,152,8),*range(152,208,4),*range(208,241,8)]
SOURCES=dict(enumerate(('33e2','3421','4575','477b','4805','486a','8d4a','8e4a','8e77','8f59','8fb4'),0x31))
def decode(raw):
    if len(raw)!=36 or bytes(raw[:6])!=b'\x24\x03S\0' + b'6\0':raise ValueError('missing SS6')
    m=json.loads((Path(__file__).resolve().parents[1]/'build/ss-v6/manifest.json').read_text())[0]
    def byte(k):return raw[k-0x9d]
    def word(k,n=2):return int.from_bytes(raw[k-0x9d:k-0x9d+n],'big')
    ph=chr(byte(0xbf))
    meanings=dict(C='cold, bypassed or no table space',A='armed',P='one match',L='locked',X='expired',T='qualification timeout',
                  H='holding',M='sampling',R='window finished',F='timer stalled')
    if ph not in meanings or byte(0xc0)!=bytes.fromhex(m['tag'])[-1]:raise ValueError('unknown SS6 tag')
    d=dict(profile='SS6',phase=ph,meaning=meanings[ph],first_speed_code=byte(0xb4))
    if ph not in 'HMRF':return d
    d.update(gate_before=byte(0xa3),gate_low=byte(0xa4),state_low=byte(0xa5)&63,count_low=word(0xa6),
             ready_3e10=f'{word(0xac,4):08x}',ready_3e14=f'{word(0xb0,4):08x}')
    if ph=='H':return d
    d.update(hold_ticks=byte(0xb5),watchdog_release=byte(0xb5)==0,gate_high=byte(0xa8),
             initial=[word(0xaa),byte(0xa9)&63],origin=byte(0xbe),sampled_bit8=bool(byte(0xbd)))
    if ph=='R':d.update(end_ticks=byte(0xbb),wrap_stop=byte(0xbb)<240)
    return d
def window(raw,meta,pairs):
    d=decode(raw)
    if d['phase']!='R' or len(meta)!=160 or len(pairs)!=174 or meta[:2]!=b'\xa0\x03' or pairs[:2]!=b'\xae\x03':
        raise ValueError('incomplete SS6 trace pages')
    def delta(ts):
        dt=(ts-d['origin'])&255
        return dt  # modulo 256 from reassertion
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
    d['hs_mask_skipped']=bool(meta[158]&1)
    d['hs_3e30_set_skipped']=bool(meta[158]&2)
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
    if d['hs_3e30_set_skipped']:
        for name in ('before_8fb4','after_8fb4','before_12f04','after_12f04'):
            for obj in (d['brackets'],d['3e30_low']):
                if name in obj:obj[name+'_bypass']=obj.pop(name)
    length=pairs[98]
    if length>72 or length%6:raise ValueError('invalid write count')
    writes=[];d['writes']=writes
    for i in range(99,99+length,6):
        tag,ts=pairs[i:i+2]
        row=dict(clock=ts,tick_mod256=delta(ts),value=pairs[i+2:i+6].hex())
        if chr(tag) in 'CAPHM':
            row.update(register='241c',phase=chr(tag))
            if chr(tag) in 'CAPH' and row['tick_mod256']:row['tick_mod256']-=256
        elif tag==0x14:row.update(register='2414')
        elif tag==0 or tag in SOURCES:row.update(register='3e30',site=SOURCES.get(tag,'untagged'))
        else:raise ValueError('unknown journal tag')
        writes.append(row)
    d['gate_writes']=[r for r in writes if r['register']=='241c']
    d['first_bit9']=None
    if meta[106]:
        i=meta[106]-1
        if i>=32 or pairs[171]%6 or pairs[171]>length or pairs[172]:raise ValueError('incomplete bit 9 snapshot')
        if not meta[74+i]&128 or not pairs[3+2*i]&128:raise ValueError('bit 9 sample missing')
        d['first_bit9']=dict(tick=pairs[66+i],counter_word=meta[107:111].hex(),reg_3e30=meta[111:115].hex(),writes_before=pairs[171]//6)
    samples=[];missing=[];previous=None;changes=[]
    for i,(start,stop) in enumerate(zip(BINS,BINS[1:])):
        f=meta[74+i]
        if not f&128:missing.append(start);continue
        lo,v=pairs[2+2*i:4+2*i]
        val=[lo+((v>>6)<<8),v&63,(f>>6)&1]
        tick=pairs[66+i]
        if not start<=tick<stop:raise ValueError('wrong timestamp slot')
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
