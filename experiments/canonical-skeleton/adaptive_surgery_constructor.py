"""Phase221: free curved graph surgery and physical placement restoration.

Actual all-channel pair tables select one coordinated transaction.
Fresh joint birth, no historical glyph or support assignment.
"""
from itertools import combinations
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from scipy.optimize import minimize
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw

import measured_topology_constructor as mt
import cohesive_curve_constructor as cc
import implicit_curve_constructor as ic
import joint_axis_restoration as a
import structural_restoration as sr
import constructive_information as c

N=mt.N
D=mt.D
LIMITS=mt.LIMITS
ROUNDS=2
SCALE=np.array([a.ADV/2-2.,9.2])
B=c.bezier(65)

def translate(g,delta):
    nodes=g.nodes.copy();nodes[:,:2]+=delta
    return a.Graph(nodes,g.edges,g.handles.copy())

def distributions(g,d):
    ink=d["ink"];n=len(ink)
    y,x=np.nonzero(ink>0)
    points=np.column_stack((x+.5,y+.5))*24/n
    out=[(points,ink[y,x],LIMITS["peripheral"])]
    points,weights=a.arc_data(g)
    out.append((points,weights,LIMITS["generated_peripheral"][0]))
    for size,stages in zip(sr.SIZES,d["stages"]):
        physical=sr.chain.inverse_frame(ink,size)
        for mask in stages:
            chains,points=sr.sk._chains(mask)
            samples=[];weights=[]
            for ch in chains:
                p=physical(ch)
                if len(p)<2:continue
                samples.extend((p[:-1]+p[1:])*.5)
                weights.extend(np.linalg.norm(np.diff(p,axis=0),axis=1))
            isolated=[p for p in sorted(points) if not sr.sk._neighbors(p,points)]
            if isolated:
                samples.extend(physical(isolated));weights.extend([24/n]*len(isolated))
            if not samples:raise ValueError("empty extracted arc")
            out.append((np.asarray(samples),np.asarray(weights),LIMITS["peripheral"]))
    return out

def placement_ratios(mass,delta):
    values=[]
    for p,w,limit in mass:
        q=sr.center_rows(p+delta,w,a.ADV)
        values.extend((q["peripheral_excess"]/limit,q["centroid_squared"]/.12))
    return np.asarray(values)

def placement(g,d):
    # Rigid translation only. Arc length, radius, span and continuous
    # shape are unchanged. Exact native skeletons must be re-extracted.
    mass=distributions(g,d)
    x0,y0,x1,y1=d["quality"]["bounds"]
    bounds=[(max(-1.5,1.65-x0),min(1.5,22.35-x1)),
            (max(-1.5,1.5-y0),min(1.5,22.5-y1))]
    before=placement_ratios(mass,np.zeros(2))
    if any(lo>hi for lo,hi in bounds):
        return None,{"reason":"no_translation_domain"}
    start=np.array([np.clip(0.,*z) for z in bounds])
    init=np.r_[start,placement_ratios(mass,start).max()]
    def constraint(z):return z[2]-placement_ratios(mass,z[:2])
    res=minimize(lambda z:z[2],init,method="SLSQP",
                 bounds=bounds+[(0.,max(4.,float(init[2])+1.))],
                 constraints={"type":"ineq","fun":constraint},
                 options={"maxiter":45,"ftol":1e-9})
    z=np.asarray(res.x,float)
    after=placement_ratios(mass,z[:2])
    record={"solver_status":int(res.status),"success":bool(res.success),
            "delta":z[:2].tolist(),"before":before.tolist(),"predicted":after.tolist(),
            "max_constraint_error":float(max(0.,-constraint(z).min()))}
    if not np.isfinite(z).all() or constraint(z).min() < -1e-6 or after.max()>=before.max()-1e-7 or np.linalg.norm(z[:2])<1e-6:
        return None,{**record,"reason":"no_verified_placement_gain"}
    return translate(g,z[:2]),{**record,"reason":"translation_proposal"}

class Information:
    def __init__(self,i,ds,rows):
        self.trees={name:[] for name in a.CHANNELS}
        for row in rows:
            if i not in row["pair"]:continue
            target,source=row["target"],row["source"];name=row["channel"]
            M,t=ic.skeleton_witness(ds,row)
            if i==target:p=ds[source]["physical"][name][0]@M.T+t
            else:p=(ds[target]["physical"][name][0]-t)@np.linalg.inv(M).T
            self.trees[name].append(cKDTree(p))
        if any(not z for z in self.trees.values()):raise ValueError("missing actual channel witnesses")
    def novelty(self,p):
        return np.stack([np.mean([1-np.exp(-.5*(tree.query(p)[0]/1.1)**2)
                                  for tree in trees],axis=0)
                         for trees in self.trees.values()])
    def score(self,p,w=None):
        z=self.novelty(p)
        return np.average(z,axis=1,weights=w) if w is not None else z.min(0)

def anchor(g,p):
    _,k=cKDTree(a.dense(g)).query(p)
    return a.attach(g,int(k)//33,(int(k)%33)/32)

def append_curve(g,i,j,controls):
    if i==j:raise ValueError("degenerate junction")
    return a.Graph(g.nodes.copy(),g.edges+((i,j),),
                   np.concatenate((g.handles,a.as_handle(controls)[None])))

def free_curve(g,i,end,info,j=None):
    # Both handles are continuous, not a finite repertoire. Free terminal
    # coordinates when no second attachment is specified.
    start=g.nodes[i,:2];end=np.asarray(end,float)
    own=a.dense(g);tree=cKDTree(own)
    old_p,old_w=a.arc_data(g);old_length=float(old_w.sum())
    old_limit=max(LIMITS["generated_peripheral"][0],
                  sr.center_rows(old_p,old_w,a.ADV)["peripheral_excess"])
    moving=j is None
    base=np.r_[end,np.zeros(4)] if moving else np.zeros(4)
    n=len(base)
    def controls(z):
        target=z[:2] if moving else end
        p=np.asarray(c.line(start,target))
        p[1:3]+=z[int(moving)*2:n].reshape(2,2)
        return p
    def values(z):
        p=controls(z);line=B@p
        w=np.linalg.norm(np.diff(line,axis=0),axis=1)
        mid=(line[1:]+line[:-1])*.5
        L=float(w.sum())
        score=info.score(mid,w) if L>1e-9 else np.zeros(len(a.CHANNELS))
        # Existing axis and new arc must stay physically concentrated.
        # A bounded translation is a placement estimate, not a distinction.
        points=np.concatenate((old_p,mid));weights=np.r_[old_w,w]
        delta=np.clip(12.-np.average(points,axis=0,weights=weights),-1.5,1.5)
        radial=sr.center_rows(points+delta,weights,a.ADV)["peripheral_excess"]
        arc=np.r_[0.,np.cumsum(w)]
        exposed=np.column_stack([np.interp(L*np.array([.25,.5,.75]),arc,line[:,k])
                                 for k in range(2)])
        t=np.linspace(0.,1.,65)
        derivative=np.stack(((1-t)**2,2*t*(1-t),t*t),axis=1)@(3*np.diff(p,axis=0))
        vel=np.linalg.norm(derivative,axis=1)
        unit=derivative/np.maximum(vel[:,None],1e-9)
        turn=np.arccos(np.clip(np.sum(unit[1:]*unit[:-1],axis=1),-1.,1.)).max()
        margins=np.r_[L-3.,min(9.,34.-old_length)-L,
                     tree.query(exposed)[0].max()-cc.CLEAR,
                     (old_limit-radial)*50.,
                     vel.min()/max(vel.mean(),1e-9)-.12,.60-turn]
        return score,margins
    if old_length>31.:return None,{"reason":"no_arc_budget"}
    score,margins=values(base)
    bounds=([(3.,21.),(3.,21.)] if moving else [])+[(-3.,3.)]*4+[(0.,1.)]
    def constraint(z):
        score,margins=values(z[:-1])
        return np.r_[score-z[-1],margins]
    res=minimize(lambda z:-z[-1],np.r_[base,score.min()],method="SLSQP",bounds=bounds,
                 constraints={"type":"ineq","fun":constraint},
                 options={"maxiter":60,"ftol":1e-7})
    z=np.asarray(res.x,float);score,margins=values(z[:-1])
    record={"solver_status":int(res.status),"success":bool(res.success),
            "channel_novelty":score.tolist(),"minimum_margin":float(margins.min()),
            "epigraph_error":float(max(0.,z[-1]-score.min()))}
    if not np.isfinite(z).all() or margins.min() < -1e-5 or z[-1]>score.min()+1e-5:
        return None,{**record,"reason":"continuous_proposal_infeasible"}
    p=controls(z[:-1])
    if moving:
        j=len(g.nodes)
        g=a.Graph(np.vstack((g.nodes,[*p[-1],cc.R])),g.edges,g.handles.copy())
    candidate=append_curve(g,i,j,p)
    return candidate,{**record,"reason":"free_cubic_proposal","controls":p.tolist()}

def extension(g,info):
    own=a.dense(g);tree=cKDTree(own)
    z=np.arange(3.,21.01,.5);x,y=np.meshgrid(z,z);p=np.column_stack((x.ravel(),y.ravel()))
    dist=tree.query(p)[0]
    radial=np.linalg.norm(sr.radial_coordinates(p,a.ADV),axis=1)
    allowed=(dist>=3.1)&(dist<=7.)&(radial<=.88)
    if not allowed.any():return None,{"reason":"no_free_terminal_start"}
    p=p[allowed]
    # A numerical start for continuous optimization, not a shape template.
    score=info.score(p);idx=int(np.argmax(score))
    target=p[idx];h,i=anchor(g,target)
    return free_curve(h,i,target,info)

def bridge(g,info):
    own=a.dense(g)
    sites=own[np.unique(np.r_[np.arange(0,len(own),4),len(own)-1])]
    i,j=np.triu_indices(len(sites),1)
    x,y=sites[i],sites[j]
    dist=np.linalg.norm(x-y,axis=1);mid=(x+y)/2
    clear=cKDTree(own).query(mid)[0]
    allowed=(dist>=3.7)&(dist<=8.5)&(clear>=1.7)
    if not allowed.any():return None,{"reason":"no_free_bridge_start"}
    x,y,mid=x[allowed],y[allowed],mid[allowed]
    k=int(np.argmax(info.score(mid)))
    h,u=anchor(g,x[k]);h,v=anchor(h,y[k])
    if u==v or any(set(e)=={u,v} for e in h.edges) or np.linalg.norm(h.nodes[u,:2]-h.nodes[v,:2])<3.:
        return None,{"reason":"degenerate_bridge_anchors"}
    return free_curve(h,u,h.nodes[v,:2],info,j=v)

def coherent_edges(g):
    adj=[[] for _ in g.nodes]
    for k,(i,j) in enumerate(g.edges):
        adj[i].append((k,j));adj[j].append((k,i))
    seen=set();groups=[]
    def walk(k,j):
        out=[]
        while k not in seen:
            seen.add(k);out.append(k)
            if len(adj[j])!=2:break
            k,j=next((e,v) for e,v in adj[j] if e!=k)
        return tuple(out)
    for i,row in enumerate(adj):
        if len(row)!=2:
            for k,j in row:
                if k not in seen:groups.append(walk(k,j))
    for k,(i,j) in enumerate(g.edges):
        if k not in seen:groups.append(walk(k,j))
    return groups

def remove(g,group):
    keep=[k for k in range(len(g.edges)) if k not in group]
    if not keep:return None
    ids=sorted({i for k in keep for i in g.edges[k]})
    lookup={i:j for j,i in enumerate(ids)}
    h=a.Graph(g.nodes[ids].copy(),tuple(tuple(lookup[i] for i in g.edges[k]) for k in keep),
              g.handles[keep].copy())
    return h if a.connected(h) else None

def prune(g,info):
    curves=list(a.curves(g));best=None
    for group in coherent_edges(g):
        h=remove(g,group)
        if h is None:continue
        _,weights=a.arc_data(h)
        if weights.sum()<8.:continue
        points=np.concatenate([B@curves[k][0] for k in group])
        key=(float(info.score(points).mean()),group)
        if best is None or key<best[0]:best=(key,h)
    if best is None:return None,{"reason":"no_coherent_deletion"}
    return best[1],{"reason":"coherent_deletion","removed_edges":list(best[0][1])}

def galleries(records,stages,out,k):
    mt.gallery(records,out,k)
    cols=8;nr=math.ceil(len(records)/cols)
    axes=Image.new("L",(cols*84,28+nr*88),255);draw=ImageDraw.Draw(axes)
    draw.text((8,6),"Actual local generating axes",fill=0)
    for j,rec in enumerate(records):
        x=j%cols*84;y=28+j//cols*88
        g=rec.get("graph")
        if g is not None:
            g=a.Graph(np.asarray(g["nodes"]),tuple(map(tuple,g["edges"])),np.asarray(g["handles"]))
            for p,_ in a.curves(g):
                draw.line([tuple(z) for z in (B@p)*68/24+[x+4,y]],fill=0,width=1)
        draw.text((x+4,y+70),f'{rec["identity"]}:{rec["number"]}',fill=0)
    axes.save(out/f"local-axes-{k}.png")
    for j,size in enumerate(sr.SIZES):
        for t,kind in enumerate(("raw","minimized")):
            im=Image.new("L",(cols*84,28+nr*88),255);draw=ImageDraw.Draw(im)
            draw.text((8,6),f"Actual local {kind} {size}px",fill=0)
            for l,(rec,stage) in enumerate(zip(records,stages)):
                x=l%cols*84;y=28+l//cols*88
                if stage is not None:im.paste(Image.fromarray(np.uint8(255-255*stage[j][t])),(x+4,y))
                draw.text((x+4,y+70),f'{rec["identity"]}:{rec["number"]}',fill=0)
            im.save(out/f"local-{kind}-{size}-{k}.png")

def local_options(gs,ds,rows,data,out,k):
    options=[];records=[];stages=[];attempts=[]
    for i,(g,d) in enumerate(zip(gs,ds)):
        old={z for j,z in data["geometry_failures"] if i==j}
        block=[{"g":g,"d":d,"bad":old,"record":None}]
        info=Information(i,ds,rows);seen={g.pack().tobytes()+repr(g.edges).encode()}
        def materialize(h,kind,proposal):
            key=h.pack().tobytes()+repr(h.edges).encode()
            if key in seen:return None,None,None
            seen.add(key)
            d0,rec=mt.describe(h)
            rec.update(identity=i,number=1+sum(z["identity"]==i for z in records),
                       operation=kind,proposal=proposal)
            rec["decision"]="extraction_failed" if d0 is None else "physical_reject"
            records.append(rec);stages.append(None if d0 is None else d0["stages"])
            return h,d0,rec
        def offer(h,kind,proposal):
            attempts.append({"identity":i,"operation":kind,"proposal":proposal})
            if h is None:return
            h,d0,rec=materialize(h,kind,proposal)
            if d0 is None:return
            if kind!="placement" and set(rec["geometry_failures"])&{"radial_center","centroid"}:
                p,diagnostic=placement(h,d0)
                attempts.append({"identity":i,"operation":kind+"_placement","proposal":diagnostic})
                if p is not None:
                    pp,dd,rr=materialize(p,kind+"_placement",diagnostic)
                    if dd is not None and set(rr["geometry_failures"])<=set(rec["geometry_failures"]):
                        h,d0,rec=pp,dd,rr
            bad=set(rec["geometry_failures"])
            if bad-old:return
            rec["decision"]="eligible"
            block.append({"g":h,"d":d0,"bad":bad,"record":rec})
        if old&{"radial_center","centroid"}:
            h,q=placement(g,d);offer(h,"placement",q)
        for name,fn in (("extension",extension),("bridge",bridge)):
            h,q=fn(g,info);offer(h,name,q)
        h,q=prune(g,info);offer(h,"deletion",q)
        if h is not None:
            h,z=extension(h,info);offer(h,"reconnection",{"deletion":q,"extension":z})
        options.append(block)
    galleries(records,stages,out,k)
    return options,records,stages,attempts

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    b=ic.Basis();fields,s=mt.potentials(b,np.zeros((N,mt.LAYERS,D)))
    charts=[cc.chart(b,q) for q in fields]
    blank=[np.zeros(len(ch.paths),int) for ch in charts]
    result={"status":"ADAPTIVE_SURGERY_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"birth":{"empty_identities":N,"joint_birth_transactions":1,
            "layers":mt.LAYERS,"potentials":fields.tolist(),"singular_values":s,
            "latent_paths":[len(ch.paths) for ch in charts]},"limits":LIMITS,"trace":[],"accepted_transactions":0}
    bits,info=cc.solve(charts,blank,seconds=120)
    result["birth"]["solver"]=info
    print("joint baseline",info.get("status"),flush=True)
    if bits is None:
        result["final"]=None
        (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n");return
    gs=tuple(cc.graph(ch,q) for ch,q in zip(charts,bits))
    signed=np.zeros((N,D))
    data,ds,rows,w=cc.export(b,gs,signed,"Joint curved baseline")
    states=[("Joint curved baseline",gs,ds)];result["initial"]=data
    a.charts(states,out)
    (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    if rows is not None:
        for k in range(1,ROUNDS+1):
            options,records,stages,attempts=local_options(gs,ds,rows,data,out,k)
            table=mt.pair_tables(options)
            choice,info,cache=mt.select(options,table,rows,w,{tuple(z) for z in data["geometry_failures"]})
            rec={"kind":"adaptive_surgery","round":k,"proposal":info,
                 "option_counts":[len(z) for z in options]}
            if choice is None:rec["decision"]="no_exact_joint_progress"
            else:
                trial=tuple(options[i][j]["g"] for i,j in enumerate(choice))
                dd,ss,nr,nw=cc.export(b,trial,signed,f"Adaptive transaction {k}")
                states.append((f"Adaptive transaction {k}",trial,ss))
                ok,reason=cc.decision(data,dd,rows,nr,w,nw)
                rec.update(result=dd,decision=reason)
                if nr is not None:
                    error=float(np.max(abs(np.asarray(info["selected_rank"])-np.asarray(a.rank(nr)))))
                    rec["exact_rank_parity_max_error"]=error
                    if error>1e-6:ok=False;rec["decision"]="pair_table_parity_failure"
                if ok:
                    for i,j in enumerate(choice):
                        if j:options[i][j]["record"]["decision"]="selected"
                    gs,data,ds,rows,w=trial,dd,ss,nr,nw
                    result["accepted_transactions"]+=1
            (out/f"local-edits-{k}.json").write_text(json.dumps({
                "attempts":attempts,"records":records,"option_counts":[len(z) for z in options],
                "pair_table":[{"key":list(key),"rows":z} for key,z in table.items()],
                "affine_cache":[{"key":list(key),"result":z} for key,z in cache.items()]},
                indent=2,allow_nan=False)+"\n")
            galleries(records,stages,out,k)
            result["trace"].append(rec);a.charts(states,out)
            (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
            print("adaptive",k,rec["decision"],info,flush=True)
            if rec["decision"] not in ("structural_progress","geometry_restoration_progress") or data["structurally_feasible"]:break
    if rows is not None and not data["structurally_feasible"]:
        try:
            bounded=tuple(a.fit_parameter_chart(g) for g in gs)
            if any(q.serial()!=z.serial() for q,z in zip(gs,bounded)):
                dd,ss,nr,nw=cc.export(b,bounded,signed,"Exact subdivision")
                states.append(("Exact subdivision",bounded,ss));result["subdivision_audit"]=dd
                if nr is None:raise ValueError("bounded chart extraction")
            else:ss,nr=ds,rows
            trial,proposal=a.smooth_proposal(bounded,ss,nr,LIMITS,.25)
        except (ValueError,RuntimeError) as exc:
            trial=None;proposal={"reason":"solver_error","detail":str(exc)}
        rec={"kind":"continuous_refinement","proposal":proposal}
        if trial is None:rec["decision"]="unavailable"
        else:
            dd,ss,nr,nw=cc.export(b,trial,signed,"Free cubic trial")
            states.append(("Free cubic trial",trial,ss))
            ok,why=cc.decision(data,dd,rows,nr,w,nw);rec.update(result=dd,decision=why)
            if ok:data=dd;result["accepted_transactions"]+=1
        result["trace"].append(rec);print("continuous",rec["decision"],flush=True)
    result["final"]=data
    result["limitations"]=[
        "Fresh joint continuous curved birth; latent chart no longer bounds later new cubic endpoints or handles.",
        "One deterministic continuous starting point per operation and bounded local optimizer, not globally free topology exploration.",
        "Placement changes only translation; shape-distinction judgments remain actual and independently normalized.",
        "Coherent branch deletion, addition and bridge support enabled; arbitrary signed-boundary and radius optimization remain open.",
        "Actual paired neighborhood, no independent glyph admission or threshold relaxation; no formal qualification or reading claims."
    ]
    a.charts(states,out)
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    (out/"partial.json").unlink()

if __name__=="__main__":
    main(sys.argv[1])
