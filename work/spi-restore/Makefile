CROSS ?= arm-none-eabi-
CC = $(CROSS)gcc
HAL = drivers/STM32F4xx_HAL_Driver
USB = drivers/usb/Core
CPU = -mcpu=cortex-m4 -mthumb -mfpu=fpv4-sp-d16 -mfloat-abi=hard
FLAGS = $(CPU) -DSTM32F401xC -DUSE_HAL_DRIVER -DHSE_VALUE=25000000U -std=gnu11 -Os -ffunction-sections -fdata-sections -Wall -Wextra -Isrc -I$(USB)/Inc -I$(HAL)/Inc -I$(HAL)/Inc/Legacy -Idrivers/CMSIS/Device/ST/STM32F4xx/Include -Idrivers/CMSIS/Include
SOURCES = $(wildcard src/*.c) $(wildcard $(USB)/Src/*.c) $(addprefix $(HAL)/Src/stm32f4xx_,hal.c hal_cortex.c hal_rcc.c hal_rcc_ex.c hal_gpio.c hal_pcd.c hal_pcd_ex.c hal_pwr.c hal_pwr_ex.c hal_flash.c hal_flash_ex.c hal_dma.c ll_usb.c) startup_stm32f401ccux.s
all: build/bridge.bin
build/bridge.bin: $(SOURCES) $(wildcard src/*.h) Makefile STM32F401CCUX_FLASH.ld
	mkdir -p build
	$(CC) $(FLAGS) $(EXTRA) $(SOURCES) -TSTM32F401CCUX_FLASH.ld -Wl,--gc-sections,-Map=build/bridge.map -nostartfiles -Wl,--start-group -lc -lgcc -lnosys -Wl,--end-group -o build/bridge.elf
	$(CROSS)objcopy -O binary build/bridge.elf $@
	$(CROSS)size build/bridge.elf
