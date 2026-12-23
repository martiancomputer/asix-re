#include "r4.h"
#include <assert.h>
#include <string.h>
static int read32(enum r4_bank bank,uint16_t address,uint32_t *out) {
    assert(bank==R4_ALT && address==0x09dc); *out=0x03000080;return 0;
}
int main(void) {
    uint8_t b[4]={0};
    const uint8_t states[8]={0,3,0,2,1,1,0,0};
    for (unsigned i=0;i<256;i++) {
        struct r4_setup q=r4_decode(0xabcd2100u|i,0x12345678);
        assert(q.direction==(i&128) && q.type==(i&96) && q.recipient==(i&31));
        assert(q.request==0x21 && q.value==0xabcd && q.index==0x5678 && q.length==0x1234);
        assert(r4_speed_class(i)==states[i&7]);
    }
    struct r4_setup q=r4_decode(0x09dc81c0,0x00040001);
    assert(!r4_vendor_in(q,b,3,read32));
    assert(r4_vendor_in(q,b,4,read32)==4 && !memcmp(b,"\x80\x00\x00\x03",4));
    q.direction=0;assert(!r4_vendor_in(q,b,4,read32));
    q=r4_decode(0x00fc2ac0,0x00010001);
    for(unsigned i=0;i<4;i++,q.value++) {
        assert(r4_vendor_in(q,b,1,0)==1 && b[0]==(uint8_t)"\x84\x01\x00\x07"[i]);
    }
}
