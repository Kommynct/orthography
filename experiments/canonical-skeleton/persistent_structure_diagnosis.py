"""Phase244: read-only causal diagnostics on Phase243 exports, never seeds."""
import json
import os
from pathlib import Path
import sys
from time import perf_counter

import numpy as np
import shapely as S
from shapely.geometry import Polygon, MultiPolygon

import benchmark_measured_constructive_growth as b
import feedback_restoration as feedback
import phase_performance_deep as deep
import scalable_joint_search as scale

q=b.q
a=b.a
r=b.r
v=b.v
w=b.w
ARCHIVE=Path(__file__).parent/"results/eight-identity-scaling/eight-identity-scaling-20261215-04"
ARMS=("replay","radius_floor","sweep_only","rigid_matched","macro_displacement")
MAX_MOVE=1.25
RIDGE=.01

def read_path(data):
    """Inverse of the archived polygon-only M/L/Z serialization."""
    polygons=[];shell=None;holes=[]
    for part in data.strip().split(" Z"):
        if not part.strip():continue
        text=part.strip()
        if not text.startswith("M "):raise ValueError("unexpected archived path")
        xy=np.asarray([list(map(float,z.split())) for z in text[2:].split(" L ")])
        if xy.ndim!=2 or xy.shape[1]!=2 or len(xy)<3:raise ValueError("invalid ring")
        signed=np.sum(xy[:,0]*np.roll(xy[:,1],-1)-xy[:,1]*np.roll(xy[:,0],-1))
        if signed>0:
            if shell is not None:polygons.append(Polygon(shell,holes))
            shell=xy;holes=[]
        elif signed<0 and shell is not None:holes.append(xy)
        else:raise ValueError("invalid ring orientation/order")
    if shell is not None:polygons.append(Polygon(shell,holes))
    z=Polygon() if not polygons else polygons[0] if len(polygons)==1 else MultiPolygon(polygons)
    if not z.is_valid:raise ValueError("invalid archived polygon")
    return z

def restore(data):
    g=data["graph"]
    graph=a.Graph(np.asarray(g["nodes"],float).reshape(-1,3),
                  tuple(tuple(edge) for edge in g["edges"]),
                  np.asarray(g["handles"],float).reshape(-1,2,2))
    return q.f.State(graph,read_path(data["added"]),read_path(data["cut"]),data["precision"])

def map_region(region,fn):
    if region.is_empty:return region
    polys=[Polygon(fn(np.asarray(p.exterior.coords)),
                   [fn(np.asarray(h.coords)) for h in p.interiors])
           for p in S.get_parts(region)]
    z=polys[0] if len(polys)==1 else MultiPolygon(polys)
    if not z.is_valid:raise ValueError("nonlinear signed boundary became invalid")
    return z

def map_state(state,fn):
    g=state.graph;nodes=g.nodes.copy()
    nodes[:,:2]=fn(nodes[:,:2])
    handles=np.stack([a.as_handle(fn(p)) for p,_ in a.curves(g)])
    out=q.f.State(a.Graph(nodes,g.edges,handles),map_region(state.added,fn),
                  map_region(state.cut,fn),state.precision)
    return q.center(out)

def features(points):
    x,y=((points-12.)/8.).T
    return np.column_stack((np.ones(len(x)),x,y)),np.column_stack((x*x,x*y,y*y))

def centered_rms(delta,weights):
    z=delta-np.average(delta,axis=0,weights=weights)
    return float(np.sqrt(np.average(np.sum(z*z,axis=1),weights=weights)))

def macro_pair(state,trees):
    """One collective, non-affine, witness-directed displacement; no search."""
    points,weights=a.arc_data(state.graph)
    weights=weights/weights.sum()
    linear,quadratic=features(points)
    root=np.sqrt(weights)[:,None]
    projection=np.linalg.lstsq(root*linear,root*quadratic,rcond=1e-8)[0]
    basis=quadratic-linear@projection
    force=np.zeros_like(points)
    for tree in trees:
        distance,index=tree.query(points)
        delta=points-tree.data[index]
        force+=delta/np.maximum(distance[:,None],1e-6)*np.exp(-distance[:,None]**2/8.)
    if not trees:raise ValueError("missing measured rival views")
    force/=len(trees)
    coeff=np.linalg.solve(basis.T@(weights[:,None]*basis)+RIDGE*np.eye(3),
                          basis.T@(weights[:,None]*force))
    def displacement(z):
        l,b=features(z)
        return (b-l@projection)@coeff
    controls=np.concatenate([p for p,_ in a.curves(state.graph)])
    peak=float(np.linalg.norm(displacement(np.vstack((points,controls))),axis=1).max())
    factor=min(1.,MAX_MOVE/max(peak,1e-12))*min(20.,1./max(peak,1e-12))
    # Explicit bounded proposal, no response-based line search or ranking.
    # Normalize only up to the fixed gain and reapply the physical move cap.
    factor=min(factor,MAX_MOVE/max(peak,1e-12))
    macro=map_state(state,lambda z:z+factor*displacement(z))
    moved,_=a.arc_data(macro.graph)
    rms=centered_rms(moved-points,weights)
    radial=centered_rms(points,weights)
    angle=2*np.arcsin(np.clip(rms/max(2*radial,1e-12),0.,1.))
    matrix=np.array([[np.cos(angle),-np.sin(angle)],[np.sin(angle),np.cos(angle)]])
    rigid=map_state(state,lambda z:(z-12.)@matrix.T+12.)
    rotated,_=a.arc_data(rigid.graph)
    rigid_rms=centered_rms(rotated-points,weights)
    if abs(rms-rigid_rms)>1e-7:raise ValueError("unmatched rigid control")
    return macro,rigid,{"rival_views":len(trees),"coefficients":coeff.tolist(),
        "projection":projection.tolist(),"gain":factor,"sample_control_max_move":peak*factor,
        "macro_centered_rms":rms,"rigid_centered_rms":rigid_rms,"rigid_angle_radians":float(angle)}

def radius_floor(state):
    graph=state.graph;nodes=graph.nodes.copy()
    nodes[:,2]=.85
    return q.center(state.replace_graph(a.Graph(nodes,graph.edges,graph.handles.copy())))

def sweep_only(state):
    return q.center(q.f.State(state.graph,precision=state.precision))

def feature_row(record):
    edges=np.asarray(record["state"]["graph"]["edges"],int).reshape(-1,2)
    degree=np.bincount(edges.ravel(),minlength=len(record["state"]["graph"]["nodes"]))
    views=record["coherence"]["actual_views"]
    return {"identity":record["identity"],"number":record["number"],
        "stage":record.get("growth_stage"),"generating_nodes":len(degree),
        "generating_junctions":int(np.count_nonzero(degree>=3)),
        "generating_terminals":int(np.count_nonzero(degree==1)),
        "region_topology":record["quality"]["vector_topology"],
        "native_views":{k:{"junctions":z["junction_pixels"],"terminals":z["terminal_pixels"],
                           "topology":z["topology"]} for k,z in views.items()},
        "diagnosis":b.g.diagnosis({"record":record})}

def audit_metrics(table):
    nominal,robust,tensor,keys,_=table
    choice=(0,)*q.N
    scores=r.group_scores(tensor,keys,choice)
    rows=q.group_rows(robust,choice)
    return q.group_rows(nominal,choice),r.phase_summary(rows,scores,r.AUDIT_PHASES)

def summarize_arm(name,group,table,out,cache):
    nominal,audit=audit_metrics(table)
    score=np.asarray(audit["scores"])
    count=len(r.PHASES)
    initial=score[:,:,:count,:count]
    affine=q.audit_affine([z["d"] for z in group],cache)
    topology=[r.topology_profile(z["phases"]) for z in group]
    persistence=[w.persistence(z["phases"],r.AUDIT_PHASES) for z in group]
    r.phase_charts(group,out,name+"-phases",r.AUDIT_PHASES)
    return {"complete":True,"records":[z["record"] for z in group],
        "features":[feature_row(z["record"]) for z in group],
        "local":b.local_quality(group,q.N),
        "nominal":nominal,"axis_flags":sum(z["similarity"]>q.sr.LIMIT for z in nominal if z["channel"]=="axis"),
        "nominal_flags":sum(z["similarity"]>q.sr.LIMIT for z in nominal if z["channel"]!="axis"),
        "construction_flags":int(np.count_nonzero(initial>q.sr.LIMIT)),
        "construction_worst":float(initial.max()),"nine_phase":audit,
        "topology":topology,"persistence":persistence,"affine":affine}

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=True);started=perf_counter()
    old=json.loads((ARCHIVE/"summary.json").read_text())
    if old["source_commit"]!="c3ba78d0de3a5402631663e1b0c65a6e980be6bc" or old["selected_state_id"]!=13:
        raise ValueError("wrong frozen Phase243 archive")
    initial=json.loads((ARCHIVE/"round-0.json").read_text())["proposals"]
    if len(initial)!=64:raise ValueError("incomplete initial archive")
    result={"status":"PERSISTENT_STRUCTURE_DIAGNOSTICS_ONLY",
        "source_commit":os.environ.get("GITHUB_SHA"),"archive_source":old["source_commit"],
        "archive_selected":13,"historical_geometry_diagnostic_only":True,
        "historical_seed_used":False,"alphabet_generated":False,
        "formal_synthesis_authorized":False,"protected_outcomes_read":False,
        "initial_features":[feature_row(z) for z in initial],
        "archived_domains":[{"round":z["round"],"exact":z["exact_feasibility"],
          "zero_compatible_pairs":z["domain_support"]["zero_compatible_pairs"],
          "compatible_pairs":z["domain_support"]["compatible_pairs"],
          "locally_admissible_pairs":z["domain_support"]["locally_admissible_pairs"]} for z in old["trace"]],
        "arms":{},"macro_guide":[]}
    states=[restore(z) for z in old["final"]["states"]]
    def materialize(pool,name,values):
        measured=pool.materialize([(s,i,ARMS.index(name)+1,name) for i,s in enumerate(values)],capture_errors=True)
        good=[z for z in measured if "record" in z]
        for z in good:z["record"]["decision"]="diagnostic_only"
        if good:q.galleries(good,out,ARMS.index(name))
        result["arms"][name]={"complete":all("phases" in z for z in measured),
            "records":[z.get("record",{"materialization_error":z.get("materialization_error"),
                                      "state":q.serial(values[i])}) for i,z in enumerate(measured)]}
        return measured
    with deep.VisiblePool(fast_dp=True) as pool:
        base=materialize(pool,"replay",states)
        if not result["arms"]["replay"]["complete"]:raise ValueError("incomplete replay")
        errors=[float(read_path(path).symmetric_difference(z["d"]["region"]).area)
                for path,z in zip(old["final"]["paths"],base,strict=True)]
        if max(errors)>1e-6:raise ValueError("archive vector replay mismatch")
        _,robust,tensor,keys,_=pool.original_groups([base])[0]
        score=r.group_scores(tensor,keys,(0,)*q.N)
        replay_error=float(np.max(abs(score-np.asarray(old["final"]["independent_phase"]["scores"]))))
        if replay_error>1e-6:raise ValueError("archive five-phase replay mismatch")
        result["replay_vector_area_error"]=errors;result["replay_five_phase_max_error"]=replay_error
        rows=q.group_rows(robust,(0,)*q.N)
        macro=[];rigid=[]
        for i,s in enumerate(states):
            trees,witnesses=feedback.all_rival_views(base,rows,i)
            try:
                m,k,guide=macro_pair(s,trees)
                macro.append(m);rigid.append(k)
                result["macro_guide"].append({"identity":i,"witnesses":witnesses,**guide})
            except (ValueError,S.errors.GEOSException) as exc:
                result["macro_guide"].append({"identity":i,"witnesses":witnesses,"error":str(exc)})
                macro.append(None);rigid.append(None)
        group_states={"replay":states,"radius_floor":[radius_floor(s) for s in states],
                      "sweep_only":[sweep_only(s) for s in states],
                      "rigid_matched":rigid,"macro_displacement":macro}
        groups={"replay":base}
        for name in ARMS[1:]:
            values=group_states[name]
            if any(s is None for s in values):
                result["arms"][name]={"complete":False,"error":"paired macro/rigid construction unavailable",
                    "states":[None if s is None else q.serial(s) for s in values]}
                continue
            measured=materialize(pool,name,values)
            if result["arms"][name]["complete"]:groups[name]=measured
        b.write(out/"summary.json",result)
        # Freeze all states before independent full nine-phase and affine audits.
        checks=[[{**z,"phases":r.phase_descriptions(z,r.AUDIT_PHASES)} for z in group]
                 for group in groups.values()]
        audits=pool.original_groups(checks,r.AUDIT_PHASES)
        cache={};charts=[]
        for (name,_),group,table in zip(groups.items(),checks,audits,strict=True):
            result["arms"][name]=summarize_arm(name,group,table,out,cache)
            if name=="replay":
                row=result["arms"][name]["nine_phase"]
                err=float(np.max(abs(np.asarray(row["scores"])-np.asarray(old["independent_phase_audit"]["scores"]))))
                if err>1e-6 or row["flags"]!=old["independent_phase_audit"]["flags"]:
                    raise ValueError("archive nine-phase replay mismatch")
                result["replay_nine_phase_max_error"]=err
            charts.append((name,[z["s"].graph for z in group],[z["d"] for z in group]))
            print(name, result["arms"][name]["construction_flags"],result["arms"][name]["nine_phase"]["flags"],flush=True)
            b.write(out/"summary.json",result)
        a.charts(charts,out)
    result["end_to_end_seconds"]=perf_counter()-started
    b.write(out/"summary.json",result)

if __name__=="__main__":
    with scale.inventory_size(8):main(sys.argv[1])
