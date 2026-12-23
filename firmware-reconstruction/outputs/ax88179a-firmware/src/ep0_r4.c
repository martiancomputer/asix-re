/* Portable reconstruction of tested IN paths only. The caller owns EP0 state and I/O. */
#include "r4.h"
struct r4_setup r4_decode(uint32_t lo,uint32_t hi)
{
    return (struct r4_setup){lo & 0x80, lo & 0x60, lo & 0x1f, (lo>>8)&255,
                             lo>>16, hi&65535, hi>>16};
}
uint8_t r4_speed_class(uint32_t word)
{
    switch(word & 7) {
        case 1: return 3;
        case 3: return 2;
        case 4: case 5: return 1;
        default: return 0;
    }
}
size_t r4_vendor_in(struct r4_setup q, uint8_t *out, size_t capacity,
                    int (*read32)(enum r4_bank, uint16_t, uint32_t *))
{
    if(!out || q.direction!=0x80 || q.type!=0x40 || q.recipient) return 0;
    if(q.request==0x2a && q.length==1 && q.index==1 && capacity &&
       q.value>=0xfc && q.value<=0xff) {
        static const uint8_t version[4]={0x84,1,0,7};
        out[0]=version[q.value-0xfc];
        return 1;
    }
    /* Restricted subset with exact request length, bank and buffer checks. */
    if(q.request==0x81 && q.length==4 && q.index<=1 && capacity>=4 && read32) {
        uint32_t v;
        if(read32((enum r4_bank)q.index,q.value,&v)!=0) return 0;
        for(unsigned i=0;i<4;i++)out[i]=(uint8_t)(v>>(8*i));
        return 4;
    }
    return 0;
}
