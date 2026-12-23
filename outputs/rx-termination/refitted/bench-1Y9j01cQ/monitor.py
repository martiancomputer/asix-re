from measure import stat,counters
from router import router
from pathlib import Path
import json,time,os
def router_stats():
 keys=['speed','carrier','carrier_changes','statistics/tx_errors','statistics/rx_errors','statistics/rx_dropped','statistics/tx_dropped','statistics/rx_crc_errors']
 s=router('for d in eth0.3 eth0.2; do for k in '+' '.join(keys)+'; do cat /sys/class/net/$d/$k; done; done').split()
 assert len(s)==len(keys)*2
 return {name:dict(zip(keys,map(int,s[i*len(keys):(i+1)*len(keys)]))) for i,name in enumerate(('asix','peer'))}
def state():
 return {'link':stat()[1:],'stats':counters(),'router':router_stats()}
start=time.monotonic()
a=state();initial=stat()
changes=[];count=0;last=initial
print('start',a,flush=True)
while not Path('finish').exists() and time.monotonic()-start<260:
 try:s=stat()
 except OSError:s=[]
 if s!=last:changes.append([time.monotonic()-start,s[1:],s[:1]!=initial[:1]]);last=s
 count+=1;time.sleep(.08)
b=state()
out={'time':time.monotonic()-start,'start':a,'end':b,'polls':count,'changes':changes}
Path('monitor.json').write_text(json.dumps(out,indent=1))
print('end',b,'polls',count,'changes',changes[:5])
