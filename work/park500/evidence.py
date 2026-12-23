"""Assert the extracted clock dependency chain and the image entry site."""
from pathlib import Path
import hashlib
out=Path(__file__).resolve().parents[2]/'outputs/park500'
rows=(out/'clock.tsv').read_text().splitlines()
assert all('unresolved' not in r for r in rows)
pcs={int(r.split()[0],16):r.split('\t')[2] for r in rows}
for pc,dst in [(0x3f19,0xa3c2),(0xa441,0xaade),(0xaade,0x9233),(0x3f55,0x458b),(0x4599,0xb19d),(0x4189,0x42b8),(0x42bf,0xb19d),(0x41a8,0x8bf1),(0x41b5,0xa3c2),(0xa456,0xa3b1),(0xa3b1,0xa324),(0xb259,0x2531),(0xb261,0x2531),(0x3f20,0xc342),(0xa33f,0xc342)]:
 assert pcs[pc]==f'ACALL 0x{dst:06x}',(hex(pc),pcs[pc])
for pc,s in [(0x418d,'JZ 0x0041d7'),(0xb257,'MOV R7,#0x6'),(0xb25f,'MOV R7,#0x7'),(0x2538,'MOV 0xb6,R7'),(0x253a,'MOV R7,0xb7'),(0x121c4,'INC 0x09'),(0x121ca,'INC 0x08')]:
 assert pcs[pc]==s,(hex(pc),pcs[pc])
print('PASS Ghidra clock path and call-site assertions:',len(pcs),'instruction starts checked for successful decode')
