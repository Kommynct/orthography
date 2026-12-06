"""Experimental strict-monotone channel aggregation with worst-pair objective."""
import sys
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase97'))
import cut_generate as G
import combined as C
from solver_worst import solve

ALPHA=.25
VERSION='raw-tail-max-plus-mean-v1'

def channel_cost(d,refs):
    return np.stack([C.channel_risk(x,b) for x,b in zip(d,refs)])

def risk(d,refs):
    r=channel_cost(d,refs)
    return r.max(0)+ALPHA*r.mean(0)

def run(seed,rounds,workers,resume=False):
    original=G.G.matrices
    state={}
    def matrices(*args,**kwargs):
        d,r,opt=original(*args,**kwargs)
        guard=C.risk(d,G.G.REF);np.fill_diagonal(guard,0)
        state['guard']=guard
        return d,r,opt
    def solver(*args,**kwargs):
        return solve(*args,**kwargs,guard=state['guard'])
    G.C.risk=risk;G.C.RISK_VERSION=VERSION;G.G.matrices=matrices;G.solve=solver
    G.main(seed,rounds,workers,resume)

if __name__=='__main__':
    import argparse
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=99001);p.add_argument('--rounds',type=int,default=8);p.add_argument('--workers',type=int,default=2);p.add_argument('--resume',action='store_true');a=p.parse_args();run(a.seed,a.rounds,a.workers,a.resume)
