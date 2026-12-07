"""Full-count provisional direct-region development, not production acceptance."""
from pathlib import Path
import sys,json,argparse,itertools,time
import numpy as np
import shapely as S
from shapely.geometry import Polygon,Point
from shapely.affinity import scale as affine_scale
from scipy.stats import qmc
from direct import Direct
from freepatch import patch_options
from medial import parts

A='abcdefghijklmnopqrstuvwxyz0123456789'

def free_region(u,w):
    # Independent boundary knots in a continuous numerical patch. The patch
    # can be added, cut or refined, not a prescribed glyph type.
    x=np.array([.9+(w-1.8)*u[0],1.4+21.2*u[1]])
    n=3+int(7*u[2]);a=(np.arange(n)+.72*u[3:3+n])*2*np.pi/n+2*np.pi*u[13]
    radius=(2.+4.1*u[14])*(.55+.85*u[3:3+n]);p=x+np.column_stack((np.cos(a)*radius*(.55+u[15]),np.sin(a)*radius*(.7+1.0*u[16])))
    return Polygon(p)

def birth_vector(d,phase):
    # The full 36-block is generated as one finite direction from empty.
    # No individually accepted shapes or stored glyph bank.
    gen=qmc.Halton(48,scramble=True,seed=135310+phase);gs=[]
    for u in gen.random(d.n):
        l,t,r,b=d.domain.bounds
        p=np.array([l+(r-l)*(.1+.8*u[0]),t+(b-t)*(.1+.8*u[1])]);q=np.array([l+(r-l)*(.1+.8*u[2]),t+(b-t)*(.1+.8*u[3])])
        # Wider arbitrary support is an alternative to a sweep; free region
        # operations can introduce any number of subsequent boundary knots.
        g=d.sweep(p,q,None,1.05+2.35*u[4],1.05+2.35*u[5],(u[6]-.5)*1.35) if u[7]<.62 else free_region(u[8:25],d.c.w)
        h=free_region(u[25:42],d.c.w)
        if u[42]<.55:
            if u[43]<.5:g=g.union(h)
            else:
                k=g.difference(h)
                if not k.is_empty and k.area>2:g=k
        # Different finite directions may include an independently positioned
        # local cut in a surviving medial support region.
        g=d.clip(g)
        if g.is_empty or not g.is_valid:return None
        if u[44]<.42:
            a=g.representative_point();r0=np.sqrt(g.area/np.pi)*(.18+.30*u[45]);cut=Point(a.x+(u[46]-.5)*r0,a.y+(u[47]-.5)*r0).buffer(r0,quad_segs=16)
            h=d.clip(g.difference(cut));g=h if not h.is_empty and h.area>2 and h.is_valid else g
        if g.is_empty or not g.is_valid or g.area<2:return None
        gs.append(g)
    return gs

def digit_key(z,labels):
    ix=np.array(labels[26:]);m=z['m'];p=np.minimum(m[1][np.ix_(ix,ix)],m[3][np.ix_(ix,ix)]);n=m[2][np.ix_(ix,ix)];e=z['pairs'][np.ix_(ix,ix)];return (float(p.min()),float(n.min()),float(e.min()),*np.sort(p.min(1)))

def mapping(z,labels):
    labels=list(labels);base=digit_key(z,labels)
    for _ in range(3):
        best=(base,labels)
        for a,b in itertools.product(range(26),range(26,36)):
            q=labels.copy();q[a],q[b]=q[b],q[a];k=digit_key(z,q)
            if k>best[0]:best=(k,q)
        if best[0]<=base:break
        base,labels=best
    return labels

def metric(z,mode):
    if mode=='physical':return tuple(z['ph'])+tuple(z['nn'])+tuple(z['near'])
    if mode=='native':return tuple(z['nn'])+tuple(z['ph'])+tuple(z['near'])
    return tuple(z['near'])+tuple(z['ph'])+tuple(z['nn'])

def summary(d,z,gs,labels):
    r=d.report(gs);m=z['m'];r['digit']=list(digit_key(z,labels)[:3]);r['blank_native']=float(m[2,:36,36].min());r['blank_group']=float(m[3,:36,36].min());r['wrong_physical']=int((z['ph']<=0).sum());r['wrong_native']=int((z['nn']<=0).sum());return r

def save(path,d,gs,labels,trace):
    tmp=path.with_suffix('.tmp');tmp.write_text(json.dumps({'width':d.c.w,'regions':[S.to_geojson(g) for g in gs],'labels':labels,'trace':trace},indent=2)+'\n');tmp.replace(path)

def birth(out,width,phase):
    d=Direct(36,width);g=birth_vector(d,phase)
    if g is None:
        (out/f'birth_{width}_{phase}_invalid.json').write_text(json.dumps({'width':width,'phase':phase,'invalid':True}));print('invalid birth',width,phase,flush=True);return
    z=d.state(g);labels=mapping(z,list(range(36)));r=summary(d,z,g,labels);r['phase']=phase;r['provisional']=bool(min(z['guards'])<=0);save(out/f'birth_{width}_{phase}.json',d,g,labels,[{'birth':r}]);print('birth',width,phase,r['guards'],r['eq'],r['wrong_physical'],r['wrong_native'],r['digit'],flush=True)

def load(path):
    a=json.loads(path.read_text());d=Direct(36,a['width']);g=[S.from_geojson(x) for x in a['regions']];return d,g,a['labels'],a['trace']

def choose(out):
    best=None
    for p in sorted(out.glob('birth_*_*.json')):
        if p.name.endswith('_invalid.json'):continue
        j=json.loads(p.read_text());r=j['trace'][0]['birth'];k=(int(r['blank_native']>0 and r['blank_group']>0),r['guards'][0],r['guards'][1],r['eq'])
        if best is None or k>best[0]:best=(k,p,j)
    if best is None:raise ValueError('no complete provisional block')
    (out/'design.json').write_text(json.dumps(best[2],indent=2)+'\n');print('selected',best[1],best[0],flush=True)

def restore(out,count=8):
    path=out/'design.json';d,g,labels,trace=load(path);step=len(trace)-1;d.rng.fast_forward((step+1)*89);z=d.state(g);m=z['m'];base=z['guards'];mode='native' if m[2,:36,36].min()<=0 else 'physical' if base[0]<=0 else 'native' if base[1]<=0 else 'structure';best=(metric(z,mode),g,z,None)
    if mode=='physical':v=np.minimum(m[1,:36],m[3,:36]);i,j=np.unravel_index(v.argmin(),v.shape)
    elif mode=='native':
        v=m[2,:36];i,j=(int(v[:,36].argmin()),36) if v[:,36].min()<=0 else np.unravel_index(v.argmin(),v.shape)
    else:i,j=np.unravel_index(z['pairs'].argmin(),z['pairs'].shape)
    print('restore',step,mode,i,j,base,z['eq'],flush=True)
    active=[int(i)]+([int(j)] if j<36 else []);choices=[];tested=0;screened=0;trials=[]
    for idx in active:
        rival=g[int(j) if idx==i else int(i)] if j<36 else Polygon();other=int(j) if idx==i else int(i)
        opts=d.patches(g[idx],count,rival)+patch_options(d,g[idx],rival,135700+step*43+idx,max(4,count//2));local=[]
        for h in opts:
            try:
                a,aa=d.obs.descriptor(h);b,bb=d.obs.descriptor(rival);forward=d.obs.pair(a,b,aa,bb);back=d.obs.pair(b,a,bb,aa);e=d.eq.distance(h,rival) if not rival.is_empty else 1.
                score=min(forward[1],forward[3],back[1],back[3]) if mode=='physical' else (forward[2] if rival.is_empty else min(forward[2],back[2])) if mode=='native' else e
            except (ValueError,AssertionError,S.GEOSException):continue
            local.append((float(score),h))
        local.sort(key=lambda x:x[0],reverse=True);screened+=len(local)
        if local:choices.append((idx,local[0][1]))
        for score,h in local[:4]:
            q=list(g);q[idx]=h;zz=d.state(q);tested+=1
            # Keep independent non-target family from worsening an existing
            # violation; no surrogate averaging or human threshold.
            good=(zz['guards'][1]>=min(base[1],0)-1e-10 if mode=='physical' else zz['guards'][0]>=min(base[0],0)-1e-10 if mode=='native' else np.all(zz['guards']>=base-1e-10)) and zz['eq']>=z['eq']-1e-10
            k=metric(zz,mode);trials.append({'id':idx,'pair':score,'guards':zz['guards'].tolist(),'eq':zz['eq'],'valid':bool(good)})
            if good and k>best[0]:best=(k,q,zz,idx)
    if len(choices)>1:
        q=list(g)
        for i,h in choices:q[i]=h
        zz=d.state(q);tested+=1;good=(zz['guards'][1]>=min(base[1],0)-1e-10 if mode=='physical' else zz['guards'][0]>=min(base[0],0)-1e-10 if mode=='native' else np.all(zz['guards']>=base-1e-10)) and zz['eq']>=z['eq']-1e-10;k=metric(zz,mode)
        trials.append({'id':'coupled','guards':zz['guards'].tolist(),'eq':zz['eq'],'valid':bool(good)})
        if good and k>best[0]:best=(k,q,zz,[i for i,_ in choices])
    _,g,z,changed=best;labels=mapping(z,labels);r=summary(d,z,g,labels);trace.append({'step':step,'mode':mode,'active':active,'changed':changed,'screened':screened,'tested':tested,'trials':trials,'after':r});save(path,d,g,labels,trace);print('accepted',changed,'physical',r['guards'],'eq',r['eq'],'wrong',r['wrong_physical'],r['wrong_native'],flush=True)

def main():
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('stage',choices=['birth','choose','restore']);p.add_argument('--width',type=int,default=14);p.add_argument('--phase',type=int,default=0);p.add_argument('--count',type=int,default=8);a=p.parse_args();a.out.mkdir(exist_ok=True,parents=True)
    if a.stage=='birth':birth(a.out,a.width,a.phase)
    elif a.stage=='choose':choose(a.out)
    else:restore(a.out,a.count)
if __name__=='__main__':main()
