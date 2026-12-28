"""Headless x86 integration test of UKNC_Run from the user's EmuStudio 0.15i CDR.
The original EXE runs inside Unicorn. No Win32 code is called on the host.
Only the application's runtime, screen surface and file/keyboard devices are provided.
"""
from pathlib import Path
import argparse
import hashlib
import json
import sys
import time
sys.path.insert(0, 'build/arm-tools')
import pefile
from PIL import Image
from unicorn import Uc, UC_ARCH_X86, UC_MODE_32, UC_HOOK_CODE
from unicorn.x86_const import UC_X86_REG_EIP, UC_X86_REG_ESP, UC_X86_REG_EAX

ap = argparse.ArgumentParser()
ap.add_argument('--app',type=Path,default=Path('build/EmuStudio'))
ap.add_argument('--disk',type=Path,default=Path('dist/DOODLE.DSK'))
ap.add_argument('--frames',type=int,default=500)
ap.add_argument('--out',type=Path,default=Path('build/est-x86'))
ap.add_argument('--controls',action='store_true',help='Exercise GRB/RGB, movement, shooting and pause')
ap.add_argument('--old',action='store_true',help='Use the pre-fix snapshot and symbols for the old disk')
ap.add_argument('--rt11',action='store_true',help='Boot the RT-11 disk with R DOODLE in STARTS.COM')
args = ap.parse_args()
delay=500 if args.rt11 else 0
if args.rt11:
    assert not args.old
    if args.disk==Path('dist/DOODLE.DSK'): args.disk=Path('dist/DOODLE-RT11.DSK')
    if args.out==Path('build/est-x86'): args.out=Path('build/est-rt11')
    args.frames+=delay
assert args.frames>=365 and (not args.controls or args.frames>=480)
assert not (args.old and args.controls)
args.out.mkdir(parents=True,exist_ok=True)
binary = (args.app/'EmuStudio.exe').read_bytes()
sha = lambda data: hashlib.sha256(data).hexdigest()
assert sha(binary)=='1c281a314097e4ec84e4690a32d991eba6783b573a3c7d2ed083419e8ad3d07c'
image = pefile.PE(data=binary)
base = image.OPTIONAL_HEADER.ImageBase
pe = image.get_memory_mapped_image()
assert base==0x400000
u=Uc(UC_ARCH_X86, UC_MODE_32)
u.mem_map(base,(len(pe)+4095)&~4095)
u.mem_write(base,pe)
u.mem_map(0x100000,0x200000)
u.mem_map(0x600000,0x2000000)
u.reg_write(UC_X86_REG_ESP,0x2fff00)
def get(addr,n=4):
    return int.from_bytes(u.mem_read(addr,n),'little')
def put(addr,v,n=4):
    u.mem_write(addr,int(v).to_bytes(n,'little'))
def cstr(addr):
    return bytes(u.mem_read(addr,256)).split(b'\0')[0].decode('cp1251','replace')
def allocate(n):
    global heap
    ptr=heap
    heap+=(n+31)&~31
    assert 0<=n and heap<0x2600000
    return ptr
def host_string(s):
    data=s.encode('ascii')+b'\0'
    ptr=allocate(len(data))
    u.mem_write(ptr,data)
    return ptr
def on(addr,func,pop=0):
    def call(uc,pc,size,user):
        sp=u.reg_read(UC_X86_REG_ESP)
        result=func(lambda i:get(sp+4*i))
        if result is not None:
            u.reg_write(UC_X86_REG_EAX,result&0xffffffff)
        u.reg_write(UC_X86_REG_ESP,sp+4+4*pop)
        u.reg_write(UC_X86_REG_EIP,get(sp))
    u.hook_add(UC_HOOK_CODE,call,begin=addr,end=addr)

heap=0x700000
ref=Path('build/before-hw') if args.old else Path('.')
symbols=json.loads((ref/'build/symbols.json').read_text())
snapshot=(ref/'dist/DOODLE.uknc').read_bytes()
disk=args.disk.read_bytes()
assert len(disk)==819200
files={name:(args.app/name).read_bytes() for name in
       ('UKNC.rom','KCGD.rom','KSM.rom','KSM_FONT.rom','15IE.rom','15IE_FONT.rom')}
files.update({'DOODLE.DSK':disk,'Work.dsk':bytes(len(disk))})
print('EmuStudio.exe',sha(binary),'UKNC.rom',sha(files['UKNC.rom']),'DSK',sha(disk),flush=True)
put(0x47ec38,host_string('DOODLE.DSK'))
put(0x47e55c,host_string('EmuStudio v0.15i'))
opened=[]
def file_open(a):
    name=cstr(a(1))
    mode=cstr(a(2))
    print('open',name,mode,flush=True)
    assert mode=='rb' and name in files
    opened.append(name)
    data=files[name]
    buf=allocate(len(data))
    u.mem_write(buf,data)
    # The v7.1 CRT's inline getc consumes the prefilled buffer.
    fp=allocate(32)
    put(fp,buf)
    put(fp+4,len(data))
    return fp
frame=0
messages=[]
def log(fmt):
    s=cstr(fmt(1))
    if '%' in s:
        import re
        params=[]
        for i,k in enumerate(re.findall(r'%(?:[0-9.]*)([sdiuxXc])',s)):
            arg=fmt(i+2)
            params.append(cstr(arg) if k=='s' else arg)
        try:s=s%tuple(params)
        except (TypeError,ValueError):pass
    if s.strip() and len(messages)<80:
        print(frame,s.strip(),flush=True)
    messages.append(s)
    return len(s)
def fatal(a):
    raise RuntimeError(cstr(a(1)))
on(0x448d50,lambda a:allocate(a(1))) # malloc
on(0x447b70,log)
on(0x448d30,file_open)
on(0x448930,lambda a:-1) # fill after EOF
on(0x448860,lambda a:0)
on(0x4128d0,fatal)
on(0x4151c0,lambda a:0) # Window_Resize
on(0x414f00,lambda a:0) # DirectDraw_Clear at reset
width,height=1024,768
canvas=allocate(width*height*4)
put(0x47f188,width)
put(0x47ec48,height)
put(0x47f334,1,1)
surface=allocate(16)
table=allocate(256)
put(0x47f324,surface)
put(surface,table)
put(table+0x64,0x600100)
put(table+0x80,0x600200)
def lock_surface(a):
    desc=a(3)
    assert get(desc)==124
    put(desc+16,width*4)
    put(desc+36,canvas)
    return 0
on(0x600100,lock_surface,5)
on(0x600200,lambda a:0,2)
for i,(slot,n) in enumerate([(0x5a3820,2),(0x5a37c0,1),(0x5a37a4,2)]):
    # ShowWindow, UpdateWindow and SetWindowTextA do not reach Windows.
    ptr=0x600300+0x10*i
    put(slot,ptr)
    on(ptr,lambda a:1,n)
start=time.monotonic()
events={130:(2,1),137:(2,0),155:(28,1),162:(28,0),270:(28,1),276:(28,0)}
if args.controls:
    del events[270],events[276]
    for when,code,hold in [(270,0xc8,5),(280,0xcd,5),(290,0xcb,5),(300,0xd0,5),
                           (310,28,6),(357,0xcd,10),(360,0xc8,9),(372,0x1e,8),
                           (400,0x19,5),(423,28,6)]:
        events[when]=code,1
        events[when+hold]=code,0
if delay:
    events={t+(delay if t>=270 else 0):ev for t,ev in events.items()}
captures=[110,260,288,385,414,468] if args.controls else [110,260,315,355]
captures=[t+(delay if t>=260 else 0) for t in captures]
if delay: captures+=[360,435,510,580,640,700]
history=[]
def present(a):
    global frame
    ram=get(0x55a9d8)
    def val(k):
        return get(ram+0x20000+symbols[k],2)
    history.append({k:val(k) for k in ('state','frames','score','left','right','held','bullets','selected','rgbmode','sx','scroll')})
    history[-1]['map']=get(0x55afdc,2)
    if frame%20==0 or frame==args.frames-1:
        print('frame',frame,'map',oct(get(0x55afdc,2)),'state',val('state'),
              'score',val('score'),'frames',val('frames'),'time',round(time.monotonic()-start,2),flush=True)
    if frame in captures or frame==args.frames-1:
        rgb=Image.frombytes('RGB',(width,height),bytes(u.mem_read(canvas,4*width*height)),'raw','BGRX')
        rgb.save(args.out/f'screen{frame}.png')
        (args.out/f'ram{frame}.bin').write_bytes(u.mem_read(ram,0x30000))
    frame+=1
    if frame in events:
        key,down=events[frame]
        put(0x47f1c0+key,0x80 if down else 0,1)
    if frame>=args.frames:
        u.emu_stop()
    return 0
on(0x415b00,present)
try:
    u.emu_start(0x43a330,0,timeout=240_000_000)
except Exception:
    print('frame',frame,'pc',hex(u.reg_read(UC_X86_REG_EIP)), 'sp',hex(u.reg_read(UC_X86_REG_ESP)))
    print('stack',u.mem_read(u.reg_read(UC_X86_REG_ESP),32).hex())
    raise
assert frame==args.frames, (frame,hex(u.reg_read(UC_X86_REG_EIP)))
(args.out/'history.json').write_text(json.dumps(history,indent=1))
assert opened[-2:]==['DOODLE.DSK','Work.dsk']
history=history[delay:]
assert history[260]['state']==1 and history[-1]['state']==2
assert history[-1]['score']>0 and history[-1]['frames']>=30
assert any(r['scroll'] for r in history if r['state']==2)
menu=(args.out/f'ram{260+delay}.bin').read_bytes()
deltas=[]
for i,p in enumerate([menu[0x20000:0x30000],menu[:0x20000:2],menu[1:0x20000:2]]):
    start=512+32768+65536*i+32768
    deltas.append(sum(x!=y for x,y in zip(p[32768:32768+11520],snapshot[start:start+11520])))
print('Menu byte differences vs UKNCBTL',deltas)
if args.old:
    assert deltas==[6860,0,0] and any('System ROM off at location PC = 0x40E' in line for line in messages)
else:
    assert deltas==[0,0,0] and not any('System ROM off' in line for line in messages)
    assert all(r['map']==0o1001 for r in history[260:])
if args.controls:
    assert history[278]['selected']==2 and history[288]['rgbmode']==1
    assert history[298]['rgbmode']==0 and history[308]['selected']==0
    assert any(r['right'] and r['held'] and r['bullets'] for r in history[360:367])
    assert any(r['left'] for r in history[372:380])
    assert history[355]['sx']!=history[369]['sx']
    assert history[410]['state']==history[420]['state']==3
    assert history[410]['frames']==history[420]['frames']<history[-1]['frames']
    print('PASS GRB/RGB, move while shooting, pause, resume')
(args.out/'verified.json').write_text(json.dumps({'sha256':sha(disk),'frames':frame,'controls':args.controls,'old':args.old}))
print('Complete',frame,flush=True)
