"""Time actual page swaps on the two VM2 cores. Build with --timing first."""
import json
from pathlib import Path
import struct
import subprocess as sp
from statistics import mean
from animations import setup, fixture_data, crossing, ram
from play import buttons, s

build=Path('build')
labels=('loop','capframe','pace','swap')
sensors=('stamp','frames','flight','jetmode','silent','scratch','storeat','curpage','score','bullets','cool','hitstep')
clock=6250   # PPU ticks per ms in UKNCBTL
config=build/'clock.cfg'
assert s['mcmd']==352
config.write_text(' '.join(map(str,[*(s[x] for x in labels),-1,*(s[x] for x in sensors)])))
results={}


def replay(keys):
    held=set()
    for now in map(set,keys):
        for key in sorted(held-now):
            yield f'k {buttons[key]} 0'
        for key in sorted(now-held):
            yield f'k {buttons[key]} 1'
        held=now
        yield 'f 1'


def run(image,commands):
    trace=build/'frames.txt'
    sp.run(['build/clock.exe','-',str(image),str(config),str(trace)],
           input=commands+'\n',text=True,check=True,timeout=180,
           creationflags=getattr(sp,'CREATE_NO_WINDOW',0))
    frames=[]
    start=end=None
    for line in trace.read_text().splitlines():
        count,pc,*values,cmd=map(int,line.split())
        v=dict(zip(sensors,values))
        if pc in (s['loop'],s['capframe']):
            start=count
            end=None
        elif pc==s['pace'] and start is not None and end is None:
            end=count
            old=v['stamp']
        elif pc==s['swap'] and end is not None:
            assert cmd==0 and v['silent']==0, (v,cmd)
            v.update(busy=end-start,ticks=(v['stamp']-old)&65535,at=count)
            assert v['storeat']-v['scratch']<=1666,v
            frames.append(v)
            start=end=None
    return frames


def report(name,frames):
    assert frames
    times=[x['busy']/clock for x in frames]
    gaps=[(b['at']-a['at'])/clock for a,b in zip(frames,frames[1:])]
    assert all(a['curpage']!=b['curpage'] for a,b in zip(frames,frames[1:]))
    record=dict(frames=len(times),mean_ms=round(mean(times),3),max_ms=round(max(times),3),
                late=sum(v>40 for v in times),missed=sum(r['ticks']!=2 for r in frames),
                min_interval=round(min(gaps),3),max_interval=round(max(gaps),3),
                fps=round(1000/mean(gaps),4))
    results[name]=record
    print(name,record,flush=True)


def flight(base,kind,side,foe='',fire=False):
    data=fixture_data(base,kind,side)
    if foe.endswith('_cross'):
        data=crossing(base,foe[:-6],side)
    elif foe:
        struct.pack_into('<5H',data,ram+s['enemy'],72,7,s[foe],0,0)
    image=build/'timed.uknc'
    image.write_bytes(data)
    command='f 7 '+('k 0113 1 ' if fire else '')+'f 54'
    # The fixture replaces all platforms on both pages. Time from actual
    # pickup through the final powered step, including every page swap.
    frames=run(image,command)
    steps=50 if kind=='pl_jet' else 36
    first=next(i for i,row in enumerate(frames) if row['flight']==steps)
    rows=frames[first:first+steps+1]
    assert [r['flight'] for r in rows]==list(range(steps,-1,-1))
    assert all(r['jetmode']==(kind=='pl_jet') for r in rows)
    assert rows[-1]['frames']-rows[0]['frames']==steps
    if fire:
        assert sum(r['cool']==6 for r in rows)>=5
    report(f'{kind} {side:+d} {foe or "standard"}'+(' fire' if fire else ''),rows)


if __name__=='__main__':
    base=setup()
    for side in (-1,1):
        flight(base,'pl_hat',side)
        for foe in ('','obj_ufo','obj_blob','obj_bug','obj_hole','obj_ufo_cross','obj_hole_cross'):
            for fire in (False,True):
                flight(base,'pl_jet',side,foe,fire)
    inputs=build/'inputs.json'
    if inputs.exists():
        rows=run('dist/DOODLE.uknc',' '.join(replay(json.loads(inputs.read_text()))))
        assert rows[0]['frames']==0
        report('keyboard',rows)
        jet=[r for r in rows if r['jetmode'] and r['flight']]
        if len(jet)>=2 and jet[0]['frames']+len(jet)-1==jet[-1]['frames']:
            report('keyboard jet',jet)
    (build/'cadence.json').write_text(json.dumps(results,indent=2))
    assert all(not r['missed'] and not r['late'] for r in results.values())
