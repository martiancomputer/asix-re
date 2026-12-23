#include <assert.h>
#include "trace.h"

int main(void)
{
    struct asix_trace trace;
    for (unsigned value = 0; value < 256; ++value) {
        assert(asix_trace_capture(0x40b3, value, &trace));
        assert(trace.selector == 0xb1 && trace.readback == value);
        assert(trace.branch_taken == (value < 128));
        assert(asix_trace_capture(0x4143, value, &trace));
        assert(trace.selector == 0x89 && trace.readback == value);
        assert(trace.branch_taken == ((value / 8) % 2));
    }
    assert(!asix_trace_capture(0x4f39, 0, &trace));
}
