"""Source-disjoint continuous-support fixtures; not production glyphs."""
import numpy as np


def graph(x,e):return {'points':np.asarray(x,float),'edges':np.asarray(e,int).reshape(-1,2)}


def families(seed):
    rng=np.random.default_rng(seed)
    for i in range(24):
        # A narrow open bent path versus a three-arm attachment or a broad bend.
        # Shape variability is independent of transform, subdivision, perturbation.
        x=np.array([[0.,0.],[.3,rng.uniform(-.05,.05)],[.65,rng.uniform(-.04,.04)],[1.,0.]])
        a=graph(x,[[0,1],[1,2],[2,3]])
        s=rng.uniform(.7,1.3);theta=rng.uniform(-np.pi,np.pi);f=rng.choice([-1,1]);c,d=np.cos(theta)*s,np.sin(theta)*s;m=np.array([[c,-f*d],[d,f*c]]);t=rng.uniform(-.5,.5,2)
        y=x+rng.uniform(-.003,.003,x.shape);p=y@m.T+t;b=graph(p,[[0,1],[1,2],[2,3]])
        q=graph(np.vstack((x,[x[1,0],rng.uniform(.5,.7)])),[[0,1],[1,2],[2,3],[1,4]])
        q['points']=q['points']@m.T+t
        inv=np.linalg.inv(m);w=[*inv.ravel(),*(-inv@t)]
        yield {'id':f'{seed}-{i:02d}','a':a,'near':b,'distinct':q,'inverse':w}
