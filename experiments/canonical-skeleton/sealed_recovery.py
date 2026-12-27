"""Finish a frozen collective verification from complete, pinned measurements only."""
from hashlib import sha1,sha256
import json
import os
from pathlib import Path
import re
import shutil
import sys
from tempfile import TemporaryDirectory

import numpy as np

from response_audit import read,save
import stability_evidence
import verify_collective_transaction as verify
import verify_turn_pixels

HERE = Path(__file__).resolve().parent
DERIVED = ("summary.json","verification.json","changes.npz","dependence.json")


def checksums(lines,count):
    found = {}
    for line in lines:
        assert re.fullmatch(r"[0-9a-f]{64}  [A-Za-z0-9_./-]+",line)
        name = line[66:]
        path = Path(name)
        assert (not path.is_absolute() and ".." not in path.parts and path.parts
                and str(path)==name and name not in found)
        found[name] = line[:64]
    assert len(found)==count
    return found


def digest(root,name):
    path = root/name
    assert path.is_file() and path.resolve()==path.absolute()
    return sha256(path.read_bytes()).hexdigest()


def original(folder,bindings):
    raw = (folder/"SHA256SUMS").read_bytes()
    header = f"blob {len(raw)}".encode()+b"\0"
    assert sha1(header+raw).hexdigest()==bindings["manifest_blob"]
    files = checksums(raw.decode("ascii").splitlines(),bindings["files"])
    assert all(files[k]==v for k,v in bindings["committed"].items())
    for name,value in files.items():
        assert digest(folder,name)==value
    assert not set(files).intersection((*DERIVED,"turns.png","recovery.json"))
    return files


def validate_inputs(folder,bindings):
    record = bindings["origin"]
    assert folder.name==record["id"]
    original = (folder/"provenance.txt").read_text().splitlines()
    assert original[:8]==[record[k] for k in ("request","source","tree","run")]+[
        "1","github-hosted","Linux","X64"]
    inputs = checksums([r for r in original if re.match(r"[0-9a-f]{64}  ",r)],bindings["inputs"])
    # These were changed by the failure record or the recovery source.
    changed = bindings["changed_inputs"]
    assert all(inputs[k]==v for k,v in changed.items())
    root = HERE.parents[1]
    for name,value in inputs.items():
        if name not in changed:
            assert digest(root,name)==value
    request = dict(schema=1,mode="collective-four",source_commit=record["source"],
                   protected="never_read",id=record["id"])
    data = (json.dumps(request,indent=2)+"\n").encode()
    assert sha256(data).hexdigest()==inputs["experiments/canonical-skeleton/response-audit-request.json"]
    assert read(folder/"failure.json")==dict(status="FAILED_NO_ADMISSION",exit=1,request=record["request"])
    assert 'assert record["tags"]==' in (folder/"error.log").read_text()
    return len(inputs)-len(changed)


def parity(old,new):
    for arm in "ABCP":
        with (np.load(old/arm/"crossings.npz",allow_pickle=False) as a,
              np.load(new/arm/"crossings.npz",allow_pickle=False) as b):
            assert set(a)==set(b)
            for key in a:
                x,y = a[key],b[key]
                assert x.dtype==y.dtype and np.array_equal(x,y,equal_nan=True)
        a,b = (read(path/arm/"stability.json") for path in (old,new))
        for field in ("seconds","peak_KiB"):
            assert min(a.pop(field),b.pop(field))>=0
        assert verify.encode(a)==verify.encode(b)


def recover(out):
    source = read(HERE/"recovery-source.json")
    origin = source["origin"]
    request = read(HERE/"response-audit-request.json")
    assert request["mode"]=="sealed-recovery" and request["protected"]=="never_read"
    assert request["id"]==out.name!=origin["id"] and os.environ["GITHUB_RUN_ATTEMPT"]=="1"
    old = out.parent/origin["id"]
    files = original(old,source)
    same = validate_inputs(old,source)
    measured_at = {k:origin[k] for k in ("source","request","run")}
    with TemporaryDirectory() as tmp:
        root = Path(tmp)/old.name
        for name in files:
            target = root/name
            target.parent.mkdir(parents=True,exist_ok=True)
            shutil.copyfile(old/name,target)
            assert digest(root,name)==files[name]
        # No construction, measurement or audit draws. The old report writer
        # regenerates crossings and stability only inside this temporary tree.
        verify.summarize(root,measured_at=measured_at)
        parity(old,root)
        status = read(root/"verification.json")
        assert status["verified"] and status["equivariant"] and all(status["search_parity"].values())
        assert status["rows"]==392100 and status["confirmed_winners"]==status["directional_maxima"]==784200
        examples = []
        for arm in "ABC":
            v = read(root/arm/"turns.json")
            examples.append(((root/arm/(arm+"-audit-pixels.npz")).read_bytes(),"E21",arm,v["rows"]))
        verify_turn_pixels.panel(root,examples)
        stability_evidence.run(root,exposed=())
        completed = list(DERIVED)
        if any(rows for _,_,_,rows in examples):
            completed.append("turns.png")
        for name in completed:
            assert not (out/name).exists()
            shutil.copyfile(root/name,out/name)
        hashes = {name:digest(out,name) for name in completed}
    assert original(old,source)==files
    save(out/"recovery.json",dict(origin=origin,measurement_files=len(files),unchanged_inputs=same,
         manifest=source["manifest_blob"],derived=hashes,matched_tables=list("ABCP"),
         arm_draws=0,challenge_draws=0,projections=0,new_scores=0))


if __name__=="__main__":
    assert __debug__ and len(sys.argv)==2
    recover(Path(sys.argv[1]))
