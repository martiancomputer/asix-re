/* Offline experiment selector at the normal 0x3F1E entry. No register backend.
   Call once per service interval. A separate watchdog or external recovery
   must cover a CPU that stops executing. No device timing is assumed here. */
#include <stdint.h>
enum { STOCK, WAIT_ONLY, PARK_WAIT };
enum { NONE, ENTER_9233, START_C342, RESUME_A324, KEEP_LINK, INVALID };
enum { NEW, WAITING, PARKED, FINISHED };
typedef struct { uint16_t start; uint32_t budget; uint8_t state; } Hold;
unsigned step(Hold *h,unsigned mode,uint16_t ticks,uint16_t interval,
              unsigned before_attach,unsigned ss_seen,unsigned timer_ok) {
    if (h->state == FINISHED) return NONE;
    if (ss_seen || !before_attach) { h->state=FINISHED; return KEEP_LINK; }
    if (h->state == NEW) {
        if (mode> PARK_WAIT || interval>2000) return INVALID;
        if (!timer_ok || mode==STOCK || !interval) {
            h->state=FINISHED; return START_C342;
        }
        h->start=ticks; h->budget=65536;
        h->state=mode==PARK_WAIT ? PARKED : WAITING;
        return h->state==PARKED ? ENTER_9233 : NONE;
    }
    if (timer_ok && (uint16_t)(ticks-h->start)<interval && --h->budget) return NONE;
    unsigned action=h->state==PARKED ? RESUME_A324 : START_C342;
    h->state=FINISHED;
    return action;
}
