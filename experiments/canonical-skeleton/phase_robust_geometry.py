"""Phase228: actual independent-phase structural responses inside selection.

Use unchanged native raster, optical extraction, and bidirectional fine
transform grid. Cache only exactly identical point arrays within a channel.
"""
from itertools import product
import numpy as np
from scipy.spatial import cKDTree
import shapely as S
from PIL import Image, ImageDraw

import coherent_free_geometry as m
import affine_joint_selection as h

q=h.q
a=q.a
v=q.v
PHASES=((0.,0.),(.05,0.),(-.05,0.),(0.,.05),(0.,-.05))
AUDIT_PHASES=PHASES+((.05,.05),(.05,-.05),(-.05,.05),(-.05,-.05))

def phase_descriptions(option,phases=PHASES):
    d=option["d"];s=option["s"]
    result=[d]
    for phase in phases[1:]:
        shifted=q.translated(s,np.asarray(phase))
        result.append(q.visible_description(shifted.region(v.FINE_TOL)))
    return result

def topology_profile(desc):
    expected=desc[0]["quality"]["vector_topology"]
    rows=[{name:z["topology"] for name,z in d["quality"]["axes"].items()} for d in desc]
    return {"rows":rows,"mismatches":sum(t!=expected for row in rows for t in row.values()),
            "tested":sum(len(row) for row in rows)}

def materialize(s,i,j,op):
    z=m.materialize(s,i,j,op)
    if z["d"] is not None:
        try:
            z["phases"]=phase_descriptions(z)
            z["record"]["phase_topology"]=topology_profile(z["phases"])
        except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
            z["record"].update(decision="phase_extraction_reject",phase_error=str(exc))
    return z

def directional_scores(points, *, ties=None, public=None, transforms=None):
    """Retain float64 through filtering, reduction, winner selection and phase storage."""
    # When measuring hidden endpoints, construct the public block first.
    # Neither its order nor its reduction shape can depend on the other points.
    unique=[];index={};lookup=np.empty(len(points),dtype=int)
    if public is None:
        public = np.ones(len(points),bool)
    public = np.asarray(public)
    if public.shape!=(len(points),) or public.dtype!=bool or not public.any():
        raise ValueError("invalid public partition")
    order = np.concatenate((np.flatnonzero(public),np.flatnonzero(~public)))
    for h in order:
        p = points[h]
        key=np.ascontiguousarray(p,dtype=np.float64).tobytes()
        if key not in index:
            index[key]=len(unique);unique.append(p)
        lookup[h]=index[key]
    first = int(lookup[public].max())+1
    refs = [np.stack([a.old.point_vectors(p,[a.ID],dtype=np.float64)[0] for p in block])
            for block in (unique[:first],unique[first:]) if block]
    n=len(unique)
    scores=np.empty((n,n),np.float64);winner=np.empty((n,n),np.int32)
    for j,p in enumerate(unique):
        z=a.old.point_vectors(p,a.old.FINE if transforms is None else transforms,dtype=np.float64)
        sim=refs[0]@z.T
        if len(refs)>1:
            sim=np.vstack((sim,refs[1]@z.T))
        scores[:,j]=sim.max(1)
        winner[:,j]=sim.argmax(1)
        if ties is not None:
            # Target by source. Keep the first argmax even on numerical ties.
            gap = scores[:,j,None]-sim
            ties.append(np.stack(((gap==0).sum(1),(gap<=1e-12).sum(1)),axis=-1))
    return scores,winner,np.asarray(lookup),n

def keys_for(options):
    return [(i,j,u,w) for i,j in q.PAIRS for u in range(len(options[i])) for w in range(len(options[j]))]

def phase_tables(options,phases=PHASES,*,score_fn=None,matched=(),within=False):
    """Each local pair, every independent phase combination, both directions.

    The tensor retains each exact measured pair response. Worst witnesses
    retain source and target phase independently, not a common group shift.
    """
    if within:
        if matched or len({len(block) for block in options})!=1:
            raise ValueError("within-group alignment")
        keys=[(i,j,h,h) for i,j in q.PAIRS for h in range(len(options[i]))]
    else:
        keys=keys_for(options)+list(matched)
    count=len(phases)
    nominal={k:[] for k in keys};robust={k:[] for k in keys}
    tensor=np.empty((len(keys),len(q.VISIBLE),count,count),np.float64)
    unique_counts={}
    for name in a.CHANNELS:
        entries=[];points=[]
        for i,block in enumerate(options):
            for j,z in enumerate(block):
                if len(z["phases"])!=count:raise ValueError("incomplete phase description")
                ds=z["phases"][:1] if name=="axis" else z["phases"]
                for k,d in enumerate(ds):
                    if name not in d["points"]:
                        if name=="axis":continue
                        raise ValueError("missing visible channel")
                    entries.append((i,j,k));points.append(d["points"][name])
        if not points:continue
        score,winner,lookup,nu=(directional_scores(points) if score_fn is None else score_fn(name,points))
        ids={entry:int(k) for entry,k in zip(entries,lookup)}
        unique_counts[name]={"descriptions":len(entries),"unique":nu}
        for ix,key in enumerate(keys):
            i,j,u,w=key
            if name=="axis" and ((i,u,0) not in ids or (j,w,0) not in ids):continue
            n=1 if name=="axis" else count
            x=np.asarray([ids[i,u,k] for k in range(n)])
            y=np.asarray([ids[j,w,k] for k in range(n)])
            forward=score[x[:,None],y[None,:]]
            backward=score[y[None,:],x[:,None]]
            sim=np.maximum(forward,backward)
            def row(ik,jk):
                first=forward[ik,jk]>=backward[ik,jk]
                t,s=(x[ik],y[jk]) if first else (y[jk],x[ik])
                return {"channel":name,"pair":[i,j],"similarity":float(sim[ik,jk]),
                        "target":i if first else j,"source":j if first else i,
                        "transform":int(winner[t,s]),
                        "target_phase":ik if first else jk,
                        "source_phase":jk if first else ik}
            nominal[key].append(row(0,0))
            if name!="axis":
                tensor[ix,q.VISIBLE.index(name)]=sim
                pi,pj=np.unravel_index(sim.argmax(),sim.shape)
                z=row(int(pi),int(pj))
                excess=np.maximum(sim.astype(float)-q.sr.LIMIT,0.)
                z.update(comparisons=n*n,flags=int(np.count_nonzero(excess)),
                         same_phase_flags=int(np.count_nonzero(np.diag(excess))),
                         excess_sum=float(excess.sum()))
                robust[key].append(z)
    for key in keys:
        if {z["channel"] for z in robust[key]}!=set(q.VISIBLE):
            raise ValueError("incomplete independent-phase response")
    return nominal,robust,tensor,keys,unique_counts

def phase_rank(rows):
    return (max(max(0.,z["similarity"]-q.sr.LIMIT) for z in rows),
            sum(z["flags"] for z in rows),sum(z["excess_sum"] for z in rows),
            max(z["similarity"] for z in rows))

def group_rank(rows,phase_rows,records):
    base=m.rank(rows,records)
    topo=[z["phase_topology"]["mismatches"] for z in records]
    pr=phase_rank(phase_rows)
    return (*base[:2],max(topo),sum(topo),pr[0],pr[1],*base[2:],pr[2],pr[3])

def ranked_choices(options,nominal,robust,baseline,base_rows,base_robust):
    old=None if baseline is None else group_rank(base_rows,base_robust,[z["record"] for z in baseline])
    old_nom=None if baseline is None else m.rank(base_rows,[z["record"] for z in baseline])
    result=[]
    for choice in product(*(range(len(block)) for block in options)):
        if old is not None and not any(choice):continue
        rr=q.group_rows(nominal,choice);pr=q.group_rows(robust,choice)
        records=[options[i][j]["record"] for i,j in enumerate(choice)]
        rank=group_rank(rr,pr,records)
        if old is not None:
            if rank>=old:continue
            b=m.rank(rr,records)
            if old[2]==0 and rank[2]>0:continue
            if old[4]==0 and rank[4]>0:continue
            if old_nom[2]==0 and b[2]>0:continue
            if old_nom[4]==old_nom[5]==0 and (b[4]>0 or b[5]>0):continue
            if old_nom[7]==0 and old_nom[4]==0 and (b[7]>0 or b[4]>0):continue
        result.append((rank,choice))
    return sorted(result)

def robust_conflicts(i,group,rows):
    if group is None:return []
    trees=[]
    for name in q.VISIBLE:
        incident=[r for r in rows if i in r["pair"] and r["channel"]==name]
        r=max(incident,key=lambda z:z["similarity"])
        target,source=r["target"],r["source"]
        tp,sp=r["target_phase"],r["source_phase"]
        ds=[z["d"] for z in group]
        ds[target]=group[target]["phases"][tp];ds[source]=group[source]["phases"][sp]
        M,t=q.ic.skeleton_witness(ds,r)
        if i==target:
            points=ds[source]["physical"][name][0]@M.T+t-np.asarray(PHASES[tp])
        else:
            points=(ds[target]["physical"][name][0]-t)@np.linalg.inv(M).T-np.asarray(PHASES[sp])
        trees.append(cKDTree(points))
    return trees

def summary(group,rows,w,phase_rows,scores):
    z=m.group_summary(group,rows,w)
    records=[x["record"] for x in group]
    z["phase227_rank"]=z["rank"]
    z["rank"]=group_rank(rows,phase_rows,records)
    z["phase_topology"]=[r["phase_topology"] for r in records]
    z["independent_phase"]=phase_summary(phase_rows,scores,PHASES)
    z["robust_visible_pass"]=z["independent_phase"]["flags"]==0 and not any(r["mismatches"] for r in z["phase_topology"])
    z["structurally_feasible_at_measured_phases"]=z["structurally_feasible"] and z["robust_visible_pass"]
    return z

def phase_summary(rows,scores,phases):
    # Scores shape pair x visible-channel x phase x phase.
    rank=phase_rank(rows)
    return {"phases":phases,"channels":q.VISIBLE,"pairs":q.PAIRS,
            "tested":sum(z["comparisons"] for z in rows),
            "flags":rank[1],"worst":rank[3],"excess_sum":rank[2],
            "same_phase_flags":sum(z["same_phase_flags"] for z in rows),
            "rows":rows,"scores":scores.tolist()}

def group_scores(tensor,keys,choice):
    lookup={key:k for k,key in enumerate(keys)}
    return tensor[[lookup[i,j,choice[i],choice[j]] for i,j in q.PAIRS]]

def phase_charts(group,out,name,phases):
    n=len(phases);tile=76
    for view in ("filled","raw","minimized"):
        cols=q.N if view=="filled" else q.N*len(q.sr.SIZES)
        image=Image.new("L",(cols*tile+100,n*(tile+12)+26),255)
        draw=ImageDraw.Draw(image);draw.text((6,5),name+" "+view,fill=0)
        for k,phase in enumerate(phases):
            y=26+k*(tile+12);draw.text((6,y+8),str(phase),fill=0)
            for i,z in enumerate(group):
                d=z["phases"][k]
                if view=="filled":
                    im=Image.fromarray(np.uint8(np.rint(255*(1-d["ink"])))).resize((64,64))
                    image.paste(im,(100+i*tile,y))
                else:
                    for j,_ in enumerate(q.sr.SIZES):
                        mask=d["stages"][j][0 if view=="raw" else 1]
                        im=Image.fromarray(np.uint8(255-255*mask))
                        image.paste(im,(100+(i*len(q.sr.SIZES)+j)*tile,y))
        image.save(out/f"{name}-{view}.png")
