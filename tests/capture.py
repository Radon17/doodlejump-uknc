"""Replay actual lateral and vertical collisions on the VM2 core."""
from animations import setup, out, ram, match_sprites, capture_poses, screen
from play import Machine, s, signed
from struct import pack_into

# Sprite, initial centre and feet relative to the hazard, velocity and facing.
paths=[('hole',-25,21,6,-3,1),('hole',57,27,-6,-3,-1),
       ('hole',16,-20,0,1,-1),('hole',12,98,0,-12,1),
       ('ufo',-25,18,6,-2,1),('ufo',65,24,-6,-2,-1),
       ('ufo',12,100,0,-12,1),('ufo',26,98,0,-12,-1)]


def trial(base,kind,x,y,vx,vy,side,flip=0,shoot=0,over=0):
    b=base.copy()
    def put(sym,*args):
        pack_into('<%dH'%len(args),b,ram+s[sym],*(a&65535 for a in args))
    put('field',*([0]*75))
    put('enemy',144,144,s['obj_'+kind],over,0)
    put('top',-18)
    put('px',2*(144+x),144+y,2*vx,vy)
    put('sx',144+x)
    put('facing',side)
    put('somersault',flip)
    put('cool',shoot)
    file=out/'path.uknc'
    file.write_bytes(b)
    m=Machine(str(file))
    seq=[]
    contact=None
    try:
        for i in range(120):
            m.run(1,['L'] if vx<0 else ['R'] if vx else [])
            v,objects=m.view()
            st=m.mem('state')
            t=v('captick')
            if st==5:break
            if t and contact is None:
                contact=(v('sx'),v('py'),signed(v('vy')),signed(v('facing')),*objects[-1][:2])
            seq.append((screen(m),t,signed(v('vy')),v('somersault'),v('cool')))
            if not t and i>=28:break
    finally:
        m.close()
    if contact is None:
        assert kind=='ufo' and y<0 and any(v[2]==-14 for v in seq)
        return seq
    assert st==5 and seq[-1][1]>=(61 if kind=='ufo' else 24)
    index=next(i for i,v in enumerate(seq) if v[1])
    if flip:
        assert any(p[3]>flip for p in seq[:index]) and not seq[index][3]
    if shoot:
        assert seq[index][4]>=3
        if kind=='ufo':
            assert all(p[4]>=3 for p in seq if 1<=p[1]<=8)
    else:
        poses=capture_poses('obj_'+kind,contact)
        # Video can trail the current logic step by one complete page.
        match_sprites([p[0] for p in seq[max(0,index-1):]],poses)
    return seq


if __name__=='__main__':
    base=setup()
    for path in paths:
        trial(base,*path)
    trial(base,'ufo',19,-20,0,1,-1)
    trial(base,'ufo',-25,18,6,-2,1,flip=1)
    trial(base,'hole',57,27,-6,-3,-1,flip=6)
    trial(base,'ufo',20,60,0,-12,1,shoot=6)
    trial(base,'hole',16,49,0,-9,1,shoot=6)
    trial(base,'ufo',64,7,-6,-2,-1,over=1)
    print('PASS 14 approaches including flipped, shooting, overlay and UFO stomp')
