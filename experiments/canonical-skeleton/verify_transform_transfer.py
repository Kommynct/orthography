"""Rebuild held transforms and validate them independently of construction and primary reduction."""
from hashlib import sha256
from pathlib import Path
import resource
import sys
from time import perf_counter

import numpy as np

from feasibility_observations import d, t
from response_audit import read, save
from verify_joint_feasibility import ARMS, MOVES, PAIRS, index, saved, tables
from verify_fork_repair import compare


def panel(record):
    seed = bytes.fromhex(record["entropy"])
    assert len(seed)==96
    result = []
    for j in range(0,len(seed),4):
        u,v = [(int.from_bytes(seed[k:k+2],"big")+.5)/65536 for k in (j,j+2)]
        angle = 15*(j//4)+3.75+7.5*u
        interior = .67+.83*v
        extra = (interior,1.5) if j%8 else (1.5,interior)
        for x,y in [(0.67,1.5),(1.,1.),(1.5,.67),extra]:
            result += [[x,y,False,angle],[x,y,True,angle]]
    assert result==record["matrices"] and len(result)==192 and len(set(map(tuple,result)))==192
    assert not set(np.asarray(d.GRID)[:,3]).intersection(z[3] for z in result)
    return np.array(result,float)


def reload(source):
    full = []
    for name in ARMS:
        states = read(source/(name+".json"))
        t.reload_bytes(saved(states))
        group = []
        with np.load(source/(name+"-audit-pixels.npz"),allow_pickle=False) as f:
            values = [f["masks_"+s] for s in ("14","18","24")]
            assert all(z.shape==(4,33,2,64,64) for z in values)
        for i,record in enumerate(states):
            assert record["identity"]==i and record["operation"]==name
            group.append(dict(s=t.f.restore(record["state"]),
                    phases=[dict(stages=[x[i,h] for x in values]) for h in range(33)]))
        full.append(group)
    return full


def independently(source,grid):
    begin = perf_counter()
    rows = index(source)
    folder = source/"transfer"
    full = reload(source)
    primary = read(folder/"measurement.json")
    proof = d.verify(full,folder,expected_groups=4,within=True,phase_count=33,
                     filename="supplement.npz",extra_grid=grid)
    work = primary["work"]
    assert proof["requests"]==work["point_requests"]==3184
    assert proof["hits"]==work["cache_hits"] and proof["transforms"]==work["directed_transform_scores"]
    assert all(proof[k]<=1e-12 for k in ("dense_error","winner_error","direction_error","selected_error"))
    def align(z):
        return z.reshape(6,4,6535,*z.shape[2:]).swapaxes(0,1).reshape(4,39210,*z.shape[2:])
    with (np.load(folder/"supplement.npz",allow_pickle=False) as f,
          np.load(folder/"verified.npz",allow_pickle=False) as v):
        assert f["keys"].tolist()==v["keys"].tolist()==[[i,k,h,h] for i,k in PAIRS for h in range(4)]
        directed,reverse,choice,ties = [align(f[k]) for k in ("directed","reverse","choices","tie_counts")]
        alt = align(v["maxima"])
        compare(directed,alt)
        compare(directed,align(v["selected"]))
        score = directed.max(-1)
        compare(score,align(v["dense"]))
        compare(score,align(v["winner"]))
        assert choice.shape==directed.shape==(4,39210,2)
        assert ties.shape==(4,39210,2,2) and np.all(ties[...,0]<=ties[...,1])
        assert 1<=ties.min()<=ties.max()<=len(grid) and 0<=choice.min()<=choice.max()<len(grid)
        ties_at = (ties>1).sum((0,1,2))
        turns = align(f["transform"])
        assert np.array_equal(align(f["values"]),score) and np.array_equal(reverse,directed.argmax(-1))
    old,original = tables(source)
    exposure = {}
    for h,n in enumerate(ARMS):
        worst = int(score[h].argmax())
        op = int(np.argmax(score[h]-old[h]))
        exposure[n] = dict(peak=score[h,worst],worst=worst,identity=rows[worst],
                  new=np.flatnonzero((score[h]>.74)&(old[h]<=.74)),
                  flags=int((score[h]>.74).sum()),overtook=int((score[h]>old[h]).sum()),
                  max_rise=score[h,op]-old[h,op],rise_row=op)
        for key,peaks in primary["panels"].items():
            witness = peaks[h]
            i,k = witness["source"],witness["target"]
            l,r = witness["phases"]
            ch = witness["channel"]
            ix = witness["transform"]
            if i>k:
                which = rows.index([k,i,ch,r,l])
            else:
                which = rows.index([i,k,ch,l,r])
            assert witness["arm"]==n and turns[h,which]==ix and bool(reverse[h,which])==(i<k)
            assert turns[h,which]==choice[h,which,int(i<k)]
            assert score[h,which]==witness["score"] and (folder/(key+".png")).stat().st_size>0
            if key=="witnesses":
                assert ch!="axis" and score[h,which]==score[h].reshape(6,6535)[:,1:].max()
            else:
                pair = PAIRS.index(tuple(sorted((i,k))))
                assert key=="pair-%d-%d"%PAIRS[pair] and score[h,which]==score[h].reshape(6,6535)[pair,1:].max()
    shifts = {}
    for u,v in MOVES:
        i,k = ARMS.index(u),ARMS.index(v)
        fixed = np.array([all(l>1 or u[l]==v[l] for l in row[:2]) for row in rows])
        for z in (directed,alt):
            compare(z[i,fixed],z[k,fixed])
        flip = reverse[i]!=reverse[k]
        shifts[u+"-"+v] = dict(direction_changes=int(flip.sum()),
                               winner_changes=np.flatnonzero(flip|(turns[i]!=turns[k])))
    save(folder/"turnover.json",dict(changes=shifts,directional_ties=ties_at,
         direction_gap_ties=int((np.abs(directed[...,0]-directed[...,1])<=1e-12).sum())))
    save(folder/"restart.json",dict(independent=proof,exposure=exposure,seconds=perf_counter()-begin,
         peak_KiB=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss))
    return np.hstack((old,score)),np.hstack((original,alt.max(2)))


def decisions(source,x,y):
    folder = source/"transfer"
    original = read(source/"control.json")
    moves = read(folder/"moves.json")
    rows = index(source)
    layers = np.array([0 if c=="axis" else 1 if max(p,r)<9 else 2 for _,_,c,p,r in rows])
    labels = np.r_[layers,layers+3]
    assert set(moves)==set(original["moves"]) and len(moves)==5
    arms = {k:saved(read(source/(k+".json"))) for k in ARMS}
    def excess(values):
        return float(max(0.,values.max()-.74))
    for u,v in MOVES:
        key = u+"-"+v
        i,k = ARMS.index(u),ARMS.index(v)
        fixed = np.tile([all(h>1 or u[h]==v[h] for h in row[:2]) for row in rows],2)
        move = moves[key]
        before,after = original["arms"][u],original["arms"][v]
        clear = x[i]<=.74
        passes = int((clear & ~fixed).sum())
        fails = int((~clear & ~fixed).sum())
        assert (move["at_risk"],move["incident_failures"])==(passes,fails)
        assert move["new"]==np.flatnonzero(clear & (x[k]>.74)).tolist()
        assert move["repaired"]==np.flatnonzero(~clear & (x[k]<=.74)).tolist()
        stable = not move["new"]
        improved = True
        assert move["fixed_error"]==max(compare(z[i,fixed],z[k,fixed]) for z in (x,y))
        for z in (x,y):
            for h in range(6):
                stable &= excess(z[i,labels==h])>=excess(z[k,labels==h])
            improved &= excess(z[i])-excess(z[k])>1e-6
        eligible = after["valid"] and after["retained"]
        feasible = bool(eligible and x[k].max()<=.74)
        advance = bool(original["moves"][key]["progress"] and eligible and stable and improved
                       and before["valid"] and before["retained"] and min(passes,fails)>0)
        replace = advance and feasible
        assert (move["progress"],move["replace"],move["preserved"],move["feasible"])==(
            advance,replace,stable,feasible)
        result = (folder/(key+"-state.json")).read_bytes()
        assert result==arms[v if replace else u]
        for name,blob in [("original",arms[u]),("trial",arms[v]),("result",result)]:
            assert sha256(blob).hexdigest()==move["checkpoint"][name]
    assert not list(folder.glob("*.stage"))
    # Require the shared passing barriers on the combined envelope of the two grids.
    envelope = x.reshape(4,2,-1).max(1)
    lost = envelope[:,:6535]>.74
    codes = lost.T@np.array([8,4,2,1])
    common = np.flatnonzero(codes==6)
    routes = {m:moves["00-"+m]["progress"] and moves[m+"-11"]["replace"] for m in ("10","01")}
    clear = bool(all(envelope[0,h]<=.74 for h,r in enumerate(rows) if 1 in r[:2]))
    initial = read(source/"verification.json")
    joint = (initial["opportunity"] and clear and len(common)>0 and not any(routes.values())
             and all(not moves["00-"+m]["progress"] for m in routes)
             and moves["00-11"]["replace"] and all(moves[m+"-11"]["replace"] for m in routes)
             and not any(moves["00-"+m]["replace"] for m in routes))
    result = dict(verified=True,rows=x.size,shared_patterns=np.bincount(codes,minlength=16),
                  clear=clear,common=common,routes=routes,coupled=joint,
                  replacements=[k for k,z in moves.items() if z["replace"]])
    save(folder/"verification.json",result)
    return result


def verify(out):
    base = read(out/"verification.json")
    assert base["verified"]
    submitted = base["decision"]["submitted"]
    assert submitted==(out/"trials").exists()
    from transform_transfer import transact
    grid = panel(read(out/"transfer.json"))
    status = {}
    for label in (("reference","trials") if submitted else ("reference",)):
        source = out/label
        x,y = independently(source,grid)
        transact(source)
        status[label] = decisions(source,x,y)
    if not submitted:
        save(out/"transfer-summary.json",dict(verified=True,grid=len(grid),rows=156840,
             additional_directional_maxima=313680,additional_verified_choices=313680,
             reference=status["reference"]["coupled"],trials=None,selected=None,selected_pass=False,
             flat=base["decision"]["flat"],transfer=False,flat_transfer=False))
        return
    with (np.load(out/"reference/transfer/supplement.npz",allow_pickle=False) as f,
          np.load(out/"trials/transfer/supplement.npz",allow_pickle=False) as g):
        for key in ("values","directed","choices","tie_counts","transform","reverse"):
            assert f[key][::4].tobytes()==g[key][::4].tobytes()
    selected = "00-"+base["decision"]["chosen"]
    save(out/"transfer-summary.json",dict(verified=True,grid=len(grid),rows=313680,
         additional_directional_maxima=627360,additional_verified_choices=627360,
         reference=status["reference"]["coupled"],trials=status["trials"]["coupled"],
         selected=selected,selected_pass=selected in status["trials"]["replacements"],
         flat=base["decision"]["flat"],
         transfer=bool(base["decision"]["joint"] and all(r["coupled"] for r in status.values())),
         flat_transfer=bool(base["decision"]["flat"] and base["decision"]["joint"] and
                            all(r["coupled"] for r in status.values()))))


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=2:
        raise ValueError("transfer verification mode")
    verify(Path(sys.argv[1]))
