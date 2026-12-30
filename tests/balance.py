"""Check the real VM2 platform generator against a separate timing model.

Only the initial sustained flight is injected into the test snapshot. No
writes to the emulator after starting it. No generator patches or RNG hooks.
"""
from pathlib import Path
from struct import pack_into
from collections import Counter
import sys
from play import Machine, s, signed


class Draw:
    def __init__(self, value):
        self.value = value
        self.inputs = []

    def __call__(self, n):
        while True:
            self.value = (25173*self.value+13849)&65535
            v = self.value ^ (self.value >> 8)
            if v < 65536//n*n:
                self.inputs.append(v)
                return v%n


def separate(target, other, distance):
    return target + (distance if 0 < target-other < distance else 0)


def fixture(wait):
    m = Machine()
    try:
        m.run(wait)
        # Enter can arrive partway through a title frame. Stop after
        # the timer has been added but before the first random draw.
        old,now=m.mem('bonusrng'),m.mem('ticks')
        m.cmd('k 0153 1 b %d'%s['drawrange'])
        seed=m.mem('bonusrng')
        assert (seed-old-now)&65535 <= 4
        m.cmd('k 0153 0')
        for _ in range(90):
            m.run()
            if m.mem('state')==2:
                break
        assert m.mem('state')==2
        m.run(6)
        assert not m.mem('score')
        m.cmd('d build/bonus_base.uknc')
    finally:
        m.close()
    ram = 512+32768
    data = bytearray(Path('build/bonus_base.uknc').read_bytes())
    pack_into('<HH',data,ram+s['flight'],32000,1)
    Path('build/bonus_test.uknc').write_bytes(data)
    return seed


def verify(wait, rows, apk=False):
    if apk:
        import apk_balance as arm
    draw = Draw(fixture(wait))
    m = Machine('build/bonus_test.uknc')
    totals = Counter()
    try:
        cap,jet = m.mem('hatleft',2)
        assert 1000<=cap<3000 and cap<=jet<12000
        assert cap==jet or jet-cap>=2000
        assert cap == 1000 + draw(2000)
        assert jet == separate(cap+draw(12000-cap),cap,2000)
        assert draw.value == m.mem('bonusrng')
        if apk:
            assert arm.init(*draw.inputs) == (jet,cap)
        print('Start',wait,'cap/jet',cap,jet)
        serial=0
        first=[]
        for i in range(4*rows+100):
            m.cmd('b %d'%s['render'])
            v,objects=m.view()
            if v('serial')==serial:
                continue
            serial+=1
            score=v('score')+65536*v('scorehi')
            assert v('serial')==serial, (i,score,serial,v('serial'))
            draw.inputs.clear()
            oldjet, oldcap = jet, cap
            row = serial%8
            item='pl0'
            if row==7:
                item='pl2'
            elif score>jet:
                item='pl_jet'
                jet=separate(jet+10000+draw(10000),cap,2000)
            elif score>cap:
                item='pl_hat'
                cap=separate(cap+10000+draw(10000),jet,3800)
            elif draw(100)>90:
                item='pl_spring'
                if row!=2 and draw(100)>=81 and min(jet,cap)-score>800:
                    item='pl_trampoline'
            elif row==2:
                item='pl1'
            actual=next((t for x,y,t,dx,l in objects[:-1] if t and y==signed(v('top'))),None)
            assert actual==s[item], (i,serial,score,item,actual,objects)
            targets=tuple(score+signed(v(k)) for k in ('hatleft','jetleft'))
            assert targets==(cap,jet),(serial,score,targets,cap,jet)
            assert draw.value==m.mem('bonusrng'), (serial,draw.value,m.mem('bonusrng'))
            if apk and row!=7:
                result = arm.choose(score,oldjet,oldcap,*draw.inputs,moving=(row==2))
                code = {'pl_spring':0,'pl_jet':2,'pl_hat':3,'pl_trampoline':5}.get(item,0xffffffff)
                assert result==(code,jet,cap),(serial,result,item,jet,cap)
            totals[item]+=1
            if item in ('pl_jet','pl_hat') and len(first)<6:
                first.append((item,score))
            if serial>=rows:
                break
        assert serial==rows
        if apk: print('VM2 / ARM64 matched:',rows-totals['pl2'],'eligible rows')
        print('First flights',first)
        print(rows,'rows,',score,'points',dict(totals))
    finally:
        m.close()


if __name__=='__main__':
    verify(35,int(sys.argv[1]) if len(sys.argv)>1 else 2500,'--apk' in sys.argv)
