"""Independent stimulus-generation and word-superiority source-only checks."""
import hashlib,json,tempfile,zipfile,re
from pathlib import Path
from collections import Counter
import numpy as np
from scipy.ndimage import zoom
from scipy.io import loadmat
from rtnet_run import gate,source_images
from rtnet_source_audit import SPECS,download
from rtnet_schedule_audit import CONDITIONS
from rtnet_geometry_audit import get_mnist,idx_images,idx_labels
from rtnet_noise import background

WSE={
 "stimulus_code":("gdyqv",29422,"c966c88fe5c0f47a1a81b64c5d857af24f0c5f51f90601b82804ba0cc0380ff0"),
 "included_archive":("dkwrj",154120,"395211f9099a5b3cc89353bc67054c4a3e7ecefd22073a12eb9e78533029df5c"),
 "single_letter_workbook":("zchsk",14434,"3e9847c54850a8a8740f7b30f71e439deb0aaea4f077ad2c346185904c7b1aa8"),
}

def physical(root):
    gate()
    paths={}; sources={}
    for name in ("behavior","images"):
        paths[name],sources[name]=download(root,name,*SPECS[name])
    x,y,bases,d,s,_=source_images(paths)
    test,sources["test_images"]=get_mnist(root,"t10k-images-idx3-ubyte.gz")
    lab,sources["test_labels"]=get_mnist(root,"t10k-labels-idx1-ubyte.gz")
    if not np.array_equal(idx_labels(lab,10000)[bases-1],y+1):
        raise ValueError("clean diagnostic mapping mismatch")
    clean=idx_images(test,10000)[bases-1].astype(float)/255
    mat=loadmat(paths["images"])["mnist"]
    flat=np.concatenate([mat[c][0,0] for c in CONDITIONS])
    mean,span,diag=background(flat)
    center=x-mean[:,None,None]
    out={"sources":sources,"conditions":{},"test_images_diagnostic_only":True,
         "participant_responses_decoded":False,
         "background_columns":["low","high","mean","std","sd_over_span","saturated_fraction"]}
    for order in (0,1,3):
        # Spatial-only zoom per image; no across-image interpolation.
        a=np.stack([np.clip(zoom(v,3,order=order,grid_mode=True,mode="grid-mirror"),0,1) for v in clean])
        if a.shape!=x.shape: raise ValueError("resized field mismatch")
        energy=(a*a).sum(axis=(1,2))
        slope=(a*center).sum(axis=(1,2))/energy
        residual=center-a*slope[:,None,None]
        unfit=center-a*np.maximum(1-span,.05)[:,None,None]
        rms=np.sqrt((residual**2).mean(axis=(1,2)))
        rho=((residual-residual.mean(axis=(1,2),keepdims=True))*(a-a.mean(axis=(1,2),keepdims=True))).mean(axis=(1,2))/(residual.std(axis=(1,2))*a.std(axis=(1,2)))
        for k,c in enumerate(CONDITIONS):
            z=slice(k*120,(k+1)*120)
            out["conditions"].setdefault(c,{})[str(order)]={
              "slope_quantiles":np.quantile(slope[z],[0,.25,.5,.75,1]).tolist(),
              "slope_over_headroom_quantiles":np.quantile((slope/np.maximum(1-span,.05))[z],[0,.25,.5,.75,1]).tolist(),
              "residual_rms_mean":float(rms[z].mean()),
              "headroom_model_rms_mean":float(np.sqrt((unfit[z]**2).mean(axis=(1,2))).mean()),
              "residual_sd_over_background_mean":float((residual.std(axis=(1,2))/diag[:,3])[z].mean()),
              "residual_signal_correlation_mean":float(rho[z].mean()),
              "observed_center_saturation_fraction":float((x[z]>=1).mean()),
              "background_quantiles":np.quantile(diag[z],[0,.25,.5,.75,1],axis=0).tolist()}
    return out

def archive_info(path):
    with zipfile.ZipFile(path) as z:
        items=[v for v in z.infolist() if not v.is_dir()]
        total=sum(v.file_size for v in items)
        if len(items)>5000 or total>50000000: raise ValueError("archive inventory exceeds bounds")
        types=Counter(Path(v.filename).suffix.lower() for v in items)
        # No participant filenames or raw records emitted.
        return {"files":len(items),"uncompressed_bytes":total,"extensions":dict(types),
                "workbook_sheet_xml_count":sum(bool(re.fullmatch(r"xl/worksheets/sheet\d+\.xml",v.filename)) for v in items)}

def wse(root):
    result={"sources":{},"participant_responses_decoded":False,"zip_members_opened":False}
    for name,spec in WSE.items():
        path,result["sources"][name]=download(root,name,*spec)
        if name=="stimulus_code":
            lines=path.read_bytes().decode("latin1").splitlines()
            pattern=re.compile(r"fprintf|fscanf|fopen|font|eccentric|spacing|crowd|response|letter|word|duration|contrast",re.I)
            hit=[(i+1,line[:300]) for i,line in enumerate(lines) if pattern.search(line)]
            result["code_lines"]=len(lines)
            result["source_code_matches"]=[{"line":i,"code":v} for i,v in hit[:180]]
            result["match_count"]=len(hit)
        else:
            result[name]=archive_info(path)
    return result

def main(output):
    with tempfile.TemporaryDirectory() as t:
        root=Path(t)
        result={"status":"SOURCE_DIAGNOSTICS_ONLY","protected_outcomes_read":False}
        for name,fn in (("physical",physical),("word_superiority_crowding",wse)):
            try:
                result[name]=fn(root)
            except Exception as exc:
                # Preserve other independently completed diagnostics.
                result[name]={"status":"FAILED","exception_type":type(exc).__name__}
                print("SOURCE_DIAGNOSTIC_FAILED",name,type(exc).__name__)
    out=Path(output); out.write_text(json.dumps(result,indent=2,allow_nan=False)+"\n")
    print("SOURCE_DIAGNOSTICS_SHA256",hashlib.sha256(out.read_bytes()).hexdigest())

if __name__=="__main__":
    import sys
    main(sys.argv[1])
