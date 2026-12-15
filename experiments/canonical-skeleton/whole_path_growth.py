"""Phase240: measured-domain whole-path construction.

A path is a single continuous transaction, not a motif or an admission.
Analytic generating-axis responses choose proposal directions only; every
retained candidate is independently measured by the original full pipeline.
"""
import math
import numpy as np
import shapely as S
from scipy.spatial import cKDTree

import measured_constructive_growth as g
import phase_performance as perf

q=g.q
a=g.a
r=g.r
w=g.w
x=g.x
f=g.f
t=g.t
e=g.e
m=g.m
v=g.v
scale=g.scale
STAGES=(2,3,3)
DIRECTIONS=g.DIRECTIONS
GRID=tuple(a.old.FINE)
assert sum(STAGES)==q.BIRTH_POLLS

def rank_support(factors,i,u):
    """Measured compatibility with all actually available local-pass domains."""
    counts=[];best=[];sizes=[]
    for j in range(factors.n):
        if i==j:continue
        eligible=list(scale.indices(factors.domains[j]))
        sizes.append(len(eligible))
        count=(factors.support[i,j][u]&factors.domains[j]).bit_count()
        counts.append(count)
        edge=factors.edges[min(i,j),max(i,j)]
        rows=edge[u] if i<j else edge[:,u]
        # Empty locally admissible rival domain is reported, not treated as
        # compatibility. For direction guidance use its measured options.
        domain=eligible or list(range(len(rows)))
        best.append(min((tuple(rows[k,[4,5,7,8,10,11,12,13]]),k) for k in domain))
    return {"counts":counts,"domain_sizes":sizes,
            "zero_support_neighbors":sum(k==0 for k in counts),
            "worst_best_phase_excess":float(max(z[0][0] for z in best)),
            "best_phase_flags_sum":int(sum(z[0][1] for z in best)),
            "best_rival_options":[int(z[1]) for z in best]}

def support_report(options,nominal,robust):
    factors=scale.Factors.measured(options,nominal,robust)
    pairs=[]
    for i,j in factors.pairs:
        total=factors.domains[i].bit_count()*factors.domains[j].bit_count()
        passing=sum((factors.support[i,j][u]&factors.domains[j]).bit_count()
                    for u in scale.indices(factors.domains[i]))
        pairs.append({"pair":[i,j],"locally_admissible_pairs":total,"compatible_pairs":passing})
    return {"domains":[z.bit_count() for z in factors.domains],
            "pairs":pairs,"zero_compatible_pairs":sum(z["compatible_pairs"]==0 for z in pairs),
            "compatible_pairs":sum(z["compatible_pairs"] for z in pairs),
            "locally_admissible_pairs":sum(z["locally_admissible_pairs"] for z in pairs)}

def path_support(option):
    """Actual measured native support, relative to each path's own sweep.

    Radius is geometric correspondence scale, not a new diagnostic gate.
    Arc support is measured for all five phases and all three minimized sizes.
    """
    s=option["s"]
    if not s.graph.edges:return []
    views=f.self_views(option)
    traces,degree=x.paths(s.graph)
    rows=[]
    for index,trace in enumerate(traces):
        points=trace["points"];ds=np.linalg.norm(np.diff(points,axis=0),axis=1)
        mid=(points[:-1]+points[1:])*.5
        length=float(ds.sum())
        if length<=1e-9:raise ValueError("degenerate generating path")
        radii=[s.graph.nodes[j,2] for j in trace["ends"]]
        radius=float(min(radii))
        other=[z["points"] for j,z in enumerate(traces) if j!=index]
        if other:
            separated=cKDTree(np.concatenate(other)).query(mid)[0]>radius
        else:separated=np.ones(len(mid),bool)
        native=[]
        for phase,channel,tree in views:
            distance=tree.query(mid)[0]
            native.append({"phase":phase,"channel":channel,
                 "supported_arc_fraction":float(np.average(distance<=radius,weights=ds)),
                 "supported_distinct_arc_fraction":float(np.average((distance<=radius)&separated,weights=ds)),
                 "mean_distance":float(np.average(distance,weights=ds))})
        rows.append({"index":index,"edges":trace["edges"],"ends":list(trace["ends"]),
                     "length":length,"radius":radius,"native":native,
                     "min_support":min(z["supported_arc_fraction"] for z in native),
                     "min_distinct_support":min(z["supported_distinct_arc_fraction"] for z in native),
                     "worst_mean_distance":max(z["mean_distance"] for z in native)})
    total=sum(z["length"] for z in rows)
    for row in rows:row["length_share"]=row["length"]/total
    return rows

def reference_rows(group,i,extras=()):
    """Proposal-only references: actual native points and generating axes."""
    options=[z for j,z in enumerate(group or []) if j!=i]
    seen={id(z) for z in options}
    for z in extras:
        if id(z) not in seen:
            options.append(z);seen.add(id(z))
    refs=[];bounds=[];cache={}
    for z in options:
        points=[]
        for phase in z["phases"]:
            points.extend(phase["points"][name] for name in q.VISIBLE if name.endswith("/minimized"))
        if "axis" in z["d"]["points"]:points.append(z["d"]["points"]["axis"])
        begin=len(refs)
        for pts in points:
            key=perf.centered(pts).tobytes()
            if key not in cache:cache[key]=perf.descriptor(perf.centered(pts),(a.ID,))[0][0]
            refs.append(cache[key])
        bounds.append((begin,len(refs)))
    return (np.stack(refs) if refs else None,bounds)

def proxy_responses(points,refs,bounds):
    if refs is None:return ()
    # The source is the *proposed generating axis*, not its future native
    # skeleton. All 1200 transforms retained, one direction only here.
    # No proxy score can qualify a glyph or replace a measured response.
    z,_=perf.descriptor(perf.centered(points),GRID)
    maxima=(refs@z.T).max(axis=1)
    return tuple(float(maxima[l:h].max()) for l,h in bounds)

def controls(start,end,k):
    u=q.poll(k);span=float(np.linalg.norm(end-start))
    if span<1.5:return None
    base=np.asarray(q.c.line(start,end),float)
    delta=(2*u[6:10].reshape(2,2)-1)*min(3.8,.5*span)
    for j in range(8):
        p=base.copy();p[1:3]+=delta*.5**j
        if x.regular_curve(p) is not None:return p
    return None

def prune_unused(s):
    graph=s.graph
    ids=sorted({j for edge in graph.edges for j in edge})
    lookup={old:new for new,old in enumerate(ids)}
    return s.replace_graph(a.Graph(graph.nodes[ids].copy(),
        tuple((lookup[i],lookup[j]) for i,j in graph.edges),graph.handles.copy()))

def chain(s,start,end,ends,k,count):
    """One coherent open or closed whole-path proposal, free internal knots."""
    nodes=s.graph.nodes
    sr=nodes[ends[0],2] if ends[0] is not None else .85+.65*q.poll(k)[10]
    er=nodes[ends[1],2] if ends[1] is not None else .85+.65*q.poll(k)[11]
    positions=[np.asarray(start,float)]
    positions.extend(q.disk(q.poll(k+71*j)) for j in range(1,count))
    positions.append(np.asarray(end,float))
    radii=[sr,*[.85+.65*q.poll(k+71*j)[10] for j in range(1,count)],er]
    current=ends[0];lines=[]
    for j in range(count):
        p=controls(positions[j],positions[j+1],k+103*j)
        if p is None:return None,None
        target=ends[1] if j==count-1 else None
        s,(_,current)=s.insert(p,radii[j:j+2],(current,target))
        line=x.B@p
        lines.extend(line if j==0 else line[1:])
    return prune_unused(s),np.asarray(lines)

def area_extent_proxy(s):
    pts,weights=a.arc_data(s.graph)
    radii=np.asarray([np.mean(rr) for _,rr in a.curves(s.graph)])
    # Approximate swept area; overlaps and signed regions require actual
    # measurement. This is a direction ranking, not a physical gate.
    lengths=np.asarray([np.linalg.norm(np.diff(x.B@p,axis=0),axis=1).sum()
                        for p,_ in a.curves(s.graph)])
    area=float(2*lengths@radii+math.pi*radii.mean()**2)
    raw=a.axis_points(s.graph)
    extent=float(np.ptp(raw,axis=0).max()+2*radii.max())
    delta=np.average(pts,axis=0,weights=weights)-12.
    center=q.sr.center_rows(pts-delta,weights,a.ADV)
    penalty=(max(0.,9.-extent),max(0.,12.-area,area-75.)/75.)
    return penalty,center["peripheral_excess"],raw,area,extent

def choose_path(empty,k,*,option=None,refs=None,bounds=(),mode="activation",weak=None):
    parent=empty
    if option is not None:parent=option["s"]
    best=None;own=[];traces=[];degree=None
    if option is not None and parent.graph.edges:
        own=[tree for _,_,tree in f.self_views(option)]
        traces,degree=x.paths(parent.graph)
    for j in range(DIRECTIONS):
        seed=k+7919*j;u=q.poll(seed)
        base=parent;graph=base.graph
        count=1+q.pick(u[2],4)
        anchor=0.;trace_index=None;ends=(None,None)
        try:
            if mode=="activation":
                start=q.disk(q.poll(seed+19));end=q.disk(q.poll(seed+43))
            elif mode=="rewrite":
                if not traces:continue
                trace_index=weak if weak is not None else q.pick(u[1],len(traces))
                trace=traces[trace_index];i,h=trace["ends"]
                ends=(i,h);start,end=graph.nodes[[i,h],:2].copy()
                terminals=[idx for idx,node in enumerate((i,h)) if degree[node]==1]
                if terminals and u[3]<.8:
                    moving=terminals[q.pick(u[4],len(terminals))]
                    ids=list(ends);ids[moving]=None;ends=tuple(ids)
                    if moving==0:start=q.disk(q.poll(seed+19))
                    else:end=q.disk(q.poll(seed+43))
                if ends[0] is not None and ends[0]==ends[1] and count==1:continue
                keep=[i for i in range(len(graph.edges)) if i not in trace["edges"]]
                # Keep existing endpoint IDs until the new path is inserted.
                base=base.replace_graph(a.Graph(graph.nodes.copy(),
                     tuple(graph.edges[i] for i in keep),graph.handles[keep].copy()))
            else:
                if not graph.edges:continue
                if u[0]<.5:
                    i=q.pick(u[1],len(graph.nodes))
                else:
                    edge=q.pick(u[1],len(graph.edges))
                    base,i=base.split(edge,.15+.7*u[5])
                    if any(x.regular_curve(p) is None for p,_ in a.curves(base.graph)):
                        continue
                graph=base.graph
                start=graph.nodes[i,:2];radius=graph.nodes[i,2]
                anchor=max((float(tree.query(start)[0]) for tree in own),default=0.)
                anchor=max(0.,anchor-radius)
                if u[3]<.5:
                    h=None;end=q.disk(q.poll(seed+43))
                else:
                    ids=[h for h in range(len(graph.nodes)) if h!=i or count>1]
                    if not ids:continue
                    h=ids[q.pick(u[4],len(ids))];end=graph.nodes[h,:2]
                ends=(i,h)
            child,line=chain(base,start,end,ends,seed,count)
            if child is None:continue
            physical,peripheral,axis,area,extent=area_extent_proxy(child)
            ds=np.linalg.norm(np.diff(line,axis=0),axis=1);mid=(line[:-1]+line[1:])*.5
            total=sum(np.linalg.norm(np.diff(x.B@p,axis=0),axis=1).sum()
                      for p,_ in a.curves(child.graph))
            novel=min((float(ds[tree.query(mid)[0]>1.175].sum()/total) for tree in own),default=0.)
            similarities=proxy_responses(axis,refs,bounds)
            # Structural proxy preference is global to the entire proposed
            # axis. No isolated branch clearance can hide a transform match.
            priority=(physical,anchor,tuple(sorted(similarities,reverse=True)),
                      -novel,peripheral,j)
            if best is None or priority<best[0]:
                best=(priority,child,{"mode":mode,"direction":j,"segments":count,
                      "source_trace":trace_index,"predicted_source_axis_similarities":similarities,
                      "predicted_area":area,"predicted_extent":extent,
                      "anchor_support_deficit":anchor,"native_distinct_arc_share_proxy":novel,
                      "proposal_peripheral_excess":peripheral})
        except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException):
            continue
    if best is None:return None,{"reason":"no regular whole path","mode":mode,"directions":DIRECTIONS}
    _,child,guide=best
    guide["directions"]=DIRECTIONS
    guide["proposal_only"]=True
    return q.center(child),guide

class Strategy:
    stages=STAGES
    def begin(self,options,nominal,robust,selected):
        self.factors=None if nominal is None else scale.Factors.measured(options,nominal,robust)
        self.used=[set() for _ in options]
        self.provisional=[]
        self.extra={}
        self.metrics={}
        self.options=options
        self.selected=selected
        if self.factors is not None:
            self.metrics={(i,u):rank_support(self.factors,i,u)
                          for i,block in enumerate(options) for u in range(len(block))}

    @staticmethod
    def support_report(options,nominal,robust):
        return support_report(options,nominal,robust)

    def activate(self,empty,k):
        # Signed activation remains accessible. For sweep activation the
        # previously proposed same-stage axes are analytic directions only.
        if q.poll(k)[0]<.23:
            return g.activate(empty,k)
        refs=np.stack(self.provisional) if self.provisional else None
        bounds=[(j,j+1) for j in range(len(self.provisional))]
        state,guide=choose_path(empty,k,refs=refs,bounds=bounds)
        if state is None:
            state,detail=g.activate(empty,k)
            guide={"whole_path_unavailable":guide,"fallback":detail}
        if state.graph.edges:
            z=perf.descriptor(perf.centered(a.axis_points(state.graph)),(a.ID,))[0][0]
            self.provisional.append(z)
        return state,guide

    def source(self,options,selected,slot,i,nominal,robust):
        if self.factors is None or not selected:
            self.extra[i]=[]
            return g.choose_source(options,selected,slot,i,robust)
        bank=options[i]
        def priority(u):
            z=self.factors.local[i][u]
            d=self.metrics[i,u]
            # Preserve locally passing candidates as sources where possible.
            # Rotate through distinct measured domain options, never discard
            # them from the final joint selection.
            return (u in self.used[i],tuple(z[[0,1,2,3,6,9]]),
                    d["zero_support_neighbors"],d["worst_best_phase_excess"],
                    d["best_phase_flags_sum"],-sum(d["counts"]),
                    tuple(z[14:16]),u)
        u=min(range(len(bank)),key=priority)
        self.used[i].add(u)
        best=None
        for row in selected:
            choice=list(row["choice"]);choice[i]=u
            group=[options[j][jopt] for j,jopt in enumerate(choice)]
            rr=q.group_rows(nominal,choice);pp=q.group_rows(robust,choice)
            profile=w.profile(rr,pp,[z["record"] for z in group])
            rank=e.order(profile,row["focus"])
            if best is None or (rank,choice)<best[0]:
                best=((rank,choice),group,pp,profile,row["focus"])
        (_,choice),group,rows,profile,focus=best
        diagnostic=self.metrics[i,u]
        self.extra[i]=[options[j][u] for j,u in zip(
            (j for j in range(q.N) if j!=i),diagnostic["best_rival_options"],strict=True)]
        return bank[u],group,rows,{"source_focus":focus,"source_choice":choice,
            "source_profile":profile,"source_number":bank[u]["record"]["number"],
            "domain_support":diagnostic}

    def edit(self,option,k,group,rows,i):
        diag=g.diagnosis(option);s=option["s"];u=q.poll(k)
        guide={"diagnosis":diag,"joint_guidance":group is not None}
        support=path_support(option)
        guide["path_support"]=support
        if diag["missing_axis"] or set(diag["physical"])&{
            "unsupported_axis_path","redundant_overlap","legacy_parameter_regularity","short_coherent_path","radius"
        } or diag["legacy"] or diag["cohesion"][0]>1:
            z,detail=g.edit(option,k,group,rows,i)
            guide["operation"]="measured_local_repair"
            guide["proposal"]=detail
            return z,guide
        refs,bounds=reference_rows(group,i,self.extra.get(i,[]))
        # Signed geometry, arbitrary free operations, deletion and incidence
        # changes remain expressible; a subset of slots uses those operations.
        if u[0]<.2:
            op=q.OPS[q.pick(u[1],len(q.OPS))]
            trees=[] if group is None else f.all_rival_views(group,rows,i)[0]
            try:z=q.edit(s,k,op,trees,1.4)
            except (ValueError,v.engine.InvalidGeometry,S.errors.GEOSException):z=None
            if z is not None:
                guide.update(operation=op,proposal={"free_transaction":True})
                return z,guide
            guide["unavailable_primary"]=op
        # Short disappearing arms are rewritten, not decorated. Other slots
        # alternate whole-body path growth and replacement using free polls.
        weak=None
        if support:
            weak=min(support,key=lambda z:(z["min_distinct_support"],z["min_support"],
                                           z["length_share"],-z["worst_mean_distance"],z["index"]))["index"]
        lost=diag["junction_loss_24raw_to_14min"] or diag["phase_topology_mismatches"]
        mode="rewrite" if lost or u[2]<.45 else "growth"
        z,detail=choose_path(s,k,option=option,refs=refs,bounds=bounds,
                            mode=mode,weak=weak if lost else None)
        guide.update(operation="whole_path_"+mode,proposal=detail)
        if z is None:
            guide["unavailable_primary"]=detail
            z,detail=g.edit(option,k+7919,group,rows,i)
            guide.update(operation="measured_fallback",proposal=detail)
        return z,guide

def construct(empty,offset,measure,materialize):
    return g.construct(empty,offset,measure,materialize,strategy=Strategy())
