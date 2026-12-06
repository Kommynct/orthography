"""Synthetic deterministic infrastructure task. Never a glyph generator or scientific benchmark."""
import argparse
import json
from pathlib import Path
import checkpoint


def main():
    p=argparse.ArgumentParser();p.add_argument('--target',type=int,default=10);p.add_argument('--chunk',type=int,required=True);a=p.parse_args()
    if a.target<1 or a.chunk<1:raise ValueError('invalid fixture bounds')
    saved=checkpoint.resume('synthetic-restart-v1')
    if saved:
        header,payload=saved;state=json.loads(payload)
        if state['step']!=header['step'] or state['target']!=a.target:raise ValueError('invalid synthetic restart')
    else:state={'step':0,'value':7,'target':a.target}
    end=min(a.target,state['step']+a.chunk)
    while state['step']<end:
        state['step']+=1;state['value']=(state['value']*1664525+1013904223+state['step'])%2**32
    data=json.dumps(state,sort_keys=True).encode()
    if end<a.target:checkpoint.yield_run(data,end,'synthetic-restart-v1')
    Path('.ci-output').mkdir(exist_ok=True)
    Path('.ci-output/final.json').write_bytes(data+b'\n')


if __name__=='__main__':main()
