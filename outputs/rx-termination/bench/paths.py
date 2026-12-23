from wired import *
def neigh(src,dst):
 def mac(n):return Path('/sys/class/net',n,'address').read_text().strip()
 data=remote("ip -j neigh show dev eth0 to "+src+"; cat /sys/class/net/eth0/address; test $(id -u) = 0 && echo 'admin' || echo 'normal'").splitlines()
 print('peer sees',[(x['state'],x.get('lladdr')==mac('eth0'),x.get('lladdr')==mac('wlan0')) for x in json.loads(data[0])],'remote session',data[-1])
 print('local sees',[(x['state'],x.get('lladdr')==data[1]) for x in json.loads(local('ip','-j','neigh','show','dev','eth0','to',dst))])
def counts():
 return [[int(Path('/sys/class/net',n,'statistics',ctr).read_text()) for ctr in ('rx_packets','tx_packets','rx_bytes','tx_bytes')] for n in ('eth0','wlan0')]
if __name__=='__main__':
 src,dst=active(),peer4()
 neigh(src,dst)
 start=counts();ping(src,dst,10);print('wired & wifi deltas',[[x-y for x,y in zip(row,old)] for row,old in zip(counts(),start)])
 neigh(src,dst)
