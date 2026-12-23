from pathlib import Path
import sys,csv,re
fw=Path(sys.argv[1])
rom=Path('work/compare/v7.bin').read_bytes()
ranges='3e82-3eaf 3ef3-3fa5 416b-4262 a324-a46d 9233-9288 934e-93da 4d88-4e23 45d8-45f8 2531-2541 203b-206a 7ba7-7bd4 12862-12896 457b-45b0 b19d-b269 42b1-42f6 11592-11621 11639-11699 11ff1-12027 121a5-1227b 7dd0-7e21 6157-6198 8540-854f 8696-86ba 7c23-7dbb 8bf1-8c2e 112e1-113a3 8bc5-8bce 0b90-0bbc 3cb6-3cbd 0b21-0b32 8f2c-8fd6 9074-90b6 3cbd-3d03 109a1-109bf 8476-8540 3e34-3e82 bf01-bf50 10be0-10bf2'
rs=[tuple(int(x,16)for x in r.split('-')) for r in ranges.split()]
rows=list(csv.DictReader((fw/'research/r4/instructions.csv').open()))
pcs=set()
for i,r in enumerate(rows):
 p=int(r['pc'],16);b=bytes.fromhex(r['bytes']); assert rom[p:p+len(b)]==b
 if any(a<=p<z for a,z in rs):pcs.add(p)
 if re.search(r'(?:CALL|JMP) 0x0+(?:458b|42b8|b19d|b257|b25f|115fc|1161b|7424|11ffc|11ff1|9233|a324|a3b1|aade|a3c2|a35e|7dba|4d93)$',r['instruction']):
    pcs.update(int(x['pc'],16) for x in rows[max(i-5,0):i+3])
Path('outputs/park500/clock-pcs.txt').write_text(''.join(f'{p:05x}\n' for p in sorted(pcs)))
