from pathlib import Path
import csv,json,zipfile
def read(f):return json.loads(Path(f).read_text())
def save(f,rows):
 with Path(f).open('w') as stream:
  w=csv.DictWriter(stream,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
def packet(d):
 rows={}
 for series in ('rates','threshold','boundary'):
  for r in read(d/(series+'.json')):
   n={'rates':20,'threshold':12,'boundary':30 if r['interval']==.05 else 10}[series]
   payload=56 if series=='rates' else 400
   sent='peer' if r.get('reverse') else 'adapter'
   k=(series,sent,round(r['interval']*1000),payload,n)
   seq=r.get('seq',r.get('received'))
   assert len(set(seq))==len(seq) and set(seq)<=set(range(1,n+1)) and k not in rows
   rows[k]=len(seq)
 return rows
old=packet(Path('../../bench'));new=packet(Path('.'))
assert old.keys()==new.keys()
data=[dict(test=k[0],origin=k[1],interval_ms=k[2],payload_bytes=k[3],sent_each=k[4],flashless_replies=old[k],R4_replies=new[k]) for k in sorted(old,key=lambda x:(x[0],x[1],x[2]))]
print('Matched',sum(k[4] for k in new),sum(old.values()),sum(new.values()))
extra=read('extended-ping.json')
for trial in extra:
 assert trial['seq']==list(range(1,101))
 data.append(dict(test='extended',origin='peer' if trial['reverse'] else 'adapter',interval_ms=20,payload_bytes=trial['payload'],sent_each=100,flashless_replies='',R4_replies=trial['received']))
save('ping-comparison.csv',data)
perf=[]
for p in sorted(Path('.').glob('result-*.json'),key=lambda x:x.stat().st_mtime_ns):
 r=read(p)
 a=r['client']['sum_received']
 assert r['peer_return_ethernet'] and r['stable'] and r['link_mbps']==100 and r['usb_mbps']==480
 direction=r['mode']
 key='tx_bytes' if direction=='send' else 'rx_bytes'
 assert r['wired'][key]>=a['bytes']
 perf.append(dict(protocol='UDP' if r['udp'] else 'TCP',origin='adapter' if direction=='send' else 'peer',seconds=r['seconds'],pacing=r['rate'] or 'uncapped',receiver_Mbps=a['mbps'],TCP_retransmissions=r['client']['sum_sent']['retransmits'],UDP_lost=a['lost'],UDP_datagrams=a['packets'],ASIX_rx_drops=r['wired']['rx_dropped'],ASIX_tx_drops=r['wired']['tx_dropped'],ASIX_bytes=r['wired'][key],wired_path_verified=True))
save('iperf-summary.csv',perf)
print(Path('iperf-summary.csv').read_text())
if Path('monitor.json').exists():
 m=read('monitor.json');print(m['polls'],'polls',m['changes'],'changes')
 print('local change',{k:m['end']['stats'][k]-v for k,v in m['start']['stats'].items()})
 print('router change',{role:{k:m['end']['router'][role][k]-v for k,v in row.items()} for role,row in m['start']['router'].items()})
 with zipfile.ZipFile('R4-bench-results.zip','w',compression=zipfile.ZIP_DEFLATED) as z:
  for f in [*Path('.').glob('*.json'),*Path('.').glob('*.csv')]:
   z.write(f,'stock/'+f.name)
  for name in ('rates.json','threshold.json','boundary.json'):
   z.write(Path('../../bench')/name,'flashless/'+name)
 with zipfile.ZipFile('R4-bench-results.zip') as z:assert z.testzip()==None
