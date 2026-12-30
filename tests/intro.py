"""Verify the UKNC menu at 25 fps, including hidden-page cleanup."""
import numpy as np
from PIL import Image
from colors import screen
from video_memory import reference, palette_image
from title import motion
from classic import sprite
from play import Machine, s


def record():
    m=Machine('dist/DOODLE.uknc')
    frames={}
    try:
        # Run through the loop twice. A stale pixel on the other page
        # can survive one lap if the same area is never redrawn.
        prev=m.mem('shown')
        for _ in range(256):
            m.run(1)
            phase=m.mem('shown')
            assert phase==(prev+1)%64,(prev,phase)
            prev=phase
            assert m.mem(s['head']+78)==s['tagb' if phase%2 else 'taga']+2
            image=screen(m)
            # All four enlarged pixels on the nose stay navy, even mid-jump.
            y = 87 - motion[phase]
            assert (image[y:y+2,98:100]==(0,0,96)).all()
            assert sprite('dr_right')[9,15] == sprite('dr_rightodskok')[9,15] == 4
            tick=m.mem('shownsky')
            expected=palette_image(reference(phase,clock=tick))
            assert np.array_equal(image,expected),(phase,np.argwhere(image!=expected)[0])
            frames[tick%256]=Image.fromarray(image).resize((640,576),Image.Resampling.NEAREST)
        assert len(frames)==256
        frames[0].save('dist/Title.gif',save_all=True,loop=0,duration=40,
                       append_images=[frames[k] for k in range(1,256)],disposal=1)
        with Image.open('dist/Title.gif') as gif:
            # GIF encoders merge equal consecutive frames into one delay.
            step=0
            for i in range(gif.n_frames):
                gif.seek(i)
                duration=gif.info['duration']
                assert duration>0 and duration%40==0
                for _ in range(duration//40):
                    assert gif.convert('RGB').tobytes()==frames[step].tobytes()
                    step+=1
            assert step==256
        print('PASS 256 title frames, both display pages, 10.24 s GIF')
        # Running the game reuses both buffers occupied by the title.
        # Return through pause and check the reloaded code and graphics.
        m.key('down')
        m.key('enter')
        assert m.mem('silent')==1
        m.key('esc')
        m.key('enter')
        m.run(50)
        assert m.mem('state')==2
        m.key('esc')
        m.key('esc')
        m.run(34)
        for _ in range(64):
            assert m.mem('state')==1 and m.mem('silent')==1
            phase=m.mem('shown')
            assert np.array_equal(screen(m),palette_image(reference(phase,silent=1,clock=m.mem('shownsky')))),phase
            m.run(1)
        print('PASS full loop on return from pause with sound off')
    finally:
        m.close()


if __name__=='__main__':
    record()
