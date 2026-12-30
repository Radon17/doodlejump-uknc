"""Check the first visible title frame on boot and on return from gameplay."""
from pathlib import Path
import numpy as np
from colors import screen
from test import Machine, s, start
from video_memory import reference, palette_image


def check_menu(m, image):
    phase = m.mem('shown')
    assert m.mem('state') == 1
    assert np.array_equal(image, palette_image(reference(phase,clock=m.mem('shownsky')))), (m.frame, phase)


def boot(disk):
    m = Machine('build/rom.bin', str(disk))
    try:
        m.run(56)
        m.cmd('k 030 1 f 4 k 030 0 f 6 k 0153 1 f 4 k 0153 0')
        parked = 0
        for _ in range(800):
            m.run()
            link = m.mem(0o272)
            if link == s['link'] + 8:  # last word of the temporary black tag
                assert not screen(m).any(), (disk, m.frame)
                parked += 1
            elif parked:
                assert link == s['head'], (disk, m.frame, link)
                check_menu(m, screen(m))
                print('PASS', disk.name, parked, 'black frames, then a complete menu')
                return
        raise AssertionError(('missing loader or menu', disk))
    finally:
        m.close()


def back(result, delay):
    m = start()
    try:
        m.run(delay)
        if result:
            m.run(15, ['R'])
            m.run(102)
            assert m.mem('state') == 5
        else:
            m.key('esc')
            m.run(5)
            assert m.mem('state') == 3
        previous = screen(m)
        first = None
        phases = set()
        for i in range(60):
            m.run(1, ['esc'] if i < 3 else [])
            image = screen(m)
            if m.mem('state') == 1:
                if first is None:
                    first = i
                check_menu(m, image)
                phases.add(m.mem('shown'))
            else:
                assert first is None and np.array_equal(image, previous), (result, delay, i)
        assert len(phases) > 2
        print('PASS', 'result' if result else 'pause', delay, 'held', first,
              'frames, then', len(phases), 'complete title frames')
    finally:
        m.close()


if __name__ == '__main__':
    boot(Path('dist/DOODLE.DSK'))
    rt = Path('dist/DOODLE-RT11.DSK')
    if rt.exists():
        boot(rt)
    for wait in (8, 9):
        back(False, wait)
    back(True, 11)
