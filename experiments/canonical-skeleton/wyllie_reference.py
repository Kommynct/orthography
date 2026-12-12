"""Pre-outcome Wyllie reference-image and schedule confound certification."""
import hashlib,io,json,posixpath,re,sys,tempfile,zipfile,xml.etree.ElementTree as ET
from collections import Counter
from pathlib import Path
import numpy as np
from PIL import Image
from wyllie_design import download,projection,seq,M,R,P,design_admission,SHA
from geometry_observer import optical_distances
ROOT=Path(__file__).parent
SOURCE=ROOT/"results/recognition-source/recognition-source-wyllie-20261212-04/source.json"
RD="{http://schemas.microsoft.com/office/spreadsheetml/2017/richdata}"
RR="{http://schemas.microsoft.com/office/spreadsheetml/2022/richvaluerel}"
def asset_map(z):
    meta=ET.fromstring(z.read("xl/metadata.xml"))
    future=meta.find(M+"futureMetadata");value=meta.find(M+"valueMetadata")
    if future.get("name")!="XLRICHVALUE":raise ValueError("metadata type")
    rich=ET.fromstring(z.read("xl/richData/rdrichvalue.xml"))
    structure=ET.fromstring(z.read("xl/richData/rdrichvaluestructure.xml"))
    s=structure.find(RD+"s")
    if s.get("t")!="_localImage" or [k.get("n") for k in s]!=["_rvRel:LocalImageIdentifier","CalcOrigin"]:raise ValueError("rich structure")
    rel=ET.fromstring(z.read("xl/richData/richValueRel.xml"))
    rmap={x.get("Id"):x.get("Target") for x in ET.fromstring(z.read("xl/richData/_rels/richValueRel.xml.rels"))
          if x.get("Type","").endswith("/image") and x.get("TargetMode")!="External"}
    sheet=ET.fromstring(z.read("xl/worksheets/sheet1.xml"))
    cells={c.get("r"):c for c in sheet.iter(M+"c")}
    result={}
    for i in range(24):
        vm=int(cells["B"+str(i+16)].get("vm"))-1
        rc=value[vm].find(M+"rc")
        if rc.get("t")!="1":raise ValueError("wrong metadata type")
        idx=int(future[int(rc.get("v"))].find(".//"+RD+"rvb").get("i"))
        rv=rich[idx]
        if rv.get("s")!="0":raise ValueError("rich structure index")
        ident=int(rv.find(RD+"v").text)
        rid=rel[ident].get(R+"id")
        path=posixpath.normpath("xl/richData/"+rmap[rid])
        if not re.fullmatch(r"xl/media/image[0-9]+\.jpeg",path):raise ValueError("image path")
        result[i]=path
    if len(set(result.values()))!=24:raise ValueError("image collision")
    return result
def geom(p):
    prior=json.loads(SOURCE.read_text())
    expected={i["path"]:i["sha256"] for i in prior["images"]}
    masks={};report=[]
    with zipfile.ZipFile(p) as z:
        mapping=asset_map(z)
        for i,path in mapping.items():
            b=z.read(path);sha=hashlib.sha256(b).hexdigest()
            if sha!=expected[path]:raise ValueError("image SHA mismatch")
            with Image.open(io.BytesIO(b)) as im:
                if im.size!=(300,300) or im.format!="JPEG":raise ValueError("source dimensions")
                lum=np.asarray(im.convert("L"),dtype=np.float32)/255
                edge=np.r_[lum[0,:],lum[-1,:],lum[:,0],lum[:,-1]]
                fg=lum<.5
                y,x=np.where(fg)
                if not len(x):raise ValueError("no glyph")
                thumb=np.asarray(im.convert("L").resize((20,20),Image.Resampling.BOX))
                picture=["".join("#" if v<100 else "+" if v<180 else "." if v<235 else " " for v in row) for row in thumb]
                report.append({"code":i if i<16 else i-16,"kind":"LETTER" if i<16 else "DIGIT","path":path,"sha256":sha,
                  "mode":im.mode,"edge_luminance":float(edge.mean()),"dark_fraction":float(fg.mean()),
                  "bbox":[int(x.min()),int(y.min()),int(x.max()+1),int(y.max()+1)],"thumbnail":picture})
                # No recentering or size normalization: full source canvas, common downsample.
                if i<16:
                    g=im.convert("L").resize((90,90),Image.Resampling.LANCZOS)
                    masks[str(i)]=1-np.asarray(g,dtype=np.float32)/255
    d=optical_distances(masks,labels=[str(i) for i in range(16)])
    return d,report
def confounds(rows):
    out=Counter();stream=Counter()
    for r in rows:
        p=int(r["Target Position"])-1;s=[x for x in seq(r) if x is not None and x!=""]
        out[(r["Target Position"],r.get("Distractor Type","-"),r["Target Type"],r["Native Language"],r.get("Block Type","-"))]+=1
        stream[(len(s),len(set(s)),int(s[p-1].startswith("DIGIT_")),int(s[-1].startswith("DIGIT_")))]+=1
    return {"position_condition_cross":[[*k,v] for k,v in sorted(out.items())],
            "stream_length_unique_preceding_digit_final_digit":[[*k,v] for k,v in sorted(stream.items())]}
def main(out):
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/"source.xlsx";download(p)
        rows,_=projection(p)
        d,report=geom(p)
        obj={"status":"SOURCE_REFERENCE_ONLY","sha256":SHA,"protected_outcomes_read":False,"outcomes_read":False,
             "independent_qualified":False,"images":report,"distance_proxy":d.tolist(),
             "schedule":{k:confounds([r for r in v if r.get("Block Title")=="EXPERIMENT"]) for k,v in rows.items()}}
        Path(out).write_text(json.dumps(obj,indent=2,ensure_ascii=False,allow_nan=False)+"\n")
if __name__=="__main__":main(sys.argv[1])
