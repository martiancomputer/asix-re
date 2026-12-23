"""Run on the original AMD controller with the ASIX in its USB-C socket."""
import time
from pathlib import Path

usb = Path("/sys/bus/usb/devices")
hub = usb / "usb2"
port = hub / "2-0:1.0/usb2-port1"
control = hub / "power/control"
regs = Path("/sys/kernel/debug/usb/xhci/<controller>/ports")


def read(path):
    return path.read_text().strip()


def identify(path):
    try:
        return (read(path / "idVendor"), read(path / "idProduct"),
                read(path / "devnum"), read(path / "speed"))
    except OSError:
        return ()


def capture():
    if identify(usb / "1-1")[:2] != ("0b95", "1790"):
        raise SystemExit("Start with the ASIX attached at 1-1")
    if (hub.resolve().parent.name != "<controller>" or
            (port / "peer").resolve().name != "usb1-port1"):
        raise SystemExit("Companion mapping changed")
    paths = [regs / name / "portsc" for name in ("port01", "port05")]
    for path in paths:
        print(path.parent.name, read(path))
    previous = read(control)
    try:
        control.write_text("on")
        time.sleep(1)
        if read(hub / "power/runtime_status") != "active":
            raise SystemExit("USB 3 root hub failed to resume")
        print("Ready. Unplug for 5 s, reconnect, wait 10 s, repeat flipped.", flush=True)
        start = time.monotonic()
        last = None
        check_at = start
        devices = None
        while time.monotonic() - start < 240:
            now = time.monotonic()
            state = tuple(read(path) for path in paths)
            if state != last:
                print(round(now-start, 5), "HS", state[0], "SS", state[1], flush=True)
                last = state
            if now >= check_at:
                current = tuple(identify(usb / name) for name in ("1-1", "2-1"))
                if current != devices:
                    print("USB2, USB3 (VID, PID, device, speed)", current, flush=True)
                    devices = current
                check_at = now + 0.1
            time.sleep(0.0005)
    except KeyboardInterrupt:
        pass
    finally:
        control.write_text(previous)
        print("Restored USB 3 power policy", read(control))


if __name__ == "__main__":
    capture()
