#define HOST_TEST
#define READ_ONLY
#include "../src/nor.c"
#include <stdio.h>
void run(uint8_t op,uint32_t addr,int result){
    Frame q={.magic=MAGIC,.cmd=op,.addr=addr},r;
    q.crc=crc32(&q,60);nor_process(&q,&r);assert(r.cmd==result);
}
int main(void){
    run(WAKE,0,INACTIVE);
    run(SELECT,4,ARG);
    run(SELECT,6,OK);
    run(WAKE,1,ARG);
    for(int i=STAGE;i<=ERASE;i++)run(i,0,LOCKED);
    assert(calls==0);
    run(WAKE,0,OK);
    assert(t==5 && calls==1);
    run(ID,0,OK);run(RELEASE,0,OK);
    assert(!route && calls==2);
    puts("read-only wake and interlock tests passed");
}
