/* OpenDAC DFU runtime handover; STM32F401/F411 BlackPill.
 * Adapted from the user's dfu.md. No reset/magic RAM/BOOT0 required.
 */
#include "dfu.h"
#include "stm32f4xx_hal.h"

#define STM32_ROM_BASE (0x1FFF0000UL)

static volatile uint8_t detach_requested;
static uint8_t dfu_status[6] = {0, 0, 0, 0, 0, 0};
static uint8_t dfu_state;

void dfu_request_detach(void) { detach_requested = 1U; }
uint8_t dfu_detach_pending(void) { return detach_requested; }
uint8_t *dfu_get_status(void)
{
    /* bStatus=OK; bwPollTimeout=0; bState=appDETACH/appIDLE; iString=0. */
    dfu_status[4] = detach_requested ? 1U : 0U;
    return dfu_status;
}
uint8_t *dfu_get_state(void)
{
    dfu_state = detach_requested ? 1U : 0U;
    return &dfu_state;
}

__attribute__((noreturn)) void dfu_enter_bootloader(void)
{
    /* Load vectors while application clocks and memory map are intact. */
    const uint32_t rom_sp = *(volatile const uint32_t *)(STM32_ROM_BASE);
    const uint32_t rom_pc = *(volatile const uint32_t *)(STM32_ROM_BASE + 4U);

    __disable_irq();
    HAL_RCC_DeInit();
    HAL_DeInit();

    /* HAL_RCC_DeInit may reconfigure SysTick; clear it AFTER both calls. */
    SysTick->CTRL = 0U;
    SysTick->LOAD = 0U;
    SysTick->VAL = 0U;

    /* F4 implements fewer than 8 NVIC blocks; the CMSIS arrays are 8 wide. */
    for (uint32_t i = 0; i < 8U; ++i) {
        NVIC->ICER[i] = 0xFFFFFFFFUL;
        NVIC->ICPR[i] = 0xFFFFFFFFUL;
    }

    __HAL_RCC_SYSCFG_CLK_ENABLE();
    __HAL_SYSCFG_REMAPMEMORY_SYSTEMFLASH();
    SCB->VTOR = STM32_ROM_BASE;
    __DSB();
    __ISB();

    /* Both operands are in registers BEFORE replacing MSP; never return. */
    __asm volatile(
        "msr msp, %0\n"
        "cpsie i\n"
        "bx %1\n"
        : : "r"(rom_sp), "r"(rom_pc) : "memory"
    );
    __builtin_unreachable();
}
