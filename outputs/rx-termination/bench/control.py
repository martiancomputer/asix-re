from paths import *
import re
src,dst=active(),peer4()
def run():
 import time
 rows=[]
 for interface,source in [('eth0',src),('wlan0',lanips(json.loads(local('ip','-j','addr','show','dev','wlan0'))[0])[0])]:
  for size in [56,1472]:
   a=counts()
   res=sp.run(['ping','-n','-I',interface,'-I',source,'-c','20','-s',str(size),'-i','.1','-W','1',dst],capture_output=True,text=True,timeout=8)
   b=counts()
   lines=[l for l in res.stdout.splitlines() if 'packet loss' in l or 'rtt' in l]
   print(interface,size,lines,flush=True)
   rows.append(dict(leg='ASIX' if interface=='eth0' else 'wireless control',size=size,summary=lines,asix_rx_tx_delta=[x-y for x,y in zip(b[0],a[0])]))
 Path('control.json').write_text(json.dumps(rows,indent=1))
 neigh(src,dst)
run()
