"""Vary ROM keyboard timing to exercise the floppy boot loader."""
import numpy as np
from pathlib import Path
from play import Machine, s
from video_memory import check


def boot(delay):
    m=Machine('build/rom.bin','dist/DOODLE.DSK')
    try:
        m.run(delay)
        m.cmd('k 030 1 f 4 k 030 0 f 6 k 0153 1 f 4 k 0153 0')
        for n in range(28):
            m.run(20)
            if m.mem(0o272)==s['head'] and m.mem('state')==1:
                break
        else:raise AssertionError(('boot failed',delay))
        m.cmd('d build/reboot.uknc')
    finally:
        m.close()
    img=Path('build/reboot.uknc').read_bytes()
    check(np.frombuffer(img,dtype='u1',offset=33280).reshape(3,65536))
    return (n+1)*20


if __name__=='__main__':
    delays=[54,56,59,61,65,68,72,80,89,101,121]
    print('PASS cold boots',[(t,boot(t)) for t in delays])
