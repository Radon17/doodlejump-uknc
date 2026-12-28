"""Drive an unmodified booted game via the UKNC keyboard matrix."""
import subprocess as sp,json,sys
from pathlib import Path

s=json.loads(Path('build/symbols.json').read_text())
buttons={'L':0o116,'R':0o133,'U':0o154,'enter':0o153,'esc':6,'P':0o53,'down':0o134,'space':0o113,'A':0o72,'D':0o57}
def signed(x):return x-65536 if x>=32768 else x
class Machine:
    def __init__(self,img="build/first.uknc",disk="-"):
        self.proc=sp.Popen(['build/check.exe',disk,img],stdin=sp.PIPE,stdout=sp.PIPE,text=True,bufsize=1)
        self.down=set()
        self.frame=0
    def cmd(self,op):self.proc.stdin.write(op+'\n')
    def mem(self,n,size=1,plane=0):
        self.cmd('r %d %d %d'%(plane,s[n] if isinstance(n,str) else n,size))
        v=list(map(int,self.proc.stdout.readline().split()))
        assert len(v)==size,(n,v)
        return v if size>1 else v[0]
    def run(self,n=1,keys=()):
        for k in sorted(self.down-set(keys)):self.cmd('k %d 0'%buttons[k])
        for k in sorted(set(keys)-self.down):self.cmd('k %d 1'%buttons[k])
        self.down=set(keys)
        self.cmd('f %d'%n)
        self.frame+=n
    def key(self,k,n=3):
        self.run(n,[k]);self.run(3)
    def close(self):
        self.proc.stdin.close()
        assert self.proc.wait(timeout=10)==0
    def view(self):
        v=self.mem('frames', (s['cachea']-s['frames'])//2)
        def val(key):return v[(s[key]-s['frames'])//2]
        p=v[(s['field']-s['frames'])//2:]
        objs=[tuple(map(signed,p[i:i+5])) for i in range(0,len(p),5)]
        return val,objs
def steer(x,tx,v):
    delta=tx-x
    if delta>96:delta-=192
    if delta< -96:delta+=192
    delta-=v*.43
    if abs(delta)<5:return []
    return ['R' if delta>0 else 'L']
def demo(n=500, wait=40):
    m=Machine()
    seq=[]
    def step(keys=[]):
        m.run(1,keys)
        seq.append(keys)
    for i in range(wait):step()
    for i in range(4):step(['enter'])
    while m.mem('state')!=2 and m.frame<110:step()
    prev=None
    for i in range(n):
        st=m.mem('state')
        if st!=2:break
        v,objs=m.view()
        x,y=v('sx'),v('py')
        velocity=signed(v('vy'))
        dx=signed(v('vx'))/2
        f=v('frames')
        score=v('score')
        plat=objs[:-1]
        ex,ey,kind,*_=objs[-1]
        keys=[]
        if f>=16 and f<38:
            keys=steer(x,96,dx)
        elif f>=38:
            dest=[]
            apex=y-(velocity*(velocity+1)//2 if velocity<0 else 0)
            for bx,by,typ,move,lifetime in plat:
                if typ not in [s[k] for k in ('pl0','pl1','pl2','pl_hat','pl_spring','pl_jet','pl_trampoline')]:continue
                if by<apex+1:continue
                if kind and abs(ex-bx)<32 and ey-10<by<ey+50:continue
                priority=by
                if typ in [s[k] for k in ('pl_jet','pl_hat','pl_spring','pl_trampoline')] and by<apex+47:priority-=50
                if move:priority+=9
                if typ in [s['pl_jet'],s['pl_hat']]:priority-=75
                target=bx+16
                # Land at the inside edge when an enemy guards the next jump.
                if kind and ey-35<by<ey+120 and ex-5<=target<=ex+37:
                    target=ex-8 if ex>160 else ex+40
                    if not -3<=target-bx<=35: continue
                dest.append((priority,target,by))
            if dest:
                _,tx,ty=min(dest)
                keys=steer(x,tx,dx)
        if kind and ey<=y+3 and ey+54>=min(y,apex if f>=38 else y) and not v('flight'):
            if ex-6<x+dx*2<ex+38:
                keys=['L'] if ex>160 else ['R']
        if kind and ey<y-25 and abs(x-ex-16)<17 and kind!=s['obj_hole']:keys+=['U']
        if f==6:keys+=['U']
        if i%20==0 or (velocity<0 and (prev is None or prev>=0)):
            print('t=%3d f=%3d x=%3d y=%3d v=%3d pts=%4d n=%2d fly=%2d foe=%5d'%(i,f,x,y,velocity,score,v('serial'),v('flight'),kind))
        prev=velocity
        step(keys)
    print('state',m.mem('state'),'score',m.mem('score')+65536*m.mem('scorehi'),'frames',m.mem('frames'),'time',i)
    m.cmd('s build/long.rgb d build/long.uknc')
    m.close()
    Path('build/inputs.json').write_text(json.dumps(seq))
if __name__=='__main__':demo(int(sys.argv[1]) if len(sys.argv)>1 else 1600,int(sys.argv[2]) if len(sys.argv)>2 else 40)
