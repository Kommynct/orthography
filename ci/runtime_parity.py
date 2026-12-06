"""Bounded actual rendering and historical solver checks, never candidate qualification."""
import argparse
import hashlib
import json
import math
import re
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import run


def probe(out,full):
    import numpy as np
    from PIL import ImageFont,features
    import shapely
    source=run.check_source()
    env=run.environment()
    if not all(env[k] for k in ('reference_python_matches','reference_packages_match','reference_fonts_match')):
        raise ValueError('reference Python/package/font mismatch')
    sys.path.insert(0,str(run.ROOT/'phase107'))
    from outline_controls import CH,load_font
    controls={}
    for name in env['fonts']:
        path=subprocess.check_output(['fc-match','-f','%{file}',name],text=True)
        shapes,meta=load_font(name)
        raster={}
        for size in (12,24,48):
            font=ImageFont.truetype(path,size)
            records=[]
            for ch in CH:
                mask=font.getmask(ch,mode='L')
                records.append([ch,list(mask.size),hashlib.sha256(bytes(mask)).hexdigest(),font.getlength(ch)])
            raster[str(size)]=records
        controls[name]={'outline_metadata':meta,'areas':[float(g.area) for g in shapes],
                        'normalized_wkb':[hashlib.sha256(shapely.to_wkb(shapely.normalize(g),byte_order=1)).hexdigest() for g in shapes],
                        'raster':raster}
    with tempfile.TemporaryDirectory(prefix='orthography-native-parity-') as d:
        root=Path(d);work=root/'source';run.extract_source(source,work)
        cmd=[sys.executable,'phase104/solver_regression.py']+(['--native-resume'] if full else [])
        log=root/'solver.log'
        step_env=dict(os.environ,OPENBLAS_NUM_THREADS='1',OMP_NUM_THREADS='1',MKL_NUM_THREADS='1',PYTHONHASHSEED='0')
        timing=run.execute(cmd,work,log,240 if full else 45,step_env)
        if timing['exit_code']!=0:
            print(log.read_text()[-3000:],file=sys.stderr)
            raise ValueError('historical solver fixture did not complete: '+timing['status'])
        result=json.loads((work/'phase104/solver_regression.json').read_text())
        arrays={}
        if full:
            with np.load(work/'phase104/solver_regression_resume_checkpoint.npz',allow_pickle=False) as archive:
                for k in sorted(archive.files):
                    a=archive[k]
                    if a.dtype.kind in 'biufc':arrays[k]={'shape':list(a.shape),'dtype':str(a.dtype),'sha256':hashlib.sha256(a.tobytes()).hexdigest()}
    record={'schema':1,'scope':'bounded historical control and solver fixtures; no scientific admission or glyph qualification','source_commit':source,'environment':env,'freetype':features.version_module('freetype2'),'controls':controls,'solver':result,'numeric_checkpoint_arrays':arrays,'solver_resources':timing,'full_resume':full}
    run.atomic_json(out,validate(record))
    print('Reference fonts, native outlines, grayscale raster and historical solver fixtures recorded; full resume='+str(full))


CH='abcdefghijklmnopqrstuvwxyz0123456789'
SIZES=('12','24','48')
ARRAYS={'committed','committed_anchored','committed_parameters','current','current_anchored','imported','initial','parameters','start'}


def valid_digest(s):
    return isinstance(s,str) and re.fullmatch(r'[0-9a-f]{64}',s) is not None


def validate(record):
    reference=json.loads((run.ROOT/'environment.json').read_text())
    if record.get('schema')!=1 or not re.fullmatch(r'[0-9a-f]{40}',record.get('source_commit','')) or type(record.get('full_resume')) is not bool:
        raise ValueError('invalid parity record identity')
    env=record['environment']
    if (env['python'],env['packages'],env['fonts'])!=(reference['python'],reference['packages'],reference['fonts']):
        raise ValueError('reference runtime identity mismatch')
    if set(record['controls'])!=set(reference['fonts']):raise ValueError('incomplete control fonts')
    for name,row in record['controls'].items():
        if row['outline_metadata']['sha256']!=reference['fonts'][name]['sha256'] or len(row['areas'])!=len(CH) or len(row['normalized_wkb'])!=len(CH) or not all(math.isfinite(v) and v>0 for v in row['areas']) or not all(valid_digest(h) for h in row['normalized_wkb']):
            raise ValueError('incomplete native outline observations')
        if set(row['raster'])!=set(SIZES):raise ValueError('incomplete raster sizes')
        for size in SIZES:
            masks=row['raster'][size]
            if len(masks)!=len(CH) or [m[0] for m in masks]!=list(CH) or any(len(m)!=4 or len(m[1])!=2 or any(type(n) is not int or n<0 for n in m[1]) or not valid_digest(m[2]) or not math.isfinite(m[3]) or m[3]<=0 for m in masks):
                raise ValueError('incomplete or malformed raster observations')
    full=record['full_resume'];arrays=record['numeric_checkpoint_arrays']
    if set(arrays)!=(ARRAYS if full else set()):raise ValueError('incomplete checkpoint arrays')
    if any(not valid_digest(v['sha256']) or not isinstance(v['dtype'],str) or not isinstance(v['shape'],list) or any(type(n) is not int or n<0 for n in v['shape']) for v in arrays.values()):
        raise ValueError('malformed checkpoint array identity')
    if set(record['solver'])!=({'lp','masks','resume','checkpoints'} if full else {'lp','masks'}) or record['solver_resources'].get('status')!='pass' or record['solver_resources'].get('exit_code')!=0:
        raise ValueError('incomplete solver fixture')
    return record


def compare(a,b):
    x,y=(validate(json.loads(p.read_text())) for p in (a,b))
    if x['source_commit']!=y['source_commit'] or x['full_resume']!=y['full_resume']:raise ValueError('parity scope/source mismatch')
    reference=json.loads((run.ROOT/'phase104/solver_regression.json').read_text())
    historical={k:reference[k] for k in x['solver']}
    result={'scope':x['scope'],'source_commit':x['source_commit'],'full_resume':x['full_resume'],'reference_fonts_equal':x['environment']['fonts']==y['environment']['fonts'],'freetype_versions':[x['freetype'],y['freetype']],
            'outline_count':len(CH)*len(x['controls']),'raster_count':len(CH)*len(x['controls'])*len(SIZES),
            'raster_exact':all(x['controls'][k]['raster']==y['controls'][k]['raster'] for k in x['controls']),
            'outline_wkb_exact':all(x['controls'][k]['normalized_wkb']==y['controls'][k]['normalized_wkb'] for k in x['controls']),
            'maximum_outline_area_delta':max(abs(p-q) for k in x['controls'] for p,q in zip(x['controls'][k]['areas'],y['controls'][k]['areas'])),
            'solver_json_exact':x['solver']==y['solver'],'solver_matches_historical':x['solver']==y['solver']==historical,
            'numeric_checkpoint_arrays_exact':x['numeric_checkpoint_arrays']==y['numeric_checkpoint_arrays'] if x['full_resume'] else None,
            'numeric_checkpoint_array_count':len(x['numeric_checkpoint_arrays']),
            'environment_equal':run.same_environment(x['environment'],y['environment'])}
    result['exact_fixture_parity']=all(result[k] for k in ('reference_fonts_equal','raster_exact','outline_wkb_exact','solver_json_exact','solver_matches_historical')) and result['maximum_outline_area_delta']==0 and (not result['full_resume'] or result['numeric_checkpoint_arrays_exact'])
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
    q=sub.add_parser('probe');q.add_argument('out',type=Path);q.add_argument('--full-resume',action='store_true')
    q=sub.add_parser('compare');q.add_argument('a',type=Path);q.add_argument('b',type=Path);q.add_argument('--require-exact',action='store_true')
    a=p.parse_args()
    if a.mode=='probe':probe(a.out,a.full_resume)
    else:
        result=compare(a.a,a.b);print(json.dumps(result,indent=2))
        raise SystemExit(int(a.require_exact and not result['exact_fixture_parity']))
