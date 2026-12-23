from router import router
from common import *
import time
def stats():
 p=Path('/sys/class/net/eth0')
 d=Path('/sys/bus/usb/devices/2-1')
 return [int((d/'devnum').read_text()),int((d/'speed').read_text())]+[int((p/a).read_text()) for a in ('carrier','speed','carrier_changes','statistics/rx_packets','statistics/tx_packets','statistics/rx_bytes','statistics/tx_bytes','statistics/rx_errors','statistics/tx_errors')]
def ports():
 return [int(s) for s in router('for d in eth0.4 eth0.2; do for k in carrier_changes speed statistics/rx_errors statistics/rx_crc_errors statistics/tx_errors statistics/rx_dropped statistics/tx_dropped; do cat /sys/class/net/$d/$k; done; done').split()]
r=ports()
t=time.monotonic()
a=stats()
n=0;changes=0;last=a;intervals=[]
while time.monotonic()-t<45:
 try:b=stats()
 except (FileNotFoundError,OSError):changes+=1;break
 if b[:5]!=last[:5]:changes+=1
 n+=1
 if time.monotonic()-t>=len(intervals)+1:
  intervals.append([round(time.monotonic()-t,2)]+[x-y for x,y in zip(b[5:],last[5:])]);last=b
 time.sleep(.025)
end=ports()
out=dict(duration=round(time.monotonic()-t,2),samples=n,changes=changes,usb_mbps=a[1],ethernet_mbps=a[3],carrier_changes=b[4]-a[4],router_deltas=[x-y for x,y in zip(end,r)],traffic=[x-y for x,y in zip(b[5:],a[5:])])
print(out)
out['seconds_rxpkt_txpkt_rxbytes_txbytes_rxerr_txerr']=intervals
Path('stability.json').write_text(json.dumps(out,indent=1))
