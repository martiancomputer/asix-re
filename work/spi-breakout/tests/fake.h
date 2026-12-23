#include <assert.h>
static uint8_t flash[CAP],sr,fake_id[3]={0x85,0x60,0x13};
static unsigned t,calls;
static __attribute__((unused)) void HAL_Delay(uint32_t ms){t+=ms;}
static uint32_t HAL_GetTick(void){return t++;}
static void open_bus(void){}
static void close_bus(void){}
static int transaction(uint8_t op,uint32_t addr,const uint8_t *src,uint8_t *dst,unsigned len){
    calls++;
    switch(op){
    case 0xab:assert(!len);break;
    case 0x9f:memcpy(dst,fake_id,3);break;
    case 3:assert(addr+len<=CAP);memcpy(dst,flash+addr,len);break;
    case 5:*dst=sr;break;
    case 6:sr|=2;break;
    case 4:sr&=~2;break;
    case 0x20:assert(sr==2 && !(addr&4095) && addr+4096<=CAP);memset(flash+addr,255,4096);sr=0;break;
    case 2:assert(sr==2 && len==256 && !(addr&255));memcpy(flash+addr,src,len);sr=0;break;
    default:assert(0);
    }
    return 0;
}
