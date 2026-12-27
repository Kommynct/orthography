"""Construction-only screening of a numerical block and its single-site controls."""
from time import perf_counter

import blind_worker
import recovery_screen as screen


def source_text(root):
    return screen.method(root)+"\n"+(root/"block_search.py").read_text()


def projection(search,data,folder,replay):
    assert len(search["blocks"])==len(search["sites"])==2
    assert search["sites"][0]!=search["sites"][1] and search["units"]<=1314
    if not replay:
        folder.mkdir()
        (folder/"GALLERY.md").write_text("# Construction observations\n\n"
            "[First site](first/GALLERY.md) · [Second site](second/GALLERY.md) · "
            "[Sealed ranking](../block-answer.json)\n\n"
            "At each site the numerical incumbent precedes its alternative. The ranking "
            "also tests all four combinations with independently crossed placements.\n")
    views = []
    for site,block,label in zip(search["sites"],search["blocks"],("first","second"),strict=True):
        member = data["members"][site]
        assert len(block["pool"])==2 and block["history"][-1]==block["pool"][0]["probe"]
        records = screen.project(block["pool"],member["state"]["precision"],folder/label,replay)
        views.append([dict(clouds=z["clouds"],veto=z["veto"] or z["area"]<=member["area"])
                      for z in records])
    return dict(sites=search["sites"],maps=data["maps"],pairs=data["pairs"],views=views)


def observe(source,data,folder,*,replay=False):
    then = perf_counter()
    search,worker = blind_worker.invoke(source,data)
    if search["abstain"]:
        assert search["reason"] and perf_counter()-then<=45
        return search,dict(generate=worker,seconds=perf_counter()-then)
    payload = projection(search,data,folder,replay)
    rank,other = blind_worker.invoke(source+"\npropose = rank_block\n",payload,
                                    timeout=max(.1,45-(perf_counter()-then)))
    search.update(selection=rank,active=rank["active"],attempts=[b["pool"][h]["program"]
                  for b,h in zip(search["blocks"],rank["picks"],strict=True)])
    elapsed = perf_counter()-then
    assert elapsed<=45
    return search,dict(generate=worker,rank=other,seconds=elapsed)
