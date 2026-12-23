/* Offline, 40-pin D4=1 path only. No hardware backend.
 * Callback wait_match represents 35FC, which tests the expected value until
 * a firmware timer expires. Reports errors without treating them as fatal.
 * Event status reads use callbacks, never presumed write-through on hardware.
 */
#include <stdint.h>
typedef uint32_t word;
typedef uint8_t byte;
typedef struct {
    word (*read)(unsigned);
    void (*write)(unsigned,word);
    int (*wait_match)(unsigned,word,word);
    void (*timeout)(unsigned);
} Bus;
static void rmw(Bus b,unsigned a,word clear,word set){
    b.write(a,(b.read(a)&~clear)|set);
}
static void check(Bus b,unsigned a,word bit,unsigned id){
    if(!b.wait_match(a,bit,bit)) b.timeout(id);
}
static void ready(Bus b){
    check(b,0x3e10,1024,21);
    if(!(b.read(0x3e50)&2)) check(b,0x3e14,1,22);
    if(!(b.read(0x3e30)&2)) check(b,0x3e10,65536,23);
}
/* Controller transactions from 9074 to 90B3. Omit diagnostic strings,
 * interrupt enable, CPU-local storage, and logging side effects.
 * x is an offline copy of XRAM, with A5/A6 already populated. */
void startup(Bus b,const byte *x){
    rmw(b,0x3e00,1,0);
    rmw(b,0x3e00,0,0x06000000);
    rmw(b,0x3e08,1,0);
    rmw(b,0x3e50,0x87,0);
    rmw(b,0x3e30,7,0);
    ready(b);
    b.write(0x3e98,1); b.write(0x3e98,0);
    ready(b);
    check(b,0x3e10,4,24); check(b,0x3e10,8,25);
    byte flags=x[0x1674];
    rmw(b,0x3404,0x6700,flags&16?0x0400:0x6100);
    word packed=((x[0x167a]&15)<<12)|((x[0x167b]&15)<<8)|((x[0x167c]&15)<<4);
    b.write(0x3444,flags&16?packed:0);
    rmw(b,0x1030,0,0x100010); rmw(b,0x1034,0,0x100010);
    int pair=x[0xa5] && x[0xa6];
    rmw(b,0x260c,255,pair?x[0xa5]:0);
    rmw(b,0x260c,0xff0000,pair?(word)x[0xa6]<<16:0);
    rmw(b,0x2610,0x101,flags&4?0x100:0);
    rmw(b,0x2610,0x202,flags&8?0x200:0);
    rmw(b,0x241c,0,1); /* 9139 */
    b.write(0x1800,0);
    rmw(b,0x3404,0,0x21); rmw(b,0x3414,0,0x400);
    rmw(b,0x2410,4,0); rmw(b,0x180c,0,0x400000); rmw(b,0x1c84,3,0);
    if(x[0x1677]&128){
        const unsigned a[]={0x100c,0x108c,0x1854,0x341c,0x2540,0x1080};
        for(unsigned j=0;j<6;j++) b.write(a[j],UINT32_MAX);
    }
    b.write(0x1008,0x35);
    b.write(0x3418,0); b.write(0x341c,b.read(0x341c)); b.write(0x3418,0x3b7);
    b.write(0x253c,0); b.write(0x2540,b.read(0x2540)); b.write(0x253c,0x7ffff);
    b.write(0x1850,1);
    b.write(0x1100,(b.read(0x1800)&7)>=4?512:64);
    rmw(b,0x1088,0,0x10001);
    switch(b.read(0x1800)&7){
    case 1:case 3:rmw(b,0x3e30,0,2);break;
    case 4:case 5:rmw(b,0x3e50,0,2);break;
    }
}
