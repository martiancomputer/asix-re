"""Local R4 machine-code experiments, isolated peripheral models."""
from check import Test,stock,out,root
from chip import Chip,capture
import csv
dest=out/'map'
def save(n,h,rows):
 with (dest/n).open('w') as f:
    w=csv.writer(f);w.writerow(h.split());w.writerows(rows)
def run(pc,word=0,r7=0,r5=0,ab=0,alt0=0):
 m=Test();m.pbus[0x1880]=word;m.ram[7]=r7;m.ram[5]=r5;m.x[0xab]=ab;m.alt[0]=alt0
 m.pc=0x3f84;m.call(pc);m.until({0x3f84},50000)
 assert m.sfr[0x81]==80
 return m
def bus(m):
 return [(k,v) for _,_,t,k,v in m.events if t=='PBUS-W']
if __name__=='__main__':
 rows=[]
 for pc,p,q in [(0x6c7b,0,0),(0x6c7b,1,0),(0x6c7b,1,1),(0x11224,0,0),(0xf899,0,0)]:
    def probe(v):
        m=run(pc,v,p,q)
        assert any(a==0x1880 for a,x in bus(m)),(hex(pc),bus(m))
        return m.pbus[0x1880]
    constant=probe(0);mask=probe(0xffffffff)^constant
    for v in [1<<i for i in range(32)]+[0xaaaaaaaa,0x55555555,0x12345678]:
        assert probe(v)==(v&mask)|constant
    print(hex(pc),p,q,hex(mask),hex(constant),[(hex(k),hex(v)) for k,v in bus(run(pc,0,p,q))])
    rows.append([hex(pc),p,q,hex(mask),hex(constant)])
 save('pbus.csv','entry r7 r5 keep_mask set_mask',rows)
 rows=[]
 for mode in range(4):
    for ab in [0,1]:
        m=run(0x4d93,r7=mode,r5=2,ab=ab)
        pairs=[(hex(k),hex(v)) for n,pc,t,k,v in m.events if t in ('selector2','mac')]
        print(mode,ab,pairs)
        rows.append([mode,ab,hex(m.alt[10]),hex(m.mac[0x4c]),hex(m.mac[0x4e]),pairs])
 save('selector-a.csv','mode AB alt0a mac4c mac4e writes',rows)
def packed(word,fields):
 m=Test();m.pc=0x11812;m.pbus[0x1880]=word
 for a,v in fields.items():m.x[a]=v
 m.until({0x118e1})
 assert len(bus(m))==1
 return m.pbus[0x1880]
sources={}
for a in (0x11b1,0x11c5,0x11c6):
 for bit in range(8):
    v=packed(0,{a:1<<bit})
    if v:sources[a,bit]=v
print('field sources',[(hex(a),b,hex(v)) for (a,b),v in sources.items()])
save('fields.csv','xram bit mask',[(hex(a),b,hex(v)) for (a,b),v in sources.items()])
for w in [0,0xffffffff,0x12345678]:
 for value in [0,1,0x55,0xaa,0xff]:
    expected=w&~1023
    for (a,bit),v in sources.items():
        if value>>bit&1:expected|=v
    assert packed(w,dict.fromkeys((0x11b1,0x11c5,0x11c6),value))==expected
for w in (0,1,4,0xfaceb00c,0xffffffff):
 m=Test();m.pbus[0x1880]=w;m.pc=0x3f84
 for a in [0x1296a,0x11224]:
    m.sfr[224]=0;m.call(a);m.until({0x3f84})
 print('prepared 11224',hex(w),hex(m.pbus[0x1880]))
 m=Test();m.pbus[0x1880]=w;m.pc=0x1270d;m.until({0x1272a})
 print('1270d',hex(w),hex(m.pbus[0x1880]))
for k in range(256):
 m=Test();m.pc=0xd926;m.alt[0]=k;m.until({0xd941})
 assert m.alt[0]==k&~4 and (0xd93b in m.visited)==bool(k&4)
print('PASS 256 selector 0 cases')
def descriptor(mode,k):
 m=Test();m.alt[0]=k;m.x[0x1676]=mode
 m.x[0xeac:0xebe]=stock[0x211:0x223]
 m.x[0xebe:0xec8]=stock[0x226:0x230]
 m.pc=0x3f84;m.call(0xd942);m.until({0x3f84})
 assert m.x[0xebd]==m.x[0xec6]==m.x[0x14c3]
 return tuple(m.x[i] for i in (0xeb0,0xeb1,0xebd,0xec6,0x14c3))
rows=[]
for mode in range(4):
 for k in range(256):
    desc=descriptor(mode,k)
    expected=1 if k&4 or mode==0 else 2 if mode<3 else 3
    assert desc[2]==expected
    assert desc==descriptor(mode,k&4)
    if k in [0,4,0x41,0x49,0x4d]:rows.append((mode,hex(k),*desc))
save('descriptors.csv','mode selector0 class subclass configurations qualifier_count cached_count',rows)
print('PASS 1024 descriptor combinations')
def prepared(w,site):
 m=Test();m.pbus[0x1880]=w;m.pc=0x3f84
 if site==0x11224:
    for sub in (0x1296a,site):
        m.sfr[224]=0;m.call(sub);m.until({0x3f84})
 else:
    m.pc=site;m.until({0x1272a})
 return m.pbus[0x1880]
for site,keep,setbits in [(0x11224,0xffffffff,0x100),(0x1270d,0xfffffc00,0x3e3)]:
 for w in [0,0xffffffff,0x12345678]+[1<<i for i in range(32)]:
    assert prepared(w,site)==(w&keep)|setbits
blocks=[]
for size in [8,16]:
 m=Test();m.ram[1:6]=bytes([0x42,7,1,0,size]);m.x[0x742:0x752]=bytes(range(16))
 m.pc=0x3f84;m.call(0xd44c);m.until({0x3f84},20000)
 z=[(n,hex(p),hex(k),hex(v)) for n,p,t,k,v in m.events if t=='opaque81']
 print('block',size,z)
 blocks.extend([[size,*r] for r in z])
save('blocks.csv','input_bytes step pc modeled_address buffer',blocks)
