"""Phase242: coupled direction selection from measured native alternatives.

Partial two-size/two-phase responses guide construction only. No partial
option is admitted or called feasible. Every chosen transaction goes through
the unchanged full independent-phase, affine and final audit pipeline.
"""
from itertools import combinations,product
from time import perf_counter

import numpy as np
import shapely as S
from shapely import affinity

import measured_constructive_growth as g
import native_preflight_growth as pre
import phase_performance_deep as d
import phase_performance_next as n
import whole_path_growth as h

q=g.q
r=g.r
a=g.a
v=g.v
scale=g.scale
STAGES=g.STAGES
SIZES=pre.SIZES
PHASES=r.PHASES[:2]
DIRECTIONS=6
FINALISTS=3
ERRORS=pre.ERRORS
assert sum(STAGES)==q.BIRTH_POLLS and len(PHASES)==2

def region_key(state,phase):
    shifted=state if phase==(0.,0.) else q.translated(state,np.asarray(phase))
    region=shifted.region(v.FINE_TOL)
    if region.is_empty or not region.is_valid:raise ValueError("invalid partial phase geometry")
    return d.region_key(region)

def native_pair(tasks):
    measured=[]
    for phase,task in zip(PHASES,tasks,strict=True):
        result=pre.native_preflight(task,return_samples=True)
        if "error" in result:return {"error":result["error"],"phase":list(phase)}
        result["report"]["phase"]=list(phase)
        measured.append(result)
    persistence={}
    for size in SIZES:
        samples=[]
        for phase,result in zip(PHASES,measured,strict=True):
            p,w,shape=result["samples"][size]
            samples.append((p-np.asarray(phase),w,
                affinity.translate(shape,xoff=-phase[0],yoff=-phase[1])))
        rows=g.m.bilateral(*samples)
        persistence[str(size)]={"rms":g.m.worst_rms(rows),
                               "max":max(z["max"] for z in rows.values())}
    return {"points":{size:tuple(z["points"][size] for z in measured) for size in SIZES},
            "reports":[z["report"] for z in measured],"persistence":persistence}

def geometry_priority(row):
    z=row["geometry"]
    return (len(z["flags"])+len(z["sweep_flags"])+int(z["missing_axis"]),
            z["topology"][0],max(0.,.70-(z["coverage"] or 0.)),
            (z["axis_quality"] or {"center":{"peripheral_excess":0.}})["center"]["peripheral_excess"],
            row["direction"])

def difference(x,y):
    area=x.union(y).area
    return float(x.symmetric_difference(y).area/max(area,1e-9))

def propose(state,source,group,rows,i,seed,j):
    if source is None:
        if j==0 or q.poll(seed)[0]<.40:return g.activate(state,seed)
        return pre.whole_direction(state,seed,"activation"),{"kind":"free_whole_path"}
    if j==0:return g.edit(source,seed,group,rows,i)
    s=source["s"];u=q.poll(seed)
    if not s.graph.edges or u[0]<.45:return g.edit(source,seed,group,rows,i)
    if u[0]<.65:
        op=q.OPS[q.pick(u[1],len(q.OPS))]
        trees=[] if group is None else g.f.all_rival_views(group,rows,i)[0]
        return q.edit(s,seed,op,trees,1.4),{"kind":"free_edit","operation":op}
    diag=g.diagnosis(source);support=h.path_support(source)
    lost=diag["junction_loss_24raw_to_14min"] or bool(diag["phase_topology_mismatches"])
    weak=min(support,key=lambda z:(z["min_distinct_support"],z["min_support"],
                                   z["length_share"],z["index"]))["index"] if support else None
    mode="rewrite" if lost or u[2]<.45 else "growth"
    return pre.whole_direction(s,seed,mode,weak if lost else None),{"kind":"whole_path","mode":mode}

def directions(state,source,group,rows,i,k):
    ledger=[];valid=[]
    for j in range(DIRECTIONS):
        row={"direction":j,"native_tested":False}
        ledger.append(row)
        try:
            child,detail=propose(state,source,group,rows,i,k+7919*j,j)
            row["proposal"]=detail
            if child is None:row["unavailable"]=True;continue
            child=q.center(child)
            geo,region=pre.geometry_preflight(child)
            row.update(state=q.serial(child),geometry=geo)
            valid.append({"state":child,"region":region,"row":row})
        except ERRORS as exc:row["error"]=str(exc)
    ranked=sorted(valid,key=lambda z:geometry_priority(z["row"]))
    if not ranked:return ledger,[],None
    # One strongest measured local candidate, original Phase239 direction
    # when available, then a geometrically different actual swept region.
    # No target topology or axis-to-every-rival minimax proxy.
    finalists=[ranked[0]]
    original=next((z for z in ranked if z["row"]["direction"]==0),None)
    if original is not None and original is not finalists[0]:finalists.append(original)
    while len(finalists)<FINALISTS:
        unused=[z for z in ranked if not any(z is y for y in finalists)]
        if not unused:break
        def key(z):
            priority=geometry_priority(z["row"])
            novelty=min(difference(z["region"],y["region"]) for y in finalists)
            return (*priority[:1],-novelty,*priority[1:])
        finalists.append(min(unused,key=key))
    return ledger,finalists,ranked[0]

def partial_unary(row):
    geo=row["geometry"];native=row["native"]
    reports=native["reports"]
    bad=set(geo["flags"])-{"vector_extent_or_area"}
    bad.update(geo["sweep_flags"])
    for z in reports:bad.update(z["bad"])
    value=np.zeros(scale.D)
    value[:2]=bool(bad),len(bad)
    top=sum(z["topology_mismatches"] for z in reports)
    value[2:4]=top,top
    value[6]=geo["missing_axis"]
    value[9]=len(geo["sweep_flags"])
    value[14:16]=max(z["rms"] for z in native["persistence"].values()),max(
        z["max"] for z in native["persistence"].values())
    value[16]=max(z["cohesion"] for z in reports)
    value[24]=max(z["radial"] for z in reports)
    return value

def old_entry(z):
    return {"label":["full",z["record"]["number"]],"new":False,
            "points":{size:tuple(z["phases"][k]["points"][f"{size}/minimized"]
                for k in range(len(PHASES))) for size in SIZES},
            "unary":scale.unary(z["record"])}

def new_entry(candidate,result,number):
    row=candidate["row"]
    row["native_tested"]=True
    if "error" in result:
        row["native_error"]=result
        return None
    row["native"]={"reports":result["reports"],"persistence":result["persistence"]}
    return {"label":["partial",number,row["direction"]],"new":True,
            "points":result["points"],"unary":partial_unary(row),
            "candidate":candidate}

def partial_factors(banks,scorer):
    """Actual partial response tensor, both directions, all 1200 transforms."""
    local=[np.stack([z["unary"] for z in block]) for block in banks]
    edges={(i,j):np.zeros((len(banks[i]),len(banks[j]),scale.D))
           for i,j in combinations(range(len(banks)),2)}
    records={key:{"pair":list(key),"channels":{}} for key in edges}
    for size in SIZES:
        points=[];offsets={}
        for i,block in enumerate(banks):
            for j,z in enumerate(block):
                offsets[i,j]=len(points)
                points.extend(z["points"][size])
        scores,winners,lookup,_=scorer.scores(f"{size}/minimized",points)
        ids={ij:lookup[start:start+len(PHASES)] for ij,start in offsets.items()}
        for (i,j),edge in edges.items():
            ix=np.stack([ids[i,u] for u in range(len(banks[i]))])
            iy=np.stack([ids[j,w] for w in range(len(banks[j]))])
            left=ix[:,None,:,None];right=iy[None,:,None,:]
            fw=scores[left,right];bw=scores[right,left]
            values=np.maximum(fw,bw).astype(float)
            excess=np.maximum(values-pre.LIMIT,0.)
            worst=values.max(axis=(2,3))
            edge[...,4]=np.maximum(edge[...,4],excess.max(axis=(2,3)))
            edge[...,5]+=(excess>0).sum(axis=(2,3))
            edge[...,10]=np.maximum(edge[...,10],excess[:,:,0,0])
            edge[...,11]+=excess[:,:,0,0]>0
            edge[...,12]=np.maximum(edge[...,12],worst)
            edge[...,13]+=excess.sum(axis=(2,3))
            records[i,j]["channels"][str(size)]={
                "forward":fw.tolist(),"backward":bw.tolist(),
                "forward_transform":winners[left,right].tolist(),
                "backward_transform":winners[right,left].tolist()}
    return scale.Factors(local,edges),list(records.values())

def rank_choices(factors,choices,focus):
    choices=np.asarray(choices,int)
    values=np.zeros((len(choices),scale.D))
    for i in range(factors.n):values=scale.combine(values,factors.local[i][choices[:,i]])
    for i,j in factors.pairs:
        values=scale.combine(values,factors.edges[i,j][choices[:,i],choices[:,j]])
    index=scale.ranking(values,focus)[0]
    return tuple(map(int,choices[index])),values[index].tolist()

def select_joint(banks,scorer,focus):
    """First mixed joint group, then jointly complete unused full slots.

    A partial beam is never an exact full-feasibility test. It only proposes
    a compatible context among competing selectable alternatives. The
    all-new completion is exact over the at-most-three finalists per slot.
    """
    active=[i for i,block in enumerate(banks) if block]
    missing=[i for i,block in enumerate(banks) if not block]
    fresh={i:[u for u,z in enumerate(banks[i]) if z["new"]] for i in active}
    if not active:return {},{"active":active,"missing":missing,"selected":{}}
    domains=[banks[i] for i in active]
    factors,pairs=partial_factors(domains,scorer)
    choices,stats=factors.beam(focus,None)
    if not choices:raise RuntimeError("partial beam returned no complete assignment")
    mixed,score=rank_choices(factors,choices,focus)
    pinned={i:u for i,u in zip(active,mixed,strict=True) if banks[i][u]["new"]}
    eligible=[i for i in active if fresh[i]]
    # Select a coherent additional all-new group, pinning the new options
    # already required by the best mixed group. If an identity has no native
    # finalist, it remains explicitly missing from this partial completion.
    sub=[active.index(i) for i in eligible]
    domains_new=[[pinned[i]] if i in pinned else fresh[i] for i in eligible]
    new={}
    completion_score=None
    combinations_count=0
    if eligible:
        completion=scale.Factors([factors.local[i] for i in sub],
            {(u,w):factors.edges[i,j] for u,i in enumerate(sub)
                for w,j in enumerate(sub) if u<w})
        combos=list(product(*domains_new))
        combinations_count=len(combos)
        if combinations_count>FINALISTS**len(banks):raise RuntimeError("new completion budget")
        chosen,completion_score=rank_choices(completion,combos,focus)
        new=dict(zip(eligible,chosen,strict=True))
    info={"active":active,"missing":missing,"focus":focus,
          "labels":[[z["label"] for z in block] for block in domains],
          "unary":[z.tolist() for z in factors.local],
          "partial_pair_responses":pairs,
          "mixed_choice":list(mixed),"mixed_partial_factor_values":score,
          "partial_beam":stats,"pinned_new":pinned,
          "new_completion_choice":new,"new_completion_factor_values":completion_score,
          "new_completion_combinations":combinations_count,
          "missing_native_finalists":[i for i in range(len(banks)) if i not in eligible],
          "selected":{i:banks[i][u]["label"] for i,u in new.items()},
          "proposal_only":True}
    return new,info

def construct(empty,offset,measure,materialize,*,pool,proposal_budget=256*n.MIB):
    if len(empty)!=q.N:raise ValueError("incomplete empty inventory")
    options=[[] for _ in empty];proposals=[];attempts=[];trace=[]
    selected=[];robust=None;number=0
    scorer=d.PackedMeasurements(threads=0,budget=proposal_budget,channels=len(SIZES))
    for stage,count in enumerate(STAGES):
        pending=[];guides=[];batches=[]
        banks=[list(map(old_entry,block)) for block in options]
        for j in range(count):
            num=number+j+1
            began=perf_counter();local=[];tasks=[];origins=[];ledgers=[];fallbacks=[]
            with n.geometry_optimizations(vectorized=True):
                for i,state in enumerate(empty):
                    k=offset+i*3001+(num-1)*151
                    if stage==0:source=group=rows=None;origin={}
                    else:source,group,rows,origin=g.choose_source(options,selected,j+stage-1,i,robust)
                    ledger,finalists,fallback=directions(state,source,group,rows,i,k)
                    ledgers.append(ledger);origins.append(origin);fallbacks.append(fallback)
                    local.append([])
                    for item in finalists:
                        try:
                            keys=[region_key(item["state"],phase) for phase in PHASES]
                            tasks.append((i,item,keys))
                        except ERRORS as exc:
                            item["row"]["native_tested"]=True
                            item["row"]["native_error"]={"error":str(exc),"stage":"phase_export"}
            geom_seconds=perf_counter()-began
            began=perf_counter()
            results=list(pool.pool.map(native_pair,(z[2] for z in tasks),chunksize=1))
            for (i,item,_),result in zip(tasks,results,strict=True):
                entry=new_entry(item,result,num)
                if entry is not None:local[i].append(entry)
            native_seconds=perf_counter()-began
            began=perf_counter()
            trial=[[*old,*fresh] for old,fresh in zip(banks,local,strict=True)]
            focus=g.e.FOCI[(num-1)%len(g.e.FOCI)]
            choice,info=select_joint(trial,scorer,focus)
            info.update(number=num,geometry_seconds=geom_seconds,native_seconds=native_seconds,
                        score_and_selection_seconds=perf_counter()-began,stats=scorer.stats.copy())
            batches.append(info)
            for i in range(q.N):
                origin=origins[i];entry=None
                if i in choice:
                    entry=trial[i][choice[i]];item=entry["candidate"]
                    # The selected partial option can provide a selectable
                    # same-stage context, not an independently admitted glyph.
                    banks[i].append({**entry,"new":False,"candidate":None,
                                     "label":["same_stage",num,item["row"]["direction"]]})
                else:item=fallbacks[i]
                detail={"directions":ledgers[i],"joint_batch":num,
                        "native_finalists":sum(z["native_tested"] for z in ledgers[i]),
                        "native_extracted":len(local[i]),"proposal_only":True,
                        "fallback_without_native":entry is None}
                if item is None:
                    origin["joint_preflight"]=detail
                    attempts.append({"stage":stage,"identity":i,"number":num,"unavailable":True,"guide":origin})
                    continue
                item["row"]["chosen"]=True
                detail["selected_direction"]=item["row"]["direction"]
                origin["joint_preflight"]=detail
                if stage:
                    origin["transaction"]={"operation":"joint_native_preflight",
                                           "joint_guidance":bool(selected),"proposal":detail}
                else:origin["activation"]=detail
                pending.append((item["state"],i,num,"joint_native_preflight"))
                guides.append(origin)
        # One complete materialization per allotted slot, including the
        # original five phases, all visible channels and measured persistence.
        measured=materialize(pending)
        for task,z,guide in zip(pending,measured,guides,strict=True):
            _,i,num,_=task
            if "materialization_error" in z:
                attempts.append({"stage":stage,"identity":i,"number":num,
                                 "error":z["materialization_error"],"guide":guide});continue
            z["record"]["growth_stage"]=stage
            z["record"]["constructive_guide"]=guide
            proposals.append(z)
            if "phases" in z:
                z["record"]["measured_structure"]=g.diagnosis(z)
                options[i].append(z)
        number+=count
        row={"stage":stage,"slots_per_identity":count,"proposals":len(measured),
             "option_counts":[len(z) for z in options],"joint_preflight_batches":batches}
        if all(options):
            nominal,robust,tensor,keys,counts=measure(options)
            selected,stats=scale.shortlist(options,nominal,robust,None)
            row.update(selection=selected,search=stats,unique_descriptions=counts,
                       domain_support=h.support_report(options,nominal,robust))
        else:
            selected=[];robust=None;row["incomplete_joint_pool"]=True
        trace.append(row)
    if number!=q.BIRTH_POLLS:raise RuntimeError("full birth budget changed")
    return options,proposals,attempts,trace
