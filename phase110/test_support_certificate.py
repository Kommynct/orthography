import json
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
from scipy.spatial.distance import cdist
from support_certificate import Support,linear,interval,domain,enclosure,compare
from support_certificate_fixtures import graph,families
from path_registration import transform_points

DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110'


def exact_point_distance(x,g):
    p=g['points'];e=g['edges'];v=float('inf')*np.ones(len(x))
    if len(e):
        a,b=p[e[:,0]],p[e[:,1]];d=b-a;den=np.sum(d*d,axis=1);w=x[:,None,:]-a
        t=np.divide(np.sum(w*d,axis=2),den,out=np.zeros(w.shape[:2]),where=den>0);t=np.clip(t,0,1)
        v=np.linalg.norm(w-t[:,:,None]*d,axis=2).min(1)
    return np.minimum(v,cdist(x,p).min(1))


def dense(g,n=101):
    x=g['points'];e=g['edges'];t=np.linspace(0.,1.,n);return np.vstack((x,(x[e[:,0],None,:]*(1-t[None,:,None])+x[e[:,1],None,:]*t[None,:,None]).reshape(-1,2)))


def known():
    a=graph([[0,0],[1,0]],[[0,1]]);b=graph([[0,0],[.5,0],[.5,.5]],[[0,1],[1,2]]);c=graph([[0,0],[1,0],[1,1],[0,1]],[[0,1],[1,2],[2,3],[3,0]]);d=graph([[0,0],[1,0],[1,1],[0,1]],[]);p=graph([[0,0]],[]);q=graph([[0,0],[1,0]],[])
    cases=[('exact_line',a,a,'witness'),('right_angle',a,b,'absent'),('cycle',c,c,'witness'),('cycle_vs_points',c,d,'absent'),('point_vs_points',p,q,'absent'),('line_vs_points',a,q,'absent'),('coincident_crossings',graph([[-.5,0],[.5,0],[0,-.5],[0,.5]],[[0,1],[2,3]]),graph([[-.5,0],[.5,0],[0,-.5],[0,.5],[0,0]],[[0,4],[1,4],[2,4],[3,4]]),'witness')]
    out=[]
    for name,g,h,expected in cases:
        z=compare(Support(g),Support(h),.05,[[1,0,0,1,0,0]],max_boxes=16000);assert z['status']==expected,(name,z);out.append({'case':name,'result':z})
    return out


def oracle(seed):
    rng=np.random.default_rng(seed);rows=[]
    for i in range(40):
        p=rng.normal(size=(5,2));q=rng.normal(size=(5,2));p-=p.mean(0);q-=q.mean(0);p/=np.linalg.norm(p,axis=1).max();q/=np.linalg.norm(q,axis=1).max();g=graph(p,[[0,1],[1,2],[3,4]]);h=graph(q,[[0,1],[1,2],[2,3]]);a,b=Support(g),Support(h);f=rng.choice([-1,1]);theta=rng.uniform(-np.pi,np.pi);s=rng.uniform(.7,1.3);t=rng.uniform(-.1,.1,2);m=linear(theta,s,f);lo,hi=interval(a,b,m,t);ga=graph(a.points,g['edges']);gb=graph(b.points@m.T+t,h['edges']);v=max(float(exact_point_distance(dense(ga,301),gb).max()),float(exact_point_distance(dense(gb,301),ga).max()));rad=max(np.linalg.norm(ga['points'][ga['edges'][:,0]]-ga['points'][ga['edges'][:,1]],axis=1).max(),np.linalg.norm(gb['points'][gb['edges'][:,0]]-gb['points'][gb['edges'][:,1]],axis=1).max())/600;assert lo<=v+rad+1e-9 and v<=hi+1e-9,(lo,v,hi)
        # A known exact feasible transform must survive its parameter box.
        h2=graph(g['points']@m.T+t,g['edges']);b2=Support(h2);im=np.linalg.inv(m);scale=1/s;ang=np.arctan2(im[1,0],im[0,0]);tr=im@b2.center-im@t-a.center;vv=np.r_[ang,scale,tr];half=np.array([.08,.04,.07,.07]);box=np.column_stack((vv-half,vv+half));z=enclosure(a,b2,box,f,.025);assert z is not None and z[1]<=z[3]+1e-9 and np.all(z[0][:,0]<=vv+1e-9) and np.all(z[0][:,1]>=vv-1e-9),(i,z,vv)
        rows.append({'seed':seed,'case':i,'lower':lo,'dense_sample':v,'upper':hi,'exact_transform_retained':True})
    return rows


def run(f):
    a=Support(f['a']);rows=[]
    for rel in ('near','distinct'):
        b=Support(f[rel]);z=compare(a,b,.05,[f['inverse']],max_boxes=12000);rows.append({'id':f['id'],'relation':rel,'result':z})
        assert z['status']==('witness' if rel=='near' else 'absent'),(f['id'],rel,z)
    return rows


def main():
    a=known();print('analytic',[(x['case'],x['result']['status'],x['result']['boxes']) for x in a],flush=True);b=oracle(110271)+oracle(110281);print('enclosure oracles',len(b),flush=True);out=[]
    with ProcessPoolExecutor(max_workers=4) as p:
        for v in p.map(run,[f for s in (110251,110261) for f in families(s)]):out.extend(v)
    print('held-out relations',len(out),'max boxes',max(z['result']['boxes'] for z in out),flush=True);(DEST/'support_certificate_oracles.json').write_text(json.dumps({'analytic':a,'enclosure':b,'families':out},indent=2,allow_nan=False,default=lambda x:x.item())+'\n')

if __name__=='__main__':main()
