from paths import *
import concurrent.futures
def echo(arg):
 src,dst,sz,rev=arg
 cmd=['ping','-n','-I','eth0','-c','4','-i','0.22','-W','1','-M','do','-s',str(sz)]
 p=sp.run(ssh+[' '.join(cmd+[src])] if rev else cmd+['-I',src,dst],capture_output=True,text=True,timeout=8)
 return (sz,'from server' if rev else 'from ASIX',[l for l in p.stdout.splitlines() if 'packet loss' in l],p.returncode)
if __name__=='__main__':
 src,dst=active(),peer4()
 with concurrent.futures.ThreadPoolExecutor(4) as ex:
  for x in ex.map(echo,[(src,dst,sz,rev) for sz in (56,512,1200,1400,1460,1472) for rev in (False,True)]):print(*x,flush=True)
 neigh(src,dst)
