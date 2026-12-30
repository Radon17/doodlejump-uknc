"""Shooting stars. The shared CPU atlas stores strokes, not full frames."""
from struct import pack

# All coordinates are native pixels. The star centres stay in screen space
# and the caller applies the physical scroll independently for each page.
def templates(base):
    data=bytearray()
    labels={}
    def label(name):
        if len(data)%2:data.append(0)
        labels[name]=base+len(data)
    def words(*v):data.extend(pack('<%dH'%len(v),*(x&65535 for x in v)))
    def dots(points):
        assert len(points)<128
        data.append(len(points))
        for x,y,c in points:
            assert -36<=y<=36 and -60<=x<=60
            data.extend((x*2&255,(y*2+c)&255))

    # Each point clears both high plane bits, then picks white or the
    # local ice/gold tone. Plane zero is reserved for the fading blue edge.
    for name,b in (('lgoldbit',1),('lwhite',257),('lcol',0)):
        label(name)
        words(*[(b<<(x%8) if b else x//8) for x in range(40)])
    label('ldelta')
    words(*[40*y for y in range(-36,37)])
    labels['lrow']=labels['ldelta']+72

    # Animated diffraction spikes. Use opaque white only in the hot core.
    shapes=['','w',' c /cwc/ c ',' c / w /cwc/ w / c ',
            '  c  /  c  /ccwcc/  c  /  c  ',
            '   c   /   c   /  cwc  /ccwwwcc/  cwc  /   c   /   c   ',
            '    c    /    c    /    c    /    w    /   cwc   /cccwwwccc/   cwc   /    w    /    c    /    c    /    c    ',
            '     c     /     c     /     c     /     w     /     w     /    cwc    /   cwwwc   /cccwwwwwccc/   cwwwc   /    cwc    /     w     /     w     /     c     /     c     /     c     ']
    for i,art in enumerate(shapes):
        label('shine'+str(i))
        lines=art.split('/')
        dots([(x-len(row)//2,y-len(lines)//2,int(c=='c')) for y,row in enumerate(lines) for x,c in enumerate(row) if c!=' '])
    label('shapes')
    words(*(labels['shine'+str(i)] for i in range(len(shapes))))
    # Offset, rate and slope are different for each of the four heads.
    # The last stroke is a fan of fragments with individual lifetimes.
    for name,n,org,rate,d0,slope,reach,hot in (
        ('icy',42,11,1.34,20,.78,15,4),
        ('twin',42,22,1.06,20,.78,17,3),
        ('long',46,13,1.28,21,1.12,19,6),
        ('flare',40,17,1.52,16,.515,22,5)):
        points=[]
        for k in range(reach+1):
            v=round(-k*slope)
            if name=='icy':
                if 2<=k<=7:points.append((k,v+1,1))
                if k in (7,14):points.append((k,v+(4 if k==7 else -3),1))
            if name=='long':
                if 2<=k<=7:points.append((k,v-1,1))
                if k in (8,13,18):points.append((k,v+(4 if k==8 else -4),1))
                if 3<=k<=16 and round(-(k+1)*slope)<v-1:points.append((k,v-1,1))
            if name=='twin' and k in (7,13):points.append((k,v+(4 if k==7 else -3),1))
            if name=='flare':
                if 3<=k<12:points.extend([(k,v-1,1),(k,v+1,1)])
                if k in (5,9,13,15,21):points.append((k,v+(5 if k%3 else -4),1))
            if name in ('twin','flare') and k>reach-6 and k%4 in (1,2):continue
            if name=='long' and k>=17 and k%2:continue
            points.append((k,v,int(k>hot)))
        label(name+'tail')
        dots(points)
        label(name+'walk')
        for t in range(19 if name=="flare" else n):
            d=t-d0
            x=round(org-rate*d)
            dy=round((org-x)*slope)
            heat=max(0,min(1,(41-x)/7,(x+3)/8))
            if name=='icy':level=6 if 7<=x<=22 else 5
            if name=='twin':level=5 if 16<=x<30 else 4
            if name=='long':level=7 if -3<=d<=0 else (6 if -7<=d<=3 else 5)
            if name=='flare':level=7 if d>=-2 else (6 if d>=-7 else 5)
            size=round(level*heat)
            end=reach-max(0,-x)
            count=sum(p[0]<=end for p in points) if -reach<=x<45 else 0
            data.extend((x*2&255,dy*2&255,2*size,count))
    # Burn out at a fixed point while fragments keep travelling.
    sparks=((-1.24,-1.03,9,3),(-1.06,.28,12,4),(-.74,1.12,16,5),
            (-.32,1.37,10,3),(-.19,-1.14,8,2),(.56,-.63,10,3),
            (.35,1.15,16,4),(1.23,.2,11,3),(.89,.88,12,2),
            (-1.42,.97,9,2),(-.66,-.83,6,2),(.07,1.51,13,2))
    for q in range(1,17):
        label('fan'+str(q))
        p=[]
        for vx,vy,life,sz in sparks:
            if q>=life:continue
            u,v=round(vx*q),round(vy*q+.045*q*q)
            if q>=life-3 and sz<4 and q%2:continue
            if sz>=4 and q<life-5:
                p.extend([(u-1,v,1),(u+1,v,1),(u,v-1,1),(u,v+1,1)])
            p.append((u,v,int(sz<3 or q>life-5)))
        if q<6:
            p.extend((u,round(-u*.515),1) for u in range(4,23-q*3) if u%4!=3)
        if q<5:p.extend([(i,0,0) for i in range(q-4,5-q)]+[(0,i,0) for i in range(q-4,5-q) if i])
        dots(p)
    label('fans')
    words(*(labels['fan'+str(i)] for i in range(1,17)))
    return bytes(data),labels
