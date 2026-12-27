"""Independent contact measurements on sealed arrays. No constructor imports."""
from math import fsum
import numpy as np
from scipy.spatial.distance import cdist

from joint_axis_restoration import Graph,arc_data,axis_quality,old,vc
from autonomous_free_geometry import LIMITS
from verify_open_sweep import same


def winner(records,tag,other):
    by_key = {}
    for r in records:
        for d in (0,1):
            src,dst = (r["right"],r["left"]) if d else (r["left"],r["right"])
            if src[0]==tag and dst[0]==other:
                key = (src[1],src[2],dst[2],True)
            elif dst[0]==tag and src[0]==other:
                key = (dst[1],dst[2],src[2],False)
            else:
                continue
            assert key not in by_key
            by_key[key] = r["maxima"][d],r["transforms"][d]
    assert len(by_key)==50
    return max((score,*key,idx) for key,(score,idx) in by_key.items() if key[0])


def weights(nodes,xy):
    log = -cdist(nodes[:,:2],xy,"sqeuclidean")/(2*(1.5*nodes[:,2:3])**2)
    z = np.exp(log-np.max(log,axis=1)[:,None])
    return z/np.sum(z,axis=1)[:,None]


def alignment(p,matrix):
    z = (p-np.mean(p,axis=0)).dot(matrix.T)
    r = np.max(np.hypot(z[:,0],z[:,1]))
    return 11.75*z/r,11.75*matrix/r


def contact(nodes,x,y,physical,pitch,own,index):
    transform = old.transform_matrices([old.FINE[index]])[0]
    a,j = alignment(x,transform if own else np.eye(2))
    b,_ = alignment(y,np.eye(2) if own else transform)
    kernel = np.exp(-cdist(a,b,"sqeuclidean")/(2*1.15)**2)/len(b)
    density = kernel.sum(1)
    pull = (density[:,None]*a-kernel@b)@(j/pitch)
    weight = weights(nodes,physical)
    return weight@density,weight@pull


def check_graph(before,after,proof):
    x = np.asarray(before["nodes"],float)
    y = np.asarray(after["nodes"],float)
    assert before["edges"]==after["edges"] and np.array_equal(x[:,2],y[:,2])
    z = x[:,:2]-x[:,:2].mean(0)
    # Orthogonal least squares, independently of the closed form in the proposal.
    design = np.column_stack([np.tile([1.,0.],len(z)),np.tile([0.,1.],len(z)),
                              z.ravel(),np.column_stack([-z[:,1],z[:,0]]).ravel()])
    def remove(v):
        f = np.asarray(v).ravel()
        return (f-design@np.linalg.lstsq(design,f,rcond=None)[0]).reshape(-1,2)
    blur = 24.*.65/14.
    same(blur,proof["blur"],1.e-12)
    pressure = remove(proof["force"])
    trial = remove(blur*pressure/max(1.e-8,max(np.hypot(*pressure.T)))+proof["drift"])
    limit = min(1.,min(x[:,2]/np.maximum(np.hypot(*trial.T),1.e-12)))
    for i,k in before["edges"]:
        span = np.linalg.norm(x[i,:2]-x[k,:2])
        budget = max(0.,min(span-1.5,.24*span))
        limit = min(limit,budget/max(1.e-12,np.linalg.norm(trial[i]-trial[k])))
    same(proof["step"],limit)
    shift = np.asarray(proof["shift"])
    same(shift,trial*limit)
    scale = proof["factor"]
    assert 0.<scale<=1.045
    offset = y[:,:2]-scale*(x[:,:2]+shift)
    same(offset,np.broadcast_to(offset[0],offset.shape))
    def complex_xy(v):
        v = np.asarray(v)
        return v[...,0]+1j*v[...,1]
    for e,(i,k) in enumerate(before["edges"]):
        ratio = complex_xy(y[k]-y[i])/complex_xy(x[k]-x[i])
        moved = complex_xy(before["handles"][e])*ratio
        same(after["handles"][e],np.column_stack([moved.real,moved.imag]))
    check_fit(after,proof)


def check_fit(after,proof):
    scale = proof["factor"]
    assert 0.<scale<=1.045
    graph = Graph(np.asarray(after["nodes"],float),tuple(map(tuple,after["edges"])),np.array(after["handles"]))
    p,w = arc_data(graph)
    p = p-np.average(p,axis=0,weights=w)
    radius = np.hypot(p[:,0]/9.,p[:,1]/9.2)
    rim = np.average(np.maximum(radius-.55,0.)**2,weights=w)
    mass = axis_quality(graph)["ideal_area"]
    same(proof["predicted_mass"],mass,1.e-12)
    same(proof["predicted_peripheral"],rim,1.e-12)
    cap = .94*LIMITS["generated_peripheral"][0]
    tick = min(1.045,72.*scale/mass)/(2**18)
    count = round(scale/tick)
    assert 0<count<2**18 and abs(count*tick-scale)<1.e-12
    assert mass<=72.+1.e-12 and rim<=cap+1.e-12
    if count<2**18-1:
        upper = np.maximum(radius*(count+1)/count-.55,0.)**2
        assert np.average(upper,weights=w)>=cap-1.e-12


def verify(folder,journal,pivot,priority,reserved):
    items = journal["items"]
    keys = [(k,h) for k,v in enumerate(items) for h in range(v["phases"])]
    with np.load(folder/"search"/"pixels.npz",allow_pickle=False) as data:
        ink = data["ink"]
        masks = [data[f"masks_{size}"] for size in (14,18,24)]
    def visible(k,c,h):
        return np.argwhere(masks[(c-1)//2][keys.index((k,h)),(c-1)%2])[:,::-1].astype(float)
    def physical(k,c,h):
        size = (14,18,24)[(c-1)//2]
        frame = vc.inverse_frame(ink[keys.index((k,h))],size)
        pitch = frame([1.,1.])-frame([0.,0.])
        return frame(visible(k,c,h)[:,::-1])-journal["phases"][h],pitch

    moved = set()
    for i,r in enumerate(journal["events"][-1]["edits"]):
        tag = pivot[i]
        local = items[tag]["local"]
        mixed = i+16 in reserved
        if mixed or any(local["score"]):
            assert r["action"]!="contact motion"
            if "torque" not in r:
                continue
            assert mixed and r["source"]==tag and not any(local["score"])
        else:
            assert r["action"]=="contact motion" and not r["missing"]
        nodes = np.asarray(local["axis"]["nodes"])
        drift = np.zeros_like(nodes[:,:2])
        for h in (0,1):
            for c in range(1,7):
                cloud,_ = physical(tag,c,h)
                drift += (-1 if c%2 else 1)*(weights(nodes,cloud)@cloud)
        same(r["drift"],drift/6.,1.e-12)
        others = sorted((j for j in range(4) if j!=i),key=lambda j:tuple(priority[j]))
        contributions = []
        for j,v in zip(others,r["contacts"],strict=True):
            rival = pivot[j]
            w = winner(journal["table"]["records"],tag,rival)
            assert tuple(v["witness"])==w
            score,c,h,b,own,idx = w
            xy,pitch = physical(tag,c,h)
            density,away = contact(nodes,visible(tag,c,h),visible(rival,c,b),xy,pitch,own,idx)
            same(v["density"],density,1.e-12)
            same(v["away"],away,1.e-12)
            contributions.append(np.asarray(v["away"])*score**12)
        force = [fsum(row) for row in np.asarray(contributions).reshape(3,-1).T]
        same(r["force"],np.reshape(force,drift.shape),1.e-12)
        if mixed:
            continue
        target = items[i+16]["local"]["axis"]
        if "torque" in r:
            target = r["torque"]["input"]
        if "distribution" in r:
            from verify_turn_distribution import verify as check_turn
            proof = r["distribution"]
            check_turn(proof,target,r["blur"])
            target = proof["input"]
        check_graph(local["axis"],target,r)
        moved.add(16+i)
    return moved
