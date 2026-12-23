from wired import *
import uuid
assert Path('/sys/bus/usb/devices/1-1/1-1:2.0/net/eth0').exists()
assert nm('-g','GENERAL.STATE','dev','show','eth0').startswith('30')
assert not Path('.profile').exists()
dst=peer4()
net=ipaddress.ip_network(dst+'/24',strict=False)
used={dst}
for row in json.loads(local('ip','-j','address')):used.update(lanips(row))
for items in (local('ip','-j','-4','neigh','show'),remote('ip -j -4 neigh show dev eth0')):
 used.update(i['dst'] for i in json.loads(items))
for row in json.loads(local('ip','-j','-4','route','show','default')):used.add(row.get('gateway'))
src=next(str(net[i]) for i in range(249,220,-1) if str(net[i]) not in used)
tbl='25413'
assert not any(str(r.get('table'))==tbl or r.get('priority')==1101 for r in json.loads(local('ip','-j','rule')))
assert not any(str(r.get('table'))==tbl for r in json.loads(local('ip','-j','route','show','table','all')))
u=str(uuid.uuid4())
nm('con','add','type','ethernet','ifname','eth0','con-name','Temporary ASIX measurement','connection.uuid',u,'save','no','autoconnect','no','ipv4.method','manual','ipv4.addresses',src+'/24','ipv4.dad-timeout','3000','ipv4.may-fail','no','ipv4.never-default','yes','ipv4.ignore-auto-dns','yes','ipv4.ignore-auto-routes','yes','ipv4.route-metric','32000','ipv4.routes',f'{dst}/32 table={tbl}','ipv4.routing-rules',f'priority 1101 from {src}/32 to {dst}/32 table {tbl}','ipv6.method','link-local','ipv6.never-default','yes','ipv6.ignore-auto-dns','yes')
Path('.profile').write_text(u)
nm('-w','16','con','up','uuid',u,'ifname','eth0')
assert active()==src
print('bound path',json.loads(local('ip','-j','route','get',dst,'from',src))[0]['dev'],'normal',json.loads(local('ip','-j','route','get',dst))[0]['dev'])
ping(src,dst,6)
