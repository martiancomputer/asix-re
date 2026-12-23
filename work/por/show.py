import sys,csv
from pathlib import Path
d=Path.cwd()/'firmware-reconstruction/outputs/ax88179a-firmware/research/r4'
s={int(r['pc'],16):r['instruction'].replace('0x00','0x') for r in csv.DictReader((d/'instructions.csv').open())}
for arg in sys.argv[1:]:
 if arg.startswith('@'):
  t=int(arg[1:],16);print('to',arg,' '.join(x['source'] for x in csv.DictReader((d/'edges.csv').open()) if int(x['target'],16)==t));continue
 a,b=map(lambda k:int(k,16),arg.split('-'))
 print(' '.join(f'{i:x}:{v}'for i,v in s.items()if a<=i<b))
