"""Guard the firmware-specific mask reconstruction and validate measured stages."""
from early import checked,stock,root,H
import json
def at(a,raw):
 s=H(raw)
 assert stock[a:a+len(s)]==s,hex(a)
at(0x108e5,'7d087c3e1131aa3109307037')
assert 0x108f1+0x37==0x10928 and stock[0x10928]==0x22
at(0x4534,'e47f01fefdfc90000bec010ba8')
at(0x4518,'e4900008a3f0a3f090001661e075f008a4ff900008a1e5f0f0a3eff0')
at(0x4785,'1145187f08114d527d107c3e1131aa312b49')
at(0x8c6e,'1145187f08114d527d107c3e1131aa312b49')
at(0x12b49,'e4fffefdec54c0fce4fbfaf978c0c3010b21')
at(0x3556,'e4ff7e04fd1135f17e04118fe71135e8')
at(0x35f1,'fc900008ac110ba8e4ff22')
at(0x3590,'118fdc7f141135ea')
at(0x8fdc,'900008ac110ba8e47f01fefdfc900008b0110ba8')
at(0x35be,'7027ff0d1135f2fe7d01118fe81135e8')
at(0x9019,'e47f041190687f04118fe61135e8')
at(0x9040,'e47f081190687f08118fe61135e8')
at(0x9068,'fefdfc900008ac110ba8e422')
at(0x35e8,'7f107e3e1135fcef22')
for n in (29,30,31):checked(n)
data=json.loads((root/'startup-results.json').read_text())
for n in ('29','30','31'):
 assert data[n]['distinct_boot_addresses']>=2
 assert data[n]['decoded']['polls']==[0,0,0]
stages=[int(x,16) for x in data['29']['decoded']['stages']]
assert [v>>30 for v in stages]==[0,3,3,0]
assert [v&1 for v in stages]==[0,0,0,1]
assert stages[1]==stages[2]
assert all(int(x,16)==0 for x in data['30']['decoded']['stages'])
assert all(x['status14_low']=='01' for x in data['31']['decoded']['stages'])
print('Call sites, poll masks, branch target, build hashes and stage comparisons passed')
