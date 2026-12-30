"""Measure C2, T2, R1 and H1 on the VM2 with sound. Check real display positions."""
import numpy as np
from glints import sprite_rgb
from animations import setup, fixture, screen
from play import s, signed
from test import start


def visible_y(m):
    link=m.mem('link')
    bank='tagb' if link>=s['tagb'] else 'taga'
    offset=link-s[bank]-6
    assert offset%8==0 and 0<=offset<8*320
    return offset//8


def first_spring():
    # Unmodified cold-boot snapshot. Eleven 40 ms frames on the left key.
    m=start()
    try:
        shown=[]
        for i in range(1,59):
            m.run(1,['L'] if 19<=i<=29 else [])
            v,_=m.view()
            if v('boost') and not shown:
                assert v('score')==50 and v('py')==148
                assert v('sx')-80 in range(7,26)
                hit=v('frames')
            if v('boost') or shown:
                if not shown or shown[-1][0]!=v('frames'):
                    shown.append((v('frames'),v('stamp'),visible_y(m)))
                if shown[-1][-1]==94:
                    break
        assert shown and shown[-1][0]-hit==18,shown
        # The newly drawn page is visible on the next swap.
        elapsed=(shown[-1][1]-shown[1][1])&65535
        assert elapsed==34,shown
        offsets=[(x[2]-y[2])%320 for x,y in zip(shown[1:],shown[2:])]
        assert sum(offsets)==201 and max(offsets)==24
        assert offsets[-5:]==[6,4,3,2,1] and np.all(np.diff(offsets[2:])<=0)
        assert v('score')==452 and v('py')==118
        print('PASS keyboard C2, 17 steps,',elapsed,'50 Hz ticks, 201 rows, 402 points')
    finally:
        m.close()


def check_roll(base,side):
    # The hero should follow the mat, then rotate about the same point.
    # Check all visible pixels, including poses that cross the page seam.
    from animations import moving_pixels
    from classic import frames
    m=fixture(base,'pl_trampoline',side)
    try:
        shown=[]
        display={}
        for _ in range(32):
            m.run()
            v,_=m.view()
            display[v('frames')]=sprite_rgb(screen(m))
            if shown and shown[-1][0]==v('frames'):continue
            if v('compress') or v('somersault'):
                shown.append((v('frames'),v('py'),v('oncoil'),v('somersault'),v('scroll')))
            if shown and not v('somersault') and not v('compress'):
                break
        assert [p[2] for p in shown[:3]]==[186,187,181]
        assert [p[3] for p in shown]==[0,0]+list(range(1,17))
        assert [p[1] for p in shown[2:6]]==[180,170,150,125]
        crossed=False
        for frame,y,feet,turn,scroll in shown:
            if turn<2:
                key='dr_leftodskok' if side<0 else 'dr_rightodskok'
                art=frames[key][0]
                x=148 if side<0 else 154
                top=feet-len(art)
            else:
                index=(turn-1+(8 if side<0 else 0))%16
                art,_,dx,dy=frames['flip'+str(index)]
                x=(160+dx+2)//4*4
                top=y+dy
                if side<0:
                    art=art[::-1]
                    top=y-22-dy-len(art)
                crossed|=(top+scroll)%320+len(art)>320
            top+=20
            image=display[frame+1]
            pic=image[top:top+len(art),x:x+art.shape[1]]
            expected=moving_pixels(art)
            ink=art!=8
            assert np.array_equal(pic[ink],expected[ink]),(side,turn,frame)
        assert crossed
        print('PASS T2 mat contact and full roll',side,'across the page seam')
    finally:
        m.close()


def check_sound(name,pcm):
    # The UKNCBTL callback records 870 samples per 40 ms frame.
    src=np.unpackbits(np.fromfile('resources/'+name+'.snd','u1'),bitorder='little')
    edges=np.flatnonzero(np.diff(src))
    heard=np.flatnonzero(np.diff(np.fromfile(pcm,'u1')))
    assert len(heard)==len(edges),(name,len(heard),len(edges))
    assert np.max(np.abs(np.diff(heard)-np.diff(edges)*5.92))<5
    print('PASS',name,len(heard),'speaker transitions')


def check_jump(base,kind,height,steps,sound):
    m=fixture(base,kind)
    pcm='build/'+kind+'.raw'
    try:
        poses=[]
        for _ in range(40):
            m.run()
            v,_=m.view()
            if v('boost') or poses:
                poses.append((v('frames'),v('stamp'),v('py'),v('score'),signed(v('vy'))))
                if not v('boost'):break
        assert poses and poses[-1][-1]==0
        frame0,tick0,y0,score0,_=poses[0]
        frame1,tick1,y1,score1,_=poses[-1]
        assert frame1-frame0==steps
        assert 2*steps<=tick1-tick0<=2*steps+2
        assert y0-y1+(score1-score0)//2==height
        print('PASS',kind,height,'pixels,',tick1-tick0,'50 Hz ticks including compression')
        m.cmd('a '+pcm)
    finally:
        m.close()
    check_sound(sound,pcm)


def check_motor(base,kind,steps,sound):
    """Match the speaker edges while the game scrolls at full speed."""
    m=fixture(base,kind)
    pcm='build/'+kind+'.raw'
    try:
        shown=[]
        for i in range(64):
            m.run()
            v,_=m.view()
            if i==33:
                m.cmd('a '+pcm)
            if v('flight') or shown:
                shown.append((v('frames'),v('stamp'),v('flight')))
                if not v('flight'):break
        assert [x[2] for x in shown]==list(range(steps,-1,-1)),shown
        assert all((b[0]-a[0])&65535==1 and (b[1]-a[1])&65535==2
                   for a,b in zip(shown,shown[1:]))
        print('PASS',kind,steps,'steps at 25 fps')
    finally:
        m.close()
    check_sound(sound,pcm)


if __name__=='__main__':
    first_spring()
    base=setup()
    for side in (-1,1):check_roll(base,side)
    check_jump(base,'pl_spring',231,17,'feder')
    check_jump(base,'pl_trampoline',406,26,'trampoline')
    check_motor(base,'pl_jet',50,'jetpack1')
    check_motor(base,'pl_hat',36,'propeller1')
