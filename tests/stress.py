"""Time the simultaneous fire, hit animation, log and jet on both VM2s."""
import argparse
import json
import struct
from cadence import setup, fixture_data, clock, s, ram, build, run


def mailboxes(base):
    # Check both CPU commands at the swap breakpoint independently of the
    # timing build. Read CPU RAM via the two high video planes.
    from play import Machine
    path = build / 'animation/jobs.uknc'
    path.write_bytes(fixture_data(base, 'pl_jet', 1))
    m = Machine(str(path))
    jet = []
    try:
        m.cmd('k 0113 1')
        for _ in range(60):
            m.cmd('b %d' % s['swap'])
            assert m.mem(2*s['mcmd'], plane=3) == 0
            assert m.mem(2*s['job'], plane=3) == 0
            if m.mem('jetmode') and m.mem('flight'):
                jet.append(m.mem('flight'))
        assert jet == list(range(50, 0, -1)), jet
    finally:
        m.close()
    print('PASS sky and actor commands complete at all 60 swaps, including 50 jet steps')


def scene(base, foe, phase, wood, jet):
    data = fixture_data(base, 'obj_blob', 1)

    def put(addr, *values):
        if isinstance(addr, str):
            addr = s[addr]
        struct.pack_into('<%dH' % len(values), data, ram + addr,
                         *(int(x) & 65535 for x in values))

    put('field', *([0] * 75))
    put('field', 192, 238, s['pl0'], 0, 0)
    put('px', 416, 222, 0, 2)
    put('sx', 208)
    put('top', -32)
    put('frames', phase)
    put('scroll', 241)
    put('enemy', 72, 75, s[foe], 0, 0)
    put('bullets', 88, 175)
    if jet:
        put('flight', 50, 1)
    if wood:
        put(s['field'] + 10, 176, wood, s['pl3'], 0, 0)
    path = build / 'animation/stress.uknc'
    path.write_bytes(data)
    # First two swaps replace the entire test field, one per page.
    # Measure the next 20 including the shot, hit and tumble.
    rows = run(path, 'f 2 k 0113 1 f 22')[2:22]
    assert len(rows) == 20
    assert [r['frames'] - phase for r in rows] == list(range(2, 22))
    assert all(a['curpage'] != b['curpage'] for a, b in zip(rows, rows[1:]))
    assert all(bool(r['flight']) == jet for r in rows)
    assert max(r['hitstep'] for r in rows) >= 16
    assert any(r['cool'] == 6 for r in rows)
    worst = max(rows, key=lambda r: r['busy'])
    return dict(foe=foe, phase=phase, wood=wood, jet=jet, frames=len(rows),
                worst=worst['frames'] - phase, max_ms=round(worst['busy'] / clock, 5),
                late=sum(r['busy'] > 40 * clock for r in rows),
                missed=sum(r['ticks'] != 2 for r in rows))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--all', action='store_true', help='Both enemies and 128 starting phases')
    args = parser.parse_args()
    base = setup()
    mailboxes(base)
    results = []
    for foe in (('obj_bug', 'obj_blob') if args.all else ('obj_bug',)):
        for phase in (range(128) if args.all else (0, 40, 84, 108, 116)):
            for wood in (0, 64, 78, 87):
                for jet in (False, True):
                    results.append(scene(base, foe, phase, wood, jet))
    totals = {k: sum(row[k] for row in results) for k in ('frames', 'late', 'missed')}
    totals['scenes'] = len(results)
    totals['worst'] = max(results, key=lambda r: r['max_ms'])
    path = build / ('stress-all.json' if args.all else 'stress.json')
    path.write_text(json.dumps(dict(totals=totals, scenes=results), indent=2))
    print(totals)
    assert totals['late'] == totals['missed'] == 0


if __name__ == '__main__':
    main()
