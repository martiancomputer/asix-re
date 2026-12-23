from wired import *
src,dst=active(),peer4()
u=uid()
tbl='25413'
assert not any(str(r.get('table'))==tbl or r.get('priority')==1101 for r in json.loads(local('ip','-j','rule')))
assert not any(str(r.get('table'))==tbl for r in json.loads(local('ip','-j','route','show','table','all')))
nm('con','modify','--temporary','uuid',u,'ipv4.routes',f'{dst}/32 table={tbl}','ipv4.routing-rules',f'priority 1101 from {src}/32 to {dst}/32 table {tbl}')
nm('-w','12','con','up','uuid',u,'ifname','eth0')
print('ASIX source route',json.loads(local('ip','-j','route','get',dst,'from',src))[0]['dev'],'normal',json.loads(local('ip','-j','route','get',dst))[0]['dev'])
ping(src,dst,6)
