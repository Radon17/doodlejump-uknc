"""Two-pass assembler for the subset of 1801VM2 used by this game.
Numbers are decimal unless prefixed with 0o or 0x. Plain symbols use @#.
"""
import re,struct
from pathlib import Path
reg={f'r{i}':i for i in range(8)}|{'sp':6,'pc':7}
two=dict(mov=0o10000,cmp=0o20000,bit=0o30000,bic=0o40000,bis=0o50000,add=0o60000,sub=0o160000)
one=dict(zip('clr com inc dec neg adc sbc tst ror rol asr asl'.split(),range(0o5000,0o6400,64)))
for tab in (one,two):
    tab.update({k+'b':v+32768 for k,v in tab.items() if k not in ('add','sub')})
one.update(jmp=0o100,swab=0o300,sxt=0o6700,mtps=0o106400,mfps=0o106700,call=0o4700)
br=dict(zip('br bne beq bge blt bgt ble bpl bmi bhi blos bvc bvs bcc bcs'.split(),[i*256 for i in [*range(1,8),*range(128,136)]]))
zero=dict(halt=0,wait=1,rti=2,reset=5,nop=0o240,ret=0o207,clc=0o241,sec=0o261)
eis=dict(mul=0o70000,div=0o71000,ash=0o72000,ashc=0o73000)
def asm(filename,base=0,defines=None):
    symbols=dict(defines or {})
    def value(x):
        # Only simple label/number sums, no Python evaluation
        v=0
        for sign,tok in re.findall(r'([+-]?)([\w.]+)',x.replace(' ','')):
            n=(int(tok,0) if tok[0].isdigit() else symbols.get(tok,0) if not step else symbols[tok])
            v+=-n if sign=='-' else n
        return v
    def emit(w): buf.extend(struct.pack('<H',w&65535))
    def spec(s):
        if s in reg:return reg[s]
        if s.startswith('#'):extra.append(value(s[1:]));return 23
        if s.startswith('-('):return 32+reg[s[2:-1]]
        m=re.fullmatch(r'(.*?)\((\w+)\)(\+?)',s)
        if m:
            off,r,post=m.groups()
            if off:
                extra.append(value(off));return 48+reg[r]
            return (16 if post else 8)+reg[r]
        extra.append(value(s.removeprefix('@#')));return 31
    src=Path(filename).read_text('utf8').lower().splitlines()
    for step in (0,1):
        buf=bytearray()
        for no,line in enumerate(src,1):
            try:
                line=line.split(';')[0].strip()
                here=base+len(buf)
                if ':' in line:
                    name,line=map(str.strip,line.split(':',1))
                    if not step:assert name not in symbols and name not in reg,name
                    symbols[name]=here
                if not line:continue
                if '=' in line:
                    name,x=map(str.strip,line.split('='));symbols[name]=value(x);continue
                op,*rest=line.split(maxsplit=1)
                args=[s.strip() for s in rest[0].split(',')] if rest else []
                extra=[]
                if op=='.word':
                    for x in args:emit(value(x))
                elif op=='.space':buf.extend(bytes(value(args[0])))
                elif op=='.org':buf.extend(bytes(value(args[0])-here))
                elif op in zero:emit(zero[op])
                elif op in two:emit(two[op]+spec(args[0])*64+spec(args[1]))
                elif op in one:emit(one[op]+spec(args[0]))
                elif op in eis:emit(eis[op]+64*reg[args[1]]+spec(args[0]))
                elif op in ('xor','jsr'):emit((0o74000 if op=='xor' else 0o4000)+64*reg[args[0]]+spec(args[1]))
                elif op=='sob':
                    d=(here+2-value(args[1]))//2
                    if step:assert 0<d<64,d
                    emit(0o77000+64*reg[args[0]]+(d&63))
                elif op in br:
                    d=(value(args[0])-here-2)//2
                    if step:assert -128<=d<=127,d
                    emit(br[op]+(d&255))
                else:raise ValueError(op)
                for w in extra:emit(w)
            except Exception as e:raise RuntimeError(f'{filename}:{no}: {line} ({e})') from e
    return bytes(buf),symbols
