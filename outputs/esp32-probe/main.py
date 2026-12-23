"""ADS1115 rail probe. 115200 baud commands: STATUS, READ, START, STOP."""
from machine import Pin, I2C
import time

i2c = I2C(0, sda=Pin(21), scl=Pin(22), freq=100000)
addresses = [a for a in i2c.scan() if 0x48 <= a <= 0x4b]
address = addresses[0] if len(addresses) == 1 else None
streaming = False
R_TOP = 22000.0
R_BOTTOM = 15000.0
RESISTOR_TOLERANCE = 0.10
DIVIDER_GAIN = 1.0 + R_TOP / R_BOTTOM
GAIN_MIN = 1.0 + R_TOP * (1 - RESISTOR_TOLERANCE) / (R_BOTTOM * (1 + RESISTOR_TOLERANCE))
GAIN_MAX = 1.0 + R_TOP * (1 + RESISTOR_TOLERANCE) / (R_BOTTOM * (1 - RESISTOR_TOLERANCE))
# Single-point A0 calibration from 50 readings at an externally supplied 3.297V.
A0_CALIBRATION = 3.297 / 3.23806728


def status():
    print("ADS1115_PROBE_V2", "SDA=21 SCL=22", "addresses=", addresses)
    print("ADC=", address, "PGA=4.096V", "rate=128SPS", "stream=", streaming)
    print("DIVIDER top=22000 bottom=15000 tolerance=10% gain=", DIVIDER_GAIN)
    print("Worst ADC voltage at 8V=", 8.0 / GAIN_MIN)
    print("A0 calibration=", A0_CALIBRATION, "A0 averaging=8")
    print("Worst-case input ceiling at ADC 3.3V=", 3.3 * GAIN_MIN)


def read_channel(channel):
    # ADS1115 config: single-shot, AINx/GND, +/-4.096V, 128SPS,
    # comparator disabled. Conversion starts only on READ or START.
    config = 0x8000 | ((4 + channel) << 12) | 0x0200 | 0x0100 | 0x0080 | 3
    i2c.writeto_mem(address, 1, config.to_bytes(2, "big"))
    deadline = time.ticks_add(time.ticks_ms(), 100)
    while not int.from_bytes(i2c.readfrom_mem(address, 1, 2), "big") & 0x8000:
        if time.ticks_diff(deadline, time.ticks_ms()) <= 0:
            raise OSError("ADC conversion timeout")
        time.sleep_ms(1)
    raw = int.from_bytes(i2c.readfrom_mem(address, 0, 2), "big")
    if raw & 0x8000:
        raw -= 65536
    return raw, raw * 0.000125


def sample():
    if address is None:
        print("ERROR expected exactly one ADS1115 at 0x48..0x4b")
        return
    for channel in range(4):
        raw, volts = read_channel(channel)
        lower = min(volts * GAIN_MIN, volts * GAIN_MAX)
        upper = max(volts * GAIN_MIN, volts * GAIN_MAX)
        print("%d,%d,%d,%.6f,%.6f,%.6f,%.6f" %
              (time.ticks_ms(), channel, raw, volts, volts * DIVIDER_GAIN, lower, upper))


def sample_a0():
    if address is None:
        raise OSError("Expected one ADS1115")
    total = 0
    for _ in range(8):
        raw, _ = read_channel(0)
        total += raw
    raw = total / 8
    volts = raw * 0.000125
    uncalibrated = volts * DIVIDER_GAIN
    print("A0,%d,%.3f,%.6f,%.6f,%.6f" %
          (time.ticks_ms(), raw, volts, uncalibrated * A0_CALIBRATION, uncalibrated))


status()
print("READY; commands STATUS A0 READ START STOP REPL")
print("CSV millis,channel,raw,adc_volts,input_nominal,input_min,input_max")
import sys
import select
poll = select.poll()
poll.register(sys.stdin, select.POLLIN)
while True:
    if poll.poll(100):
        command = sys.stdin.readline().strip().upper()
        try:
            if command == "STATUS":
                status()
            elif command == "READ":
                sample()
            elif command == "A0":
                sample_a0()
            elif command == "START":
                streaming = True
            elif command == "STOP":
                streaming = False
            elif command == "REPL":
                streaming = False
                break
            else:
                print("ERROR unknown command")
        except OSError as error:
            streaming = False
            print("ERROR", error)
    if streaming:
        try:
            sample()
        except OSError as error:
            streaming = False
            print("ERROR", error)
