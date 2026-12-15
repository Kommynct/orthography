"""Phase239: joint measured constructive growth from empty unrestricted states.

Every retained option is a genuinely exported, fully measured transaction.
Analytic path directions are proposals, never admission or optical scores.
"""
import numpy as np
from scipy.spatial import cKDTree
import shapely as S

import scalable_joint_search as scale
import whole_path_restoration as w
import conflict_path_restoration as x
import feedback_restoration as f
import constraint_portfolio as t
import portfolio_exchange as e

q=w.q
a=q.a
r=w.r
m=w.m
v=q.v

STAGES=(3,3,2)
DIRECTIONS=12
assert sum(STAGES)==q.BIRTH_POLLS

def activate(empty,k):
    """One activation, with independently variable cubic handles or signed ink."""
    if empty.graph.edges or not empty.region().is_empty:
        raise ValueError("activation must start empty")
    u=q.poll(k)
    if u[0]<.23:
        return q.center(empty.surgery(add=q.patch(k+13,large=True))),{"kind":"signed_activation"}
    angle=2*np.pi*u[2]
    direction=np.array([np.cos(angle),np.sin(angle)])
    midpoint=q.disk(u,1.8)
    span=7.5+4.5*u[3]
    p=np.asarray(q.c.line(midpoint-.5*span*direction,midpoint+.5*span*direction))
    offset=min(4.5,max(1.5,span*.65))*(2*u[6:10].reshape(2,2)-1)
    # Same original regularity requirement, applied to a proposed path
    # before expensive native extraction. Not a restriction on later edits.
    for j in range(DIRECTIONS):
        h=p.copy();h[1:3]+=offset*.5**j
        if x.regular_curve(h) is not None:
            s,_=empty.insert(h,.85+.65*u[10:12])
            return q.center(s),{"kind":"sweep_activation","handle_backoff":j}
    raise ValueError("no regular activation path")

def diagnosis(option):
    record=option["record"]
    p=record["physical"];c=record["coherence"]
    views=c["actual_views"]
    junctions={name:row["junction_pixels"] for name,row in views.items()}
    axis=c["axis"]
    return {"physical":p["bad"],"legacy":p["legacy"],"cohesion":p["cohesion"],
            "missing_axis":not p["generated_axis_present"],
            "phase_topology_mismatches":record["phase_topology"]["mismatches"],
            "junctions":junctions,
            "junction_loss_24raw_to_14min":bool(junctions["24/raw"] and not junctions["14/minimized"]),
            "unsupported_axis_fraction":None if axis is None else axis["unsupported_length_fraction"],
            "sweep_discrepancy":None if axis is None else axis["sweep_discrepancy"],
            "erosion_opening_loss":c["morphology"]["opening_loss_fraction"],
            "closing_fill":c["morphology"]["closing_fill_fraction"],
            "worst_self_rms":max(z["worst_rms"] for z in record["phase_persistence"].values()),
            "worst_self_distance":max(z["worst_distance"] for z in record["phase_persistence"].values())}

def supported_growth(option,k,trees):
    """Synthesize one new whole cubic from measured surviving incidence.

    Either attach to a free point or another existing incidence; no target
    topology or branch count. Candidate directions are continuous polls.
    """
    s=option["s"];g=s.graph
    if not g.edges:return None,{"reason":"no generating incidence"}
    own=[tree for _,_,tree in f.self_views(option)]
    curves=list(a.curves(g))
    best=None
    for poll in range(DIRECTIONS):
        u=q.poll(k+37*poll)
        # Endpoints and arbitrary interior attachments both remain possible.
        edge=None;fraction=None
        if u[0]<.5:
            i=q.pick(u[1],len(g.nodes))
            start=g.nodes[i,:2];radius=g.nodes[i,2]
        else:
            i=None;edge=q.pick(u[1],len(curves));fraction=.15+.7*u[2]
            cp,rr=curves[edge];z=fraction
            weights=np.array([(1-z)**3,3*(1-z)**2*z,3*(1-z)*z*z,z**3])
            start=weights@cp;radius=float(weights@rr)
        if u[3]<.5:
            j=None;end=q.disk(q.poll(k+37*poll+19));tail=.85+.65*u[4]
        else:
            ids=[j for j in range(len(g.nodes)) if j!=i]
            if not ids:continue
            j=ids[q.pick(u[4],len(ids))]
            end=g.nodes[j,:2];tail=g.nodes[j,2]
        length=float(np.linalg.norm(end-start))
        if length<1.5:continue
        cp=np.asarray(q.c.line(start,end),float)
        cp[1:3]+=(2*u[6:10].reshape(2,2)-1)*min(4.5,.65*length)
        z=x.regular_curve(cp)
        if z is None:continue
        # Penalize unsupported attachment relative to its actual sweep radius.
        # Prefer a path carrying novel arc length across *every* native view,
        # not a tiny feature distinct only in one raster.
        support=max(float(tree.query(start)[0]) for tree in own)
        novel=float(min(x.arc_clearance(z,own)))
        rivals=x.arc_clearance(z,trees)
        ds=np.linalg.norm(np.diff(z,axis=0),axis=1)
        center=q.sr.center_rows((z[:-1]+z[1:])*.5,ds,a.ADV)["peripheral_excess"]
        rival=float(min(rivals)) if len(rivals) else novel
        # Continuous proposal priorities only; no new acceptance threshold.
        priority=(-max(0.,support-radius),min(novel,rival),rival,novel,-center,-poll)
        if best is None or priority>best[0]:
            best=(priority,cp,i,j,edge,fraction,radius,tail,support,novel,rival,center)
    if best is None:return None,{"reason":"no regular supported direction"}
    _,cp,i,j,edge,fraction,radius,tail,support,novel,rival,center=best
    cp=cp.copy()
    if i is None:
        s,i=s.split(edge,fraction)
        cp[0]=s.graph.nodes[i,:2];radius=s.graph.nodes[i,2]
    z,_=s.insert(cp,[radius,tail],(i,j))
    return q.center(z),{"attached":[i,j],"split_edge":edge,"split_fraction":fraction,
        "native_anchor_distance":support,"minimum_self_arc_clearance":novel,
        "minimum_rival_arc_clearance":rival,"proposal_peripheral_excess":center,
        "directions":DIRECTIONS}

def edit(option,k,group=None,rows=None,i=None):
    d=diagnosis(option)
    s=option["s"];u=q.poll(k)
    if group is None:
        trees=[];witnesses=[]
    else:
        trees,witnesses=f.all_rival_views(group,rows,i)
    bad=set(d["physical"]);legacy=d["legacy"]
    # Choose a constructive transaction from measured defects. These are
    # not topology targets: all signed/axis operations are available below.
    if d["missing_axis"]:
        op="own_axis_refit"
    elif d["cohesion"][0]>1 and u[0]<.7:
        op="connect"
    elif bad&{"unsupported_axis_path","redundant_overlap"} or d["junction_loss_24raw_to_14min"]:
        op="terminal" if u[0]<.5 else "own_axis_refit"
    elif bad&{"legacy_parameter_regularity","short_coherent_path","radius"} or legacy:
        op="regularize"
    elif d["phase_topology_mismatches"] or bad&{"visible_topology_instability","sweep_resolution_instability","erosion_survival"}:
        op="own_axis_refit" if u[0]<.5 else "supported_growth"
    elif bad&{"radial_center","centroid","extent_or_area"}:
        op="deform" if u[0]<.5 else "supported_growth"
    else:
        # Free signed additions/cuts, axis rewrites, deformations, growth
        # and all original incidence edits remain accessible. No family
        # assignment or quota, and no topology-dependent admission.
        ops=("supported_growth","supported_growth","supported_growth",
             "whole_route","terminal","fill","cut","boundary_deform",
             "free_path","branch","bridge","delete","reconnect","merge",
             "deform","split_deform")
        op=ops[q.pick(u[0],len(ops))]
    guide={"diagnosis":d,"incident_witnesses":witnesses,
           "operation":op,"joint_guidance":group is not None}
    detail=None
    if op=="own_axis_refit":
        z,detail=m.reconcile(s,option["d"],"minimized")
        z,reg=w.regularize(z,True)
        detail={"refit":detail,"regularize":reg}
    elif op=="connect":
        z,detail=t.connect_components(s,option["d"],k)
    elif op=="regularize":
        z,detail=w.regularize(s,False)
    elif op=="terminal":
        z,detail=f.terminal_repair(option,k,trees)
    elif op=="whole_route" and trees:
        z,detail=x.route(s,option["d"],k,trees,False)
    elif op=="supported_growth" or op=="whole_route":
        z,detail=supported_growth(option,k,trees)
    else:
        z=q.edit(s,k,op,trees,1.4)
    if z is None:
        # A failed direction is explicitly recorded. A single fallback
        # proposes one alternative using the same measured evidence; there
        # is still only one materialized state in this transaction slot.
        guide["unavailable_primary"]={"operation":op,"detail":detail}
        z,detail=supported_growth(option,k+7919,trees)
        guide["operation"]="supported_growth_fallback"
    guide["proposal"]=detail
    return z,guide

def local_priority(z):
    return tuple(scale.unary(z["record"]))

def choose_source(options,selected,slot,i,robust):
    if selected:
        source=selected[slot%len(selected)]
        choice=source["choice"]
        group=[options[j][u] for j,u in enumerate(choice)]
        return group[i],group,q.group_rows(robust,choice),{
            "source_focus":source["focus"],"source_choice":choice,
            "source_profile":source["profile"],"source_number":group[i]["record"]["number"]}
    # Only if one or more identities could not be extracted. The incomplete
    # pool cannot yield a joint decision; no local choice is admitted.
    if options[i]:
        parent=min(options[i],key=local_priority)
        return parent,None,None,{"incomplete_joint_pool":True,"source_number":parent["record"]["number"]}
    return None,None,None,{"incomplete_joint_pool":True,"source_number":None}

def construct(empty,offset,measure,materialize,*,strategy=None):
    options=[[] for _ in empty];proposals=[];attempts=[];trace=[]
    selected=[];nominal=robust=None;number=0
    stages=STAGES if strategy is None else strategy.stages
    if sum(stages)!=q.BIRTH_POLLS:raise ValueError("birth slots changed")
    for stage,count in enumerate(stages):
        pending=[];guides=[];begin=number
        if strategy is not None:strategy.begin(options,nominal,robust,selected)
        # Freeze joint sources before any transaction in this stage.
        for i,state in enumerate(empty):
            for j in range(count):
                num=begin+j+1;k=offset+i*3001+(num-1)*151
                origin={}
                try:
                    if stage==0:
                        z,detail=(activate(state,k) if strategy is None
                                  else strategy.activate(state,k))
                        origin={"activation":detail}
                    else:
                        source,group,rows,origin=(choose_source(options,selected,j+stage-1,i,robust)
                            if strategy is None else strategy.source(options,selected,j,i,nominal,robust))
                        if source is None:
                            z,detail=(activate(state,k) if strategy is None else strategy.activate(state,k))
                            origin["activation"]=detail
                        else:
                            z,detail=(edit(source,k,group,rows,i) if strategy is None
                                      else strategy.edit(source,k,group,rows,i))
                            origin["transaction"]=detail
                    if z is None:
                        attempts.append({"stage":stage,"identity":i,"number":num,
                                         "unavailable":True,"guide":origin});continue
                    pending.append((z,i,num,"measured_growth"));guides.append(origin)
                except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException) as exc:
                    attempts.append({"stage":stage,"identity":i,"number":num,
                                     "error":str(exc),"guide":origin})
        measured=materialize(pending)
        if len(measured)!=len(pending):raise RuntimeError("materialization coverage")
        for task,z,guide in zip(pending,measured,guides,strict=True):
            _,i,num,_=task
            if "materialization_error" in z:
                attempts.append({"stage":stage,"identity":i,"number":num,
                                 "error":z["materialization_error"],"guide":guide});continue
            z["record"]["growth_stage"]=stage
            z["record"]["constructive_guide"]=guide
            proposals.append(z)
            if "phases" in z:
                z["record"]["measured_structure"]=diagnosis(z)
                options[i].append(z)
        number+=count
        row={"stage":stage,"slots_per_identity":count,"proposals":len(measured),
             "option_counts":[len(block) for block in options]}
        if all(options):
            nominal,robust,tensor,keys,counts=measure(options)
            selected,stats=scale.shortlist(options,nominal,robust,None)
            row.update(selection=selected,search=stats,unique_descriptions=counts)
            if strategy is not None:row["domain_support"]=strategy.support_report(options,nominal,robust)
        else:
            selected=[];robust=None
            row["incomplete_joint_pool"]=True
        trace.append(row)
    if number!=q.BIRTH_POLLS:raise RuntimeError("birth budget changed")
    return options,proposals,attempts,trace
