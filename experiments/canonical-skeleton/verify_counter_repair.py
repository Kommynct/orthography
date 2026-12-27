"""D9 clean restart from exported programs, without the source fixture."""
from pathlib import Path
import sys

import numpy as np

import verify_fork_repair as audit
from counter_observations import guards
from feasibility_observations import a


def view(g,i,row):
    if i>=2:
        return audit.view(g,i,row)
    double = i==0 and g["axes"][0]["key"][1]==2
    sites = [[12.375,12]] if i else [[10.6875,12],[14.0625,12]][:1+double]
    probes = dict(root=(sites[0],True),far=([6.375 if i else 6.1875,12],True),
                  middle=([15.46875 if i else 12.375,12],True))
    if i==0:
        probes["opposite"] = ([18.5625,12],double)
    return check_view(row,sites,probes,[1,len(sites)],int(not double))


def check_view(row,sites,probes,top,count):
    assert len(row["extraction"])==2
    assert set(row["probes"])==set(probes) and len(row["values"])==6
    errors,ok = [],[]
    for h,name in enumerate(("ink","filtered","normalized","threshold","raw","minimized")):
        if row["values"][h]!=top:
            errors.append([name,"topology"])
        for key,(site,want) in probes.items():
            test = row["probes"][key]
            assert test["point"]==site and test["expected"]==want and len(test["values"])==6
            if test["values"][h]!=want:
                errors.append([name,key])
        if h<4:
            continue
        obs = row["extraction"][h-4]
        hubs = obs["junction_pixels"]
        located = not sites and not hubs
        if sites and hubs:
            d = np.linalg.norm(np.array(hubs)[:,None]-np.array(sites),axis=2)
            located = d.min(0).max()<=1. and d.min(1).max()<=1.
        assert obs["incidence"]==(located and obs["terminal_pixels"]==count and not obs["isolated"])
        if not obs["incidence"] or obs["topology"]!=top:
            errors.append([name,"incidence"])
        if sites:
            if not obs["link"]["linked"]:
                errors.append([name,"link"])
            else:
                assert len(hubs)==len(sites)
                if count==3:
                    assert sorted(obs["link"]["assignment"])==[0,1,2]
        elif count==2 and not obs["straddle"]:
            errors.append([name,"straddle"])
        active = [z for z in errors if z[0] not in ("raw","minimized") or z[0]==name]
        assert obs["loss"]==(active[0] if active else None)
        ok.append(not active)
    assert row["losses"]==errors and row["first_loss"]==(errors[0] if errors else None)
    return tuple(ok)


def inspect(g):
    n = g["axes"][0]["incidence"]["cycles"]
    assert n in (1,2)
    keys = [v["key"] for v in g["axes"]]
    assert keys==[[1,1,"3/4"] if n==1 else [0,2],[1,1,"33/32"],[2,"segment"],[0,1]]
    return audit.prior.inspect_guard(g,view_check=view,holes=(n,1,0,1))


def prescribed(group,h):
    pair,rooted,taper,plain = [z["s"].graph for z in group]
    for z in group:
        s = z["s"]
        assert s.precision==1e-9 and s.added.is_empty and s.cut.is_empty
    for g,r in ((pair,.90625),(rooted,1.0625),(plain,1.03125)):
        assert (g.nodes[:,2]==r).all()
    ring = ((0,1),(1,2),(2,3),(3,0))
    assert plain.edges==ring and rooted.edges==ring+((0,4),)
    assert pair.edges==rooted.edges+((4,5),(5,6),(6,7),(7,4))*h
    assert not pair.handles[4].any() and not rooted.handles[4].any()
    assert taper.edges==((0,1),) and not taper.handles.any()
    assert np.array_equal(taper.nodes,[[6.75,12,1.25],[17.25,12,.9375]])
    assert np.array_equal(pair.nodes[:,:2],[[10.6875,12],[8.4375,8.8125],[6.1875,12],
        [8.4375,15.1875],[14.0625,12],[16.3125,8.8125],[18.5625,12],[16.3125,15.1875]][:5+3*h])
    assert np.array_equal(rooted.nodes[:,:2],[[12.375,12],[9.375,8.625],[6.375,12],
        [9.375,15.375],[18.5625,12]])
    assert np.array_equal(plain.nodes[:,:2],[[16.6875,12],[12,7.875],[7.3125,12],[12,16.125]])
    quarters = [(pair,0,1.25,1.75),(rooted,0,1.625,1.875),(plain,0,2.5625,2.25)]
    if h:
        quarters.append((pair,5,-1.25,1.75))
    for g,offset,x,y in quarters:
        dirs = [[0,-y],[-x,0],[0,y],[x,0]]
        for k,(p,_) in enumerate(list(a.curves(g))[offset:offset+4]):
            assert np.array_equal(p[1]-p[0],dirs[k]) and np.array_equal(p[3]-p[2],dirs[(k+1)%4])


def confirm(groups,checks):
    return audit.extension(groups,checks,(18.5625,12),earlier=1,removed=1,added=1)


if __name__=="__main__":
    if not __debug__ or len(sys.argv)!=3 or sys.argv[2] not in ("restart","verify"):
        raise ValueError("D9 verification mode")
    out = Path(sys.argv[1])
    if sys.argv[2]=="restart":
        audit.restart(out,program=prescribed,observe=guards,validate=inspect,edit_check=confirm)
    else:
        audit.verify(out,validate=inspect)
