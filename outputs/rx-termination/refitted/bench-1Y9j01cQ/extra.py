from measure import *
import re
src,dst=active(),peer4()
assert stat()[1:4]==[480,1,100]
rows=[]
for reverse in (False,True):
 for size in (56,1472):
  t=stat();a=counts()[0]
  args=['ping','-n','-I','eth0','-c','100','-M','do','-s',str(size),'-i','0.02','-W','1']
  if reverse:o=remote(' '.join(args+[src])+' 2>/dev/null || true',timeout=9)
  else:o=sp.run(args+['-I',src,dst],capture_output=True,text=True,timeout=9).stdout
  b=counts()[0]
  seq=[int(x) for x in re.findall(r'bytes from [^\n]+?icmp_seq=(\d+)',o)]
  summary=[l for l in o.splitlines() if 'packet loss' in l or 'rtt min/' in l]
  assert '100 packets transmitted' in o and t==stat()
  r=dict(reverse=reverse,payload=size,received=len(set(seq)),seq=seq,summary=summary,asix_rx_tx_change=[x-y for x,y in zip(b,a)])
  print(reverse,size,summary,flush=True)
  rows.append(r)
  Path('extended-ping.json').write_text(json.dumps(rows,indent=1))
neigh(src,dst)
