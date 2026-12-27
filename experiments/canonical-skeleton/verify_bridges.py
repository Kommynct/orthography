"""Characterize archived bridges after verification, never inside a worker."""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image,ImageDraw

HISTORY = "response-audit-20261227-33"
DIGESTS = {
    "index.json": "4b01c7e5e82c1ad0c5676075b5b07328c87a1f562db192b0fff1b908d0b292ae",
    "verification.json": "eeb8a3f20eccdd9950179bb2477efb44557953746fcedb6cf26b22a3e7e8e9b8",
    "A/search/response.json": "6cec21f7260da1c42df79e32d3ad0f3cb7ebe4e20d6e8ce7f0f2dd66829ed8c3",
    "A/search/pixels.npz": "f166b31c6f3f0c225a66190a07885329cd99b8b07f267a9fe71407a51dab1b51",
    "B/search/response.json": "c61462a7066a9fb8dedf41ae45f3a634d8dd572ac55fb2e3c2e1e302eba886a2",
    "B/search/pixels.npz": "113de62bf158146022235290ecf37977e86ace6cc1b68f8cc3cabc1701a53e33",
    "C/search/response.json": "789f533daed85f94b869e55a2f8e45a32f69dc56abaa7e35e0ca4bc760430dc1",
    "C/search/pixels.npz": "3e0cb71b070637ee083f911fdbbb82de61eee4650fa78c390b9b27b3f348eaca"
}


def classify(mask):
    """Delete individual pixel edges. Ignore a diagonal with an elbow."""
    adjacent = {tuple(v):set() for v in np.argwhere(mask).tolist()}
    for y,x in adjacent:
        for r in range(y-1,y+2):
            for c in range(x-1,x+2):
                if ((r,c)==(y,x) or (r,c) not in adjacent or
                    (r!=y and c!=x and ((r,x) in adjacent or (y,c) in adjacent))):
                    continue
                adjacent[y,x].add((r,c))
    def reach(start,skip=None):
        seen = {start}
        queue = [start]
        for p in queue:
            for v in adjacent[p]-seen:
                if (p,v)==skip or (v,p)==skip:
                    continue
                seen.add(v)
                queue.append(v)
        return seen
    pending = set(adjacent)
    count = 0
    while pending:
        pending -= reach(min(pending))
        count += 1
    links = sorted((p,q) for p in adjacent for q in adjacent[p] if p<q)
    assert 2*len(links)==sum(map(len,adjacent.values()))
    degrees = {p:len(v) for p,v in adjacent.items()}
    hubs = sorted(p for p,d in degrees.items() if d>=3)
    ordinary = count==1 and len(hubs)==2 and all(d in (2,3) for d in degrees.values())
    bridges = [(p,q) for p,q in links if q not in reach(p,(p,q))]
    rank = len(links)-len(adjacent)+count
    kind = "other"
    if ordinary:
        assert rank==2
        kind = "connector" if bridges else "shared"
        if bridges:
            endpoints = [x for e in bridges for x in e]
            assert all(endpoints.count(p)==1 for p in hubs)
            assert all(endpoints.count(p)==2 for p in set(endpoints)-set(hubs))
    return dict(components=count,rank=rank,hubs=hubs,bridges=bridges,kind=kind,
                tips=sum(v==1 for v in degrees.values()),isolated=sum(v==0 for v in degrees.values()))


def inspect(root,prior):
    folder = root.parent/HISTORY if prior else root
    def verified(p):
        data = (folder/p).read_bytes()
        if prior:
            assert sha256(data).hexdigest()==DIGESTS[p]
        return data
    assert json.loads(verified("verification.json"))["verified"]
    index = json.loads(verified("index.json"))
    if prior:
        assert index["source"]=="0a7b81dacff308c64f113548e3726b9eca730cad"
        assert index["request"]=="581ba2c9567a3e35cdc69e9ce7442d456c25a1e9" and str(index["run"])=="52088481391"
    cases = []
    for arm in "ABC":
        log = json.loads(verified(arm+"/search/response.json"))["journal"]
        keys = [(k,h) for k,item in enumerate(log["items"]) for h in range(item["phases"])]
        assert len(keys)==log["cost"]==35
        with np.load(BytesIO(verified(arm+"/search/pixels.npz")),allow_pickle=False) as archive:
            images = {s:archive[f"masks_{s}"] for s in (14,18,24)}
        for tag,item in enumerate(log["items"]):
            local = item["local"]
            graph = local["axis"]
            if len(graph["edges"])-len(graph["nodes"])!=1:
                continue
            counts = np.bincount(np.ravel(graph["edges"]))
            if sorted(counts[counts!=2])!=[3,3]:
                continue
            for z in local["optical"]:
                h,size = z["phase"],z["size"]
                for c,kind in enumerate(("raw","minimized")):
                    mask = images[size][keys.index((tag,h)),c].astype(bool)
                    rec = classify(mask)
                    assert len(rec["hubs"])==len(z["junctions"][c])
                    assert rec["components"]==z["topology"][4+c][0]
                    row = dict(arm=arm,tag=tag,size=size,phase=h,stage=kind,
                               incidence=z["incidence"][c],linked=z["linked"][c],
                               holes=z["topology"][4+c][1],**rec)
                    im = np.full((*mask.shape,3),255,np.uint8)
                    im[mask] = (14,24,31)
                    for pair in rec["bridges"]:
                        for u in pair:
                            im[u] = (0,143,184)
                    for u in rec["hubs"]:
                        im[u] = (206,14,71)
                    cases.append((row,im))
    if prior:
        assert len(cases)==72
    name = "prior-bridges" if prior else "bridges"
    results = dict(request=index["request"],rows=[z for z,m in cases])
    if prior:
        results.update(archive="0bf9069c95c47496cb44da54ee2047ebb0e74b0f",digests=DIGESTS)
    (root/(name+".json")).write_text(json.dumps(results,allow_nan=False,indent=2)+"\n")
    if not cases:
        return
    page = Image.new("RGB",(6*198,42+184*((len(cases)+5)//6)),"white")
    pen = ImageDraw.Draw(page)
    pen.text((4,5),("E8a" if prior else "Current")+" masks. Red junctions, blue pixels on cut edges. "
             "Shared means three paths between two junctions. Other includes malformed extractions.",fill="black")
    for k,(entry,im) in enumerate(cases):
        x,y = (k%6)*198,42+(k//6)*184
        pen.text((x+2,y),"{arm}{tag} p{phase} {size} {stage}  {kind}".format(**entry),fill="black")
        page.paste(Image.fromarray(im).resize((160,160),Image.Resampling.NEAREST),(x+5,y+16))
    page.save(root/(name+".png"))


if __name__=="__main__":
    assert __debug__ and len(sys.argv)==2
    for historical in (True,False):
        inspect(Path(sys.argv[1]),historical)
