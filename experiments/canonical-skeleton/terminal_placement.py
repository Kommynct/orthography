"""Cross a recorded terminal edit and its rigid displacement. No proposal path."""
from pathlib import Path
import os
import resource
import sys
from time import perf_counter

import numpy as np
from PIL import Image, ImageDraw

import joint_response_controls as j
import mixed_control as m
from response_audit import EPS, PAIRS, VIEWS, check, read, save
from witness_attribution import vectors

ARMS = ("S0","S1","T0","T1")
PHASES = j.AUDIT + ((.10,0.),(-.10,0.),(0.,.10),(0.,-.10))
IDS = j.index(len(PHASES))
PAIR = np.array([i==2 and k==3 and ch!="axis" for i,k,ch,x,y in IDS])
LAYER = np.array([-1 if ch=="axis" else int(max(x,y)>=5)+int(max(x,y)>=9)
                  for i,k,ch,x,y in IDS])
COMPARISONS = ((0,2),(1,3),(0,1),(2,3),(0,3))


def inputs():
    r = read(m.ROOT/"round-3.json")
    t, = [v for v in r["affine_trials"] if v["id"]==13]
    group = t["group"]
    block = [z for z in r["proposals"] if z["identity"]==2 and "phase_topology" in z]
    old,new = block[15],block[22]
    guide = new["constructive_guide"]
    check(t["choice"]==[20,14,23,0] and guide["source_choice"]==[11,12,16,0] and
          guide["source_geometry"]==old["state"] and new["state"]==group["states"][2] and
          new["operation"]=="feedback_terminal" and old["operation"]=="witness_terminal","lineage")
    restore = j.foundation.archived.restore
    states = list(map(restore,group["states"]))
    s,t = restore(old["state"]),states[2]
    u,v = s.graph,t.graph
    delta = v.nodes[0,:2]-u.nodes[0,:2]
    check(u.nodes.shape==v.nodes.shape==(6,3) and u.edges==v.edges and u.edges[-1]==(4,5)
          and np.max(abs(v.nodes[:5,:2]-u.nodes[:5,:2]-delta))<1e-10
          and np.max(abs(v.nodes[5,:2]-u.nodes[5,:2]-delta))>1e-10
          and np.array_equal(u.nodes[:,2],v.nodes[:,2]) and np.max(abs(v.handles[:-1]-u.handles[:-1]))<1e-10
          and s.precision==t.precision and all(z.added.is_empty and z.cut.is_empty for z in (s,t)),
          "nonterminal change")
    variants = (s,j.q.translated(s,delta),j.q.translated(t,-delta),t)
    arms = [states[:2]+[z,states[3]] for z in variants]
    paths = group["paths"]
    return arms,delta,[paths[:2]+[old["path"],paths[3]],paths]


def compare(y):
    check(y.shape==(4,len(IDS)) and np.isfinite(y).all(),"arm coverage")
    changes = {}
    for a,b in COMPARISONS:
        diff = {}
        for name,mask in (("pair",PAIR),("all",LAYER>=-1),("axes",LAYER==-1),
                          ("first",LAYER==0),("extra",LAYER==1),("outer",LAYER==2)):
            x,z = y[a,mask],y[b,mask]
            diff[name] = dict(gain=float(x.max()-z.max()),new=int(((x<=.74)&(z>.74)).sum()),
                              repaired=int(((x>.74)&(z<=.74)).sum()))
        changes[ARMS[a]+"-"+ARMS[b]] = diff
    g0,g1 = [changes[name]["pair"]["gain"] for name in ("S0-T0","S1-T1")]
    decision = ("BOTH_PLACEMENTS" if min(g0,g1)>EPS else
                "PLACEMENT_DEPENDENT" if max(g0,g1)>EPS else "NEITHER_PLACEMENT")
    return dict(decision=decision,interaction=g1-g0,contrasts=changes)


def describe(y):
    d = {}
    for name,which in (("axes",LAYER==-1),("first",LAYER==0),("extra",LAYER==1),
                       ("outer",LAYER==2),("pair",PAIR),("all",LAYER>=-1)):
        ids = np.flatnonzero(which)
        d[name] = dict(**j.jr.statistics(y[ids]),worst_row=IDS[ids[y[ids].argmax()]])
    return d


def work(groups):
    requests = hits = scores = 0
    for ch in VIEWS:
        points = [np.ascontiguousarray(d["points"][ch],dtype=np.float64).tobytes()
                  for group in groups for z in group
                  for d in (z["phases"][:1] if ch=="axis" else z["phases"])]
        n = len(set(points))
        requests += len(points)
        hits += len(points)-n
        scores += n*n*1200
    return dict(point_requests=requests,cache_hits=hits,directed_transform_scores=scores)


def extend(group):
    for z in group:
        z["phases"].extend(j.r.phase_descriptions(z,(PHASES[0],)+PHASES[5:])[1:])
    nine = [dict(z,phases=z["phases"][:9]) for z in group]
    guard = j.guards(nine)
    topology = [j.r.topology_profile(z["phases"]) for z in group]
    check(all(t["tested"]==78 for t in topology),"topology coverage")
    views,n = j.foundation.orbit_views(group)
    copies = [dict(pair=[i,k],**hit) for i,k in PAIRS for hit in j.foundation.pair_orbits(views[i],views[k])]
    incidence = []
    for h,d in enumerate(group[2]["phases"]):
        for k,size in enumerate(j.q.sr.SIZES):
            for b,mask in enumerate(d["stages"][k]):
                _,row = j.w.m.actual_samples(d["ink"],size,mask)
                incidence.append(dict(phase=h,channel=VIEWS[1+2*k+b],**row))
    check(len(incidence)==78,"incidence coverage")
    return dict(nine=guard,topology=topology,unique_masks=n,copies=copies,incidence=incidence,
                passed=bool(guard["passed"] and not copies and not any(t["mismatches"] for t in topology)))


def reference(values):
    _,table,_ = m.tables()
    errors = {}
    for name,k,x in (("S0",0,(20,14,16,0)),("T1",3,(20,14,23,0))):
        ref = m.gather(table,x)
        errors[name] = m.parity(values[k,LAYER<=0],ref.ravel())
        check((ref[:,1:]>.74).sum()==(5 if k==0 else 0) and (ref[:,0]<=.74).all(),"archive flags")
    audit = read(m.ROOT/"retained-13/audit.json")
    check(audit["phases"]==[list(p) for p in j.AUDIT] and audit["channels"]==VIEWS[1:] and
          audit["pairs"]==list(map(list,PAIRS)), "audit ordering")
    errors["T1_nine"] = m.parity(values[3,(LAYER>=0)&(LAYER<=1)],np.ravel(audit["scores"]))
    fixed = np.array([i!=2 and k!=2 for i,k,*_ in IDS])
    errors["fixed_pairs"] = max(m.parity(row[fixed],values[0,fixed]) for row in values)
    return errors

def witnesses(path,groups,y,out):
    canvas = Image.new("RGB",(830,580),"white")
    draw = ImageDraw.Draw(canvas)
    draw.text((16,10),"Most similar view of blocks 2 and 3 over 13 offsets",fill="#18283f",font_size=21)
    for x,title in zip((174,316,452,582),("Block 2","Block 3","Overlap","Winning comparison")):
        draw.text((x,50),title,fill="#354760",font_size=16)
    grid = np.array(j.a.old.FINE,float)
    identity, = np.flatnonzero((grid==[1,1,0,0]).all(1))
    rows = []
    with np.load(path,allow_pickle=False) as z:
        table = {tuple(x):i for i,x in enumerate(z["keys"])}
        w,r = z["transform"],z["reverse"]
    for a,name in enumerate(ARMS):
        n = np.flatnonzero(PAIR)[y[a,PAIR].argmax()]
        i,k,ch,p,q = IDS[n]
        key = table[i,k,a,a],n%(1+6*len(PHASES)**2)
        t,rev = int(w[key]),bool(r[key])
        c,b = divmod(VIEWS.index(ch)-1,2)
        fields = []
        for block,h,index in ((i,p,t if rev else identity),(k,q,identity if rev else t)):
            mask = groups[a][block]["phases"][h]["stages"][c][b]
            fields.append(vectors(mask,grid[[index]])[0].reshape(32,32))
        score = float(np.sum(fields[0]*fields[1]))
        err = m.parity([score],[y[a,n]])
        rows.append(dict(arm=name,row=IDS[n],transform=t,target=k if rev else i,score=y[a,n],error=err))
        u,v = np.stack(fields)/np.max(fields)
        blue = 1-u[...,None]*np.array([.94,.54,.14])
        amber = 1-v[...,None]*np.array([.04,.61,.95])
        top = 76+123*a
        draw.text((18,top+39),name,fill="#18283f",font_size=21)
        for x,data in zip((154,294,434),(blue,amber,blue*amber)):
            tile = Image.fromarray(np.rint(255*data).astype("uint8"))
            canvas.paste(tile.resize((112,112),Image.Resampling.NEAREST),(x,top))
        detail = f"{ch}    {y[a,n]:.6f}\nOffsets {p}, {q}\nTransform {t}, target {k if rev else i}"
        draw.multiline_text((582,top+20),detail,spacing=7,fill="#18283f",font_size=15)
    canvas.save(out/"witnesses.png")
    return rows


def gallery(out,groups):
    j.a.charts([(name,[z["s"].graph for z in g],[z["d"] for z in g])
                for name,g in groups.items()],out)
    lines = ["# Terminal change and rigid placement", "",
             "S is the original terminal and T is the reroute. 0 uses the original placement and "
             "1 the translated placement. Columns are blocks 0 to 3. Only the third changes. "
             "Each raw and minimized triplet shows 14, 18 and 24 px.", ""]
    for title,file in (("Filled","controls"),("Generating paths","generated-axes"),
                       ("Raw","raw-controls"),("Minimized","minimized-controls"),
                       ("Worst view at each placement","witnesses")):
        if (out/(file+".png")).exists():
            lines.extend(["## "+title,"",f"![{title}]({file}.png)",""])
    for name in groups:
        lines.extend(["## "+name,""])
        stem = name+"-full" if (out/(name+"-full-raw.png")).exists() else name
        for ch in ("filled","raw","minimized"):
            lines.extend([f"![{name} {ch}]({stem}-{ch}.png)",""])
    (out/"GALLERY.md").write_text("\n".join(lines))


def run(out,groups):
    start = perf_counter()
    check(j.q.N==j.a.N==4 and list(j.a.CHANNELS)==VIEWS and j.jr.LIMIT==.74 and
          len(j.a.old.FINE)==1200 and list(j.jr.PAIRS)==PAIRS and len(IDS)==6090,"configuration")
    arms,delta,paths = inputs()
    train = []
    copies = []
    meta = {}
    costs = []
    check(len(PHASES)==13 and len(set(PHASES))==13, "phase coverage")
    for k,name in enumerate(ARMS):
        g = j.export(arms[k],name,out)
        groups[name] = g
        if k in (0,3):
            check([z["record"]["path"] for z in g]==paths[k//3],"archive paths "+name)
        train.append(j.vector(j.measure([g],j.r.PHASES,out/(name+"-five.npz"))))
        costs.append(work([g]))
        copy = j.restart(g,name,out)
        guard = extend(copy)
        copies.append(copy)
        save(out/(name+"-guards.json"),guard)
        j.r.phase_charts(copy,out,name+"-full",PHASES)
        np.savez_compressed(out/(name+"-full-pixels.npz"),**j.raster_arrays(copy))
        deviations = [z for z in guard["incidence"] if
                      (z["junction_pixels"],z["terminal_pixels"],z["isolated_pixels"])!=(1,3,0)]
        meta[name] = dict(guards=guard["passed"],incidence_exceptions=deviations,
                          restart=True,topology_mismatches=sum(z["mismatches"] for z in guard["topology"]),
                          pl_copies=len(guard["copies"]))
    measured = perf_counter()
    file = out/"full.npz"
    table = j.measure(copies,PHASES,file)
    costs.append(work(copies))
    y = np.stack([np.concatenate([table[i,k,h,h] for i,k in PAIRS]) for h in range(4)])
    scored = perf_counter()
    errors = reference(y)
    errors["restart"] = m.parity(y[:,LAYER<=0],train)
    report = compare(y)
    for name,row in zip(ARMS,y):
        meta[name].update(describe(row))
    peaks = witnesses(file,copies,y,out)
    save(out/"index.json",dict(arms=ARMS,phases=PHASES,rows=IDS,transforms=j.a.old.FINE))
    save(out/"summary.json",dict(status="DIAGNOSTIC_ONLY",request=os.environ["GITHUB_SHA"],
        source=read(Path(__file__).with_name("response-audit-request.json"))["source_commit"],
        delta=delta,errors=errors,arms=meta,winners=peaks,**report,
        renders=288,raw_masks=864,minimized_masks=864,scoring=costs,
        materialize_and_five_seconds=measured-start,full_score_seconds=scored-measured,
        verification_seconds=perf_counter()-scored,seconds=perf_counter()-start,
        peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))


if __name__=="__main__":
    out = Path(sys.argv[1])
    groups = {}
    try:
        try:
            run(out,groups)
        finally:
            if groups:
                gallery(out,groups)
    except Exception as exc:
        tb = exc.__traceback__
        while tb.tb_next:
            tb = tb.tb_next
        print(f"Terminal {type(exc).__name__} in {tb.tb_frame.f_code.co_name} line {tb.tb_lineno}, "
              f"{' '.join(str(exc).splitlines())[:240]}",file=sys.stderr)
        sys.exit(5)
