from early import checked,root,sha
import json
def decode(n,b):
    assert len(b)==36 and int(b[4:8:2])==n
    if n==47:
        return dict(code45_latched=b[2]==83,events=[(5+(x>>7),x&127) for x in b[8:8+min(20,b[30])]],last=b[29],elapsed=b[32],iterations=int.from_bytes(b[33:35],"big"))
    if 36<=n<=38:
        from post import decode_post
        return dict(code45_latched=b[2]==83,**decode_post(n,b))
    row=dict(code45_latched=b[2]==83,polls=[b[24],b[26],b[30]],status3404=hex(b[20]),state0772=b[22])
    def val(i):return None if b[i]==255 else hex(b[i])
    if n==25:
        row.update(BE=val(8),masked_BE=val(9),B1=val(10),selector89=val(12),selector40=val(14),mode740=b[16],timeout25=b[17]==2)
    if n==26:
        row.update(other_polls=[val(i) for i in range(8,18,2)],loop_E11_count=b[19],loop_E0D_count=b[35],E11_top=val(18),E0D_top=val(34))
    if n==27:
        row.update(poll_address_LSB_and_value_LSB=[[hex(b[i+1]),hex(b[i])] for i in range(8,20,2) if b[i+1]],pre_clear_3e00_low=val(32),pre_set_3e00_high=val(33),pre_clear_3e08_low=val(34))
    if n==28:
        row.update(id_read_result=b[8],id_word=b[12:16].hex(),write1008=val(10),first_1800_at_92ae=b[32:36].hex(),latest_1800_low_at_33af=val(19),gate_108ec=val(18))
    if n in (29,30):
        row.update(register="3E10" if n==29 else "3E14",stages=[b[i:i+4].hex() for i in (8,12,16,32)])
    if n==31:
        row.update(stages=[dict(status10=b[i:i+2].hex()+'xx'+b[i+3:i+4].hex(),status14_low=b[i+2:i+3].hex()) for i in (8,12,16,32)])
    if n in (32,33):
        row.update(register="3E10" if n==32 else "3E14",pulse_stages=[b[i:i+4].hex() for i in (8,12,16,32)])
    if n==34:
        row.update(reg98=[b[i:i+4].hex() for i in (8,12,32)],status10_between=b[16:20].hex())
    if n==35:
        row.update(count=b[32],samples=[dict(mask={32:10,16:16,4:2,8:3}.get(b[k]),bits=[j for j,m in [(24,128),(16,64),(10,32),(3,8),(2,4),(1,2),(0,1)] if b[k+1]&m]) for k in range(8,8+2*min(b[32],6),2)])
    if n in (39,40,41):
        row.update(register="1800" if n==39 else "2534",late_stages=[b[i:i+4].hex() for i in (8,12,16,32)])
    if n==42:
        row.update(state2534={a:[val(i),val(i+1),b[i+2] if i!=12 else None] for a,i in zip(["92a7","109db","33a8","8d92"],[8,12,16,32])})
    if n==43:
        row.update(before=b[16],reg241c_old=b[18],reg241c_staged=b[19],burst=list(b[8:16]),count=b[32])
    if n==44:
        row.update(before=list(b[8:12]),after=list(b[12:16]),state_before=val(16),flags1670=val(18),count=b[32])
    if n==45:
        row.update(first=list(b[8:12]),cleared=list(b[12:16]),reasserted=list(b[16:20]),count=b[32])
    if n==46:
        row.update(consecutive=list(b[8:12]),delayed=list(b[12:20]),count=b[32])
    return row
if __name__=='__main__':
    result={}
    for p in sorted(root.glob('startup-*.jsonl')):
        for line in p.read_text().splitlines():
            e=json.loads(line)
            if e['action']=='link':addr=tuple(e['address']);speed=e['speed']
            if e['action']!='trace' or e['build']<25:continue
            n=e['build'];b=bytes.fromhex(e['raw'])
            r=result.setdefault(n,dict(sha256=sha(checked(n)),boots={},decoded=decode(n,b)))
            assert r['decoded']==decode(n,b) and speed==480
            r['boots'][addr]=b.hex()
    for n,r in result.items():
        r['distinct_boot_addresses']=len(r.pop('boots'))
        print(n,r['distinct_boot_addresses'],r['decoded'])
    assert {25,26,27,28}.issubset(result)
    (root/'startup-results.json').write_text(json.dumps(result,indent=2)+'\n')
