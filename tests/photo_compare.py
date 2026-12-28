"""Sample a photo at the 320x288 game pixel centres. No photo is edited or saved."""
from pathlib import Path
import cv2
import numpy as np
import sys
import json

photo=cv2.imdecode(np.frombuffer(Path(sys.argv[1]).read_bytes(),np.uint8),cv2.IMREAD_COLOR)
assert photo.shape==(1280,960,3),photo.shape
corners=np.float32([[17,158],[781,241],[714,719],[115,920]])
screen=np.float32([[0,0],[320,0],[320,288],[0,288]])
y,x=np.mgrid[:288,:320]
centres=np.float32(np.c_[x.ravel()+0.5,y.ravel()+0.5]).reshape(-1,1,2)
folder=Path('build/photo-check')
def diff(frame,points):
    mat=cv2.getPerspectiveTransform(screen,points)
    xy=cv2.perspectiveTransform(centres,mat).reshape(288,320,2)
    observed=cv2.remap(photo,xy,None,cv2.INTER_LINEAR)
    return np.abs(frame.astype(np.float32)-observed).mean(axis=-1)

test=json.loads((folder/'results.json').read_text())
print('Mean absolute RGB error, byte units (lower is better). Fixed photo corners.')
def measure(label):
    pixels=np.fromfile(folder/(label+'.raw'),dtype=np.uint8).reshape(288,320,2,4)
    d=diff(pixels[:,:,0,:3],corners)
    print(f'{label:18s} full={d.mean():.2f} top={d[:103].mean():.2f} bottom={d[103:].mean():.2f}')
    return pixels[:,:,0,:3]
modes=[n for n in test['old'] if n!='sha256']
frames={name:measure('old-'+name) for name in modes}
fixed=measure('new-combined')
assert np.array_equal(fixed,frames['normal'])
# Are the same relative differences visible with a small camera alignment error?
rng=np.random.default_rng(20261227)
wins=0
for _ in range(64):
    corners2=corners+rng.uniform(-2,2,(4,2)).astype('f')
    wins+=int(diff(frames['combined'],corners2).mean()<diff(frames['rom'],corners2).mean())
print('Combined better than ROM only under corner perturbations:',wins,'of 64')
