from router import router
from paths import *
import re
def meter():
 keys=('rx_packets','tx_packets','rx_bytes','tx_bytes','rx_errors','tx_errors','rx_crc_errors','rx_dropped','tx_dropped')
 vals=router('for d in eth0.4 eth0.2; do for k in '+' '.join(keys)+'; do cat /sys/class/net/$d/statistics/$k; done; done').split()
 assert len(vals)==len(keys)*2
 data=dict(zip([k+'_'+counter for k in ['adapter_port','server_port'] for counter in keys],map(int,vals)))
 data.update({'host_'+k:int(Path('/sys/class/net/eth0/statistics',k).read_text()) for k in keys})
 for row in local('ethtool','-S','eth0').splitlines():
  if 'ntbs:' in row:
   k,v=row.strip().split(':');data[k]=int(v)
 return data
def measure():
 src,dst=active(),peer4()
 res=[]
 for reverse in (False,True):
  for delay in (.05,.25):
   args=['ping','-n','-I','eth0','-s','400','-c','30' if delay==.05 else '10','-i',str(delay),'-W','1']
   a=meter()
   if reverse:
    o=remote(' '.join(args+[src])+' 2>/dev/null || true')
   else:
    o=sp.run(args+['-I',src,dst],capture_output=True,text=True).stdout
   b=meter()
   out=dict(reverse=reverse,interval=delay,seq=[int(x) for x in re.findall(r'bytes from [^\n]+?icmp_seq=(\d+)',o)],counters={k:b[k]-v for k,v in a.items()})
   res.append(out);print(reverse,delay,out['seq'],{k:v for k,v in out['counters'].items() if v},flush=True)
 Path('boundary.json').write_text(json.dumps(res,indent=1))
 neigh(src,dst)
measure()
