"""Phase220: measured structural topology transactions on a joint curved state.

No historical geometry, motif catalog or independently synthesized inventory.
Finite reversible edits of the same current state are measured on actual
exports; all identities choose one simultaneous transaction using exact pair
responses. The numerical chart is still a bounded support discretization.
"""
from itertools import combinations, product
import json
import math
import os
from pathlib import Path
import sys

import numpy as np
from scipy.fft import dct
from scipy.spatial import cKDTree
from PIL import Image, ImageDraw
import shapely as S

import cohesive_curve_constructor as cc
import implicit_curve_constructor as ic
import joint_axis_restoration as a
import structural_restoration as sr
import vector_topology_constructor as v
import affine_region_exchange as affine

N=a.N
D=ic.D
LAYERS=3
LIMITS=cc.LIMITS
ROUNDS=2
PROPOSALS=12
OPTIONS=5

def canonical_subspace(U):
    """Basis independent of the arbitrary orientation of a tied eigenspace."""
    U=np.asarray(U,float)
    P=U@U.T
    chosen=[]
    for j in range(len(P)):
        z=P[:,j].copy()
        for _ in range(2):
            for q in chosen:z-=q*(q@z)
        n=np.linalg.norm(z)
        if n>1e-7:
            chosen.append(z/n)
            if len(chosen)==U.shape[1]:break
    if len(chosen)!=U.shape[1]:
        raise ValueError("canonical subspace rank loss")
    return np.stack(chosen,axis=1)

def response_modes(B,w,k):
    mean=w@B
    P=np.eye(B.shape[1])-np.outer(mean,mean)/(mean@mean)
    G=P@((B.T*w)@B)@P
    e,U=np.linalg.eigh((G+G.T)/2)
    e=e[::-1];U=U[:,::-1]
    bases=[];i=0
    while i<len(e) and sum(z.shape[1] for z in bases)<k:
        j=i+1
        while j<len(e) and abs(e[j]-e[i])<=1e-8*max(1.,abs(e[i])):j+=1
        if e[i]<=1e-10:raise ValueError("insufficient response rank")
        bases.append(canonical_subspace(U[:,i:j]))
        i=j
    return np.concatenate(bases,axis=1)[:,:k],np.sqrt(e[:k])

def potentials(b,empty):
    if empty.shape!=(N,LAYERS,D) or np.any(empty):
        raise ValueError("requires jointly empty fields")
    xy=b.xy.reshape(-1,2);B=b.B.reshape(-1,D)
    w=np.exp(-np.sum((xy-12.)**2,axis=1)/50.)
    modes,s=response_modes(B,w,16)
    simplex=np.zeros((N,N-1))
    for j in range(N-1):
        z=math.sqrt((j+1)*(j+2))
        simplex[:j+1,j]=1/z;simplex[j+1,j]=-(j+1)/z
    mix=dct(np.eye(16),axis=0,norm="ortho")
    fields=[]
    for j in range(LAYERS):
        block=simplex@mix[1+j*6:N+j*6]@modes.T
        fields.append(np.stack([q/max(np.sqrt(w@((B@q)**2)/w.sum()),1e-9)
                                for q in block]))
    return np.stack(fields,axis=1),s.tolist()

def connected_support(ch,bits):
    active=[p for p,k in zip(ch.paths,bits) if k]
    if not active:return False
    used={i for p in active for i in p.ends}
    adj={i:set() for i in used}
    for p in active:
        i,j=p.ends;adj[i].add(j);adj[j].add(i)
    seen={min(used)};todo=list(seen)
    for i in todo:
        for j in sorted(adj[i]-seen):seen.add(j);todo.append(j)
    return seen==used

def path_information(ch,i,ds,rows):
    # All incident actual skeleton witnesses, every abstraction independently.
    # Proposal ranking only; no admission from this saliency field.
    by={name:[] for name in a.CHANNELS}
    for row in rows:
        if i not in row["pair"]:continue
        target,source=row["target"],row["source"];name=row["channel"]
        M,t=ic.skeleton_witness(ds,row)
        if i==target:
            p=ds[source]["physical"][name][0]@M.T+t
        else:
            p=(ds[target]["physical"][name][0]-t)@np.linalg.inv(M).T
        tree=cKDTree(p)
        by[name].append(np.array([float(np.mean(np.exp(-.5*(tree.query(q.points)[0]/1.1)**2)))
                                  for q in ch.paths]))
    # A useful path cannot owe its proposal saliency solely to one level.
    shared=np.stack([np.mean(z,axis=0) for z in by.values()])
    return 1-shared.max(0)

def edits(ch,bits,information,seen):
    """Connected one/two-support flips, including addition/deletion/exchange."""
    length=np.array([p.length for p in ch.paths])
    old=np.asarray(bits,int)
    candidates=[]
    for k in (1,2):
        for flip in combinations(range(len(old)),k):
            q=old.copy();q[list(flip)]^=1
            key=tuple(int(z) for z in q)
            if key in seen or not connected_support(ch,q):continue
            mass=float(q@length)
            if not 8.-1e-9<=mass<=34.+1e-9:continue
            novelty=float(q@(length*information)/mass)
            candidates.append(((-novelty,k,flip),q))
    candidates.sort(key=lambda z:z[0])
    return candidates[:PROPOSALS]

def describe(g):
    path=""
    try:
        z=a.region(g,allow_disconnected=True)
        path=v.path(z)
        d=a.describe(g,allow_disconnected=True,region_override=z)
    except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
        return None,{"path":path,"error":str(exc),"graph":g.serial()}
    bad=a.geometry_failures([d],{**LIMITS,"generated_peripheral":[LIMITS["generated_peripheral"][0]]})
    legacy=[k for _,k in bad];corrected=[]
    lengths=cc.branch_lengths(g);quality=d["quality"]["generated_axis"]
    for k in legacy:
        if k=="curve_regularity_or_overlap" and quality["shortest_edge"]<1.5 and min(lengths)>=1.5 and quality["minimum_relative_speed"]>=.12 and quality["max_sample_turn"]<=.60 and quality["coverage"]>=.70:
            continue
        corrected.append(k)
    if any(not row["exposed_samples"] for row in cc.exposure_rows(g)):
        corrected.append("coherent_path_exposure")
    return d,{"path":path,"graph":g.serial(),"geometry_failures":corrected,
              "legacy_geometry_failures":legacy,"quality":d["quality"],
              "structural_branch_lengths":lengths,"curvature":ic.curvature(g)}

def gallery(records,out,round_index):
    # Every materialized local edit, including invalid/rejected proposals.
    n=len(records);cols=6;nr=math.ceil(n/cols)
    im=Image.new("L",(cols*126,28+nr*145),255);draw=ImageDraw.Draw(im)
    draw.text((8,6),f"Round {round_index}: local measured topology proposals",fill=0)
    for j,record in enumerate(records):
        x=j%cols*126;y=28+j//cols*145
        if record["path"]:
            ink=v.raster(record["path"],112)
            im.paste(Image.fromarray(np.uint8(np.rint((1-np.clip(ink,0,1))*255))),(x+6,y))
        draw.text((x+4,y+113),f'{record["identity"]}:{record["number"]} {record["decision"]}',fill=0)
    im.save(out/f"local-edits-{round_index}.png")

def local_options(charts,bits,gs,ds,rows,data,seen,out,round_index):
    options=[];records=[];skeletons=[]
    for i,(ch,bb,g,d) in enumerate(zip(charts,bits,gs,ds)):
        old={k for j,k in data["geometry_failures"] if i==j}
        options.append([{"bits":bb.copy(),"g":g,"d":d,"bad":old,"record":None}])
        information=path_information(ch,i,ds,rows)
        for number,(score,q) in enumerate(edits(ch,bb,information,seen[i]),1):
            # Cache rejected local edits for an unchanged current state only.
            # A new geometry state receives fresh pair evaluations.
            seen[i].add(tuple(int(z) for z in q))
            try:
                trial=cc.graph(ch,q)
                d0,rec=describe(trial)
            except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                d0=None;rec={"path":"","graph":None,"error":str(exc)}
            rec.update(identity=i,number=number,bits=q.tolist(),
                       flips=list(score[2]),proposal_novelty=float(-score[0]))
            rec["decision"]="extraction_failed" if d0 is None else "physical_reject"
            records.append(rec)
            skeletons.append(None if d0 is None else d0["stages"])
            if d0 is None:continue
            bad=set(rec["geometry_failures"])
            if bad-old:continue
            rec["decision"]="eligible"
            options[i].append({"bits":q,"g":trial,"d":d0,"bad":bad,"record":rec})
            if len(options[i])>=OPTIONS:break
    gallery(records,out,round_index)
    for j,size in enumerate(sr.SIZES):
        for k,kind in enumerate(("raw","minimized")):
            cols=8;nr=math.ceil(len(records)/cols)
            im=Image.new("L",(cols*84,28+nr*88),255);draw=ImageDraw.Draw(im)
            draw.text((8,6),f"Actual local {kind} {size}px",fill=0)
            for z,(record,stage) in enumerate(zip(records,skeletons)):
                x=z%cols*84;y=28+z//cols*88
                if stage is not None:
                    im.paste(Image.fromarray(np.uint8(255-255*stage[j][k])),(x+4,y))
                draw.text((x+4,y+70),f'{record["identity"]}:{record["number"]}',fill=0)
            im.save(out/f"local-{kind}-{size}-{round_index}.png")
    return options,records

def pair_tables(options):
    # Flatten only current-state local perturbations. Exact all-grid responses
    # are recomputed for both edited operands, so there is no stale transform.
    flat=[];ids=[]
    for i,block in enumerate(options):
        for j,q in enumerate(block):
            flat.append(q["d"]);ids.append((i,j))
    rows=a.compare(flat)
    table={}
    for row in rows:
        i,u=ids[row["pair"][0]];j,z=ids[row["pair"][1]]
        if i==j:continue
        table.setdefault((i,j,u,z),[]).append(row)
    for key,rows in table.items():
        if len(rows)!=len(a.CHANNELS):raise ValueError("incomplete actual skeleton pair table")
    return table

def row_vector(rows):
    by={r["channel"]:r["similarity"] for r in rows}
    return np.array([by[k] for k in a.CHANNELS])

def structural_rank(values):
    p=np.asarray(values,float);e=np.maximum(p-sr.LIMIT,0.)
    return (float(e.max()),int(np.count_nonzero(e)),float(e.sum()),float(p.max()))

def select(options,table,rows,w,old_bad):
    # Exact joint local-neighborhood optimization, not independent
    # identity admission. Enumerate only coupled edits of the current group.
    pairs=list(combinations(range(N),2))
    base={tuple(pair):row_vector([r for r in rows if r["pair"]==list(pair)]) for pair in pairs}
    old_rank=structural_rank(np.concatenate(list(base.values())))
    minimum=min(q["residual"] for q in w["pairs"])
    old_affine={tuple(map(int,q["pair"])):q for q in w["pairs"]}
    feasible=[];tested=0;structural_candidates=0
    for choice in product(*(range(len(q)) for q in options)):
        if not any(choice):continue
        tested+=1;vectors=[]
        for i,j in pairs:
            v0=row_vector(table[i,j,choice[i],choice[j]])
            if np.any((base[i,j]<=sr.LIMIT)&(v0>sr.LIMIT)):break
            vectors.extend(v0)
        else:
            rank=structural_rank(vectors)
            bad={(i,k) for i,j in enumerate(choice) for k in options[i][j]["bad"]}
            if bad-old_bad:continue
            if not ((bad<old_bad and rank[0]<=old_rank[0]+1e-8) or
                    (not bad and rank<old_rank)):continue
            structural_candidates+=1
            # Prefer fewer physical failures, then exact structural rank;
            # number of edits is only a deterministic tie-break.
            feasible.append(((len(bad),rank,sum(j!=0 for j in choice),choice),choice))
    feasible.sort(key=lambda z:z[0])
    cache={};rejected=0
    # Check each necessary continuous affine pair on the actual alternative
    # regions, in rank order. No chosen group skips a pair or direction.
    for priority,choice in feasible:
        ok=True
        for i,j in pairs:
            key=(i,j,choice[i],choice[j])
            if key not in cache:
                if choice[i]==choice[j]==0:
                    cache[key]=old_affine[i,j]
                else:
                    z=affine.bidirectional(options[i][choice[i]]["d"]["region"],
                                           options[j][choice[j]]["d"]["region"],72)
                    residual=min(q["residual"] for q in z.values())
                    cache[key]={"pair":[i,j],"residual":residual,
                                "exact_control_tolerance_flag":residual<=sr.EXACT_CONTROL_TOL,
                                "witnesses":z}
            q=cache[key]
            if q["residual"]<minimum-1e-8 or (q["exact_control_tolerance_flag"] and not old_affine[i,j]["exact_control_tolerance_flag"]):
                ok=False;break
        if ok:
            return choice,{"tested_joint_transactions":tested,"structural_candidates":structural_candidates,
                           "affine_rejections":rejected,"affine_pair_evaluations":len(cache),
                           "selected":list(choice),"selected_rank":list(priority[1])},cache
        rejected+=1
    return None,{"tested_joint_transactions":tested,"structural_candidates":structural_candidates,
                 "affine_rejections":rejected,"affine_pair_evaluations":len(cache)},cache

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True)
    b=ic.Basis();fields,s=potentials(b,np.zeros((N,LAYERS,D)))
    charts=[cc.chart(b,q) for q in fields]
    blank=[np.zeros(len(ch.paths),int) for ch in charts]
    result={"status":"MEASURED_TOPOLOGY_CONTROLS_ONLY","source_commit":os.environ.get("GITHUB_SHA"),
            "alphabet_generated":False,"formal_synthesis_authorized":False,"protected_outcomes_read":False,
            "historical_seed_used":False,"birth":{"empty_identities":N,"joint_birth_transactions":1,
            "layers":LAYERS,"potentials":fields.tolist(),"singular_values":s,
            "latent_paths":[len(ch.paths) for ch in charts]},"limits":LIMITS,
            "trace":[],"accepted_transactions":0}
    bits,info=cc.solve(charts,blank,seconds=120)
    result["birth"]["solver"]=info
    print("joint baseline",info.get("status"),flush=True)
    if bits is None:
        result["final"]=None
        (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
        return
    bits=[np.asarray(q,int) for q in bits]
    gs=tuple(cc.graph(ch,q) for ch,q in zip(charts,bits));edits0=np.zeros((N,D))
    data,ds,rows,w=cc.export(b,gs,edits0,"Joint curved baseline")
    states=[("Joint curved baseline",gs,ds)]
    result["initial"]=data
    a.charts(states,out)
    (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
    if rows is not None:
        for k in range(1,ROUNDS+1):
            # Every round starts from the last jointly accepted actual state.
            seen=[{tuple(int(z) for z in bb)} for bb in bits]
            options,records=local_options(charts,bits,gs,ds,rows,data,seen,out,k)
            table=pair_tables(options)
            old_bad={tuple(q) for q in data["geometry_failures"]}
            choice,info,cache=select(options,table,rows,w,old_bad)
            rec={"kind":"measured_topology","round":k,"proposal":info,
                 "option_counts":[len(z) for z in options]}
            if choice is None:
                rec["decision"]="no_exact_joint_progress"
            else:
                trial=tuple(options[i][j]["g"] for i,j in enumerate(choice))
                dd,ss,nr,nw=cc.export(b,trial,edits0,f"Measured transaction {k}")
                states.append((f"Measured transaction {k}",trial,ss))
                ok,reason=cc.decision(data,dd,rows,nr,w,nw)
                rec.update(result=dd,decision=reason)
                if nr is not None:
                    predicted=np.asarray(info["selected_rank"],float)
                    measured=np.asarray(a.rank(nr),float)
                    rec["exact_rank_parity_max_error"]=float(np.max(abs(predicted-measured)))
                    if rec["exact_rank_parity_max_error"]>1e-6:
                        ok=False;rec["decision"]="pair_table_parity_failure"
                if ok:
                    for i,j in enumerate(choice):
                        if j:options[i][j]["record"]["decision"]="selected"
                    bits=[options[i][j]["bits"] for i,j in enumerate(choice)]
                    gs,data,ds,rows,w=trial,dd,ss,nr,nw
                    result["accepted_transactions"]+=1
            # All local materializations and all measured cross-block rows
            # remain inspectable, whether or not they formed a joint trial.
            (out/f"local-edits-{k}.json").write_text(json.dumps({
                "records":records,"option_counts":[len(z) for z in options],
                "pair_table":[{"key":list(key),"rows":z} for key,z in table.items()],
                "affine_cache":[{"key":list(key),"result":z} for key,z in cache.items()]},
                indent=2,allow_nan=False)+"\n")
            gallery(records,out,k)
            result["trace"].append(rec)
            a.charts(states,out)
            (out/"partial.json").write_text(json.dumps(result,allow_nan=False)+"\n")
            print("topology",k,rec["decision"],info,flush=True)
            if rec["decision"] not in ("structural_progress","geometry_restoration_progress"):break
            if data["structurally_feasible"]:break
    if rows is not None and not data["structurally_feasible"]:
        try:
            bounded=tuple(a.fit_parameter_chart(g) for g in gs)
            if any(q.serial()!=z.serial() for q,z in zip(gs,bounded)):
                dd,ss,nr,nw=cc.export(b,bounded,edits0,"Exact subdivision")
                states.append(("Exact subdivision",bounded,ss));result["subdivision_audit"]=dd
                if nr is None:raise ValueError("bounded chart extraction")
            else:ss,nr=ds,rows
            trial,proposal=a.smooth_proposal(bounded,ss,nr,LIMITS,.25)
        except (ValueError,RuntimeError) as exc:
            trial=None;proposal={"reason":"solver_error","detail":str(exc)}
        rec={"kind":"continuous_refinement","proposal":proposal}
        if trial is None:rec["decision"]="unavailable"
        else:
            dd,ss,nr,nw=cc.export(b,trial,edits0,"Free cubic trial")
            states.append(("Free cubic trial",trial,ss))
            ok,reason=cc.decision(data,dd,rows,nr,w,nw)
            rec.update(result=dd,decision=reason)
            if ok:data=dd;result["accepted_transactions"]+=1
        result["trace"].append(rec)
        print("continuous",rec["decision"],flush=True)
    result["final"]=data
    result["limitations"]=[
        "Three continuous implicit curve layers, finite noded numerical support chart. Local one/two-interval moves cannot invent arbitrary new latent curves.",
        "Birth objective remains sampled physical mismatch, used only to initialize the joint state.",
        "Saliency orders a bounded local neighborhood; all selected structural pair scores are actual extracted full-grid responses.",
        "No independent glyph-bank search; only simultaneous edits of the same within-experiment state.",
        "Independent signed-region capability retained with zero edits in this controlled topology probe. Adaptive field and radius/boundary optimization remain incomplete.",
        "No formal qualification, reading, mapping, width, threshold or human-performance claim."]
    a.charts(states,out)
    (out/"summary.json").write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    (out/"partial.json").unlink()

if __name__=="__main__":
    main(sys.argv[1])
