"""Reproducible static analysis of the R4 image. No USB I/O."""
from pathlib import Path
import json,re,csv,hashlib,struct,binascii
from collections import deque,Counter
root=Path(__file__).resolve().parents[1]
out=root/'research/r4'
blob=(root/'build/ax88179a-r4.bin').read_bytes()
assert hashlib.sha256(blob).hexdigest()=='aae3ae10bb1193c02ca4215c19c4ca0fa59416666b160785688eab07aa63dac7'
code=blob[512:512+78955]
assert binascii.crc_hqx(code,0)==0x60c1
def hx(n):return f'{n:05x}'
def table(name,header,rows):
    with (out/(name+'.csv')).open('w') as f:
        w=csv.writer(f);w.writerow(header.split());w.writerows(rows)
def word(p,n=2):return int.from_bytes(code[p:p+n],'big')
cand={}
for ln in (out/'candidates.tsv').read_text().splitlines():
    pc,h,flow,fall,jump,asm=ln.split('\t')
    p=int(pc,16);b=bytes.fromhex(h)
    if p+len(b)>len(code):continue
    assert code[p:p+len(b)]==b
    cand[p]=(b,flow,None if fall=='-' else int(fall,16),[int(a,16) for a in jump.split(',') if a],asm)
# The reset entry consumes the first three bytes. Later flat-mode decoding
# at zero would swallow the first interrupt vector as the address low byte.
assert code[:3]==bytes.fromhex('020e39')
cand[0]=(code[:3],'UNCONDITIONAL_JUMP',None,[0xe39],'LJMP16 0x0e39')
init=[];descs=[];xram={};p=0x56
while code[p]:
    start=p;h=code[p];p+=1
    assert h>>6==1
    n=h&31
    if h&32:n=n*256+code[p];p+=1
    dst=word(p);p+=2
    init.append([hx(start),hx(p),hx(dst),n,code[p:p+n].hex()])
    for k,v in enumerate(code[p:p+n]):xram[dst+k]=v
    if n>=2 and code[p+1] in (1,2,3,6,15) and code[p]>=2:
        kind=code[p+1];size=int.from_bytes(code[p+2:p+4],'little') if kind in (2,15) else code[p]
        if size==n:
            j=0
            while j<n:
                sz=code[p+j]
                if sz<2 or j+sz>n:break
                d=code[p+j:p+j+sz]
                descs.append([hx(p+j),hx(dst+j),f'{d[1]:02x}',sz,d.hex()])
                j+=sz
    p+=n
assert p==0x826
table('init','record_pc data_pc xram length hex',init)
table('descriptors','code xram type length hex',descs)
def switch(pc,target):
    width=3 if target==0xbd2 else 6
    p=pc;bank=p&0xff0000;edges=[]
    for _ in range(256):
        if p+4>len(code):return None
        dest=word(p)
        if not dest:
            default=bank|word(p+2)
            if default>=len(code) or not edges:return None
            return edges+[('default',default)],p+4
        if (dest|bank)>=len(code):return None
        edges.append((hex(word(p+2,width-2)),bank|dest));p+=width
    return None
vectors=(3,0x13,0x23,0x2b,0x43,0x53)
roots=[0,*vectors]
visited={};edges=[];tables=[];issues=[];covered={};data=set(range(0x56,0x827))
entries=set(roots);targets=set()
def walk(seeds,group):
    queue=deque(seeds)
    while queue:
        pc=queue.popleft()
        if pc in visited:continue
        if pc in data or pc not in cand:
            issues.append([hx(pc),'branch to data or undecoded byte']);continue
        b,flow,fall,dst,asm=cand[pc]
        if any(i in covered or i in data for i in range(pc,pc+len(b))):
            issues.append([hx(pc),'overlap']);continue
        visited[pc]=group
        for i in range(pc,pc+len(b)):covered[i]=pc
        for a in dst:
            edges.append([hx(pc),flow,hx(a)])
            targets.add(a);queue.append(a)
            if flow.endswith('CALL'):entries.add(a)
        if flow=='COMPUTED_JUMP':issues.append([hx(pc),asm])
        if flow.endswith('CALL') and dst and dst[0] in (0xbd2,0xbfa):
            z=switch(fall,dst[0])
            if z:
                rows,stop=z;data.update(range(fall,stop))
                for key,to in rows:
                    tables.append([hx(pc),hx(fall),hx(stop),key,hx(to)])
                    edges.append([hx(pc),'switch '+key,hx(to)])
                    targets.add(to);queue.append(to)
            else:issues.append([hx(pc),'invalid inline switch'])
            continue
        if fall is not None:queue.append(fall)
walk([0],'reset')
walk(vectors,'vector')
# Additional starting points established by the prior instrumented images.
walk([0x3e9e,0x31aa,0x2c9c,0x7451,0x74cd,0x845c,0x112e1,0x9074,0x9103,0x33a8,0x4894,0x8d24,0x45f8,0xde07,0xde6b,0x10033,0x105bc,0xf481,0x109db,0x7094,0x2531,0x203b,0x854f],'evidence')
table('switches','call start end_exclusive key target',tables)
table('edges','source kind target',edges)
table('unresolved','pc reason',issues)
table('entries','entry provenance',[[hx(i),visited.get(i,'unresolved')] for i in sorted(entries)])
table('vectors','vector target instruction',[[hx(i),hx(cand[i][3][0]),cand[i][-1]] for i in roots])
def kind(i):
    if i in covered:return visited[covered[i]]
    if i in data:return 'init' if 0x56<=i<=0x826 else 'switch'
    return 'unclassified'
regions=[];begin=0
for i in range(1,len(code)+1):
    if i==len(code) or kind(begin)!=kind(i):
        regions.append([hx(begin),hx(i),i-begin,kind(begin)]);begin=i
table('regions','start end_exclusive length category',regions)
ordered=sorted(visited)
table('instructions','pc bytes group instruction',[[hx(i),cand[i][0].hex(),visited[i],cand[i][-1]] for i in ordered])
table('dptr','pc literal next_instruction',[[hx(i),hx(word(i+1,3)),cand[i+4][-1] if i+4 in visited else ''] for i in ordered if code[i]==0x90])
sfr=[]
for i in ordered:
    b,flow,fall,jump,asm=cand[i]
    if b[0] in (0x75,0xe5,0xf5,0xc0,0xd0,0x05,0x15,0x43,0x53,0x63,0x45,0x55,0x65,0xc5,0x25,0x35,0x95,0xb5) or 0x86<=b[0]<=0x8f or 0xa6<=b[0]<=0xaf:direct=b[1:2]
    elif b[0]==0x85:direct=b[1:3]
    else:direct=[]
    for v in direct:
        if v>=128:sfr.append([hx(i),f'{v:02x}',asm])
table('sfr','pc direct instruction',sfr)
table('requests','direction code target',[(('OUT' if a=='0de73' else 'IN'),k,addr) for _,a,_,k,addr in tables if a in ('0de73','1003b')])
stats=dict(bytes=len(code),instructions=len(visited),decoded_bytes=len(covered),data_bytes=len(data),overlap=len(data.intersection(covered)),unknown_bytes=len(code)-len(set(covered)|data),entries=len(entries),direct_calls=sum(f.endswith('CALL') for _,f,_ in edges),tables=len(set(r[1] for r in tables)),switch_arms=len(tables),init_records=len(init),xram_initialized=len(xram),highest_init=hx(max(xram)),root_groups=Counter(visited.values()),issues=len(issues),descriptor_records=len(descs))
(out/'stats.json').write_text(json.dumps(stats,indent=2)+'\n')
print(stats)
# Partition at call entries. In a shared tail the first reached owner wins.
names={0xe39:'reset_flat',0x3e9e:'startup_main',0x203b:'selector_write',0x2531:'selector_read',0x7b3c:'controller_read',0x2c9c:'controller_write',0x31aa:'controller_read_bank0',0x7451:'startup_b1c',0x74cd:'apply_factory_fields',0x112e1:'config_defaults',0x3556:'poll_status',0x9074:'usb_init',0x9103:'usb_gate_path',0x90bb:'or_gate',0x4d69:'clear_gate_mask',0x8ffd:'pulse_3e98',0xbd2:'dispatch_byte',0xbfa:'dispatch_dword',0xde07:'vendor_out',0x10033:'vendor_in_switch',0x6fbb:'setup_from_controller',0x7175:'setup_dispatch',0xcbd3:'setup_std_entry',0xbac8:'setup_feature_entry',0x206a:'setup_handler_206a',0x4fc4:'setup_handler_4fc4',0x4b5b:'setup_handler_4b5b',0x973e:'setup_handler_973e',0x33a8:'speed_dispatch',0x4894:'event_4894',0x85_52:'apply_09dc',0x1335b:'configuration_nibble',0xba8:'store_be32',0xb90:'load_be32',0x4534:'prepare_bit0'}
for i in vectors:names[cand[i][3][0]]='irq_vector_'+hx(i)
for _,a,_,k,t in tables:
    if a in ('0de73','1003b') and k!='default':
        dest=int(t,16)
        if dest not in (0xf5d8,0x1070b):names.setdefault(dest,('in_' if a=='1003b' else 'out_')+k)
funcstarts=(entries|set(names))&set(visited)
arcs={}
for p,flow,t in edges:
    if not flow.endswith('CALL'):arcs.setdefault(int(p,16),[]).append(int(t,16))
owned={};groups={}
def assign(entry):
    q=[entry]
    while q:
        i=q.pop()
        if i not in visited or i in owned or (i!=entry and i in funcstarts):continue
        owned[i]=entry;groups.setdefault(entry,[]).append(i)
        q.extend(arcs.get(i,[]))
        _,flow,fall,dst,_=cand[i]
        if fall is not None and fall not in data:q.append(fall)
for e in sorted(funcstarts):assign(e)
for i in ordered:
    if i not in owned:assign(i)
with (out/'bodies.tsv').open('w') as f:
    for e,items in sorted(groups.items()):
        ranges=[]
        for i in sorted(items):
            if not ranges or i!=ranges[-1][1]+1:ranges.append([i,i])
            ranges[-1][1]=i+len(cand[i][0])-1
        print(hx(e),','.join(hx(a)+'-'+hx(b) for a,b in ranges),names.get(e,'fn_'+hx(e)),sep='\t',file=f)
table('calls','owner site target name',[[hx(owned[int(s,16)]),s,t,names.get(int(t,16),'fn_'+t)] for s,flow,t in edges if flow.endswith('CALL')])
