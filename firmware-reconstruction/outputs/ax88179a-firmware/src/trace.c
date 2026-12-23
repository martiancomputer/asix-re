#include "trace.h"

int asix_trace_capture(uint32_t call_site, uint8_t value, struct asix_trace *trace)
{
    switch (call_site) {
    case 0x40b3:
        /* JNB ACC.7 skips the conditional body. */
        *trace = (struct asix_trace){0xb1, value, !(value & 0x80)};
        return 1;
    case 0x4143:
        /* JB ACC.3 skips the conditional body. */
        *trace = (struct asix_trace){0x89, value, !!(value & 0x08)};
        return 1;
    default:
        return 0;
    }
}
