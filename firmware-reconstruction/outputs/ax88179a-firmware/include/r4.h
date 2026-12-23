/* Recovered logical addresses. An address in one space is not an alias in another. */
#ifndef AX_R4_H
#define AX_R4_H
#include <stdint.h>
#include <stddef.h>
enum r4_bank { R4_CTL=0, R4_ALT=1 }; /* USB index. Internal selectors are 0 and 0x40. */
enum r4_ctl {
    R4_CTRL_STATUS=0x1100, R4_SETUP_WORD=0x1300,
    R4_SPEED=0x1800, R4_RETRY_OBS=0x2414, R4_GATE=0x241c, R4_STATE=0x2534,
    R4_EVENT_MASK_A=0x253c, R4_EVENT_A=0x2540, R4_EVENT_MASK_B=0x3418,
    R4_EVENT_B=0x341c, R4_STATUS10=0x3e10, R4_STATUS14=0x3e14
};
enum r4_xram {
    R4_SPEED_CLASS=0x772, R4_SETUP_RAW=0x89d, R4_IN_DATA=0x8a8,
    R4_SETUP_DIR=0x153c, R4_SETUP_TYPE=0x153d, R4_SETUP_RECIPIENT=0x153e,
    R4_REQUEST=0x153f, R4_VALUE=0x1540, R4_INDEX=0x1542, R4_LENGTH=0x1544
};
struct r4_setup { uint8_t direction,type,recipient,request; uint16_t value,index,length; };
struct r4_setup r4_decode(uint32_t lo,uint32_t hi);
uint8_t r4_speed_class(uint32_t word);
size_t r4_vendor_in(struct r4_setup q, uint8_t *out, size_t capacity,
                    int (*read32)(enum r4_bank, uint16_t, uint32_t *));
#endif
