from pathlib import Path
import subprocess as sp,sys,os,shutil
guard = '--guard-video' in sys.argv
if guard: sys.argv.remove('--guard-video')
faults = '--video-faults' in sys.argv
if faults: sys.argv.remove('--video-faults')
timing = '--timing' in sys.argv
if timing: sys.argv.remove('--timing')
assert sum([guard,faults,timing])<=1
base=Path(sys.argv[1] if len(sys.argv)>1 else '../ukncbtl/emulator')
cc=Path(sys.argv[2] if len(sys.argv)>2 else shutil.which('g++') or 'g++')
e=base/'emubase'
Path('build').mkdir(exist_ok=True)
for name in ['stdafx.h','Common.h']:
    Path('build',name).write_text((base/name).read_text('utf-8-sig').replace('const TCHAR* REGISTER_NAME[]','extern const TCHAR* REGISTER_NAME[]'),encoding='utf8')
def section(file,start,end):
    s=(base/file).read_text('utf-8-sig')
    a=s.index(start)
    return s[a:s.index(end,a)+len(end)]
Path('build/screen.inc').write_text('#include <initializer_list>\n'+section('ScreenView.cpp','const DWORD ScreenView_StandardRGBColors[','\n};')+'\n'+section('ScreenView.cpp','const DWORD ScreenView_StandardGRBColors[','\n};')+'\n'+section('Emulator.cpp','void Emulator_PrepareScreenRGB32(void*','\n}').replace('const uint32_t* colors','const DWORD* colors'),encoding='utf8')
env=os.environ.copy()
env['PATH']=str(cc.parent)+';'+env['PATH']
units=list(e.glob('*.cpp'))
exe='build/check.exe'
if timing:
    # Observe the private copy of the interpreter. Count every PPU tick,
    # including memory waits, interrupt handlers and WAIT instructions.
    original=e/'Processor.cpp'
    source=original.read_text('utf-8-sig')
    enter='void CProcessor::Execute()\n{'
    pc='m_instructionpc = m_R[7];'
    assert source.count(enter)==source.count(pc)==1
    source=source.replace(enter, '''extern CProcessor* clockedPPU;
extern unsigned long long ppuTime;
extern unsigned char watchedPC[65536];
void samplePC(unsigned pc);
'''+enter+'\n    if(this==clockedPPU) ++ppuTime;')
    source=source.replace(pc,pc+'\n        if(this==clockedPPU && watchedPC[m_instructionpc]) samplePC(m_instructionpc);')
    checked=Path('build/FrameClock.cpp')
    checked.write_text(source,encoding='utf8')
    units[units.index(original)]=checked
    exe='build/clock.exe'
elif guard:
    # Instrument a private copy only. All PPU loads, stores and opcode fetches
    # pass through TranslateAddress, including direct byte copies.
    original=e/'Memory.cpp'
    source=original.read_text('utf-8-sig')
    signature='int CSecondMemoryController::TranslateAddress('
    start=source.index('{',source.index(signature))+1
    test=r"""
    if (address >= 0100000 && address < 0177000 &&
        (m_Port177054 == 01001 || m_Port177054 == 01360)) {
        fprintf(stderr, "Direct PPU access: PC=%06o address=%06o map=%06o\n",
                m_pProcessor->GetPC(), address, m_Port177054);
        exit(51);
    }
"""
    checked=Path('build/MemoryGuard.cpp')
    checked.write_text(source[:start]+test+source[start:],encoding='utf8')
    units[units.index(original)]=checked
    exe='build/guard.exe'
elif faults:
    # Build only the test translation unit in build/, never edit installed sources.
    original=e/'Memory.cpp'
    source=original.read_text('utf-8-sig')
    a=source.index('uint8_t CMemoryController::GetByte(')
    j=source.index('return m_pBoard->GetRAMByte(0, offset);',a)
    source=source[:j]+"""
        if (m_pProcessor == m_pBoard->GetPPU() && address >= 0x8000 && address < 0xfe00 &&
            VideoReadTest::inGame(m_pBoard)) {
            return VideoReadTest::readByte(m_pBoard, address, m_pBoard->GetRAMByte(0, offset));
        }
        """+source[j:]
    a=source.index('uint16_t CSecondMemoryController::GetPortWord(')
    j=source.index('return m_Port177014;',a)
    source=source[:j]+"""
        if (m_Port177010 >= 0x8000 && VideoReadTest::inGame(m_pBoard))
            return VideoReadTest::readPlanes(m_Port177010, m_Port177014);
        """+source[j:]
    j=source.index('\n',source.index('#include "Processor.h"'))
    source=source[:j]+'\n'+Path('tests/video_faults.inc').read_text('utf8')+source[j:]
    checked=Path('build/MemoryFaults.cpp')
    checked.write_text(source,encoding='utf8')
    units[units.index(original)]=checked
    exe='build/faults.exe'
flags=['-DFRAME_CLOCK'] if timing else []
sp.run([cc,*flags,'-std=c++17','-O2','-static','-Ibuild','-iquote','build','-iquote',str(e),'-I'+str(base),'tests/check.cpp',*units,'-o',exe],env=env,stderr=open("build/errors.txt","w"),check=True)
