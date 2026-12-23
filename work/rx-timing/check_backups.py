from pathlib import Path
import csv,hashlib,json
base=Path(__file__).resolve().parents[2]/'outputs'
p=base/'asix-108'
hashes=set()
def sha(data):return hashlib.sha256(data).hexdigest()
files=sorted([*p.glob('before-d*.bin'),*p.glob('backup-d*.bin')])
with (base/'rx-timing/flash-audit.csv').open('w') as out:
 w=csv.writer(out);w.writerow(['backup','expected','bytes','match','sha256'])
 for f in files:
    n=int(f.name.split('-d')[1].split('.')[0].split('-')[0])
    exp=n if f.name.startswith('backup') else n-1
    image=p/f'diag108-d{exp}.bin' if exp>1 else p/'diag108.bin' if exp==1 else p.parent/'asix-comparison/r0-1.0.6.bin'
    data=f.read_bytes()
    ok=len(data)==524288 and data==image.read_bytes().ljust(524288,b'\xff')
    w.writerow([f.name,image.name,len(data),ok,sha(data)])
    assert ok
    hashes.add(sha(data))
print(len(files),'matching backups',len(hashes),'distinct contents')
