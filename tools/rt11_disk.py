"""Create a dedicated UKNC RT-11SJ game disk without modifying the source volume."""
from pathlib import Path
import datetime
import hashlib
import struct
import sys

RAD=' ABCDEFGHIJKLMNOPQRSTUVWXYZ$.%0123456789'
SOURCE=Path('BASE_SYSTEM_UKNC_V2.dsk')
SHA='5c02d52e3b51833539d082eabc9804e39b564e7297f592142176f5e78f8507aa'
START=6*512
DATA=14
KEEP={'SWAP.SYS','RT11SJ.SYS','MZ.SYS','TT.SYS','NL.SYS','SL.SYS',
      'DIR.SAV','DUP.SAV','PIP.SAV','RESORC.SAV'}

def encode(s):
    a,b,c=(RAD.index(ch) for ch in s.ljust(3))
    return (a*40+b)*40+c

def decode(v):
    return RAD[v//1600]+RAD[v//40%40]+RAD[v%40]

def entries(image):
    header=struct.unpack_from('<5H',image,START)
    assert header==(4,0,1,0,DATA),header
    block=DATA
    for pos in range(START+10,START+1024-13,14):
        flag,a,b,c,count,job,date=struct.unpack_from('<7H',image,pos)
        if flag&0o4000:
            assert block==len(image)//512
            return
        if flag&0o2000:
            name=(decode(a)+decode(b)).rstrip()+'.'+decode(c).rstrip()
            yield name,block,image[block*512:(block+count)*512],image[pos:pos+14]
        else:
            assert flag&0o1000
        block+=count
    raise ValueError('Missing end of directory')

def make(image,sav,auto=True):
    assert len(image)==819200 and hashlib.sha256(image).hexdigest()==SHA
    assert len(sav)%512==0 and 0<len(sav)<=96*512
    destination=bytearray(len(image))
    destination[:START+10]=image[:START+10]
    block=DATA
    pos=START+10
    def add(data,entry):
        nonlocal block,pos
        assert len(data)%512==0 and len(entry)==14
        assert block*512+len(data)<=len(image) and pos+42<=START+1024
        destination[block*512:block*512+len(data)]=data
        destination[pos:pos+14]=entry
        pos+=14
        block+=len(data)//512

    used=set()
    for name,start,data,entry in entries(image):
        if name in KEEP:
            if name in ('SWAP.SYS','RT11SJ.SYS'):
                assert start==block
            # A fresh swap area contains no leftovers from the original user's session.
            add(bytes(len(data)) if name=='SWAP.SYS' else data,entry)
            used.add(name)
    assert used==KEEP,KEEP-used
    today=datetime.date.today()
    year=today.year-1972
    assert 0<=year<128
    date=(year//32<<14)|(today.month<<10)|(today.day<<5)|(year%32)
    commands=b'SET TT SCOPE\r\n'+(b'R DOODLE\r\n' if auto else b'')
    for base,ext,data in [('STARTS','COM',commands.ljust(512,b'\0')),('DOODLE','SAV',sav)]:
        add(data,struct.pack('<7H',0o2000,encode(base[:3]),encode(base[3:]),encode(ext),
                             len(data)//512,0,date))
    struct.pack_into('<7HH',destination,pos,0o1000,0,0,0,len(image)//512-block,0,0,0o4000)
    files={name:data for name,_,data,_ in entries(destination)}
    assert files['DOODLE.SAV']==sav and files['STARTS.COM'].startswith(commands)
    assert files.keys()==KEEP|{'DOODLE.SAV','STARTS.COM'}
    return bytes(destination)

if __name__=='__main__':
    source=Path(sys.argv[1]) if len(sys.argv)>1 else SOURCE
    system=source.read_bytes()
    sav=Path('dist/DOODLE.SAV').read_bytes()
    Path('build/rt').mkdir(parents=True,exist_ok=True)
    for name,auto in [('dist/DOODLE-RT11.DSK',True),('build/rt/prompt.dsk',False)]:
        image=make(system,sav,auto)
        Path(name).write_bytes(image)
        print(name,len(image),hashlib.sha256(image).hexdigest())
