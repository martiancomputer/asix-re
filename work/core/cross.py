from chip import out,root,Core,stock
import csv
from validation import csvout
versions=[]
for v in (4,6,7):
    code=(root/f'work/compare/v{v}.bin').read_bytes()
    cpu=Core(code);cpu.step();reset=cpu.pc
    assert code[reset:reset+32]==stock[0xe39:0xe39+32]
    cpu.until({reset+32});assert cpu.width()==3 and cpu.sfr[129]==80
    cpu.step();init=cpu.pc
    cpu.until({reset+36});cpu.step()
    versions.append(dict(version='1.0.'+str(v),entry=hex(reset),table_loader=hex(init),application=hex(cpu.pc),steps=cpu.steps,initialized=len(cpu.xwrites),SP=hex(cpu.sfr[129])))
    print(versions[-1])
csvout('cross-version.csv',versions)
