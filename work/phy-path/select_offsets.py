import csv,sys
from pathlib import Path
fw=Path(sys.argv[1])
rows=list(csv.DictReader((fw/'research/r4/instructions.csv').open()))
ranges='88d1-896c 3e0b-3e12 ba90-ba9a bad5-bbc7 bc70-bc76 5504-5514 b6d5-b6e1 4fdf-5030 cbc1-cbd4 133db-133e4 17ca-17d1 178c-1799 1079-1092 17d1-17fa 4550-45b1 3cb6-3cbd 450f-4518 7b38-7b3c 5555-555c 0b45-0b59 a9e5-a9eb cf22-cf28 f772-f77a f698-f6a2 133db-133e4 2c98-2c9c 92aa-9314 d28a-d291 8a0d-8a62 131ff-1320d 133a5-133ad 4d8f-4e23 544a-5470 45f8-4a42 8c2e-8f20 7acd-7ad0 115e8-115fc 12a2b-12a45 7175-7220 131dc-131ee 1323f-13246 10900-10938 2d0b-2de4 31af-33a8 3498-3556 1311c-13126 b8c4-b8d4 0ae4-0b45 0b90-0bb4 12c85-12c96 12dec-12dfc 11279-11280 132fb-1330c 12fad-12fb4 130b0-130c0 9a00-9a15 8530-854f 1098e-109bf 93ab-943f d90f-d921 4b00-4b25 12d58-12d62 128cf-128db 3549-3556 13296-132a0 1121d-11270 12b40-12b5b 4a42-4a80 4a90-4ae0 9310-9364 7c23-7ca0 8be0-8bf7 0854-0888 3e9e-3f45 4d29-4d52 7451-7679 7ad0-7b10 845c-8476 854f-87b0 112e1-113be 61c7-6280 12960-129d0 7388-7432 203b-206a 2531-2541 130b0-130c6 4e1c-4e23 7c23-7cb0 46e0-4710 8d24-8da0 8ae3-8bcf 8f20-92aa 1098e-10b51 33a8-3499 4534-457b 3556-3647 2c9c-2d0b 2de4-2e13 7b3c-7bd4 31aa-31db 12a45-12a4f 12efe-12f0e 132d5-132dd 4a42-4a6e 4d52-4d70 42b1-42f7 45b0-45ec 4a9d-4b20 4a70-4a93 c330-c34b 4880-48fa 1059f-1060f 113be-11420 108e5-1098e 13296-132a0 12b49-12b5b 8c60-8ca0 109bf-109db 1161b-11620 115fc-1161b 7424-742a'
r=[tuple(int(v,16) for v in x.split('-'))for x in ranges.split()]
b=Path('work/compare/v7.bin').read_bytes()
with open('outputs/phy-path/offsets.txt','w') as f:
 for x in rows:
  p=int(x['pc'],16);code=bytes.fromhex(x['bytes'])
  assert b[p:p+len(code)]==code
  if any(a<=p<z for a,z in r) or any(t in x['instruction'] for t in ('0x00203b','0x002531','0x0090bb','0x004d69','0x0090bd','0x004d6b','0x004d29','0x004d2d','0x0031aa','0x002c9c','0x002de4','0x007b3c')):print(x['pc'],file=f)
