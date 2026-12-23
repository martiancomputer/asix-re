/* Offline byte-level test for the hold, including the actual selector helper.
   Peripheral tick values are injected at reads of SFR B7. */
#include <stdint.h>
#include <stdio.h>
#include <string.h>
#include <assert.h>
static uint8_t b[78955];
enum mode { NORMAL, STALLED, TORN_ONCE, ALWAYS_TORN, BACKSTEP, JUMP, SLOW, STEP3 };
static void run(int park,int mode,unsigned start,int ie){
 uint8_t r[8]={0},a=0,c=0,ea=ie,mark='X',psw=0,selector=0;
 unsigned pc=0x3f20,dp=0,ret[8],sp=0,n=0,reads=0,parks=0,depth=0,peak=0;
 for(unsigned cycles=0;cycles<70000000;cycles++){
    assert(pc<sizeof b);
    if(pc==0xa324||pc==0xc342){
        assert(pc==(park?0xa324:0xc342) && parks==(unsigned)park);
        assert(sp==1 && ret[0]==0x3f23 && depth==0 && ea==ie);
        if(!park)assert(r[7]==1);
        if(mode==STALLED||mode==ALWAYS_TORN)assert(mark=='W' && n==1048576);
        else if(mode==BACKSTEP||mode==JUMP)assert(mark=='J' && n==2);
        else assert(mark=='D' && n==(mode==SLOW?50001:mode==STEP3?168:mode==TORN_ONCE?502:501));
        printf("%d,%d,%u,%d,%u,%u,%c,%u\n",park,mode,start,ie,n,reads,mark,peak);return;
    }
    if(pc==0x9233){assert(park && ++parks==1);memset(r,0x55,8);pc=ret[--sp];continue;}
    if(pc==0x2531)assert(r[7]==(reads%3==1?6:7));
    #define NEXT() (b[pc++])
    #define BR(x) do {int rel=(int8_t)NEXT();if(x)pc+=rel;}while(0)
    #define SUB(x) do {int v=a-(int)(x)-c;c=v<0;a=(uint8_t)v;}while(0)
    uint8_t op=NEXT(),k;
    if(op>=0x78 && op<=0x7f){r[op&7]=NEXT();continue;}
    if(op>=0xe8 && op<=0xef){a=r[op&7];continue;}
    if(op>=0xf8){r[op&7]=a;continue;}
    if(op>=0x98 && op<=0x9f){SUB(r[op&7]);continue;}
    switch(op){
    case 0x01:case 0x11:case 0x21:case 0x31:{
        unsigned addr=((op&32)<<11)+b[pc]*256+b[pc+1];pc+=2;
        if(op&16){assert(sp<8);ret[sp++]=pc;}
        pc=addr;break;}
    case 0x22:assert(sp);pc=ret[--sp];break;
    case 0x90:dp=65536*b[pc]+256*b[pc+1]+b[pc+2];pc+=3;break;
    case 0xe0:assert(dp==0xd4||dp==0x76f||dp==0x772||dp==0x14bf);a=dp==0x14bf?mark:dp==0xd4;break;
    case 0xf0:assert(dp==0x14bf);mark=a;break;
    case 0x74:a=NEXT();break;
    case 0x60:BR(a==0);break;
    case 0x70:BR(a!=0);break;
    case 0x40:BR(c);break;
    case 0x80:BR(1);break;
    case 0xd8:r[0]--;BR(r[0]);break;
    case 0x14:a--;break;
    case 0x1a:r[2]--;break;
    case 0xc3:c=0;break;
    case 0xd3:c=1;break;
    case 0x94:k=NEXT();SUB(k);break;
    case 0x64:a^=NEXT();break;
    case 0x6d:a^=r[5];break;
    case 0x00:break;
    case 0x10:assert(NEXT()==0xaf);BR(ea);ea=0;break;
    case 0xc0:assert(NEXT()==0xd0 && !depth);psw=c;depth++;break;
    case 0xd0:assert(NEXT()==0xd0 && depth==1);c=psw;depth--;break;
    case 0x92:assert(NEXT()==0xaf);ea=c;break;
    case 0x8f:assert(NEXT()==0xb6 && !ea);selector=r[7];break;
    case 0xaf:{
        assert(NEXT()==0xb7 && !ea);
        unsigned phase=reads%3,inc=n;
        if(mode==STALLED)inc=0;
        if(mode==SLOW)inc=n/100;
        if(mode==STEP3)inc=3*n;
        if(mode==BACKSTEP)inc=0u-n;
        if(mode==JUMP)inc=n*512;
        uint16_t ticks=start+inc;
        if(phase==2 && (mode==ALWAYS_TORN || (mode==TORN_ONCE && !n)))ticks+=256;
        r[7]=selector==6?ticks&255:ticks>>8;
        reads++;if(phase==2)n++;break;}
    default:fprintf(stderr,"unexpected %02x at %x\n",op,pc-1);assert(0);
    }
    if(sp*3+depth>peak)peak=sp*3+depth;
 }
 assert(0);
}
int main(int argc,char **argv){
 assert(argc==3);
 puts("park,clock_case,initial_16bit,entry_EA,iterations,selector_reads,marker,clock_stack_bytes");
 for(int p=0;p<2;p++){
    FILE *fp=fopen(argv[p+1],"rb");assert(fp);
    assert(!fseek(fp,512,SEEK_SET) && fread(b,1,sizeof b,fp)==sizeof b);fclose(fp);
    for(int m=0;m<=STEP3;m++)for(int e=0;e<2;e++)for(int s=0;s<2;s++)run(p,m,s?65300:0,e);
 }
}
