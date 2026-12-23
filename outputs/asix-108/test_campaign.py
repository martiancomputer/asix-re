"""Offline only. Replay captured descriptors with all USB methods mocked."""
import campaign as c,repeat,json
from unittest.mock import patch
fixtures={}
for p in c.root.glob('campaign-*.jsonl'):
 for line in p.read_text().splitlines():
    r=json.loads(line)
    if r['action']=='capture':fixtures[r['build']]=bytes.fromhex(r['raw'])
def trial(changed=False):
 calls=[]
 def flash(d,old,n):
    assert d==old
    calls.append(n)
    c.verify(n)
    return n
 def snap(n):
    b=bytearray(fixtures[n])
    if changed and n==18:b[24]=1
    return n,bytes(b)
 with patch.object(c.u,'device',side_effect=lambda:calls[-1] if calls else 16),patch.object(c,'capture',snap),patch.object(c,'deploy',flash),patch.object(c,'event',lambda *a,**k:None),patch.object(repeat,'repeat',return_value=True):
    c.run('adaptive')
 return calls
assert trial(True)==[17,18]
assert trial()==[17,18,19,20,23,24,21,22,23]
print('Replayed adaptive sequence and unexpected timeout stop')
