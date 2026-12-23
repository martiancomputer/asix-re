#ifndef OPEN_DAC_DFU_H
#define OPEN_DAC_DFU_H

#include <stdint.h>

/* Called only after a valid DFU_DETACH request on USB interface 1. */
void dfu_request_detach(void);
uint8_t dfu_detach_pending(void);
uint8_t *dfu_get_status(void);  /* 6-byte DFU_GETSTATUS response. */
uint8_t *dfu_get_state(void);   /* 1-byte DFU_GETSTATE response. */
__attribute__((noreturn)) void dfu_enter_bootloader(void);

#endif
