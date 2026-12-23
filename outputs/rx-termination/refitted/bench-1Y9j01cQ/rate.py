from paths import *
import re
def icmp(foreign):
 cmd="nstat -az | grep -E '^(IcmpInEchos |IcmpOutEchoReps |IcmpOutEchos |IcmpInEchoReps |TcpExtIPReversePathFilter |IcmpInErrors )'"
 text=remote(cmd) if foreign else local('sh','-c',cmd)
 return {l.split()[0]:int(l.split()[1]) for l in text.splitlines()}
def sub(b,a):return {k:b[k]-a[k] for k in a}
src,dst=active(),peer4()
results=[]
for interval in (.25,.10,.05,.02):
 left=icmp(False);right=icmp(True)
 p=sp.run(['ping','-n','-I','eth0','-I',src,'-c','20','-i',str(interval),'-W','1',dst],capture_output=True,text=True,timeout=10)
 ri=icmp(True);le=icmp(False)
 seq=[int(x) for x in re.findall(r'bytes from [^\n]+?icmp_seq=(\d+)',p.stdout)]
 row=dict(interval=interval,received=seq,local_delta=sub(le,left),server_delta=sub(ri,right))
 print(row,flush=True)
 results.append(row)
Path('rates.json').write_text(json.dumps(results,indent=1))
neigh(src,dst)
