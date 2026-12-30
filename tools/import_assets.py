"""Regenerate the UKNC logo masks and sound bitstreams from a local APK."""
import argparse
from io import BytesIO
from pathlib import Path
import subprocess
from zipfile import ZipFile

import numpy as np
from PIL import Image, ImageDraw, ImageFont

SOUNDS = {
    'jump': .1, 'feder': .62, 'trampoline': .45, 'lomise': .32,
    'pucanje': .17, 'pada': 1.25, 'monsterpogodak': .38, 'bijeli': .25,
    'propeller1': .5, 'jetpack1': .65, 'usaugateufo': 1.55,
}

def title_mask(font, text, width):
    left, top, right, bottom = font.getbbox(text)
    image = Image.new("L", (right-left+10, bottom-top+10))
    ImageDraw.Draw(image).text((5-left, 5-top), text, font=font, fill=255)
    mask = image.crop(image.getbbox()).resize((width,30), Image.Resampling.LANCZOS)
    return np.packbits(np.asarray(mask)>92, axis=1, bitorder="little").tobytes()

def sound(data, duration):
    pcm = subprocess.check_output([
        'ffmpeg','-loglevel','error','-i','pipe:0','-ac','1','-ar','4096',
        '-f','s16le','pipe:1'
    ], input=data)
    samples = np.frombuffer(pcm, dtype="<i2").astype(float)
    active = np.where(abs(samples)>abs(samples).max()*.015)[0]
    samples = samples[active[0]:min(active[-1]+1,active[0]+int(duration*4096))]
    samples = np.pad(samples, (0,-len(samples)%16))
    return np.packbits(samples>0,bitorder="little").tobytes()

if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('apk', type=Path)
    parser.add_argument('--out', type=Path, default=Path('resources'))
    args = parser.parse_args()
    outputs = {}
    with ZipFile(args.apk) as apk:
        font = ImageFont.truetype(BytesIO(apk.read('assets/doodlejumpbold_v2.ttf')),80)
        for word,width in [('doodle',150),('jump',104)]:
            outputs[word+'.mask'] = title_mask(font, word, width)
        for name,duration in SOUNDS.items():
            outputs[name+'.snd'] = sound(apk.read('assets/'+name+'.ogg'),duration)
    args.out.mkdir(parents=True,exist_ok=True)
    for name,payload in outputs.items():
        (args.out/name).write_bytes(payload)
    print(f'Wrote {len(outputs)} UKNC resources to {args.out}')
