from variants import *
stock=(root.parents[1]/'work/compare/v7.bin').read_bytes()
assert sha(stock)=='9738dff048958df09d61d3dfc6cb373ec3ce037e9ea39cf514547811e1abb176'
def make(n):
 assert __debug__ and n in (25,26,27,28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47)
 orig=build(23)
 b=bytearray(orig[512:])
 changed=set()
 def put(pc,size,data):
    assert len(data)<=size and not changed.intersection(range(pc,pc+size))
    changed.update(range(pc,pc+size))
    b[pc:pc+size]=data.ljust(size,b'\0')
 def hook(a,t):
    assert b[a:a+3]==stock[a:a+3]
    put(a,3,bytes([17,t>>8,t&255]))
 for a in [0x4561,0x8ce8,0x8d87,0x8e80,0x8f75,0x10953]:
    assert stock[a:a+5]==H('7f501145b0')
    put(a,5,stock[a:a+5])
 if n==25:
  # D25 before and after masking BE, with the original MOV R5,A left in place
  hook(0x74a4,0x414f)
  put(0x414f,11,H('900014a5 ef f0 a3 54 7f f0 22'))
  # R7 selector reads, preserve the flat pointer. A subsequently overwritten.
  for a,t,size,dst in [(0x40b3,0x40eb,23,0xa7),(0x4143,0x3eca,24,0xa9)]:
     hook(a,t)
     put(t,size,H('112531 c082 c083 c093 900014')+bytes([dst])+H('ef f0 d093 d083 d082 22'))
  hook(0x3e2a,0x343a)
  put(0x343a,10,H('112531 900014ab ef f0 22'))
  # Writer tail after actual B7/B6 writes, still inside original critical section.
  # Save mode 740, restore ACC, DPTR and original PSW/EA. Only test R2:R3 in mode 2.
  assert b[0x2061:0x206a]==H('8db78fb6d0d092af22')
  put(0x2065,5,H('01427f'))
  # 428d restores DPTR and accumulator, then resume PSW restoration at 3444
  put(0x427f,22,H('c0e0 e0 900014ad f0 b40203 01415a 90000740 013444'))
  put(0x3444,7,H('d0e0 d0d0 92af 22'))
  put(0x415a,12,H('ba0105 bbf402 a3 f0 01428d'))
 if n==26:
    for k,a in enumerate((0x4816,0x8cf2,0x8f7d,0x9024,0x904b)):
        t=(0x427f,0x40eb,0x3eca)[k//2]+9*(k%2)
        displaced=bytes(b[a:a+3])
        assert displaced==H('1135ea' if k==1 else '1135e8')
        hook(a,t)
        put(t,9,displaced+H('900014')+bytes([0xa5+2*k])+H('f022'))
    put(0x4291,4,b'')
    put(0x40fd,5,b'')
    put(0x3ed3,15,b'')
    for pc,t,size,addr in [(0x4794,0x414f,23,0xaf),(0x8c7d,0x343a,17,0xbf)]:
        assert b[pc:pc+3]==H('312b49')
        hook(pc,t)
        # Capture last top byte and increment a distinct execution counter.
        put(t,size,H('900014')+bytes([addr])+H('ec f0 a3 e0 04 f0 21 2b 49'))
 if n==27:
    # R0/R1 are overwritten in original 0B9C before use. R4:R7 untouched.
    hook(0x3623,0x427f)
    put(0x427f,22,H('900008ab e0 f8 7906 900014a6 013eca'))
    put(0x3eca,24,H('e0 6007 a3 a3 d9f9 013eda e8 f0 1582 ef f0 900008ac 01a9e5'))
    # capture low 3E00, high 3E00 and low 3E08 before the three normal writes
    for a,t,size,src,dst in [(0x4546,0x414f,11,0xf3,0xbd),(0x4552,0x415a,12,0xf0,0xbe),(0x4558,0x40eb,15,0xf3,0xbf)]:
        origcall=bytes(b[a:a+3])
        hook(a,t)
        put(t,size,origcall+H('90000b')+bytes([src])+H('e0 80')+bytes([(0x40fa-(t+10))&255]) if t==0x40eb else origcall+H('90000b')+bytes([src])+H('e0 01')+bytes([0x34,0x3a if src==0xf3 else 0x41]))
    put(0x40fa,8,H('900014bf f0 22'))
    put(0x343a,17,H('900014bd f0 22 00 900014be f0 22'))
 if n==28:
    store=H('ec f0 a3 ed f0 a3 ee f0 a3 ef f0')
    hook(0x7c36,0x343a)
    put(0x343a,17,H('1118bb 900014a5 ef f0 22'))
    hook(0x7c59,0x40eb)
    put(0x40eb,23,H('117dac 900014a9')+store+H('22'))
    hook(0x109d0,0x3eca)
    put(0x3eca,15,H('900014a7 e528 f0 e4 012d4e'))
    hook(0x108ec,0x3ed9)
    put(0x3ed9,9,H('900014af ef f0 210930'))
    for a,t in [(0x92ae,0x427f),(0x33af,0x414f)]:
        assert b[a:a+3]==H('117483')
        put(a,3,bytes([17,t>>8,t&255]))
    put(0x427f,22,H('900014bd e0 04 700b')+store+H('017483'))
    put(0x414f,23,H('900014ad ec f0 a3 ed f0 a3 a3 ef f0 017483'))
 if n in (29,30):
    # These four sites discard the incoming R4:R7 before their next use.
    # Reuse the native 32-bit MMIO reader and 0BA8 big-endian XRAM store.
    for a,t,size,dst,old,tail in [
        (0x4541,0x414f,23,0xa5,'114534','014534'),
        (0x4549,0x427f,22,0xa9,'e4fffe','e4fffe22'),
        (0x4555,0x40eb,23,0xad,'114534','014534'),
        (0x455b,0x3eca,24,0xbd,'e47f87','e47f8722')]:
        assert b[a:a+3]==H(old)
        hook(a,t)
        reg=0x10 if n==29 else 0x14
        put(t,size,bytes([0x7d,reg])+H('7c3e 1131aa 900014')+bytes([dst])+H('110ba8')+H(tail))
    put(0x343a,17,b'')
 if n==31:
    put(0x343a,17,H('7d107c3e0131aa 7d147c3e0131aa'))
    for a,t,size,dst,old,tail in [
        (0x4566,0x3eca,24,0xa5,'900000d4','900000d422'),
        (0x4578,0x427f,22,0xa9,'013556','013556'),
        (0x907a,0x40eb,23,0xad,'118ffd','018ffd'),
        (0x9016,0x414f,23,0xbd,'113556','013556')]:
        assert b[a:a+len(H(old))]==H(old)
        put(a,len(H(old)),bytes([1 if a==0x4578 else 17,t>>8,t&255]))
        # Replace byte 1 of status with 3E14 low. Both 31AA calls precede stock reinitialization.
        put(t,size,H('11343a900014')+bytes([dst])+H('110ba8 113441 900014')+bytes([dst+2])+H('ef f0')+H(tail))
 if n in (32,33):
    # Before assertion, immediately after deassertion, after 3556, after E24.
    for a,t,size,dst,old,tail in [
        (0x907a,0x414f,23,0xa5,'118ffd','018ffd'),
        (0x9016,0x427f,22,0xa9,'113556','013556'),
        (0x9019,0x40eb,23,0xad,'e47f04','e47f0422'),
        (0x9040,0x3eca,24,0xbd,'e47f08','e47f0822')]:
        assert b[a:a+3]==H(old)
        hook(a,t)
        reg=0x10 if n==32 else 0x14
        put(t,size,bytes([0x7d,reg])+H('7c3e1131aa900014')+bytes([dst])+H('110ba8')+H(tail))
    put(0x343a,17,b'')
    assert b[0x8ffd:0x9016]==stock[0x8ffd:0x9016]
 if n==34:
    # Timing-sensitive: after the write of 1 capture 3E98 then 3E10.
    # Reconstruct CLR A before 2D4C stages zero. Preserve both stock write calls.
    def record(reg,dest):
        return bytes([125,reg])+H('7c3e1131aa900014')+bytes([dest])+H('110ba8')
    hook(0x907a,0x414f)
    put(0x414f,23,record(0x98,0xa5)+H('018ffd'))
    hook(0x900b,0x427f)
    put(0x427f,22,record(0x98,0xa9)+H('0140eb'))
    put(0x40eb,23,record(0x10,0xad)+H('e4012d4c'))
    hook(0x9016,0x3eca)
    put(0x3eca,24,record(0x98,0xbd)+H('013556'))
    put(0x343a,17,b'')
 if n==35:
    # Only native 3E10 polls. No extra MMIO. R0:R3 are overwritten by A9E5.
    hook(0x3623,0x427f)
    # Reject other registers. Restore original DPTR before tail jump.
    put(0x427f,22,H('900008aa e0 643e 7009 a3 e0 6410 7003 01414f 01343a'))
    put(0x343a,17,H('900008ac 01a9e5 e8 f0 a3 e9 f0 01343a'))
    # Native mask at 8AD..8AF packed into tag. E21=20 E23=10 E24=04 E25=08
    put(0x414f,23,H('900008ad e0 c4 f8 a3 e0 23 23 23 48 f8 a3 e0 48 f8 0140eb'))
    # Status bits 24,16,10 => packed bits 7,6,5 and raw bits 3:0
    put(0x40eb,23,H('ec 5401 03 f9 ed 5401 03 03 49 f9 ee 5404 23 23 23 49 f9 013eca'))
    put(0x3eca,24,H('ef 540f 49 f9 900014bd e0 fa 54f8 7006 ea 04 f0 0133fb 01343a'))
    # Store first six pairs, count up to eight. ADD changes carry which is
    # cleared by 3CB6 before the compare. DPL is bounded by masked index.
    put(0x3586,3,stock[0x3586:0x3589])
    put(0x33fb,17,H('ea 5406 6406 6038 ea 23 24a5 f582 013441'))
 if 36<=n<=38:
    from post import patch_post
    patch_post(n,b,stock,put,hook)
 if n in (39,40):
    from post import stage
    stage(n,b,stock,put,hook)
 if n==41:
    from post import transitions
    transitions(n,b,stock,put,hook)
 if n==42:
    from post import speed_samples
    speed_samples(b,stock,put)
 if n==43:
    from post import burst
    burst(b,stock,put,hook)
 if n==44:
    from post import split
    split(b,stock,put,hook)
 if n==45:
    from post import replay
    replay(b,stock,put,hook)
 if n==46:
    from post import spaced
    spaced(b,stock,put,hook)
 if n==47:
    from post import timed
    timed(b,stock,put)
 for salt in range(1,128):
    b[0x141:0x163]=(f'D{n}'+chr(511)*4+chr(255)+chr(511)+chr(255)+chr(511)*3+chr(255)+chr(511)+chr(0)+chr(salt<<8)).encode('utf-16le')
    if n in (28,29,30,31,32,33,34,35,36,37,38,39,40,41,42,43,44,45,46,47):
        b[0x147:0x153]=bytes([255])*12; b[0x15f:0x163]=bytes([255])*4; b[0x141+25]=salt
    if 36<=n<=38:b[0x147:0x163]=bytes([salt,1])*13+bytes(2)
    if n==42:
        for off in (0x149,0x14d,0x151,0x161):b[off]=0
    if n in (43,44,45,46):b[0x15f]=0
    if n==47:b[0x147:0x163]=bytes([255])*27+bytes([salt])
    if n==35:b[0x15f]=0
    if n==27:
        b[0x147:0x153]=bytes([255,0])*6; b[0x15f:0x163]=bytes([255])*4; b[0x141+25]=salt
    if n==26:
        b[0x141+17]=0; b[0x141+15]=0; b[0x141+16]=255; b[0x141+32]=255; b[0x141+33]=0; b[0x141+25]=salt
    im=bytearray(orig[:512])+b
    struct.pack_into('>H',im,12,binascii.crc_hqx(b[:78955],0))
    s=sum(struct.unpack_from('>9H',im))
    if s<=65535:break
 struct.pack_into('>H',im,18,65535-s)
 assert len(im)==len(orig) and sum(struct.unpack_from('>10H',im))==65535
 assert binascii.crc_hqx(b[:78955],0)==int.from_bytes(im[12:14],'big')
 assert all(x==y or i in [12,13,18,19] or 0x341<=i<0x363 or i-512 in changed for i,(x,y) in enumerate(zip(orig,im)))
 return bytes(im)
if __name__=='__main__':
 import sys
 n=int(sys.argv[1])
 if n==47:raise SystemExit("D47 quarantined after enumeration loss")
 im=make(n)
 print(sha(im))
 (root/f'diag108-d{n}.bin').write_bytes(im)
def checked(n):
 im=make(n)
 assert (root/f'diag108-d{n}.bin').read_bytes()==im
 listing=(root/f'd{n}-listing.txt').read_text()
 assert 'Boundaries verified' in listing
 if n==25:
    assert sha(im)=='6291f9bb0914781d16631d747f8618578cfa074970ef35e7e094298048038a3a'
    for op in ('002065 AJMP 0x00427f','00428d MOV DPTR,#0x740','00415a CJNE R2,#0x1,0x004162','00415d CJNE R3,#0xf4,0x004162','003446 POP PSW','003448 MOV 0xaf,CY'):
        assert op in listing
 if n==26:
    assert sha(im)=="8596a6a67b12fff1f2663113cc15ebd7e892bb6c473dd2b6cc56c0a6c730cfb7"
    assert listing.count("AJMP 0x012b49")==2
 if n==27:
    assert sha(im)=="06e1eda252b4abb58bc9718208a447b523cee1c023bc0d7313c54e49a913ae99"
    assert "DJNZ R1,0x003eca" in listing and "003ede AJMP 0x00a9e5" in listing
 if n==28:
    assert sha(im)=="e885a0a90fd62a343c79153dda761368e5b558b6ff755995d0b21ab4999a6b24"
    assert listing.count("AJMP 0x007483")==2
 if n in (29,30):
    ref=make(29)
    assert sha(ref)=="a17a95bbcdf12b201d1d28bb9583c2f5944e588d41e5ae43a211e034a15ff76c"
    assert listing.count("ACALL 0x000ba8")>=4
    assert all(x==y or i in [12,13,18,19,0x343,0x345,0x35a,0x200+0x4150,0x200+0x4280,0x200+0x40ec,0x200+0x3ecb] for i,(x,y) in enumerate(zip(ref,im)))
    for pc,dst in [(0x414f,0xa5),(0x427f,0xa9),(0x40eb,0xad),(0x3eca,0xbd)]:
        assert im[512+pc:526+pc]==bytes([125,16 if n==29 else 20])+H("7c3e1131aa900014")+bytes([dst])+H("110ba8")
 if n==31:
    assert sha(im)=='08b370199219e54fd000bc26ddfa2f28ff7728e702194126f1c59e00ba4190b1'
    for op in ['004566 ACALL 0x003eca','004578 AJMP 0x00427f','00907a ACALL 0x0040eb','009016 ACALL 0x00414f']:
        assert op in listing,op
    assert listing.count('ACALL 0x00343a')==listing.count('ACALL 0x003441')==4
 if n in (32,33):
    assert sha(im)=={32:"37f70e0a02a92c6bd8a709cb8a084ed09d7fdbf522bac81f8e0dfd0d70501297",33:"d9aa2ee9ef419b2411d98a8a92df317977b80db50981237d4b04c58dfc7d4a6a"}[n]
    for op in ('00907a ACALL 0x00414f','009016 ACALL 0x00427f','009019 ACALL 0x0040eb','009040 ACALL 0x003eca','009008 ACALL 0x0091bb','009013 ACALL 0x002c9c'):
        assert op in listing,op
    for start,end in [(0x8ffd,0x9016),(0x91bb,0x91c1),(0x2c9c,0x2d03),(0x2d4c,0x2d58)]:
        assert im[512+start:512+end]==stock[start:end]
 if n==34:
    assert sha(im)=='e428e801f26c9d9fca851f84a76909f6836dcc258b90ce40c2d13ff924501f70'
    for op in ['00900b ACALL 0x00427f','00428d AJMP 0x0040eb','0040f9 CLR A','0040fa AJMP 0x002d4c','009008 ACALL 0x0091bb','009013 ACALL 0x002c9c']:
        assert op in listing
    assert im[512+0x8ffd:512+0x900b]==stock[0x8ffd:0x900b]
    assert im[512+0x900e:512+0x9016]==stock[0x900e:0x9016]
 if n==35:
    assert sha(im)=='50738585a9d8d2a3bc01ff21ae916b43f3c78548e51baf769c52b136281bedd2'
    assert '003400 JZ 0x00343a' in listing and '00343e AJMP 0x00a9e5' in listing
    assert im[0x200+0x8d92:0x200+0x8dc5]==build(23)[0x200+0x8d92:0x200+0x8dc5]
    assert im[0x200+0x8ffd:0x200+0x9016]==stock[0x8ffd:0x9016]
 if 36<=n<=38:
    from post import check_post
    ref=make(36)
    assert sha(ref)=='0dfd12fd06ac62570d8d51cdac1f7a6d3d64a14abc39637a27717a4605af8759'
    assert all(a==b or i in (12,13,18,19,0x4285,0x345) or (0x347<=i<0x361 and i%2) for i,(a,b) in enumerate(zip(im,ref)))
    check_post(n,im[512:],listing)
 if n in (39,40):
    assert sha(im)=={39:'d36ac08f1b0ca3285352633aa566d1f7cd935a1f65efa4c6b7f61e72445ab545',40:'6393db220bd298ebc316211058d9ffb6ebe3f86f0156e8541068bac727ee02cd'}[n]
    for op in ['00913c ACALL 0x00414f','00916e ACALL 0x00427f','0090a3 ACALL 0x0040eb','0090a6 ACALL 0x003eca','00415d CLR A','00415e AJMP 0x002d4c','00428d AJMP 0x0091b2','0040f9 AJMP 0x0109bf','003ed8 AJMP 0x00929f']:
        assert op in listing,op
    for a in [0x414f,0x427f,0x40eb,0x3eca]:
        assert im[512+a:519+a]==H('7d007c181131aa' if n==39 else '7d347c251131aa')
 if n==41:
    assert sha(im)=="8b298a362f5b55eeeb94a51b76b84e209c1be74fc1cc74e2855eaab6b4206a18"
    for op in ["009136 ACALL 0x00414f","00913c ACALL 0x00427f","00428d AJMP 0x0040eb","0040f9 CLR A","0040fa AJMP 0x002d4c","00916e ACALL 0x003eca"]:
        assert op in listing,op
 if n==42:
    assert sha(im)=="5e948391aa2b693556db2df2a227f69f4ec306d88d4f22ee1315a9a182962dc2"
    for op in ["0033a8 ACALL 0x0040eb","0109db ACALL 0x00427f","0092a7 ACALL 0x00414f","008d92 ACALL 0x003eca","003441 MOV R5,#0x0","003446 MOV R5,#0x4"]:
        assert op in listing,op
 if n==43:
    assert sha(im)=="6df216dad311d13b91f320a20d3e0fe1587d8cc7ffaf4ab0f45de6fe33e8f29d"
    assert listing.count("ACALL 0x00343a")==8 and "0040fe AJMP 0x002d4c" in listing
 if n==44:
    assert sha(im)=="ff4f99276c12f6a353ed7e57b3e89ba936dbd72069bf06aec71627e531543aa7"
    assert listing.count("ACALL 0x00343a")==8 and "008d4d ACALL 0x0040eb" in listing and "008d52 JNB 0xe7,0x008d5a" in listing
 if n==45:
    assert sha(im)=="5c881c532781a5716c29b3c7c2eabaf7d7ecdf47972ce50465a5504176c69725"
    for op in ["00913c ACALL 0x00414f","00415e ACALL 0x004d69","00428e ACALL 0x0090bb","003ecd JNC 0x003edc","003edc RET"]:
        assert op in listing,op
    from verify_replay import test
    for i in range(256):test(im[512:],i)
 if n==46:
    assert sha(im)=="31a0c8516e1a58fd6f3bda329ab87378ac0382d1c0f859ed70c3afe90f065026"
    assert listing.count("ACALL 0x00343a")==8 and listing.count("ACALL 0x003440")==4
    from verify_replay import test
    test(im[512:],0,True)
 if n==47:
    assert sha(im)=="8f55c1249b2d2ab54c5dd492769c0273ae4eecff5ab80e3c13014397d819485e"
    for op in ["00415d JB 0xe7,0x004163","008dbb SUBB A,#0x6e","003ed0 JNC 0x003edf","004163 AJMP 0x00343a"]:
        assert op in listing,op
 return im
