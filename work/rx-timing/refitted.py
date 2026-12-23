"""IN-only reads on the existing USB configuration. Do not select a configuration."""
import os,fcntl,sys,time,json
from pathlib import Path
import usb.core,usb.util
from ss_read import regs,root
out=root/'outputs/rx-termination/refitted'
os.umask(0o077)
with (root/'outputs/efuse-review/.trial.lock').open('a') as lock:
 fcntl.flock(lock,fcntl.LOCK_EX|fcntl.LOCK_NB)
 d,=usb.core.find(find_all=True,idVendor=0xb95,idProduct=0x1790)
 assert d.port_numbers==(1,) and d.bus in (1,2)
 p=Path('/sys/bus/usb/devices')/f'{d.bus}-1'
 def state():
  assert int((p/'devnum').read_text())==d.address
  return {k:(p/k).read_text().strip() for k in ('speed','version','bConfigurationValue')}|{'drivers':sorted(f.resolve().name for f in p.glob('*/driver')),'carrier':[f.read_text().strip() for f in p.glob('*/net/*/carrier')]}
 def rd(cmd,v,i,n,typ=0xc0):
  try:
   b=bytes(d.ctrl_transfer(typ,cmd,v,i,n,timeout=1200))
   if typ==0xc0 and len(b)!=n:return 'short'
   return b
  except usb.core.USBError as e:return 'errno '+str(e.errno)
 def fmt(v):return v[::-1].hex() if isinstance(v,bytes) else v
 log=dict(initial=state(),samples=[])
 print(log['initial'],flush=True)
 assert log['initial']['carrier']==['0']
 try:
  for j in range(3):
   rr={}
   for bank,k in (regs if j!=1 else regs[::-1]):
    v=rd(0x81,k,bank,4)
    rr[f'{bank}:{k:04x}']=fmt(v)
    if isinstance(v,str):break
   print(j,rr,flush=True)
   log['samples'].append(rr)
   time.sleep(.12)
  log['fw']=[fmt(rd(0x2a,i,1,1)) for i in (253,254,255,252)]
  log['link']=fmt(rd(1,2,1,1))
  bos=rd(6,0xf00,0,255,0x80)
  log['bos']=bos.hex() if isinstance(bos,bytes) else bos
  print('version,link,BOS',log['fw'],log['link'],log['bos'],flush=True)
  hdr=rd(0x21,0,0,256)
  ref=(root/'outputs/spi-breakout/P25Q40-_ngk211x/stock.bin').read_bytes()
  log['spi']=dict(prefix=hdr[:20].hex(),match=hdr==ref[:256]) if isinstance(hdr,bytes) else hdr
  log['final']=state()
  print(log['spi'],log['final'])
 finally:
  usb.util.dispose_resources(d)
  dest=out/f'read-{time.monotonic_ns()}.json'
  dest.write_text(json.dumps(log,indent=2))
  print(dest.name)
