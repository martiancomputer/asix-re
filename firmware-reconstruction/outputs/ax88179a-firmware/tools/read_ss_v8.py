"""SS8 fixed-page descriptor decoder. All USB transfers are standard IN."""
from pathlib import Path
import sys,json
BINS=[*range(40,152,8),*range(152,208,4),*range(208,241,8)]
SOURCES=dict(enumerate(('33e2','3421','4575','477b','4805','486a','8d4a','8e4a','8e77','8f59','8fb4'),0x31))
def decode(raw):
    profiles={'S8':'observe','X8':'skip'}
    if len(raw)!=36 or bytes(raw[:2])!=bytes([36,3]):raise ValueError('invalid SS8 descriptor')
    name=profiles.get(bytes(raw[2:6]).decode('utf-16le'))
    if not name:raise ValueError('missing SS8 signature')
    m=next(r for r in json.loads((Path(__file__).resolve().parents[1]/'build/ss-v8/manifest.json').read_text()) if r['profile']==name)
    def byte(k):return raw[k-0x9d]
    def word(k,n=2):return int.from_bytes(raw[k-0x9d:k-0x9d+n],'big')
    ph=chr(byte(0xbf))
    meanings=dict(C='cold, bypassed or no table space',A='armed',P='one match',L='locked',X='expired',T='qualification timeout',
                  H='holding',M='sampling',R='window finished',F='timer stalled')
    if ph not in meanings or byte(0xc0)!=bytes.fromhex(m['tag'])[-1]:raise ValueError('unknown SS8 tag')
    d=dict(profile='SS8',variant=name,phase=ph,meaning=meanings[ph],first_speed_code=byte(0xb4))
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
    if d['phase'] not in 'RL' or len(meta)!=160 or len(pairs)!=174 or meta[:2]!=b'\xa0\x03' or pairs[:2]!=b'\xae\x03':
        raise ValueError('incomplete SS8 trace pages')
    def delta(ts):
        dt=(ts-d.get('origin',0))&255
        return dt  # modulo 256 from reassertion
    def words(offset):return {name:meta[offset+i*4:offset+i*4+4].hex() for i,name in enumerate(('3e00','3e08','3e50'))}
    d.update(initial_regs=words(0x32),last_regs=words(0x22),last_reference=meta[0x2e:0x32].hex(),events={},brackets={})
    for i,key in enumerate(('first_speed','first_assignment','FS_branch','HS_branch','cleanup_entry','cleanup_exit')):
        valid,t=meta[62+2*i:64+2*i]
        if valid==1:d['events'][key]=delta(t)
    d['initial_regs']['3e30']=meta[115:119].hex()
    d['last_regs']['3e30']=meta[119:123].hex()
    d['first_class']=meta[123] or None
    d['hs_mask_skipped']=bool(meta[158]&1)
    d['hs_3e30_set_skipped']=bool(meta[158]&2)
    d['write_overflow']=bool(meta[159])
    # Preserve raw clocks. A full boot can span a selector wrap.
    def word(o):return meta[o:o+4].hex()
    d['first_dispatch_clock']=meta[145]
    mode=meta[133]
    if mode not in (0,16,32,33,34):raise ValueError('uncommitted SS8 event')
    d['late_event']=None
    if mode:
        event=dict(tick=delta(meta[144]),mask253c=word(124),reg3e50=word(128),
                   path='10950' if mode==16 else '48c9',skipped=mode==33,
                   branch_state=meta[132]&63 if mode in (16,34) else None)
        if mode!=16:
            event['reg3404']=word(151)
            for n,o in [('before',134),('after',139)]:
                event[n]=dict(tick=delta(meta[o]),counter=int.from_bytes(meta[o+1:o+3],'big'),state=meta[o+3]&63,gate=meta[o+4]&1)
        d['late_event']=event
    d['settle_clocks']=list(meta[148:150])
    d['settle_ticks']=(meta[149]-meta[148])&255 if d['phase']=='R' else None
    if meta[150]>2:raise ValueError('bad class decision count')
    d['decisions']=[dict(clock=meta[146+i],tick_mod256=delta(meta[146+i]),reg3404=word(2+4*i),speed_class=2 if meta[5+4*i]&16 else 3) for i in range(meta[150])]
    d['raw_events']={}
    for name,off,clock,valid in [('first_341c',10,30,meta[155]),('prior_341c',14,31,meta[155]),('prior_2540',18,32,meta[32] or any(meta[18:22])),('prior_1000',22,156,meta[156] or any(meta[22:26])),('next_341c',26,33,meta[157])]:
        if valid:d['raw_events'][name]=dict(word=word(off),clock=meta[clock],tick_mod256=delta(meta[clock]))
    d['event_time_origin']='reassertion' if d['phase']=='R' else 'raw_clock'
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
        elif tag==4:row.update(register='3404')
        elif tag==0 or tag in SOURCES:row.update(register='3e30',site=SOURCES.get(tag,'untagged'))
        else:raise ValueError('unknown journal tag')
        writes.append(row)
    d['gate_writes']=[r for r in writes if r['register']=='241c']
    d['first_bit9']=None
    if d['phase']=='L':return d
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
    if d['phase'] in 'RL':
        m=get(0x1a0);p=get(0x1ae)
        return dict(state=window(b,m,p),raw=b.hex(),metadata=m.hex(),pairs=p.hex())
    return dict(state=d,raw=b.hex())
if __name__=='__main__':
    if sys.argv[1:]!=['--read']:raise SystemExit('explicit --read required')
    import usb.core,usb.util
    dev,=usb.core.find(find_all=True,idVendor=0x0b95,idProduct=0x1790)
    try:print(json.dumps(read(dev)))
    finally:usb.util.dispose_resources(dev)
