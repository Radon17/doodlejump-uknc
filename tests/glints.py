"""Check row brightness before comparing colour IDs in sprite tests."""
import numpy as np

# RGB, in order from physical binding 0. The video list counts down.
LIGHT=np.array([[7,5,1,6],[7,2,0,6],[7,4,0,6],[7,3,1,6]],'u1')


def sprite_rgb(frame):
    # Every active row has unoccupied paper. Infer the hardware mask
    # from that white, then check every nonzero high and low component.
    # raster.py also compares the raw RGB against all three RAM planes.
    out=np.array(frame,copy=True)
    view=out[20:]
    white=view.max(axis=1,keepdims=True)
    assert np.all((white==223)|(white==255))
    assert np.all((view==0)|(view==white)|(view==white-127))
    level=np.where(view>128,255,128)-np.array([0,0,32])
    view[:]=np.where(view==0,0,level)
    return out


def rule_links(tags,bank):
    # Parameter rows at slot+1 through slot+4 inherit slot's palette.
    # Predict the bypass from unmodified colours, not the live links.
    start=0xb200 if bank=='a' else 0xf200
    aux=0xfc00 if bank=='a' else 0xfe00
    normal=start+8*((np.arange(320)+1)%320)+6
    slots=np.arange(7,320,20)
    same=np.all([tags[slots,1]==tags[slots+j,1] for j in range(1,5)],axis=0)
    # A busy sibling bank can require the explicit YRGB path even
    # when this page alone is uniform. Never inherit a mixed palette.
    paired=tags[slots,3]==aux+32*np.arange(16)+2
    assert np.all(~paired|same),(bank,slots[paired&~same])
    normal[slots[paired]]=aux+32*np.nonzero(paired)[0]+2
    assert np.array_equal(normal,tags[:,3]),(bank,np.nonzero(normal!=tags[:,3])[0])
    light=np.full(320,6,'u1')
    for k in np.nonzero(paired)[0]:
        light[slots[k]+1:slots[k]+5]=LIGHT[k%4]
    return light
