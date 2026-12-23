from paths import *
import time,statistics,sys
def stat():
 p=Path('/sys/class/net/eth0')
 usb=Path('/sys/bus/usb/devices/2-1')
 return [int((usb/'devnum').read_text()),int((usb/'speed').read_text()),int((p/'carrier').read_text()),int((p/'speed').read_text()),int((p/'carrier_changes').read_text())]
keys=['rx_bytes','tx_bytes','rx_errors','tx_errors','rx_dropped','tx_dropped','rx_crc_errors','tx_carrier_errors']
def counters():
 return {k:int(Path('/sys/class/net/eth0/statistics',k).read_text()) for k in keys}
def rcounters():
 return dict(zip(keys,map(int,remote('cat '+' '.join('/sys/class/net/eth0/statistics/'+k for k in keys)).split())))
def delta(end,start):return {k:end[k]-start[k] for k in keys}
def test(mode,t,streams=1,mss=0,rate=None,size=0,udp=False):
 src,dst=active(),peer4()
 assert json.loads(local('ip','-j','route','get',dst,'from',src))[0]['dev']=='eth0'
 assert stat()[1:4]==[5000,1,1000]
 def verify_peer():
  rows=json.loads(remote('ip -j neigh show dev eth0 to '+src))
  return any(r.get('lladdr')==Path('/sys/class/net/eth0/address').read_text().strip() for r in rows)
 ping(src,dst,3)
 if not verify_peer():raise RuntimeError('return path does not currently use ASIX')
 port=5201
 if remote("ss -H -ltn 'sport = :5201' | wc -l")!='0':
  port=55217
  if remote("ss -H -ltn 'sport = :55217' | wc -l")!='0':raise RuntimeError('ports already busy')
 srv=sp.Popen(ssh+[f'timeout {t+14}s iperf3 -s -1 -B {dst} -p {port} -J'],stdout=sp.PIPE,stderr=sp.PIPE,text=True)
 try:
  time.sleep(.9)
  if srv.poll() is not None:raise RuntimeError('test server failed to start')
  rem=rcounters();before=counters();wifi=counts()[1];begin=stat()
  args=['iperf3','-c',dst,'-B',src,'--bind-dev','eth0','-p',str(port),'-t',str(t),'-P',str(streams),'-J','--connect-timeout','3500']+{'send':[],'receive':['-R'],'duplex':['--bidir']}[mode]
  if rate:args.extend(["-b",rate])
  if size:args.extend(["-l",str(size)])
  if udp:args.extend(["-u","--udp-counters-64bit"])
  if mss:args.extend(["-M",str(mss)])
  cli=sp.Popen(args,stdout=sp.PIPE,stderr=sp.PIPE,text=True)
  samples=[];deadline=time.monotonic()+t+9
  while cli.poll() is None:
   try:samples.append(stat())
   except OSError:samples.append([])
   if time.monotonic()>deadline or samples[-1]!=begin:
    cli.terminate();break
   time.sleep(.2)
  stdout,stderr=cli.communicate(timeout=3)
  after=counters();wifiend=counts()[1];rend=rcounters()
  if cli.returncode:
   print('iperf error', [s for s in ('Permission denied','Operation not permitted','Connection refused','timed out','unable to connect','bind failed','No route','Resource temporarily unavailable') if s in stdout+stderr],len(samples))
   raise RuntimeError('test incomplete')
  c=json.loads(stdout)
  if 'error' in c:
   print('client',c['error'].replace(src,'local').replace(dst,'peer')[:180], 'samples',len(samples),'stable',all(v==begin for v in samples),'wired',delta(after,before),'remote',delta(rend,rem),'intervals',len(c.get('intervals',[])),flush=True)
   if srv.poll()!=None:
    raw,e=srv.communicate()
    print('server',json.loads(raw).get('error','none').replace(src,'local').replace(dst,'peer')[:160] if raw.startswith('{') else 'no JSON')
   raise RuntimeError('iperf client reported an error')
  assert all(x['local_host']==src and x['remote_host']==dst for x in c['start']['connected'])
  out,err=srv.communicate(timeout=5)
  if srv.returncode:raise RuntimeError('server status error')
  sv=json.loads(out)
  assert all(x['local_host']==dst and x['remote_host']==src for x in sv['start']['connected'])
  def sums(data):
   return {k:{'mbps':round(v['bits_per_second']/1e6,3),'bytes':v['bytes'],'retransmits':v.get('retransmits'),'packets':v.get('packets'),'lost':v.get('lost_packets'),'seconds':round(v['seconds'],3)} for k,v in data['end'].items() if k.startswith('sum') and isinstance(v,dict) and 'bytes' in v}
  result=dict(mode=mode,mss=mss,rate=rate,size=size,udp=udp,streams=streams,seconds=t,client=sums(c),server=sums(sv),wired=delta(after,before),peer=delta(rend,rem),wifi_rx_tx_bytes=[a-b for a,b in zip(wifiend[2:],wifi[2:])],stable=all(x==begin for x in samples) and stat()==begin,sample_count=len(samples),usb_mbps=begin[1],link_mbps=begin[3],peer_return_ethernet=verify_peer())
  print(result,flush=True)
  with Path(f'result-{mode}-{time.monotonic_ns()}.json').open('x') as f:json.dump(result,f,indent=2)
 finally:
  if srv.poll() is None:
   try:srv.communicate(timeout=1)
   except sp.TimeoutExpired:srv.terminate();srv.communicate(timeout=4)
if __name__=='__main__':
 for m in sys.argv[1:]:
  test(m,12 if m!='duplex' else 10)
