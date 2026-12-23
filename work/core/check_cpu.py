"""Checks against Ghidra, synthetic operands, and archived R4 init records."""
import csv,sys,itertools,collections
from chip import Core,stock,out
from pathlib import Path
fw=Path(sys.argv[1]).resolve()
d=fw/'research/r4'
ins=list(csv.DictReader((d/'instructions.csv').open()))
gh={int(a,16):z for a,*z in (l.rstrip('\n').split('\t') for l in (out/'flat.tsv').read_text().splitlines())}
def run():
 c=Core(stock);c.step()
 assert c.pc==0xe39 and c.width()==2
 c.until({0xe42});assert c.width()==3
 c.until({0x3e9e})
 expected={}
 for line in csv.DictReader((d/'init.csv').open()):
    p=int(line['xram'],16)
    for i,b in enumerate(bytes.fromhex(line['hex'])):expected[p+i]=b
 assert c.xwrites==set(expected) and all(c.x[i]==b for i,b in expected.items())
 print('PASS reset through bytecode initializer',c.steps,'instructions',len(expected),'XRAM bytes, SP',hex(c.sfr[129]))
 assert gh[0][3]=='e3921' and int(gh[0][3],16)>len(stock)
 assert c.sfr[129]==80
 opcodes=set();m=Core(stock);sfr=collections.defaultdict(list)
 for line in ins:
    pc=int(line['pc'],16);raw=bytes.fromhex(line['bytes'])
    assert stock[pc:pc+len(raw)]==raw
    h,kind,fall,jumps,op=gh[pc];opcodes.add(stock[pc])
    if not pc:continue
    assert raw.hex()==h
    m.sfr=bytearray(256);m.ram=bytearray(256);m.pc=pc
    m.sfr[157]=2;m.sfr[129]=0x50;m.reads.clear();m.writes.clear()
    m.step()
    if kind=='FALL_THROUGH':assert m.pc==int(fall,16),(op,pc,m.pc)
    elif kind.startswith('UNCONDITIONAL'):assert m.pc==int(jumps,16),(op,pc,m.pc)
    elif kind=='CONDITIONAL_JUMP':assert m.pc in (int(fall,16),int(jumps,16))
    elif kind in ('TERMINATOR','COMPUTED_JUMP'):assert m.pc==0
    else:raise ValueError(kind)
    for j in m.reads|m.writes:sfr[j].append((pc,op,'R'*(j in m.reads)+'W'*(j in m.writes)))
 print('PASS',len(ins),'known sites,',len(opcodes),'different opcodes; flat Ghidra byte matches outside reset',len(ins)-1)
 bits={0x10,0x20,0x30,0x72,0x82,0x92,0xa0,0xa2,0xb0,0xb2,0xc2,0xd2}
 # Build direct and bit operand map separately from data-flow emulation.
 with (out/'sfr.csv').open('w') as f:
    w=csv.writer(f);w.writerow(['pc','opcode','address_space','operand','byte','bit'])
    for line in ins:
        r=bytes.fromhex(line['bytes']);o=r[0];n=o&15
        pos=[]
        if o in bits:pos=[1]
        elif o==0x85:pos=[1,2]
        elif o in (0x05,0x15,0x25,0x35,0x42,0x43,0x45,0x52,0x53,0x55,0x62,0x63,0x65,0x75,0x95,0xb5,0xc0,0xc5,0xd0,0xd5,0xe5,0xf5) or 0x86<=o<=0x8f or 0xa6<=o<=0xaf:pos=[1]
        for j in pos:
            k=r[j]
            if k>=128:w.writerow([line['pc'],line['instruction'],'bit' if o in bits else 'direct',hex(k),hex(k&248 if o in bits else k),k&7 if o in bits else ''])
 for op in (0x24,0x34,0x94):
    z=Core(bytes([op,0]))
    for y in range(256):
        z.code=bytes([op,y])
        for x,k in itertools.product(range(256),range(2)):
            z.pc=0;z.sfr[224]=x;z.sfr[208]=k<<7;z.step()
            q=x-y-k if op==0x94 else x+y+(k if op==0x34 else 0)
            ov=((x^y) if op==0x94 else ~(x^y))&(x^q)&128
            assert z.sfr[224]==q&255 and z.bit(215)==int(q<0 or q>255) and z.bit(210)==int(bool(ov))
            assert z.bit(214)==bool((x^y^q)&16) and z.bit(208)==(q&255).bit_count()&1
 print('PASS 393216 ADD/ADDC/SUBB vectors, carry, auxiliary carry, signed overflow and parity')
 c=Core(stock);c.sfr[129]=80;c.sfr[157]=2
 c.put(0xaf,0x55);c.setbit(0xaf,1);assert c.sfr[0xaf]==0x55 and c.sfr[0xa8]==128
 c.pc=0x12345;c.call(0x10928);assert c.ram[81:84]==bytes.fromhex('452301')
 c.step();assert c.pc==0x12345 and c.sfr[129]==80
 c.pc=0;c.code=bytes.fromhex('787f78fe76a5');c.sfr[208]=0x18
 for _ in range(3):c.step()
 assert c.ram[24]==0xfe and c.ram[254]==0xa5 and c.sfr[254]==0
 print('PASS three-byte return, register bank 3, high indirect RAM, bit vs direct AF')
 mappings=list(csv.DictReader((d/'switches.csv').open()))
 for row in mappings:
    a=int(row['call'],16);z=Core(stock);z.pc=a;z.sfr[157]=2;z.sfr[129]=80
    arg=int(row['key'],16) if row['key']!='default' else next(k for k in range(256) if hex(k) not in [r['key'] for r in mappings if r['call']==row['call']])
    z.sfr[224]=arg&255;z.ram[4:8]=arg.to_bytes(4,'big')
    z.step()
    assert z.pc in (0xbd2,0xbfa)
    z.until({0xbee,0xc15},5000);z.step()
    assert z.pc==int(row['target'],16) and z.sfr[129]==80,(row,hex(z.pc))
 print('PASS',len(mappings),'switch arms including defaults by running actual POP/MOVC/JMP helpers')
if __name__=='__main__':run()
