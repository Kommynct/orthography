"""Independent checks around immutable Phase 109 code; no cached result is called a rerun."""
import argparse
import json
import math
from pathlib import Path
import runpy
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase109'))


def replay():
    dest=ROOT/'phase109/replay.json'
    ref=json.loads(dest.read_text())
    runpy.run_path(str(ROOT/'phase109/replay.py'),run_name='__main__')
    current=json.loads(dest.read_text())
    if current.keys()!=ref.keys():raise ValueError('missing checkpoint')
    for name,row in current.items():
        if row['native_replay_max_error']>1e-7 or row['per_glyph'].keys()!=ref[name]['per_glyph'].keys():raise ValueError('native checkpoint mismatch')
        for c,vals in row['per_glyph'].items():
            for k,v in vals.items():
                if not math.isfinite(v) or not math.isclose(v,ref[name]['per_glyph'][c][k],rel_tol=1e-6,abs_tol=1e-4):raise ValueError(f'checkpoint numerical replay mismatch: {name}/{c}/{k}')
    print('Fresh numerical replay verified; this is not a readability gate.')


def fresh(bank):
    import numpy as np
    import attribution as a
    from audit import native_shapes
    name=bank
    if name not in [*a.NAMES,*a.BANKS]:raise ValueError('unknown bank')
    key=name.replace(' ','_')
    if name.startswith('109'):
        shapes=native_shapes(json.loads((ROOT/a.BANKS[name]).read_text()))
        trans=np.load(ROOT/'phase109'/name/'whole.npz',allow_pickle=False)['transforms']
    else:
        shapes=a.load_font(name)[0] if name in a.NAMES else a.exported(ROOT/a.BANKS[name])
        trans=np.load(ROOT/'phase108'/('whole_'+key+'.npz'),allow_pickle=False)['transforms']
    scores,meta,witness=a.score_bank(shapes,trans)
    dest=ROOT/'.ci-output'/'attribution'/key;dest.mkdir(parents=True,exist_ok=False)
    ref=np.load(ROOT/'phase109/attribution'/(key+'.npz'),allow_pickle=False)
    differences={}
    for k,arr in scores.items():
        if k not in ref.files or arr.shape!=ref[k].shape or not np.array_equal(np.isfinite(arr),np.isfinite(ref[k])):raise ValueError('attribution array schema mismatch')
        ok=np.isfinite(arr);differences[k]=float(np.max(np.abs(arr[ok]-ref[k][ok]))) if ok.any() else None
    np.savez_compressed(dest/'scores.npz',**scores)
    (dest/'details.json').write_text(json.dumps({'bank':name,'alignment':'archived transforms; fresh attribution only','max_absolute_difference':differences,'meta':meta,'witness':witness},allow_nan=False))
    print(json.dumps({'bank':name,'max_absolute_difference':differences,'scope':'diagnostic, not a qualification or assertion of exact parity'}))


if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('mode',choices=['synthetic','replay','fresh']);p.add_argument('--bank');a=p.parse_args()
    if a.mode=='replay':replay()
    elif a.mode=='fresh':fresh(a.bank)
    else:
        import attribution
        print(json.dumps(attribution.tests(),allow_nan=False))
