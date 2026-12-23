from paths import *
import re
src,dst=active(),peer4()
res=[]
for interval in (0.12,0.15,0.16,0.17,0.18,0.19,0.2,0.225):
 a=counts()[0]
 p=sp.run(['ping','-n','-I','eth0','-I',src,'-c','12','-i',str(interval),'-W','1','-s','400',dst],capture_output=True,text=True,timeout=6)
 b=counts()[0]
 seq=[int(x) for x in re.findall(r'bytes from [^\n]+?icmp_seq=(\d+)',p.stdout)]
 row=dict(interval=interval,received=seq,wire_delta=[v-u for v,u in zip(b,a)])
 print(row,flush=True)
 res.append(row)
Path('threshold.json').write_text(json.dumps(res,indent=2))
neigh(src,dst)
