#ifndef ASIX_TRACE_H
#define ASIX_TRACE_H

#include <stdint.h>

enum {
    ASIX_SELECTOR_SFR = 0xb6,
    ASIX_READBACK_SFR = 0xb7
};

struct asix_trace {
    uint8_t selector;
    uint8_t readback;
    uint8_t branch_taken;
};

/* Models the branch immediately following each specific R4 call site. */
int asix_trace_capture(uint32_t call_site, uint8_t value, struct asix_trace *trace);

#endif
