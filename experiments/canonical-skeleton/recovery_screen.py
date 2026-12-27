"""Construction-only optical probes. No challenge, audit or verification imports."""
import json
from time import perf_counter

import numpy as np

import autonomous_free_geometry as q
import blind_worker

a = q.a
# Opposite oblique translations inside one analysis pixel. No audit phase index.
OFFSETS = ((0.,0.),(24/112/3,-24/112/4),(-24/112/3,24/112/4))


def assemble(proposal,original):
    if proposal["added"] or proposal["cut"]:
        raise ValueError("signed remainder")
    nodes = np.asarray(proposal["nodes"],float)
    curves = np.asarray(proposal["controls"],float)
    edges = tuple(map(tuple,proposal["edges"]))
    graph = a.Graph(nodes,edges,np.stack([a.as_handle(p) for p in curves]))
    if not np.array_equal([p for p,r in a.curves(graph)],curves):
        raise ValueError("changed handles")
    return q.f.State(graph,precision=original.precision)


def screens(pool,precision):
    """Return only construction measurements attainable from the trial itself."""
    result,figures = [],[]
    arrays = {}
    for h,item in enumerate(pool):
        s = assemble(item["program"],q.f.State(precision=precision))
        views,graphs,paths = [],[],[]
        for delta in OFFSETS:
            shifted = q.translated(s,np.array(delta)) if any(delta) else s
            region = shifted.region(q.v.FINE_TOL)
            paths.append(q.v.path(region))
            graphs.append(shifted.graph)
            views.append(a.describe(s.graph,allow_disconnected=True,region_override=region)
                         if not any(delta) else q.visible_description(region))
        first = views[0]
        physical = q.physical(s,first)
        clouds = [[first["points"]["axis"].tolist()]]
        clouds += [[d["points"][key].tolist() for d in views] for key in a.CHANNELS[1:]]
        veto = bool(physical["bad"] or physical["legacy"])
        result.append(dict(clouds=clouds,veto=veto,physical=physical,paths=paths,area=float(first["region"].area)))
        arrays[f"ink_{h}"] = np.stack([d["ink"] for d in views])
        arrays[f"masks_{h}"] = np.stack([d["stages"] for d in views])
        figures.append((f"probe {item['probe']}",graphs,views))
    return result,arrays,figures


def selection_input(data,site,records):
    return dict(site=site,maps=data["maps"],pairs=data["pairs"],
                views=[dict(clouds=v["clouds"],veto=v["veto"]) for v in records])


def method(root):
    return "\n".join((root/name).read_text() for name in ("recovery_method.py","path_response.py"))


def choose_source(source):
    return source+"\npropose = choose\n"


def observe(source,data,folder,*,replay=False):
    """Single adaptive boundary. Trusted renderer receives anonymous probes only."""
    begin = perf_counter()
    search,worker = blind_worker.invoke(source,data)
    if "pool" not in search:
        assert search["attempt"] is None and search["reason"]
        return search,dict(generate=worker,seconds=perf_counter()-begin)
    assert len(search["pool"])==5 and search["screened"]==49
    site = search["slot"]
    records = project(search["pool"],data["members"][site]["state"]["precision"],folder,replay)
    payload = selection_input(data,site,records)
    answer,ranker = blind_worker.invoke(choose_source(source),payload,
                                       timeout=max(.1,45-(perf_counter()-begin)))
    candidate = search["pool"][answer["selected"]]
    search.update(selection=answer,attempt=candidate["program"],curvatures=candidate["curvature"])
    assert perf_counter()-begin<=45
    return search,dict(generate=worker,rank=ranker,seconds=perf_counter()-begin)


def project(pool,precision,folder,replay):
    records,arrays,figures = screens(pool,precision)
    if not replay:
        folder.mkdir()
        np.savez_compressed(folder/"pixels.npz",**arrays)
        a.charts(figures,folder)
        (folder/"GALLERY.md").write_text("# Construction probes\n\n"
            "Edited member only, in shortlist order. The first row is the proxy leader. "
            "Columns use nominal, (1/3, −1/4) and (−1/3, 1/4) analysis pixels. "
            "Each extraction triplet is 14, 18 and 24 px. These probes cannot replace a group.\n\n"+
            "\n\n".join(f"![{label}]({label}.png)" for label in
                ("controls","generated-axes","raw-controls","minimized-controls"))+"\n")
        (folder/"observations.json").write_text(json.dumps(dict(offsets=OFFSETS,records=records),
               default=lambda x:x.tolist(),allow_nan=False,separators=(",",":"))+"\n")
    else:
        with np.load(folder/"pixels.npz",allow_pickle=False) as saved:
            assert set(saved.files)==set(arrays)
            for key,value in arrays.items():
                old = saved[key]
                assert old.shape==value.shape and old.dtype==value.dtype and old.tobytes()==value.tobytes()
        assert json.loads((folder/"observations.json").read_text())==json.loads(json.dumps(
            dict(offsets=OFFSETS,records=records),default=lambda x:x.tolist(),allow_nan=False))
    return records
