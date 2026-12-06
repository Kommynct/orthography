"""Counter and graph search with topology persistence under dilation and sampling."""
import argparse
import numpy as np
import synth94b as B
Q=B.Q
base_valid=Q.valid

def valid(z):
    if not base_valid(z):return False
    ps=Q.parts(z);top=[len(ps),sum(len(p.interiors) for p in ps)]
    for r in (-.4,.4):
        p=Q.parts(z.buffer(r));t=[len(p),sum(len(x.interiors) for x in p)]
        if t!=top:return False
    # A narrow external bay may create a spurious counter; ensure the geometry
    # remains topologically identifiable under actual antialias sampling.
    for ss in (2,4,8,16):
        if Q.S.fit.topology(Q.raster(z,ss))!=top:return False
    return True
Q.valid=valid
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=94003);p.add_argument('--rounds',type=int,default=55);p.add_argument('--export',type=Q.Path);a=p.parse_args();Q.export(a.export) if a.export else Q.main(a.seed,a.rounds)
