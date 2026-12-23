import json,sys,csv
from pathlib import Path
f=Path(sys.argv[1])
e={a['event']:a for a in map(json.loads,f.read_text().splitlines())}
if 'host_trace' in e:
    print(e['host_mode']['source'],e['host_trace']['stats'],'samples and largest gap in us')
    for t,hs,ss in e['host_trace']['rows']:
        marker=e.get('rising',{}).get('edge_us')
        print('host @',t,'us','gate offset',t-marker if marker else None,'HS',hs,'SS',ss,'SS PLS '+str((int(ss,16)>>5)&15) if ss.startswith('0x') else '')
if 'samples' in e:
    rows=e['samples']['rows']
    last={}
    with f.with_suffix('.csv').open('w') as out:
        w=csv.writer(out);w.writerow(['us_from_gate','register','word'])
        for t,k,x in rows:
            if last.get(k)!=x:
                if k in last:print(t,k,x)
                last[k]=x;w.writerow((t,k,x))
    print(len(rows),'samples,',len(last),'registers, last sample us',rows[-1][0] if rows else None)
    print('last vs initial changes',[(k,v) for k,v in last.items() if int(v,16)!=int(e['before']['words'][k[2:]],16)])
print(e.get('final','missing final state'))
