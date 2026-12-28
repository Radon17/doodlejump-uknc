"""Record actual UKNCBTL output, including its 870 sound samples per frame."""
from pathlib import Path
import shutil,json,subprocess as sp
from play import Machine, signed
from collections import deque
from PIL import Image
ff=shutil.which('ffmpeg')
base=[ff,'-v','error','-y']
target='build/video.mp4'
v=sp.Popen([*base,'-f','rawvideo','-pix_fmt','bgr0','-s','640x288','-r','25','-i','-',
            '-vf','scale=640:576:flags=neighbor,setsar=1','-c:v','libx264','-preset','veryfast','-crf','12','-pix_fmt','yuv420p',target],
            stdin=sp.PIPE)
m=Machine('dist/DOODLE.uknc')
seq=json.loads(Path('build/inputs.json').read_text())
saved=set()
recent=deque(maxlen=8)
def save_frame(frame,name):
    im=Image.frombytes('RGB',(640,288),frame,'raw','BGRX')
    im.resize((640,576),Image.Resampling.NEAREST).save('dist/'+name+'.png')

def step(keys):
    m.run(1,keys)
    m.cmd('s build/movie.rgb')
    st=m.mem('state')
    frame=Path('build/movie.rgb').read_bytes()
    assert len(frame)==640*288*4
    v.stdin.write(frame)
    if st==2:
        f,j=m.mem('flight',2)
        recent.append(frame)
        if f==20 and j not in saved:
            saved.add(j)
            save_frame(frame,'Jet' if j else 'Hat')
        if signed(m.mem('vy'))==-28 and 'trampoline' not in saved:
            save_frame(recent[0],'Trampoline')
            saved.add('trampoline')
# The initial menu wait is already in the input log. Replay it exactly as
# recorded so the game gets the same timer seed for the first two targets.
for keys in seq[:926]:step(keys)
for i in range(25):step(['esc'] if i<3 else [])
for i in range(8):step(['enter'] if i<3 else [])
m.cmd('a build/movie.raw')
m.close()
v.stdin.close()
assert v.wait(timeout=20)==0
assert saved=={0,1,'trampoline'},saved
shutil.copyfile('dist/Hat.png','dist/Flight.png')
pcm=Path('build/movie.raw').stat().st_size
assert pcm==870*m.frame,(pcm,m.frame)
sp.run([*base,'-i',target,'-f','u8','-ar','21750','-ac','1','-i','build/movie.raw',
        '-af','highpass=f=60,lowpass=f=3800,volume=0.25','-c:v','copy','-c:a','aac','-ar','44100',
        '-movflags','+faststart','dist/DoodleJump.mp4'],check=True)
print('Recorded',m.frame,'frames,',pcm,'samples')
