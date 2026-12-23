"""Correlate monotonic device windows with sampled xHCI PORTSC events."""
import argparse
import json
from pathlib import Path

BASE = Path(__file__).resolve().parents[2]/'outputs/rx-timing/xhci-check'
WAKE_MASK = 0x0e000000


def read_host(path):
    events = []
    for line in path.read_text().splitlines():
        fields = line.split()
        kind, ns = fields[0], int(fields[1])
        if kind not in ('start','edge','tick','end') or (events and ns < events[-1][0]):
            raise ValueError('unexpected or unordered host event')
        desc = ' '.join(fields[4:] if kind == 'tick' else fields[2:])
        events.append((ns, kind, desc, int(fields[3]) if kind == 'tick' else None))
    if not events or events[0][1] != 'start' or events[-1][1] != 'end':
        raise ValueError('incomplete host trace')
    gaps = [gap for _,kind,_,gap in events if kind == 'tick']
    words = {int(desc.split()[0],16) for _,kind,desc,_ in events if kind != 'end'}
    if not gaps:
        raise ValueError('no host ticks')
    summary = dict(duration_s=round((events[-1][0]-events[0][0])/1e9,6),
                   reads_after_start=int(events[-1][2]),
                   edges=sum(e[1]=='edge' for e in events),
                   max_reported_gap_us=max(gaps)/1000,
                   portsc=sorted(f'0x{x:08x}' for x in words),
                   excluding_wake_enables=sorted({f'0x{x & ~WAKE_MASK:08x}' for x in words}),
                   links=sorted({s[5:] for _,_,desc,_ in events for s in desc.split() if s.startswith('Link=')}))
    return events, summary


def window(events, path, r, number):
    origin = r['window_ns']
    if r['number'] != number or (r['low_ns'] is None) != (number == 0):
        raise ValueError(f'{path.name} has unexpected trial type or sequence')
    start = origin - (r['low_ns'] or 0) - 5_000_000
    end = origin + 100_000_000
    prior = [x for x in events if x[0] <= start and x[1] != 'end']
    after = next((x for x in events if x[0] >= end and x[1] == 'tick'), None)
    if not prior or not after:
        raise ValueError(f'{path.name} is outside host coverage')
    gaps = [x[3] for x in events if start < x[0] <= after[0] and x[1] == 'tick']
    changes = [(round((ns-origin)/1e6,3),desc) for ns,kind,desc,_ in events
               if start < ns <= end and kind == 'edge']
    samples = r['samples']
    if not samples or samples[-1][1] < 100_000_000 or any(e for a,b,v,e in samples):
        raise ValueError(f'{path.name} includes an incomplete or failed capture')
    if not r.get('final') or r['final'] != r['baseline']:
        raise ValueError(f'{path.name} lacks a matched final baseline')
    device = []
    last = 0
    for a,b,v,_ in samples:
        if not last <= a <= b:
            raise ValueError(f'{path.name} has unordered samples')
        last = b
        if b <= 100_000_000 and (not device or device[-1][1] != v & 63):
            device.append((round(b/1e6,3),v & 63))
    if not device:
        raise ValueError(f'{path.name} has no reads within 100 ms')
    return dict(file=path.name, prior=prior[-1][2], host_changes=changes,
                max_host_gap_us=max(gaps)/1000, device_ms_state=device,
                visits_5=sum(v == 5 for _,v in device))


def report(folder, host_only=False):
    events, summary = read_host(folder/'host.log')
    if host_only:
        return dict(host=summary)
    controls = sorted(folder.glob('control-*.json'))
    retries = sorted(folder.glob('run-*.json'))
    if (len(controls),len(retries)) != (1,4):
        raise ValueError(f'Found {len(controls)} control and {len(retries)} retry files. '
                         'Need 1 control and 4 retries. Use --host-only for the port trace.')
    trials = []
    for i,path in enumerate(controls + retries):
        try:
            data = json.loads(path.read_text())
        except json.JSONDecodeError as exc:
            raise ValueError(f'{path.name} has invalid or empty JSON') from exc
        trials.append(window(events,path,data,i))
    return dict(host=summary,trials=trials)


if __name__ == '__main__':
    parser = argparse.ArgumentParser()
    parser.add_argument('folder', type=Path, nargs='?', default=BASE)
    parser.add_argument('--host-only', action='store_true')
    args = parser.parse_args()
    try:
        print(json.dumps(report(args.folder, args.host_only), indent=1))
    except (OSError, ValueError, IndexError, TypeError, KeyError) as exc:
        raise SystemExit(f'Cannot analyze capture. {exc}') from None
