"""Post-seal diagnosis only. Never imported by the constructor.

Rescan the pinned, retired E7a development masks and report what changes
when diagonal neighbors are joined *after* filling the exterior.
"""
from hashlib import sha256
from io import BytesIO
import json
from pathlib import Path
import sys

import numpy as np
from PIL import Image,ImageDraw
from scipy import ndimage as ndi

from skeleton_geometry import topology


HISTORY = "response-audit-20261227-31"
DIGESTS = {
    "index.json":"9fd0dcb514cf199155740ca0078bb0c820e0e9dd1b723c1c0e135c93a3855fa0",
    "verification.json":"c202b0eb41e3709c2a2413bfe2ce26679df06a4c8b02b61c4253994b9d3154cf",
    "A/search/response.json":"04b289e1a6f0aee23a97b855992d5a3cc3be8d7df6f6f632fecb6451aceca4a5",
    "A/search/pixels.npz":"87c9d47156c46839036a024a0750a70cb3c27af256d78d6c29c9783582217ae0",
    "B/search/response.json":"fe8a98be5be82dd0cb6ca270d83726c2262d77821f7b44ee170e036dc7deb9d3",
    "B/search/pixels.npz":"b78b105e28af091f39e800982b576b32c44036f3059a234852528662ef595a00",
    "C/search/response.json":"72621ae2dde778da5c63cca930dca790e9f39ea8abb5696d4e6e72de2ddbb582",
    "C/search/pixels.npz":"95282b74a5ba5f6467a3b0d319910b2d2a33ae6b146065104e4a5311171910af",
}


def fill(mask,corners):
    """Independent flood fill. Zero means background, no implicit exterior."""
    rows,cols = mask.shape
    labels = np.zeros(mask.shape,np.int32)
    count = 0
    offsets = [(0,1),(1,0),(0,-1),(-1,0)]
    if corners:
        offsets += [(1,1),(1,-1),(-1,-1),(-1,1)]
    for y,x in zip(*np.nonzero(mask),strict=True):
        if labels[y,x]:
            continue
        count += 1
        stack = [(int(y),int(x))]
        labels[y,x] = count
        while stack:
            yy,xx = stack.pop()
            for dy,dx in offsets:
                i,j = yy+dy,xx+dx
                if 0<=i<rows and 0<=j<cols and mask[i,j] and not labels[i,j]:
                    labels[i,j] = count
                    stack.append((i,j))
    return labels,count


def examine(mask):
    assert mask.ndim==2 and np.array_equal(mask,mask.astype(bool))
    mask = mask.astype(bool)
    exterior,n = fill(~np.pad(mask,1),False)
    holes = exterior[1:-1,1:-1]>1
    labels,four = fill(holes,False)
    _,eight = fill(holes,True)
    components = fill(mask,True)[1]
    assert four==n-1 and topology(mask)==(components,eight)
    assert np.array_equal(holes,ndi.binary_fill_holes(mask)&~mask)
    assert four==ndi.label(holes,ndi.generate_binary_structure(2,1))[1]
    assert eight==ndi.label(holes,np.ones((3,3),bool))[1]
    contacts = []
    for u,v in ((0,1),(1,0)):
        left,right = labels[:-1,u:u+mask.shape[1]-1],labels[1:,v:v+mask.shape[1]-1]
        for y,x in zip(*np.nonzero((left>0)&(right>0)&(left!=right)),strict=True):
            contacts.append([[int(y),int(x+u)],[int(y+1),int(x+v)]])
    assert (four>eight)==bool(contacts)
    rgb = np.full((*mask.shape,3),255,np.uint8)
    rgb[mask] = 0
    rgb[labels==1] = [143,206,244]
    rgb[labels>1] = [144,226,180]
    for pair in contacts:
        for p in pair:
            rgb[tuple(p)] = [234,90,25]
    return dict(components=components,edge=four,corner=eight,contacts=contacts,
                mask_sha256=sha256(mask.tobytes()).hexdigest()),rgb


def recount(folder,log):
    """Read the sealed development arrays without a new projection."""
    out = []
    items = log["items"]
    keys = [(k,h) for k,v in enumerate(items) for h in range(v["phases"])]
    assert len(keys)==35
    with np.load(folder/"pixels.npz",allow_pickle=False) as f:
        pixels = {s:f[f"masks_{s}"] for s in (14,18,24)}
    for tag,v in enumerate(items):
        for z in v["local"]["optical"]:
            for c,kind in enumerate(("raw","minimized")):
                h,size = z["phase"],z["size"]
                data,_ = examine(pixels[size][keys.index((tag,h)),c])
                assert [data["components"],data["corner"]]==z["topology"][4+c]
                out.append(dict(tag=tag,phase=h,size=size,kind=kind,**data))
    assert len(out)==210
    return out


def history(root):
    prior = root.parent/HISTORY
    def verified(path):
        data = (prior/path).read_bytes()
        assert sha256(data).hexdigest()==DIGESTS[path]
        return data
    index = json.loads(verified("index.json"))
    assert index["source"]=="c308f9a6501518cc9b37303f0396b09d536dc9f5"
    assert index["request"]=="6bfbcc50c9db0d2116bf2536be6b1b8c843263a1" and str(index["run"])=="52084810153"
    assert json.loads(verified("verification.json"))["verified"]
    rows = []
    images = []
    for arm in "ABC":
        log = json.loads(verified(arm+"/search/response.json"))["journal"]
        keys = [(k,h) for k,item in enumerate(log["items"]) for h in range(item["phases"])]
        assert len(keys)==log["cost"]==35
        with np.load(BytesIO(verified(arm+"/search/pixels.npz")),allow_pickle=False) as f:
            pixels = {size:f[f"masks_{size}"] for size in (14,18,24)}
        for slot,edit in enumerate(log["events"][-1]["edits"]):
            if edit["action"]!="share wall":
                continue
            tag = 16+slot
            item = log["items"][tag]
            assert item["phases"]==2
            for z in item["local"]["optical"]:
                h,size = z["phase"],z["size"]
                for c,kind in enumerate(("raw","minimized")):
                    data,rgb = examine(pixels[size][keys.index((tag,h)),c])
                    assert [data["components"],data["corner"]]==z["topology"][4+c]
                    rows.append(dict(arm=arm,tag=tag,phase=h,size=size,kind=kind,
                                     linked=z["linked"][c],incidence=z["incidence"][c],**data))
                    images.append(rgb)
    assert len(rows)==60 and all(im.shape==(64,64,3) for im in images)
    ids = {(r["arm"],r["tag"],r["phase"],r["size"],r["kind"]) for r in rows}
    assert len(ids)==60
    result = dict(archive="6469cadd0e4afb994a6f4dc02e2af477759e5c9d",inputs=DIGESTS,rows=rows)
    (root/"connectivity.json").write_text(json.dumps(result,allow_nan=False,indent=2)+"\n")
    print("Retired development masks checked",len(rows),flush=True)
    width,height = 236,218
    page = Image.new("RGB",(6*width,10*height+36),"white")
    draw = ImageDraw.Draw(page)
    draw.text((6,6),"E7a archived pixels. Black = skeleton. Blue and green = separate interiors by edges. "
              "Orange = interior pixels joined at a corner. Counts show edge / corner.",fill="black")
    for i,(r,im) in enumerate(zip(rows,images,strict=True)):
        x,y = (i%6)*width,36+(i//6)*height
        label = "{arm}{tag} p{phase}   {size} {kind}    {edge} / {corner}".format(**r)
        draw.text((x+5,y+1),label,fill="black")
        page.paste(Image.fromarray(im).resize((192,192),Image.Resampling.NEAREST),(x+7,y+20))
    page.save(root/"connectivity.png")


if __name__=="__main__":
    assert __debug__ and len(sys.argv)==2
    folder = Path(sys.argv[1])
    assert json.loads((folder/"verification.json").read_bytes())["verified"]
    history(folder)
