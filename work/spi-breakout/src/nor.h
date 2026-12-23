#pragma once
#include <stdint.h>
typedef struct {
    uint32_t magic, addr;
    uint16_t seq;
    uint8_t cmd, len, data[48];
    uint32_t crc;
} Frame;
_Static_assert(sizeof(Frame)==64,"USB packet size");
void nor_process(const Frame *,Frame *);
void nor_release(void);
