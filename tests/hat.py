"""Match H1 and the four feet against the VM2 screen, facing both ways."""
from pathlib import Path
import sys
import numpy as np
from glints import sprite_rgb
from PIL import Image
from animations import setup, fixture, screen, moving_pixels
from play import s

sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'tools'))
from classic import sprite


def run():
    base=setup()
    spin=(0,1,3,4,0,2,3,5)
    sequence=[s['hat'+str(spin[i%8])] for i in reversed(range(36))]
    for side,facing in [('left',-1),('right',1)]:
        expected=[]
        hero=sprite('dr_'+side+'odskok')
        for phase in range(6):
            picture=np.full((33,24),8,'u1')
            x=0 if facing<0 else 6
            picture[-len(hero):,x:x+hero.shape[1]]=hero
            cap=sprite('hat'+str(phase))
            np.copyto(picture[:16,2:22],cap,where=cap!=8)
            mask=picture!=8
            expected.append((mask,picture))
        m=fixture(base,'pl_hat',facing)
        seen=set()
        try:
            assert m.mem('hatseq',36)==sequence
            for i in range(35):
                m.run()
                # In sustained flight feet stay on the camera line.
                if i<15:continue
                frame=screen(m)
                crop=sprite_rgb(frame)[105:138,148:172]
                for phase,(mask,picture) in enumerate(expected):
                    pixels=moving_pixels(picture)[mask]
                    if np.array_equal(crop[mask],pixels):
                        if phase not in seen:
                            frame.crop((148,105,172,138)).resize((240,330),0).save(
                                f'build/hat_{side}_{phase}.png')
                        seen.add(phase)
                if len(seen)==6:break
            assert len(seen)==6,(side,seen)
        finally:
            m.close()
    print('PASS H1 on the crown with four feet, both directions, all six phases')


if __name__=='__main__':
    run()
