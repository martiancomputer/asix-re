"""Synchronize bounded device trials with a fresh, independent port log."""
import fcntl
import os
from pathlib import Path
import signal
import sys
import time


def fresh(log, now=None):
    try:
        data = log.read_bytes()
        # Ignore an unfinished write. Edges between ticks are normal, especially
        # when the read-only hub handle changes the controller's wake policy.
        lines = data.split(b'\n')[:-1]
        first = lines[0].split()
        if first[0] != b'start' or lines[-1].split()[0] not in (b'tick', b'edge'):
            return False
        tick = next(line.split() for line in reversed(lines) if line.startswith(b'tick '))
        if now is None:
            now = time.monotonic_ns()
        return (int(first[1]) <= int(tick[1]) <= now
                and now - int(tick[1]) < 1_200_000_000
                and now - int(first[1]) < 10_000_000_000)
    except (FileNotFoundError, ValueError, IndexError, StopIteration):
        return False


def run_trials(t, log, power):
    for i in range(5):
        if t.stop or not fresh(log):
            raise SystemExit(f'Capture stopped before trial {i}. Check host.log for a stale or ended trace.')
        t.check(t.attr(power) == 'active', 'companion hub is no longer awake')
        print('Control (read only)' if not i else f'Volatile retry {i}/4', flush=True)
        t.trial(i, i != 0)
        time.sleep(.25)
    print('Verified final baseline', t.baseline())


def preflight():
    dev = Path('/sys/bus/usb/devices/1-1')
    if not (dev/'devnum').exists():
        raise SystemExit('No adapter at the expected USB 2 port. Check lsusb -t before retrying.')
    import wake_trial as t
    t.ready()
    t.check(os.access(f'/dev/bus/usb/001/{t.num:03d}',os.R_OK | os.W_OK),
            'user lacks access to the adapter after replug')
    t.check(os.access('/dev/bus/usb/002/001',os.R_OK), 'root hub descriptor unavailable')
    return t


def main(folder):
    t = preflight()
    os.umask(0o077)
    t.dest = folder
    log = folder/'host.log'
    for sig in (signal.SIGTERM, signal.SIGINT, signal.SIGHUP):
        signal.signal(sig, t.cancel)
    until = time.monotonic() + 8
    print('Awaiting passive host data', flush=True)
    while not fresh(log) and time.monotonic() < until and not t.stop:
        time.sleep(.05)
    if not fresh(log) or t.stop:
        raise SystemExit('No live host trace. No trial started.')
    power = Path('/sys/bus/usb/devices/usb2/power/runtime_status')
    with (t.root/'outputs/efuse-review/.trial.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        t.ready()
        with open('/dev/bus/usb/002/001', 'rb', buffering=0) as hub:
            t.check(hub.read(12)[8:12] == bytes.fromhex('6b1d0300'), 'wrong hub')
            t.fd = os.open(f'/dev/bus/usb/001/{t.num:03d}', os.O_RDWR)
            try:
                t.check(os.pread(t.fd,18,0)[8:14] == bytes.fromhex('950b90170002'), 'device changed')
                time.sleep(.2)
                run_trials(t, log, power)
            finally:
                os.close(t.fd)


if __name__ == '__main__':
    try:
        if sys.argv[1:] == ['--check']:
            preflight()
            print('Adapter and peer preflight passed')
        elif len(sys.argv) == 3 and sys.argv[1] == '--sync':
            main(Path(sys.argv[2]).resolve(strict=True))
        else:
            raise SystemExit('Use paired.sh to start a session.')
    except (OSError, RuntimeError) as exc:
        raise SystemExit(f'Capture stopped. {exc}') from None
