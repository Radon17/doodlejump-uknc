"""Check both hardware channel orders with UKNCBTL's own colour tables."""
from pathlib import Path
import numpy as np
from PIL import Image
from play import Machine, s


def screen(m, name=None):
    m.cmd('s build/monitor.rgb')
    m.mem('state')
    pic = Image.frombytes('RGB', (640,288), Path('build/monitor.rgb').read_bytes(), 'raw','BGRX')
    if name:
        pic.resize((640,576),Image.Resampling.NEAREST).save('dist/'+name+'.png')
    return np.asarray(pic)[:,::2].copy()


def squares(image, swapped=False):
    red, green, blue = (255,0,0), (0,255,0), (0,0,223)
    values = (green,red,blue) if swapped else (red,green,blue)
    for x,ink in zip((188,205,222),values):
        assert np.all(image[198:209,x:x+11]==ink), (x, image[203,x+4])
    # R, G, B under the squares are fixed black-on-paper glyphs.
    for x,bits in zip((191,208,225),('1e11111e141211','0e11101711110e','1e11111e11111e')):
        for dy,n in enumerate(bytes.fromhex(bits)):
            assert [int(not px.any()) for px in image[213+dy,x:x+5]]==[n>>k&1 for k in range(4,-1,-1)]


def capture(rgb):
    m=Machine('dist/DOODLE.uknc')
    try:
        # ScreenViewMode in UKNCBTL. Match the monitor to the chosen wiring.
        m.cmd('c %d'%(1 if rgb else 3))
        assert m.mem('rgbmode')==0
        m.key('U')
        assert m.mem('selected')==2
        squares(screen(m),swapped=rgb)
        m.key('R')
        assert m.mem('rgbmode')==1
        squares(screen(m),swapped=not rgb)
        m.key('L')
        assert m.mem('rgbmode')==0
        m.key('enter')
        assert m.mem('rgbmode')==1
        if rgb:
            m.run(6)
        else:
            m.key('enter')
        menu=screen(m,'MenuRGB' if rgb else 'MenuGRB')
        squares(menu)
        assert not m.mem('silent')
        m.key('down')
        assert m.mem('selected')==0
        m.key('down')
        m.key('down')
        assert m.mem('selected')==2
        m.key('esc')
        assert m.mem('selected')==0
        m.key('enter')
        for _ in range(85):
            if m.mem('state')==2:break
            m.run()
        assert m.mem('state')==2
        assert m.mem(s['head']+66)==(0x13 if rgb else 0x15)
        assert m.mem(s['head']+74)==m.mem(s['head']+162)
        m.run(9)
        play=screen(m)
        assert tuple(play[1,135])==(0,0,128)
        assert tuple(play[6,135])==(0,0,96)
        assert np.unique(play[:20].reshape(-1,3),axis=0).shape[0]>=32
        assert tuple(play[60,132])==(255,255,223)
        m.key('P')
        m.run(3)
        assert m.mem('state')==3
        pause=screen(m)
        m.key('esc')
        m.run(27)
        assert m.mem('state')==1 and m.mem('rgbmode')==rgb
        squares(screen(m))
        m.key('enter')
        for _ in range(85):
            if m.mem('state')==2:break
            m.run()
        m.run(11)
        m.run(15,['R'])
        m.run(102)
        assert m.mem('state')==5 and m.mem('rgbmode')==rgb
        result=screen(m)
        m.key('enter')
        m.run(40)
        assert m.mem('state')==2 and m.mem('rgbmode')==rgb
        assert m.mem(s['head']+66)==(0x13 if rgb else 0x15)
        # Outside the meteor tracks and the binding there must be a
        # continuous strip of navy, including the complete result page.
        for pic,top in ((menu,0),(play,20),(pause,20),(result,0)):
            edge=pic[top:,[40,41,278,279]]
            assert not edge[:,:,:2].any()
            assert np.all(edge[:,:,2]==edge[:,0:1,2])
            if top:
                assert set(edge[:,0,2])=={96,128}
            else:
                assert (edge[:,:,2]==96).all()
        menu[202:216,144:178]=0  # GRB or RGB is the only intentional difference.
        return menu,play,pause,result
    finally:
        m.close()


if __name__=='__main__':
    grb=capture(False)
    rgb=capture(True)
    for name,lhs,rhs in zip(('menu','game','pause','result'), grb,rgb):
        assert np.array_equal(lhs,rhs), (name,np.count_nonzero(lhs!=rhs))
    print('PASS GRB/RGB, swatches, navigation, pause, replay, pixel match')
