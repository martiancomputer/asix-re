#define HOST_TEST
#include "../src/nor.c"
#include <stdio.h>
static Frame r;
static int cmd(int op,unsigned a,unsigned n,const void *data){
    Frame q={.magic=MAGIC,.addr=a,.seq=29,.cmd=op,.len=n};
    if(data)memcpy(q.data,data,n);
    q.crc=crc32(&q,60);nor_process(&q,&r);
    assert(r.seq==29 && crc32(&r,60)==r.crc);return r.cmd;
}
int main(void){
    uint8_t a[9]="WRITE-1!",buf[256];
    for(int i=0;i<256;i++)buf[i]=i;
    uint32_t crc=crc32(buf,256);
    assert(crc32("123456789",9)==0xcbf43926);
    assert(cmd(PING,0,0,NULL)==0 && calls==0);
    assert(cmd(ID,0,0,NULL)==INACTIVE && calls==0);
    assert(cmd(SELECT,6,0,NULL)==ARG);
    assert(cmd(SELECT,4,0,NULL)==ARG);
    unsigned routes[]={15,24,25};
    for(unsigned i=0;i<3;i++){
        assert(!cmd(SELECT,routes[i],0,NULL));
        assert(!cmd(ID,0,0,NULL) && !memcmp(r.data,fake_id,3));
        assert(cmd(ARM,0,9,a)==LOCKED && cmd(STAGE,0,32,buf)==LOCKED);
        assert(cmd(PROGRAM,0,4,&crc)==LOCKED && cmd(ERASE,0,0,NULL)==LOCKED);
    }
    assert(!cmd(SELECT,14,0,NULL));
    assert(!cmd(WAKE,0,0,NULL));
    assert(cmd(READ,CAP-1,2,NULL)==ARG);
    assert(cmd(ERASE,0,0,NULL)==LOCKED);
    a[8]=ERASE;fake_id[0]=0;
    assert(cmd(ARM,0,9,a)==CHIP);fake_id[0]=0x85;
    assert(!cmd(ARM,0,9,a));t+=2001;assert(cmd(ERASE,0,0,NULL)==LOCKED);
    assert(!cmd(ARM,1,9,a));assert(cmd(ERASE,1,0,NULL)==ARG);
    assert(!cmd(ARM,0,9,a));sr=4;assert(cmd(ERASE,0,0,NULL)==PROTECTED);sr=0;
    assert(!cmd(ARM,0,9,a));assert(!cmd(ERASE,0,0,NULL));
    assert(cmd(ERASE,0,0,NULL)==LOCKED && flash[4096]==0);
    a[8]=PROGRAM;
    for(int i=0;i<8;i++)assert(!cmd(STAGE,i*32,32,buf+i*32));
    assert(!cmd(ARM,0,9,a));assert(cmd(PROGRAM,0,4,"xxxx")==ARG);
    assert(!cmd(ARM,0,9,a));assert(!cmd(PROGRAM,0,4,&crc));
    assert(!memcmp(flash,buf,256));
    assert(cmd(PROGRAM,0,4,&crc)==LOCKED);
    assert(!cmd(RELEASE,0,0,NULL));assert(cmd(READ,0,48,NULL)==INACTIVE);
    puts("offline C protocol, erase/page, CRC, bounds, WEL, timeout and lock tests passed");
}
