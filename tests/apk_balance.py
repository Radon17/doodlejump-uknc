"""Run only the ARM64 bonus decision blocks of the supplied 3.11.40 APK.

Install Unicorn 2 in build/arm-tools for this optional check. The Android
process, its renderer, other themes and scripted sections are not run.
"""
from pathlib import Path
import hashlib, struct, sys, zipfile

sys.path.insert(0, 'build/arm-tools')
from unicorn import Uc, UC_ARCH_ARM64, UC_MODE_ARM
from unicorn import arm64_const as arm

with zipfile.ZipFile(next(Path('.').glob('*.apk'))) as apk:
    binary = apk.read('lib/arm64-v8a/libDoodleJump.so')
assert hashlib.sha256(binary).hexdigest() == 'f663cc7608c9880720126fc166a600ec246f66b2eb45e274f41797e69583cfef'
cpu = Uc(UC_ARCH_ARM64, UC_MODE_ARM)
for addr, size in [(0x19a000,4096), (0x2ee000,4096), (0x2f4000,8192), (0x347000,4096), (0x350000,4096)]:
    cpu.mem_map(addr,size)
    cpu.mem_write(addr,binary[addr:addr+size])
cpu.mem_map(0x7da000,4096)
cpu.mem_map(0x7f7000,8192)
G = 0x900000
cpu.mem_map(G,0x20000)
H = G+0x73c8
P = G+0x10000

def reg(n,v):
    cpu.reg_write(getattr(arm, 'UC_ARM64_REG_X'+str(n)),v)

def word(a,v):
    cpu.mem_write(a,struct.pack('<I',v))

def seed(a,b):
    # Feed the first two XORs of the real range sampler at 350640.
    word(0x7f79c4,0)
    cpu.mem_write(0x7f79c8,struct.pack('<QQ',a,b))

def run(a,end):
    cpu.emu_start(a,end,count=300)
    assert cpu.reg_read(arm.UC_ARM64_REG_PC)==end

def thresholds():
    return struct.unpack('<ii',cpu.mem_read(H+0x64,8))  # jet, cap

def init(a,b):
    reg(19,G)
    reg(23,G+0x8580)
    reg(27,G+0x67a8)
    seed(a,b)
    run(0x2ee5e0,0x2ee6d0)
    return thresholds()

def choose(score,jet,cap,a,b=0,*,moving=False):
    # Regular platform, both powerups enabled, no pending section.
    word(P+0x50,int(moving))
    reg(19,P)
    reg(22,0xffffffff)
    reg(25,H)
    reg(27,G)
    reg(28,G+0x11000)
    cpu.mem_write(H,struct.pack('<f',score))
    for k,v in [(0x64,jet),(0x68,cap),(0x6c,1),(0x74,1),(0xd4,1)]:
        word(H+k,v)
    seed(a,b)
    run(0x2f4130,0x2f40d8)
    return (cpu.reg_read(arm.UC_ARM64_REG_W22), *thresholds())

if __name__ == '__main__':
    for a in [0,1,1999,2000,4788]:
        for b in [0,1,1999,2000,8999,9000,10999,12001]:
            cap=1000+a%2000
            jet=cap+b%(12000-cap)
            jet+=2000 if 0<jet-cap<2000 else 0
            assert init(a,b)==(jet,cap)
    print('ARM64: initial thresholds and +2000 spacing OK')
    for a in [0,1,9999,10000,23456]:
        for gap in [-1,0,1,1999,2000,3799,3800,3801]:
            old=2000
            new=old+10000+a%10000
            other=new-gap
            assert choose(old+1,other,old,a)==(3,other,new+(3800 if 0<gap<3800 else 0))
            assert choose(old+1,old,other,a)==(2,new+(2000 if 0<gap<2000 else 0),other)
            assert choose(old,old,old,0)[0]==0xffffffff
    print('ARM64: strict threshold, 10000..19999, +3800 / +2000 OK')
    assert choose(2001,2000,2000,0)[0]==2
    for d in [800,801]:
        cases=[choose(1000,1000+d,4000,a,b)[0] for a in range(100) for b in range(100)]
        print('ARM64: distance', d, 'none/spring/trampoline',*[cases.count(i) for i in [0xffffffff,0,5]])
        assert cases.count(0xffffffff)==9100
        assert cases.count(5)==(171 if d>800 else 0)
