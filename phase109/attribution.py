"""Native ink-attributed component and medial-chain correspondence.
Experimental motif recurrence evidence, separate from optical identification.
All native ink belongs to exactly one part; no duplicated match mass.
"""
import sys,json,itertools,time
from pathlib import Path
import numpy as np
import shapely as S
from shapely import affinity as A
from shapely.ops import unary_union
from scipy.optimize import linear_sum_assignment
from scipy.ndimage import affine_transform
ROOT=Path(__file__).resolve().parents[1]
for p in ('phase107','phase108'):
    sys.path.insert(0,str(ROOT/p))
from native_graph import graph
from outline_controls import CH,NAMES,load_font,exported
from coherent import canonical,apply

N=28;Y,X=np.mgrid[:N,:N];X=(X-(N-1)/2)*.065;Y=(Y-(N-1)/2)*.065
TRANS=[(a,s,r) for a in np.arange(16)*np.pi/8 for s in (.85,1.,1.18) for r in (1,-1)]
PAIRS=list(itertools.combinations(range(36),2));I,J=np.array(PAIRS).T

def parts(p):return list(p.geoms) if p.geom_type=='MultiPolygon' else [p]

def chains(p,g):
    adj=[list(g.indices[g.indptr[i]:g.indptr[i+1]]) for i in range(len(p))];used=set();out=[]
    def walk(a,b):
        q=[a,b];used.add(tuple(sorted((a,b))))
        while len(adj[q[-1]])==2 and q[-1]!=q[0]:
            n=next(k for k in adj[q[-1]] if k!=q[-2]);e=tuple(sorted((q[-1],n)))
            if e in used:break
            used.add(e);q.append(n)
        return q
    for a in range(len(p)):
        if len(adj[a])==2:continue
        for b in adj[a]:
            if tuple(sorted((a,b))) not in used:out.append(walk(a,b))
    for a in range(len(p)):
        for b in adj[a]:
            if tuple(sorted((a,b))) not in used:out.append(walk(a,b))
    assert 2*len(used)==g.nnz
    return out

def split_component(shape,spacing=.35):
    p,g,_=graph(shape,spacing);p=p+np.array(shape.bounds).reshape(2,2).mean(0);paths=chains(p,g)
    if not paths:return [shape],np.zeros((1,1),bool),{'fallback_region':True,'chains':0,'area_error':0.,'overlap_error':0.}
    sites=[];owners=[]
    for i,ids in enumerate(paths):
        line=S.LineString(p[ids]);n=max(1,int(np.ceil(line.length/spacing)));pts=S.get_coordinates(S.line_interpolate_point(line,(np.arange(n)+.5)*line.length/n));sites.extend(pts.tolist());owners.extend([i]*n)
    pts=np.round(np.asarray(sites),10);_,ix=np.unique(pts,axis=0,return_index=True);ix.sort();pts=pts[ix];owner=np.array(owners)[ix]
    if len(pts)<2:return [shape],np.zeros((1,1),bool),{'fallback_region':True,'chains':len(paths),'area_error':0.,'overlap_error':0.}
    vor=S.voronoi_polygons(S.MultiPoint(pts),extend_to=shape.envelope,ordered=True)
    assert len(vor.geoms)==len(pts)
    clipped=S.intersection(np.array(list(vor.geoms),dtype=object),shape)
    q=[];ids=[]
    for i in range(len(paths)):
        r=unary_union(clipped[owner==i]);
        if r.area>1e-10:q.append(r);ids.append(i)
    # A geometric partition must account for the full original region; no
    # missing tiny cells can be counted as proof of distinction.
    total=sum(x.area for x in q);union=unary_union(q);err=abs(union.area-shape.area);over=max(0.,total-union.area)
    if err>1e-7*max(1.,shape.area) or over>1e-7*max(1.,shape.area):raise ValueError('ink partition mismatch')
    adj=np.zeros((len(q),len(q)),bool)
    for a,b in itertools.combinations(range(len(q)),2):
        x,y=paths[ids[a]],paths[ids[b]];adj[a,b]=adj[b,a]=bool(set((x[0],x[-1]))&set((y[0],y[-1])))
    return q,adj,{'fallback_region':False,'chains':len(paths),'area_error':err,'overlap_error':over}

def partition(shape):
    atoms=[];comp=[];blocks=[];info=[]
    for i,s in enumerate(parts(shape)):
        q,a,v=split_component(s);atoms+=q;comp.extend([i]*len(q));blocks.append(a);info.append(v)
    adj=np.zeros((len(atoms),len(atoms)),bool);i=0
    for a in blocks:adj[i:i+len(a),i:i+len(a)]=a;i+=len(a)
    m=np.array([q.area for q in atoms])/shape.area;assert abs(m.sum()-1)<1e-7
    return atoms,m,adj,np.asarray(comp),info

def masks(shapes):
    base=[];v=[]
    for shape in shapes:
        s,_=canonical(shape);a=np.zeros((N,N),np.float32)
        for dx,dy in ((-.22,-.22),(.22,.22),(-.22,.22),(.22,-.22)):
            a+=S.contains_xy(s,X+dx*.065,Y+dy*.065)
        a/=4;base.append(a)
        z=[]
        for theta,scale,ref in TRANS:
            c,d=np.cos(theta)/scale,np.sin(theta)/scale;matrix=np.array([[c,-d],[ref*d,ref*c]]);center=np.array([(N-1)/2]*2);z.append(affine_transform(a,matrix,offset=center-matrix@center,order=1,mode='constant',prefilter=False))
        v.append(z)
    return np.stack(base).reshape(len(shapes),-1),np.asarray(v,dtype=np.float32).reshape(len(shapes),len(TRANS),-1)

def similarities(shapes):
    a,b=masks(shapes);n=len(a);score=np.zeros((n,n),np.float32);a2=(a*a).sum(1);b2=(b*b).sum(2)
    for i in range(0,n,24):
        d=(a[i:i+24]@b.reshape(-1,a.shape[-1]).T).reshape(-1,n,len(TRANS));s=2*d/np.maximum(a2[i:i+24,None,None]+b2[None],1e-9);score[i:i+24]=s.max(2)
    return np.maximum(score,score.T).clip(0,1)

def match(sim,ma,mb,aa,ab,ca,cb):
    weight=np.minimum(ma[:,None],mb[None]);i,j=linear_sum_assignment(sim*weight,maximize=True);m=weight[i,j];s=sim[i,j];coverage=float(m.sum());shared=float(np.sum(m*s))
    # One-to-one match: a dot cannot explain two distinct atoms. Shape-only
    # local match is intentionally independent of layout; do not conflate it
    # with coherent attachment or reading-confusion evidence.
    pair_weight=m[:,None]*m[None,:];a,b=aa[np.ix_(i,i)],ab[np.ix_(j,j)];union=(a|b);den=float((pair_weight*union).sum());adj=float((pair_weight*(a&b)).sum()/den) if den>0 else None
    a=(ca[i,None]==ca[i][None,:]);b=(cb[j,None]==cb[j][None,:]);np.fill_diagonal(a,False);np.fill_diagonal(b,False);den=float((pair_weight*(a|b)).sum());co=float((pair_weight*(a&b)).sum()/den) if den>0 else None
    return {'shared':shared,'coverage':coverage,'matched_shape':shared/coverage if coverage else None,'attachment_agreement':adj,'component_relation_agreement':co,'dominant':float((sim*np.sqrt(weight)).max()),'assignment':list(zip(i.tolist(),j.tolist(),m.tolist(),s.tolist()))}

def canonical_parts(shape,atoms):
    _,d=canonical(shape);c=shape.centroid
    return [A.scale(A.translate(q,-c.x,-c.y),1/d,1/d,origin=(0,0)) for q in atoms]

def score_bank(shapes,transforms):
    # Complete component-level and attributed medial-part matrices.
    pa=[partition(s) for s in shapes];pc=[(parts(s),np.array([q.area/s.area for q in parts(s)]),np.zeros((len(parts(s)),len(parts(s))),bool),np.arange(len(parts(s)))) for s in shapes]
    out={};witness={};meta={'atoms':[len(p[0]) for p in pa],'components':[len(p[0]) for p in pc],'max_partition_error':max(q['area_error'] for p in pa for q in p[4]),'max_partition_overlap':max(q['overlap_error'] for p in pa for q in p[4]),'fallback_regions':sum(q['fallback_region'] for p in pa for q in p[4])}
    for name,bank in [('component',pc),('medial',pa)]:
        allsh=[q for p in bank for q in p[0]];ix=np.r_[0,np.cumsum([len(p[0]) for p in bank])];sim=similarities(allsh);mat=np.full((5,36,36),np.nan);ws={}
        for i,j in PAIRS:
            a,b=bank[i],bank[j];s=sim[ix[i]:ix[i+1],ix[j]:ix[j+1]];e=match(s,a[1],b[1],a[2],b[2],a[3],b[3]);vals=[e[k] for k in ('shared','coverage','attachment_agreement','component_relation_agreement','dominant')];mat[:,i,j]=mat[:,j,i]=[np.nan if z is None else z for z in vals];ws[CH[i]+CH[j]]=e
        out[name]=mat;witness[name]=ws
    # Evaluate the mass attribution under the SAME whole-outline transform.
    # Independent local matches above are not used to compute this evidence.
    co=[canonical_parts(s,p[0]) for s,p in zip(shapes,pa)];mat=np.full((3,36,36),np.nan)
    for i,j in PAIRS:
        if not np.isfinite(transforms[i,j]).all():continue
        a=co[i];b=[apply(q,transforms[i,j]) for q in co[j]];over=np.array([[p.intersection(q).area for q in b] for p in a]);den=max(sum(p.area for p in a),sum(q.area for q in b));s=over/den;ii,jj=linear_sum_assignment(s,maximize=True);m=s[ii,jj];adj1=pa[i][2][np.ix_(ii,ii)];adj2=pa[j][2][np.ix_(jj,jj)];w=m[:,None]*m[None];ad=(w*(adj1|adj2)).sum();v=[float(s.sum()),float(m.sum()),float((w*(adj1&adj2)).sum()/ad) if ad>0 else np.nan];mat[:,i,j]=mat[:,j,i]=v
    out['coherent_medial']=mat
    return out,meta,witness

def tests():
    # Repeated components with different arrangement remain motif evidence.
    disk=S.Point(0,0).buffer(1);bar=S.box(-1,-.45,1,.45);a=unary_union([disk,A.translate(bar,4,0)]);b=unary_union([disk,A.translate(bar,0,4)]);c=unary_union([disk,A.translate(disk,4,0)])
    banks=[parts(x) for x in (a,b,c)];sh=[x for p in banks for x in p];s=similarities(sh);ma=[np.array([q.area/x.area for q in p]) for p,x in zip(banks,(a,b,c))];adj=np.zeros((2,2),bool);e=match(s[:2,2:4],ma[0],ma[1],adj,adj,np.arange(2),np.arange(2));assert e['shared']>.97
    e2=match(np.ones((1,2)),np.array([1.]),np.array([.5,.5]),np.zeros((1,1),bool),adj,np.array([0]),np.arange(2));assert e2['shared']==.5
    fixture=unary_union([S.LineString([(0,0),(0,5),(3,5)]).buffer(.7),S.LineString([(0,3),(-3,3)]).buffer(.7)]);ring=S.Point(0,0).buffer(4).difference(S.Point(0,0).buffer(2));ring=unary_union([ring,S.box(3,-.4,7,.4)]);rows=[]
    for x in (fixture,ring,a,c):
        q,m,ad,co,info=partition(x);assert abs(m.sum()-1)<1e-7;rows.append({'atoms':len(q),'mass_error':abs(m.sum()-1),'max_overlap':max(z['overlap_error'] for z in info)})
    return {'rearranged_component_match':e['shared'],'one_to_two_mass_limit':e2['shared'],'partitions':rows}

BANKS={'93':'phase93/93005_vector/alphabet92.json','94':'phase94/94008/alphabet94.json','95':'phase95/95005/alphabet94.json','99':'phase97/99001/alphabet94.json','109002':'phase109/109002/alphabet109.json','109003':'phase109/109003/alphabet109.json'}
def main():
    dest=Path(__file__).parent/'attribution';dest.mkdir(exist_ok=True);test=tests();(dest/'tests.json').write_text(json.dumps(test,indent=2));print(test,flush=True);names=[*NAMES,*BANKS];out={}
    for name in names:
        t=time.monotonic();key=name.replace(' ','_');path=dest/(key+'.npz')
        if path.exists():continue
        if name.startswith('109'):
            from audit import native_shapes
            shapes=native_shapes(json.loads((ROOT/BANKS[name]).read_text()));trans=np.load(ROOT/'phase109'/name/'whole.npz')['transforms']
        else:shapes=load_font(name)[0] if name in NAMES else exported(ROOT/BANKS[name]);trans=np.load(ROOT/'phase108'/('whole_'+key+'.npz'))['transforms']
        score,meta,witness=score_bank(shapes,trans);np.savez_compressed(path,**score);(dest/(key+'_meta.json')).write_text(json.dumps(meta,indent=2));(dest/(key+'_witness.json')).write_text(json.dumps(witness));print(name,'atoms',sum(meta['atoms']),'seconds',round(time.monotonic()-t,2),flush=True)
    for name in names:
        key=name.replace(' ','_');z=np.load(dest/(key+'.npz'));r={}
        for channel in ('component','medial','coherent_medial'):
            control=np.concatenate([np.load(dest/(f.replace(' ','_')+'.npz'))[channel][0,I,J] for f in NAMES if f!=name]);cap=float(np.quantile(control,.9));v=z[channel][0,I,J];order=np.argsort(-v);r[channel]={'cap':cap,'flags':int((v>=cap).sum()),'median':float(np.median(v)),'worst':[(CH[I[k]]+CH[J[k]],float(v[k])) for k in order[:10]]}
        r['meta']=json.loads((dest/(key+'_meta.json')).read_text());out[name]=r
    (dest/'summary.json').write_text(json.dumps(out,indent=2));print('complete',flush=True)
if __name__=='__main__':main()
