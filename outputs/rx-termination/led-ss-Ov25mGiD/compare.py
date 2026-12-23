from pathlib import Path
import csv,json
out=Path(__file__).resolve().parent
base=out.parent
def load(p):return json.loads((base/p).read_text())
def steady(rows):
 assert len(rows)>=2 and all(r==rows[0] for r in rows)
 return rows[0]
cur='ss-35352604651944.json'
new=load(cur)
assert new['initial']==new['final'] and new['final']['speed']=='5000'
ss=steady(new['reads'])
data={'SS_now':ss}
for i in ('206138075218908','206207689407725','207895840648845','208273225055342'):
 data['SS_'+i]=steady(load('ss-'+i+'.json')['reads'])
data['HS_flashless']={'0:'+k[2:]:v for k,v in steady([a['controller'] for a in load('../asix-108/flashless-1797936761876570744.json')['samples']]).items()}
data['HS_phy']={'0:'+k:v for k,v in steady(load('../phy-path/live.json')).items()}
for r in map(json.loads,(base/'../phy-path/volatile-huLdH4Yw.jsonl').read_text().splitlines()):
 if r['event'] in ('before','after_native'):data['HS_'+r['event']]={'0:'+k:v for k,v in r['words'].items()}
data['HS_gate']={'0:'+k:v for k,v in load('capture-4mf3cvyf/gate-retry-0.json')['base'].items() if int(k,16)>0x1000}
data['HS_gate'].update({'1:'+k:v for k,v in load('capture-4mf3cvyf/gate-retry-0.json')['base'].items() if int(k,16)<0x1000})
for name,folder in [('HS_orig','capture-yzhi8ah4'),('HS_replay','capture-yx702sup')]:
 records=[load(folder+'/'+g+'-control-0.json') for g in ['gate','status','speed','trim']]
 assert all(x['complete'] and not x['trigger'] for x in records)
 vals={}
 for x in records:
  for _,_,_,k,v in x['reads']:vals.setdefault(k,set()).add(v)
 data[name]={k:f'{next(iter(v)):08x}' for k,v in vals.items() if len(v)==1}
j=[l.split()[3:] for l in (base/'refitted/old-scheme/experiment-j-FUJZwIru.log').read_text().splitlines() if ' extra baseline ' in l]
assert len(j)==25
data['HS_J']={'0:'+k:f'{int(v,16):08x}' for k,v in zip('2410 2418 260c 2610 3e00 3e08 3e10 3e14 3e50 3e30'.split(),steady(j))}
r4=[x['delta'] for p in (base/'../asix-108').glob('startup-*.jsonl') for x in map(json.loads,p.read_text().splitlines()) if x.get('action')=='registers' and '3444' in x['delta']]
data['HS_R4_separate']={'0:'+k:r4[0][k] for k in r4[0] if '0:'+k in ss and all(t.get(k)==r4[0][k] for t in r4)}
for group,r in data.items():print(group,len(r.keys()&ss.keys()),[k for k in r if k in ss and ss[k]!=r[k]])
with (out/'comparison.csv').open('w') as fp,(out/'registers-le.bin').open('wb') as binary:
 w=csv.writer(fp);w.writerow(['key','SS_now','HS_flashless_observed','HS_XOR_SS','SS_history_observed',*list(data)[1:]])
 for k,v in sorted(ss.items()):
  hs=sorted({r[k] for name,r in data.items() if name.startswith('HS_') and 'R4' not in name and k in r})
  old=sorted({r[k] for name,r in data.items() if name.startswith('SS_') and name!='SS_now' and k in r})
  w.writerow([k,v,'|'.join(hs),'|'.join(f'{int(a,16)^int(v,16):08x}' for a in hs),'|'.join(old),*[r.get(k,'') for r in list(data.values())[1:]]])
  binary.write(int(v,16).to_bytes(4,'little'))
  if hs!=[v] or old!=[v]:print(k,v,hs,old)
