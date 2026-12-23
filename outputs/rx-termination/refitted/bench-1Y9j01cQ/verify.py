from router import router
from paths import *
import re
def ports():
 lan,eth=netinfo()
 peer=next(i for i in lan if i['ifname']=='eth0')
 res=[]
 for label,addr in [('ASIX',eth['address']),('peer.invalid',peer['address'])]:
  assert re.fullmatch('[0-9a-f:]{17}',addr)
  names=router('PATH=/usr/sbin:/usr/bin:/sbin:/bin; bridge fdb show | grep -i '+addr+' | cut -d " " -f 3').splitlines()
  print(label,names)
  if len(names)==1 and re.fullmatch(r'eth0\.\d+',names[0]):
   print(router('for k in carrier carrier_changes speed duplex; do echo $k $(cat /sys/class/net/'+names[0]+'/$k); done'))
  res.append(names)
 return res
if __name__=='__main__':
 src,dst=active(),peer4()
 neigh(src,dst);ports()
 print('current link',local('cat','/sys/class/net/eth0/speed','/sys/class/net/eth0/carrier_changes'))
