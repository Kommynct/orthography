"""Seal all starts before sampling the unseen panel and evaluating any submission."""
from hashlib import sha256
import os
from pathlib import Path
import subprocess
import sys

import numpy as np

from collective_starts import NAMES,two_lanes
from feasibility_observations import d,q,t
from response_audit import check,read,save
from transform_transfer import grid

HERE = Path(__file__).resolve().parent


def seal(root):
    records = read(root/"sealed.json")
    files = {str(p.relative_to(root)):sha256(p.read_bytes()).hexdigest()
             for name in NAMES for p in sorted((root/name/"search").iterdir())}
    check(records==files and len(files)==9*len(NAMES)-1,"submission seal")


def evaluate(folder,module):
    result = subprocess.run([sys.executable,str(HERE/module),str(folder)],
                      capture_output=True,close_fds=True)
    if result.returncode or result.stderr or result.stdout:
        (folder/"problem.log").write_bytes(result.stdout+result.stderr)
        return folder.name
    return None


def measure_all(root):
    def restart(k,problem):
        if problem is not None:
            return problem
        return evaluate(root/k,"verify_collective_audit.py")
    results = two_lanes(NAMES,lambda k:evaluate(root/k,"collective_audit.py"),restart)
    return [r for r in results if r is not None]


def stage(folder):
    rev = read(folder/"restart.json")
    evidence = read(folder/(folder.name+"-guards.json"))
    valid = bool(evidence["passed"] and not evidence["misses"])
    check(valid==(rev["guards"] and rev["support"]),"local decision")
    flags = {}
    for stem in ("full","supplement"):
        with np.load(folder/(stem+".npz"),allow_pickle=False) as f:
            values = f["values"].ravel()
        flags[stem] = np.flatnonzero(values>.74)
        check(flags[stem].tolist()==rev["panels"][stem]["failed"],"flag mismatch")
    with np.load(folder/"density.npz",allow_pickle=False) as f:
        stable = bool(f["scores"].max()<=.74)
    check(stable==rev["density"]["passed"],"axis density mismatch")
    clear = bool(valid and stable and all(len(r)==0 for r in flags.values()))
    # One initial diagnostic transaction per start. No prior nonempty checkpoint.
    original = (folder.parent/"empty.json").read_bytes()
    trial = t.wire(read(folder/(folder.name+".json")))
    for data in (original,trial):
        t.reload_bytes(data)
    check(original!=trial,"missing activation")
    checkpoint = folder/"transaction"
    checkpoint.mkdir()
    target = checkpoint/"result.json"
    target.write_bytes(original)
    (checkpoint/"staged.json").write_bytes(trial)
    target.write_bytes((checkpoint/"staged.json").read_bytes())
    if not clear:
        target.write_bytes((folder.parent/"empty.json").read_bytes())
    data = target.read_bytes()
    check(data==(trial if clear else original),"transaction")
    t.reload_bytes(data)
    return dict(replace=clear,local=valid,stable=stable,ordinary=len(flags["full"]),
        held=len(flags["supplement"]),original=sha256(original).hexdigest(),
        staged=sha256(trial).hexdigest(),result=sha256(data).hexdigest())


def audit(root):
    seal(root)
    req = read(HERE/"response-audit-request.json")
    check(req["protected"]=="never_read" and req["mode"]=="collective-four" and
          root.name==req["id"] and os.environ["GITHUB_RUN_ATTEMPT"]=="1","request")
    from verify_collective_transaction import preflight
    preflight(root)
    draw = os.urandom(96)
    save(root/"transfer.json",dict(entropy=draw.hex(),matrices=grid(draw)))
    print("Held commitment",sha256((root/"transfer.json").read_bytes()).hexdigest(),flush=True)
    save(root/"index.json",dict(arms=NAMES,rows=t.IDS,phases=t.PHASES,transforms=d.GRID,
           layers=t.LAYER,request=os.environ["GITHUB_SHA"],source=req["source_commit"],
           run=os.environ["GITHUB_RUN_ID"]))
    failed = measure_all(root)
    check(not failed,"measurement error in "+str(failed))
    seal(root)
    decisions = {k:stage(root/k) for k in NAMES}
    save(root/"transactions.json",decisions)


if __name__=="__main__":
    check(__debug__ and len(sys.argv)==2,"post-seal mode")
    audit(Path(sys.argv[1]))
