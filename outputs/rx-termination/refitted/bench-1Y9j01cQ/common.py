import subprocess as sp, json, ipaddress, socket, pathlib, shlex, os
from pathlib import Path
ssh=['ssh','-o','BatchMode=yes','-o','StrictHostKeyChecking=yes','-o','UpdateHostKeys=no','-o','ConnectTimeout=6','-o','ControlMaster=no','-o','ControlPath=none','peer.invalid']
def remote(cmd,timeout=12):
 r=sp.run(ssh+[cmd],capture_output=True,text=True,timeout=timeout)
 if r.returncode:
  print('control error',r.returncode, [s for s in ('Permission denied','verification failed','timed out','Connection refused','not found','No route to host') if s in r.stderr])
  raise RuntimeError('remote command failed')
 return r.stdout.strip()
def local(*args):return sp.check_output(args,text=True).strip()
def netinfo():
 lan=json.loads(remote('ip -j address show'))
 eth=json.loads(local('ip','-j','address','show','dev','eth0'))[0]
 return lan,eth
def lanips(n):
 return [a['local'] for a in n['addr_info'] if a['family']=='inet' and a['scope']=='global']
if __name__=='__main__':
 print(remote('uname -s; command -v iperf3 || true; command -v python3 || true; command -v ip || true; command -v ethtool || true'))
 lan,eth=netinfo()
 for i in lan:
  if i['ifname']=='lo':continue
  print('interface:',i['ifname'],'status:',i['operstate'],'addresses:',[(a['family'],a['scope'],a['prefixlen'],a.get('local')==socket.gethostbyname('peer.invalid')) for a in i['addr_info']])
 print('local',[(a['family'],a['scope']) for a in eth['addr_info']])
def nm(*args):
 r=sp.run(['nmcli',*args],capture_output=True,text=True)
 if r.returncode:raise RuntimeError('temporary network activation failed: '+r.stderr[:125])
 return r.stdout.strip()
def ll(i):
 return next(str(ipaddress.IPv6Address(a['local'])) for a in i['addr_info'] if a['family']=='inet6' and a['scope']=='link')
def endpoints():
 lan,eth=netinfo()
 peer=next(i for i in lan if i['ifname']=='eth0')
 return ll(eth)+'%eth0',ll(peer)+'%eth0'
