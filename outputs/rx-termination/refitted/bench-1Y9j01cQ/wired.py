from common import *
def uid():
 u=Path('.profile').read_text().strip()
 assert nm('-g','connection.id','connection','show','uuid',u)=='Temporary ASIX measurement'
 return u
def peer4():
 addr=ipaddress.ip_address(socket.gethostbyname('peer.invalid'))
 r=next(i for i in netinfo()[0] if i['ifname']=='eth0')
 assert addr.is_private and str(addr) in lanips(r)
 return str(addr)
def ping(src,dst,count=4):
 p=sp.run(['ping','-n','-I','eth0','-I',src,'-c',str(count),'-i','0.2','-W','1',dst],capture_output=True,text=True)
 print('wired ICMP',p.returncode,[l for l in p.stdout.splitlines() if 'packet loss' in l or 'rtt' in l])
 return p.returncode
def active():
 return lanips(json.loads(local('ip','-j','address','show','dev','eth0'))[0])[0]
def setup():
 u=uid()
 dst=peer4()
 net=ipaddress.ip_network(dst+'/24',strict=False)
 used={dst}
 for row in json.loads(local('ip','-j','address')):used.update(lanips(row))
 for table in (local('ip','-j','-4','neigh','show'),remote('ip -j -4 neigh show dev eth0')):
  used.update(i['dst'] for i in json.loads(table))
 for row in json.loads(local('ip','-j','-4','route','show','default')):used.add(row.get('gateway'))
 src=next(str(net[i]) for i in range(249,220,-1) if str(net[i]) not in used)
 nm('con','modify','--temporary','uuid',u,'ipv4.method','manual','ipv4.addresses',src+'/24','ipv4.dad-timeout','3000','ipv4.may-fail','no','ipv4.never-default','yes','ipv4.ignore-auto-dns','yes','ipv4.ignore-auto-routes','yes','ipv4.route-metric','32000')
 nm('-w','15','connection','up','uuid',u,'ifname','eth0')
 assert active()==src
 print('default device(s)',[r.get('dev') for r in json.loads(local('ip','-j','-4','route','show','default'))])
 print('bound route',json.loads(local('ip','-j','route','get',dst,'from',src,'oif','eth0'))[0].get('dev'))
 ping(src,dst)
 print('reverse ICMP',remote('ping -n -I eth0 -c 3 -i .25 -W 1 '+src+' 2>/dev/null | grep -E "packets transmitted|^rtt" || true'))
 print('peer on eth0',[v.get('state') for v in json.loads(local('ip','-j','neigh','show','dev','eth0','to',dst))])
 print('return via ASIX',[v.get('lladdr')==Path('/sys/class/net/eth0/address').read_text().strip() for v in json.loads(remote('ip -j neigh show dev eth0 to '+src))])
if __name__=='__main__':setup()
