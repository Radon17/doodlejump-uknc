"""Run a cold boot and the keyboard replay with direct PPU bank accesses forbidden."""
from pathlib import Path
import json
import subprocess as sp
from play import buttons


def execute(disk, image, commands):
    return sp.run(['build/guard.exe', disk, image], input=commands, capture_output=True,
                  text=True, timeout=60, creationflags=getattr(sp, 'CREATE_NO_WINDOW', 0))


boot = 'f 56 k 030 1 f 4 k 030 0 f 6 k 0153 1 f 4 k 0153 0 f 320 d build/guard-menu.uknc'
old = Path('build/before-hw/dist/DOODLE.DSK')
if old.exists():
    control = execute(old, 'build/rom.bin', boot)
    assert control.returncode == 51 and 'Direct PPU access' in control.stderr, control
    print('Old disk, expected stop:', control.stderr.strip())

cold = execute('dist/DOODLE.DSK', 'build/rom.bin', boot)
assert cold.returncode == 0, cold.stderr
menu = Path('build/guard-menu.uknc').read_bytes()
from video_memory import check
check([menu[33280+i*65536:33280+(i+1)*65536] for i in range(3)])

seq = json.loads(Path('build/inputs.json').read_text())
cmd = []
held = set()
for keys in seq:
    for key in sorted(held-set(keys)):
        cmd.append(f'k {buttons[key]} 0')
    for key in sorted(set(keys)-held):
        cmd.append(f'k {buttons[key]} 1')
    held = set(keys)
    cmd.append('f 1')
cmd.append('d build/guard-end.uknc')
replay = execute('-', 'dist/DOODLE.uknc', ' '.join(cmd))
assert replay.returncode == 0, replay.stderr
assert Path('build/guard-end.uknc').read_bytes()[512:] == Path('build/long.uknc').read_bytes()[512:]
print(f'Cold boot and {len(seq)} keyboard frames OK, no direct PPU accesses to 100000..176777')
