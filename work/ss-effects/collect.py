from pathlib import Path
import sys,csv,re
p=Path(sys.argv[1])/'research/r4'
rows=list(csv.DictReader((p/'instructions.csv').open()))
rom=Path('work/compare/v7.bin').read_bytes()
edges=list(csv.DictReader((p/'edges.csv').open()))
seeds=set()
for e in edges:
 if int(e['target'],16) in {0x31aa,0x7b3c,0x2c9c,0x2de4,0x90c5,0x4a4d,0x4a49,0x4d52,0x45b0,0x4d62,0x4d64,0x91b2,0x91b4,0x8ae8,0x8f2c,0x8f20,0x35ea,0x35e8,0x3404,0x35fc,0x90b6,0x2d58,0x10950,0x4894,0x241c,0x109db,0x8ba1,0x8b94,0x8b9b}:seeds.add(int(e['source'],16))
ranges='0c20-0c34 9074-90e6 130b0-130c0 12f23-12f2e 133bb-133c4 1311c-13126 11575-1157c 6be6-6bf0 17ca-17d1 178c-1799 1079-1092 5555-555c 17e0-17f0 2c98-2c9c 92aa-9314 d28a-d291 12cb7-12cc1 13231-13246 13238-1323f 74c4-74d0 3e0b-3e12 4d69-4d74 4b09-4b10 12862-12891 1313a-13141 35e7-3647 19a1-19bd 1f00-200b 2d0b-2de9 31aa-3556 3556-3647 42b1-42f2 4351-4380 450f-45c0 45f8-4a6e 4d52-4d70 7b38-7b9f 8ae3-8bd0 8c2e-9314 b640-b679 b6d5-b70b bc10-bc39 bd73-bda2 cd00-cd15 108ad-10a0b 1121d-1128c 128db-128e8 1296a-12976 12b49-12b5b 12f23-12f2e 12c85-12c90 12dec-12df8 1323f-13246 130b0-130b7 12a45-12a4f 11279-11280 12f04-12f0e 0ae4-0b58 0b90-0bb4 0bfa-0c36 3cb6-3cbd 11575-1157c 2e03-2e12 0cf22-0cf28 a9e5-a9eb f772-f77a'
rr=[tuple(int(k,16) for k in v.split('-')) for v in ranges.split()]
pcs=set()
for i,r in enumerate(rows):
 pc=int(r['pc'],16)
 b=bytes.fromhex(r['bytes']);assert rom[pc:pc+len(b)]==b
 if any(l<=pc<h for l,h in rr):pcs.add(pc)
 if pc in seeds or re.search('R[46],#0x(34|3e)$|DPTR,#0x(34|3e)..$',r['instruction']):
  pcs.update(int(x['pc'],16) for x in rows[max(0,i-10):i+5])
Path('outputs/ss-effects/offsets.txt').write_text(''.join(f'{pc:05x}\n' for pc in sorted(pcs)))
print(len(pcs))
