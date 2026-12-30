"""Hand-lettered title drawn on the UKNC pixel grid."""
import numpy as np

VERSION='1.1'
BUILD='X02'

# Each stroke is a start point followed by cubic Bezier segments.
# Preserve the separate ascenders, lopsided bowls and bent tails of
# doodlejumpbold. Round tips, counters and spacing are tuned at 1:1.
strokes={
    'd':[(15,18, 11,12,4,13,1,21, -2,30,3,35,10,31, 14,29,16,24,16,19),
         (16,0, 16,9,16,22,16,32)],
    'o':[(10,13, 5,13,0,18,0,24, 0,30,6,32,12,32,
          18,32,21,28,21,22, 21,17,15,12,10,13)],
    'l':[(0,0, 0,10,0,24,0,32)],
    'e':[(2,23, 8,23,18,24,18,18, 18,14,13,13,9,13,
          2,13,-1,20,0,26, 1,33,12,34,20,29)],
    'j':[(9,0, 9,0,9,0.5,9,0.5),
         (9,10, 10,20,12,41,0,35)],
    'u':[(0,10, 0,16,-1,25,8,26, 17,27,17,20,17,10)],
    'm':[(0,10, 0,13,0,20,0,26),
         (1,18, 1,9,11,5,11,15, 11,19,10,24,10,26),
         (11,16, 14,5,25,5,22,26)],
    'p':[(0,10, 0,18,1,29,1,36),
         (0,11, 6,7,13,7,16,16, 20,27,10,30,1,24)]
}


def smooth(mask):
    # Remove lone tips and fill one-pixel notches on the two contours.
    count=sum(np.roll(mask.astype(np.uint8),delta,axis)
              for axis in (0,1) for delta in (-1,1))
    return (mask & (count>=2)) | (count>=3)


def write(a,word,starts,top,scale,weight):
    yy,xx=np.mgrid[:a.shape[0],:a.shape[1]]
    dist=np.full(a.shape,1e5)
    t=np.linspace(0,1,57)[:,None]
    for ch,x0 in zip(word,starts):
        for stroke in strokes[ch]:
            p=np.array(stroke).reshape(-1,2)
            for i in range(0,len(p)-1,3):
                q=(1-t)**3*p[i]+3*t*(1-t)**2*p[i+1]+3*t**2*(1-t)*p[i+2]+t**3*p[i+3]
                for x,y in q:
                    x=x0+x*scale
                    y=top+y*(0.94 if word=="doodle" else 0.92)
                    area=np.s_[int(y)-5:int(y)+7,int(x)-5:int(x)+7]
                    dist[area]=np.minimum(dist[area],(xx[area]-x)**2+(yy[area]-y)**2)
    border=smooth(dist<=(weight+1.02)**2)
    a[border]=1
    a[smooth(dist<=weight**2)]=5


def wordmark(a):
    write(a,'doodle',[87,115,147,179,207,217],6,1.10,2.30)
    write(a,'jump',[113,132,159,191],46,1.06,2.26)

# The script repeats after 64 display frames. The bat sees the shot
# and ducks upwards. Heights are offsets from the standing pose.
motion=[0]*64
for start,length,height in [(0,23,24),(46,16,13)]:
    for t in range(length+1):
        motion[start+t]=round(4*height*t*(length-t)/length**2)
hover=[round(85+4*np.sin(i*np.pi/16)-27*np.exp(-((i-41)/6)**2))
       for i in range(64)]
stars=[(1,23),(38,42),(3,56),(36,12),(0,77),(35,111),(3,98),(38,75),
       (2,127),(37,142),(4,174),(35,188),(0,202),(38,231),(3,252),(36,252),
       (1,266),(36,215),(4,222),(38,167)]
light=[0]*4+[1]*3+[2]*3+[3]*5+[4]*4+[3]*5+[2]*3+[1]*2+[0]*3
glows=np.full((5,7,8),4,'u1')
glows[1,3,3]=6
glows[2,3,3]=0
glows[3,1:6,3]=glows[3,3,1:6]=6
glows[3,3,3]=0
glows[4,3,:7]=glows[4,:,3]=2
glows[4,2:5,2:5]=2
glows[4,3,3]=0

def animation_data():
    from assets import raw,words
    from keymap import keyboard_data
    return {**keyboard_data(),'motion':bytes(motion),'hover':bytes(hover),
            'stars':words(*(40*y+x for x,y in stars),0),
            'light':bytes(n*28 for n in light),
            'glows':raw(glows.reshape(35,8))}
