"""Phase241: exported-ink preflight, not a replacement for full measurement."""
from functools import lru_cache
from time import perf_counter

import numpy as np
import shapely as S

import measured_constructive_growth as g
import whole_path_growth as h
import phase_performance as p
import phase_performance_next as n

q=g.q
a=g.a
v=g.v
r=g.r
m=g.m
x=g.x
f=g.f
scale=g.scale
SIZES=(14,24)
STAGES=g.STAGES
DIRECTIONS=h.DIRECTIONS
NATIVE_FINALISTS=3
GRID=tuple(a.old.FINE)
LIMIT=q.sr.LIMIT
ERRORS=(ValueError,v.engine.InvalidGeometry,S.errors.GEOSException)

def geometry_preflight(state):
    """Actual exported sweep/coverage/exposure; vector area is not raster area."""
    z=state.region(v.FINE_TOL)
    if z.is_empty or not z.is_valid:raise ValueError("empty/invalid candidate region")
    bounds=list(z.bounds)
    topology=list(v.curves.topology(z))
    flags=[]
    if list(v.curves.topology(state.region(v.TOL)))!=topology:
        flags.append("sweep_resolution_instability")
    sweep_flags=[];coverage=None;exposure=[];lengths=[];axis=None
    if state.graph.edges:
        graph=state.graph
        axis=a.axis_quality(graph)
        sweep=a.region(graph,v.FINE_TOL,allow_disconnected=True)
        coverage=float(sweep.area/max(axis["ideal_area"],1e-9))
        exposure=q.cc.exposure_rows(graph)
        lengths=q.ga.path_lengths(graph)
        if coverage<.70 or any(not item["exposed_samples"] for item in exposure):
            sweep_flags.append("redundant_overlap")
        if min(lengths)<1.5:sweep_flags.append("short_coherent_path")
        if axis["minimum_relative_speed"]<.12 or axis["max_sample_turn"]>.60:
            sweep_flags.append("legacy_parameter_regularity")
        if axis["radius_range"][0]<.85-1e-8 or axis["radius_range"][1]>1.50+1e-8:
            sweep_flags.append("radius")
        if any(not S.intersects_xy(z,path.points).any()
               for path in q.cc.structural_paths(graph)):
            sweep_flags.append("unsupported_axis_path")
    vector_extent=max(bounds[2]-bounds[0],bounds[3]-bounds[1])
    if not 12<=z.area<=75 or vector_extent<9 or bounds[0]<1.65 or bounds[2]>22.35 or bounds[1]<1.5 or bounds[3]>22.5:
        flags.append("vector_extent_or_area")
    return {"flags":flags,"sweep_flags":sweep_flags,"missing_axis":not state.graph.edges,
            "area":float(z.area),"extent":float(vector_extent),"bounds":bounds,
            "topology":topology,"coverage":coverage,"exposure":exposure,
            "coherent_lengths":lengths,"axis_quality":axis},z

def native_preflight(task,*,return_samples=False):
    """Exact original optical extraction, nominal phase, two actual sizes only.

    No GEOS geometry object crosses the worker boundary. This is deliberately
    partial proposal evidence, not the six-channel five-phase scorer.
    """
    path,bounds,topology=task
    try:
        cfg=dict(q.c.CFG)
        all_sizes=cfg["skeleton_observer_sizes_px"]
        cfg["simplification_blurs"]=[cfg["simplification_blurs"][all_sizes.index(size)] for size in SIZES]
        cfg["skeleton_observer_sizes_px"]=list(SIZES)
        ink=v.raster(path,cfg["analysis_px"])
        body=q.sr.body_rows(ink,a.ADV)
        stages=v.engine.observer_skeleton_stages(ink,cfg)
        centers=[body["ink_center"]];points={};samples={};axes={};masks={}
        mismatch=0
        for size,(raw,mini) in zip(SIZES,stages):
            for kind,mask in (("raw",raw),("minimized",mini)):
                key=f"{size}/{kind}"
                quality=q.sr.axis_rows(ink,mask,size,a.ADV)
                sample,info=m.actual_samples(ink,size,mask)
                centers.append(quality)
                axes[key]={**quality,**info}
                mismatch+=list(quality["topology"])!=list(topology)
                masks[key]={"shape":list(mask.shape),"bits":np.packbits(mask).tobytes().hex()}
                if kind=="minimized":
                    samples[size]=sample
                    pts=np.argwhere(mask)[:,::-1].astype(float)
                    if len(pts)<2:raise ValueError("degenerate minimized "+key)
                    points[size]=pts
        bad=[]
        if max(z["peripheral_excess"] for z in centers)>q.LIMITS["peripheral"]+1e-10:
            bad.append("radial_center")
        if max(z["centroid_squared"] for z in centers)>.12:bad.append("centroid")
        if body["span"]<9 or not 12<=body["physical_area"]<=75 or bounds[0]<1.65 or bounds[2]>22.35 or bounds[1]<1.5 or bounds[3]>22.5:
            bad.append("extent_or_area")
        if any(z["retained_fraction"]<q.LIMITS["erosion_retained"]-1e-10 for key,z in body["views"].items() if key.endswith("/0.35")):
            bad.append("erosion_survival")
        if mismatch:bad.append("visible_topology_instability")
        persistence=m.bilateral(samples[14],samples[24])
        result={"points":points,"report":{"native_sizes":list(SIZES),"phase":[0.,0.],
                "bad":bad,"topology_mismatches":mismatch,"body":body,"axes":axes,"masks":masks,
                "cohesion":max(z["components"] for z in body["views"].values()),
                "junction_loss":bool(axes["24/raw"]["junction_pixels"] and not axes["14/minimized"]["junction_pixels"]),
                "cross_size_rms":m.worst_rms(persistence),
                "cross_size_distance":max(z["max"] for z in persistence.values()),
                "radial":max(z["radial_second_moment"] for z in centers)}}
        if return_samples:result["samples"]=samples
        return result
    except ERRORS as exc:return {"error":str(exc)}

class Responses:
    """Bounded exact reference cache. Partial native pair responses only."""
    def __init__(self):
        # <=48 full float32 transform arrays, each at most 1200*1024*4 B.
        self.cached=lru_cache(maxsize=48)(self._descriptor)
        self.identity=lru_cache(maxsize=256)(self._identity)

    @staticmethod
    def key(points):
        return p.centered(points).tobytes()

    @staticmethod
    def _descriptor(key):
        return p.descriptor(np.frombuffer(key,dtype=np.float64).reshape(-1,2),GRID)[0]

    @staticmethod
    def _identity(key):
        return p.descriptor(np.frombuffer(key,dtype=np.float64).reshape(-1,2),(a.ID,))[0][0]

    def refs(self,options,provisional=()):
        result={size:[] for size in SIZES};seen={size:set() for size in SIZES}
        for label,points in [*options,*provisional]:
            for size in SIZES:
                if size not in points:continue
                key=self.key(points[size])
                if key not in seen[size]:
                    result[size].append((label,key))
                    seen[size].add(key)
        return result

    def proxy(self,state,refs):
        # Keep this source-axis proxy only for proposing native finalists.
        # It does not decide the actual preflight or a final glyph.
        if not state.graph.edges or not refs[14]:return None
        source=self.cached(self.key(a.axis_points(state.graph)))
        target=np.stack([self.identity(key) for _,key in refs[14]])
        return float((target@source.T).max())

    def native(self,points,refs):
        rows=[]
        for size in SIZES:
            if not refs[size]:continue
            key=self.key(points[size])
            z=self.cached(key)
            target=self.identity(key)
            nominal=np.stack([self.identity(other) for _,other in refs[size]])
            forward=(nominal@z.T).max(axis=1)
            for (label,other),value in zip(refs[size],forward,strict=True):
                backward=float((target@self.cached(other).T).max())
                rows.append({"reference":label,"size":size,"forward":float(value),
                             "backward":backward,"similarity":max(float(value),backward)})
        return rows

def whole_direction(state,k,mode,weak=None):
    """Freely positioned whole path, including new interior incidences."""
    u=q.poll(k);count=1+q.pick(u[2],4)
    graph=state.graph;ends=(None,None)
    if mode=="activation":
        start=q.disk(q.poll(k+19));end=q.disk(q.poll(k+43))
    elif mode=="rewrite":
        traces,degree=x.paths(graph)
        if not traces:return None
        trace=traces[weak if weak is not None else q.pick(u[1],len(traces))]
        i,j=trace["ends"];ends=(i,j)
        start,end=graph.nodes[[i,j],:2].copy()
        terminals=[idx for idx,node in enumerate((i,j)) if degree[node]==1]
        if terminals and u[3]<.8:
            moving=terminals[q.pick(u[4],len(terminals))]
            ids=list(ends);ids[moving]=None;ends=tuple(ids)
            if moving==0:start=q.disk(q.poll(k+19))
            else:end=q.disk(q.poll(k+43))
        if ends[0] is not None and ends[0]==ends[1] and count==1:return None
        keep=[i for i in range(len(graph.edges)) if i not in trace["edges"]]
        state=state.replace_graph(a.Graph(graph.nodes.copy(),tuple(graph.edges[i] for i in keep),
                                           graph.handles[keep].copy()))
    elif mode=="growth":
        if not graph.edges:return None
        if u[0]<.5:i=q.pick(u[1],len(graph.nodes))
        else:state,i=state.split(q.pick(u[1],len(graph.edges)),.15+.7*u[5])
        graph=state.graph;start=graph.nodes[i,:2]
        if u[3]<.5:j=None;end=q.disk(q.poll(k+43))
        else:
            ids=[j for j in range(len(graph.nodes)) if j!=i or count>1]
            if not ids:return None
            j=ids[q.pick(u[4],len(ids))];end=graph.nodes[j,:2]
        ends=(i,j)
    else:raise ValueError("unknown path mode")
    child,_=h.chain(state,start,end,ends,k,count)
    return child

def geometry_rank(row):
    geo=row["geometry"]
    count=len(geo["flags"])+len(geo["sweep_flags"])+int(geo["missing_axis"])
    proxy=row["axis_proxy"]
    peripheral=(geo["axis_quality"] or {"center":{"peripheral_excess":0.}})["center"]["peripheral_excess"]
    coverage=geo["coverage"]
    return (count,geo["topology"][0],max(0.,.70-(coverage or 0.)),
            1. if proxy is None else proxy,peripheral,row["direction"])

def native_rank(row):
    geo=row["geometry"];native=row["native"]
    bad=set(native["bad"])|set(geo["sweep_flags"])|(set(geo["flags"])-{"vector_extent_or_area"})
    missing=int(geo["missing_axis"])
    scores=[z["similarity"] for z in native["responses"]]
    worst=max(scores,default=0.)
    count=sum(z>LIMIT for z in scores)
    return (len(bad)+missing,native["topology_mismatches"],native["cohesion"],
            max(0.,worst-LIMIT),count,native["junction_loss"],
            native["cross_size_rms"],native["cross_size_distance"],native["radial"],
            worst,row["direction"])

class Strategy(h.Strategy):
    stages=STAGES
    def __init__(self,pool):
        self.pool=pool
        self.responses=Responses()

    def begin(self,options,nominal,robust,selected):
        super().begin(options,nominal,robust,selected)
        self.native_provisional=[]
        self.responses=Responses()

    def choose(self,k,refs,propose):
        started=perf_counter()
        ledger=[];candidates=[]
        # The original 12 analytic direction slots are unchanged. Each
        # geometry probe is now actually swept and checked before ranking.
        with n.geometry_optimizations(vectorized=True):
            for j in range(DIRECTIONS):
                row={"direction":j,"native_tested":False}
                ledger.append(row)
                try:
                    z,detail=propose(j,k+7919*j)
                    row["proposal"]=detail
                    if z is None:row["unavailable"]=True;continue
                    z=q.center(z)
                    geo,region=geometry_preflight(z)
                    row["state"]=q.serial(z)
                    row["geometry"]=geo
                    row["axis_proxy"]=self.responses.proxy(z,refs)
                    candidates.append((z,region,row))
                except ERRORS as exc:row["error"]=str(exc)
        geometry_seconds=perf_counter()-started
        if not candidates:return None,None,{"directions":ledger,"geometry_seconds":geometry_seconds,
                                          "reason":"no valid geometric direction"}
        ranked=sorted(candidates,key=lambda item:geometry_rank(item[2]))
        # Preserve a measured geometry/quality extreme, a distinct axis
        # proposal extreme, and a center-weighted alternative. All losers
        # are explicitly retained in the preflight ledger, not silently
        # counted as full candidates or excluded from an admission pool.
        finalists=[]
        orders=[
            lambda item:geometry_rank(item[2]),
            lambda item:(geometry_rank(item[2])[0],geometry_rank(item[2])[3],
                         geometry_rank(item[2])[1],geometry_rank(item[2])[4],item[2]["direction"]),
            lambda item:(geometry_rank(item[2])[0],geometry_rank(item[2])[1],
                         geometry_rank(item[2])[4],geometry_rank(item[2])[3],item[2]["direction"])]
        for order in orders:
            unused=[item for item in ranked if not any(item[2] is z[2] for z in finalists)]
            if unused:finalists.append(min(unused,key=order))
        if len(finalists)>NATIVE_FINALISTS:raise RuntimeError("native budget changed")
        start=perf_counter()
        tasks=[(v.path(z),tuple(z.bounds),tuple(v.curves.topology(z))) for _,z,_ in finalists]
        descriptions=list(self.pool.pool.map(native_preflight,tasks,chunksize=1))
        native_seconds=perf_counter()-start
        start=perf_counter()
        measured=[]
        for item,result in zip(finalists,descriptions,strict=True):
            row=item[2];row["native_tested"]=True
            if "error" in result:
                row["native_error"]=result["error"];continue
            report=result["report"]
            report["responses"]=self.responses.native(result["points"],refs)
            row["native"]=report
            measured.append((item,result))
        score_seconds=perf_counter()-start
        if measured:
            (state,_,row),result=min(measured,key=lambda z:native_rank(z[0][2]))
            points=result["points"]
        else:
            state,_,row=ranked[0]
            points=None
        row["chosen"]=True
        return state,points,{"directions":ledger,"native_finalists":len(finalists),
                "native_extracted":len(measured),"selected_direction":row["direction"],
                "geometry_seconds":geometry_seconds,"native_seconds":native_seconds,
                "score_seconds":score_seconds,"proposal_only":True,
                "fallback_without_native":not measured}

    def activate(self,empty,k):
        refs=self.responses.refs([],self.native_provisional)
        if q.poll(k)[0]<.23:
            # Preserve the original explicit signed-ink activation access.
            # The direction ledger records the other 11 as unused, not
            # evaluated or admitted.
            def propose(j,seed):
                if j:return None,{"unused":"signed_activation_slot"}
                return g.activate(empty,seed)
        else:
            def propose(j,seed):
                if j==0:return g.activate(empty,seed)
                return whole_direction(empty,seed,"activation"),{"kind":"free_whole_path"}
        state,points,guide=self.choose(k,refs,propose)
        if points is not None:self.native_provisional.append((f"same_stage/{k}",points))
        return state,guide

    def edit(self,option,k,group,rows,i):
        diag=g.diagnosis(option);s=option["s"]
        support=h.path_support(option)
        weak=min(support,key=lambda z:(z["min_distinct_support"],z["min_support"],
                                       z["length_share"],z["index"]))["index"] if support else None
        lost=diag["junction_loss_24raw_to_14min"] or bool(diag["phase_topology_mismatches"])
        refs=[];seen=set()
        for z in [*[z for j,z in enumerate(group or []) if j!=i],*self.extra.get(i,[])]:
            if id(z) in seen:continue
            seen.add(id(z))
            rec=z["record"]
            refs.append((f'{rec["identity"]}/{rec["number"]}',
                         {size:z["phases"][0]["points"][f"{size}/minimized"] for size in SIZES}))
        refs=self.responses.refs(refs)
        trees=[] if group is None else f.all_rival_views(group,rows,i)[0]
        def propose(j,seed):
            if j==0:return g.edit(option,seed,group,rows,i)
            u=q.poll(seed)
            if not s.graph.edges:
                if u[0]<.5:
                    z,detail=m.reconcile(s,option["d"],"minimized")
                    return z,{"kind":"own_axis_refit","detail":detail}
                return g.activate(q.f.State(precision=s.precision),seed)
            if u[0]<.20:
                op=q.OPS[q.pick(u[1],len(q.OPS))]
                return q.edit(s,seed,op,trees,1.4),{"kind":"free_operation","operation":op}
            mode="rewrite" if lost or u[2]<.45 else "growth"
            return whole_direction(s,seed,mode,weak if lost else None),{"kind":"whole_path","mode":mode}
        z,_,detail=self.choose(k,refs,propose)
        return z,{"operation":"native_preflight","diagnosis":diag,"path_support":support,
                  "joint_guidance":group is not None,"proposal":detail}

def construct(empty,offset,measure,materialize,*,pool):
    return g.construct(empty,offset,measure,materialize,strategy=Strategy(pool))
