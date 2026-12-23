from common import *
def router(cmd):
 p=sp.run(ssh[:-1]+['router.invalid',cmd],capture_output=True,text=True,timeout=10)
 if p.returncode:print('ssh status',p.returncode,[t for t in ['not found','Permission denied','timed out','No route to host','unreachable','Host key verification failed','no matching'] if t.lower() in p.stderr.lower()])
 return p.stdout.strip()
if __name__=='__main__':
 print(router('uname -s; for c in ethtool swconfig bridge brctl ip; do command -v "$c"; done; for f in /sys/class/net/*; do if [ -e "$f/speed" ] && [ "$(cat "$f/carrier" 2>/dev/null)" = 1 ]; then echo "${f##*/} $(cat "$f/speed" 2>/dev/null) $(cat "$f/duplex" 2>/dev/null)"; fi; done'))
