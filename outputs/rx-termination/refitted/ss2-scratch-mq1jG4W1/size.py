import sys
sys.path.insert(0,'tools')
import build_ss_recovery as b
for section in open('src/ss-v2/controller.asm').read().split('.org ')[1:]:
 a,z=map(lambda x:int(x,0),section.splitlines()[0].split()); pc=a
 for line in section.splitlines()[1:]:
  s=line.strip()
  if s.startswith('.') or s.startswith(';') or not s or s.endswith(':'):continue
  if s.split()[0] in ('SJMP','JZ','JNZ','ACALL','AJMP'):s=s.split()[0]+' '+hex(pc)
  pc+=len(b.asm.encode(pc,s,b.isa))
 print(hex(a),z-pc)
