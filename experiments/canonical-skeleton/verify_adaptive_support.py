"""Recover the support decision from archived probes and path witnesses."""
import numpy as np

from verify_joint_feasibility import inspect_guard


def inspect(g):
    holes = []
    for ax in g["axes"]:
        info = ax["incidence"]
        d = info["degrees"]
        count = sum(d)//2-len(d)+info["components"]
        assert sum(d)%2==0 and count==info["cycles"]
        assert sum(k>=3 for k in d)==len(ax["sites"])
        assert d.count(1)==info["terminals"] and ax["chord_error"]>=0
        assert ax["key"] is not None or ax["uncertified"]
        if not ax["uncertified"]:
            assert len(ax["holes"])==count and info["components"]==1
            assert all(clearance>1 for point,clearance in ax["holes"])
        for i,(point,_) in enumerate(ax["holes"]):
            assert ax["probes"][f"space{i}"]==[point,False]
        for i,sign,fraction,y in ax["signs"]:
            assert sign in (-1,1) and 0<fraction<1 and y>1+ax["chord_error"]
            assert ax["probes"][f"depth{i}.{sign}"][1]
        holes.append(count)

    def verify(group,i,row):
        ax = group["axes"][i]
        expect = [1,holes[i]]
        supported = np.ones(6,bool)
        assert len(row["values"])==6 and set(row["probes"])==set(ax["probes"])
        for n,v in enumerate(row["values"]):
            supported[n] = v==expect
        for name,x in row["probes"].items():
            assert [x["point"],x["expected"]]==ax["probes"][name]
            assert len(x["values"])==6 and all(type(value)==bool for value in x["values"])
            supported &= np.array(x["values"])==x["expected"]
        assert len(row["extraction"])==2
        answers = []
        for n,e in enumerate(row["extraction"]):
            a,b = np.asarray(ax["sites"]),np.asarray(e["junction_pixels"])
            mates = all(any(np.linalg.norm(x-y)<=1. for y in b) for x in a)
            mates &= all(any(np.linalg.norm(x-y)<=1. for x in a) for y in b)
            incidence = mates and not e["isolated"] and e["terminal_pixels"]==ax["incidence"]["terminals"]
            assert e["incidence"]==incidence
            w = e["link"]
            linked = w["status"]=="matched"
            if linked:
                perm = w["node_map"]
                assert sorted(perm)==list(range(len(perm))) and w["position"]>=0
                paths = w["path_map"]
                assert sorted(v[0] for v in paths)==list(range(len(paths)))
                assert all(s in (-1,1) and 0<=u<=1 for j,s,u in paths)
                assert len(w["depths"])==len(ax["signs"]) and len(w["end_dots"])%2==0
                linked = min(w["depths"]+w["end_dots"],default=1.)>0
            assert w["linked"]==linked
            verdict = bool(supported[:4].all() and supported[n+4] and incidence and e["topology"]==expect and linked)
            assert (e["loss"] is None)==verdict
            answers.append(verdict)
        assert (row["first_loss"] is None)==all(answers)
        return tuple(answers)

    return inspect_guard(g,view_check=verify,holes=holes)
