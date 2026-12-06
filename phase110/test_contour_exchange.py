"""Checkpointed three-block native exchange development, not an alphabet."""
from pathlib import Path
import json,time,torch as T
from contour_solver import Config,Solver,export
from checkpoint_io import save,load
DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110'

if __name__=='__main__':
    T.set_num_threads(1);p=DEST/'contour-exchange-checkpoint.npz';s=load(p,Solver) if p.exists() else Solver(Config(identities=3,seed=110391,warmup=8,check_every=8,max_boxes=1500,position_boxes=64));t=time.monotonic()
    if not s.eligible():
        for _ in range(8):
            r=s.step()
            if r is not None:
                save(p,s);(DEST/'contour-exchange-trace.json').write_text(json.dumps(s.trace,allow_nan=False,default=lambda x:x.item(),indent=2)+'\n');(DEST/'contour-exchange-native.json').write_text(export(s.model.native(),s.c));print(json.dumps(r,allow_nan=False,default=lambda x:x.item()),'seconds',round(time.monotonic()-t,2),flush=True)
                if s.eligible():break
    else:print('fixture independently feasible; no additional iteration',flush=True)
