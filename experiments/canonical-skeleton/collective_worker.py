"""Run exactly one constructor from public randomness in an isolated interpreter."""
import hashlib
import io
import json
import os
from pathlib import Path
import resource
import subprocess
import sys
import tempfile
from time import perf_counter

import numpy as np


def encoded(x):
    return json.dumps(x,default=lambda v:v.tolist(),sort_keys=True,allow_nan=False,
                      separators=(",",":")).encode()


def packet(value,pixels):
    buffer = io.BytesIO()
    np.savez_compressed(buffer,payload=np.frombuffer(encoded(value),dtype=np.uint8),**pixels)
    return buffer.getvalue()


def run(request,limit=45):
    payload = encoded(request)
    start = perf_counter()
    with tempfile.TemporaryDirectory() as scratch:
        result = subprocess.run([sys.executable,"-I","-B",str(Path(__file__).resolve())],
            cwd=scratch,input=payload,capture_output=True,timeout=limit,close_fds=True,
            env=dict(LD_LIBRARY_PATH=str(Path(sys.base_prefix)/"lib"),OPENBLAS_NUM_THREADS="1",
                     OMP_NUM_THREADS="1",MKL_NUM_THREADS="1",LC_ALL="C.UTF-8"))
    elapsed = perf_counter()-start
    if result.returncode or result.stderr:
        raise RuntimeError("construction process",result.returncode,result.stderr.decode(errors="replace")[-1400:])
    with np.load(io.BytesIO(result.stdout),allow_pickle=False) as z:
        reply = json.loads(z["payload"].tobytes())
        images = {k:z[k] for k in z.files if k!="payload"}
    if (reply["denied"]!=["checkout","directory","process","socket"] or
            reply["input"]!=json.loads(payload) or elapsed>limit):
        raise ValueError("construction receipt")
    return reply,images,dict(input_sha256=hashlib.sha256(payload).hexdigest(),
                         response_sha256=hashlib.sha256(encoded(reply)).hexdigest(),seconds=elapsed,
                         peak_KiB=resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss)


def build():
    here = Path(__file__).resolve().parent
    root = here.parents[1]
    sys.path.insert(0,str(here))
    accessed = set()
    def guard(event,args):
        if event=="open" and isinstance(args[0],(str,bytes)):
            p = Path(os.path.abspath(os.fsdecode(args[0])))
            if p.is_relative_to(root):
                name = p.relative_to(root)
                if ("results" in name.parts or
                        (p.suffix not in (".py",".pyc") and p!=here/"config.json")):
                    raise PermissionError("outside construction source",str(name))
                accessed.add(str(name))
    sys.addaudithook(guard)
    import warnings
    import scipy.optimize as so
    from PIL import Image
    import collective_activation as joint
    from development_journal import Journal
    from joint_routing import optimize
    from filled_area import plan
    from turn_distribution import reallocate
    from contact_motion import decide
    from live_purchases import allocate
    import physical_response  # binding LP smoke test, loaded before containment
    from blind_worker import contain
    q = joint.q
    Image.init()
    q.v.raster("",112)
    joint.parameters(bytes(16),bytes(16))
    packet({},dict(small=np.zeros(1)))
    # Keep the original algorithm and LP tolerances. Pin the native thread count.
    import trust_region
    def solve(*args,options=None,**kw):
        with warnings.catch_warnings():
            warnings.simplefilter("ignore",so.OptimizeWarning)
            return so.linprog(*args,options={**(options or {}),"threads":1},**kw)
    trust_region.linprog = solve
    solve([0.],bounds=[(0.,0.)],method="highs")
    denied,_ = contain()
    request = json.loads(sys.stdin.buffer.read())
    method = request["method"]
    log = Journal(stability=method!="linear")
    blank = q.joint_empty()
    if method=="smoke":
        # Two measurements of the same straight test stroke, no candidate.
        s,_ = blank[0].insert(q.c.line([6.,12.],[18.,12.]),[1.1,1.1])
        k,l = log.project([s,s],"filter")
        probe = log.local(k)
        assert len(probe["margins"])==1 and probe["key"] is not None
        assert not any(("opportunity_observations" in path or "feasibility_observations" in path
                        or "branch_observations" in path) for path in accessed)
        assert np.allclose(log.table.rows(k,l),1.,rtol=0.,atol=1e-12)
        joint.jr.directions(np.ones(6)*.8,np.eye(6,16))
        from physical_response import minimize,gradient
        ref = log.table.field((k,0,0))[0]
        slope = gradient(log.table.points[k,0,0],np.eye(2),ref,ref,1.)
        assert np.max(abs(slope))==0.
        move,proof = minimize([s.graph,s.graph],np.array([0,4,8]),
                              [(0,1,None,None,0,.8,np.ones(8)*.01)])
        assert proof["peak"]<.8 and move.shape==(8,)
        # The actual binding example must run after identical one-thread
        # initialization, in this fresh filtered process with no prior suite LP.
        x = np.zeros(12)
        x[0] = 1.
        samples = [(0,1,None,None,0,.82,-.12*x),(0,2,None,None,0,.71,.06*x),
                   (1,2,None,None,0,.5,x*0.)]
        axis,_ = blank[0].insert(q.c.line([6.,12.],[18.,12.]),[1.,1.])
        step,report = minimize([axis.graph]*3,np.array([0,4,8,12]),samples)
        chosen,meta,detail = [],{},dict(binding=step[0],peak=report["peak"])
    else:
        if method not in ("poll","linear") or set(request)!={"method","basis","initial","order"}:
            raise ValueError("unexpected constructor input")
        delta = joint.parameters(bytes.fromhex(request["basis"]),bytes.fromhex(request["initial"]))
        states,meta = joint.activation(blank,delta,request["order"])
        start = log.project(states,"collective")
        if method=="poll":
            chosen,detail = optimize(meta["coefficients"],start,log,planner=plan,completion=decide,
                                     reallocate=reallocate,block=allocate)
        else:
            chosen,detail = joint.historical(delta,start,log)
    output = dict(input=request,denied=denied,imports=sorted(accessed),empty=[q.serial(s) for s in blank],
                activation=meta,journal=log.export(),final=[q.serial(s) for s in chosen],result=detail)
    sys.stdout.buffer.write(packet(output,log.pixels()))


if __name__=="__main__":
    build()
