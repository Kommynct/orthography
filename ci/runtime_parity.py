"""Bounded actual rendering and historical solver checks, never candidate qualification."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import run


def probe(out,full):
    import numpy as np
    import PIL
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
    run.atomic_json(out,record)
    print('Reference fonts, native outlines, grayscale raster and historical solver fixtures recorded; full resume='+str(full))


def compare(a,b):
    x,y=(json.loads(p.read_text()) for p in (a,b))
    if x['source_commit']!=y['source_commit'] or x['full_resume']!=y['full_resume']:raise ValueError('parity scope/source mismatch')
    result={'scope':x['scope'],'source_commit':x['source_commit'],'full_resume':x['full_resume'],'reference_fonts_equal':x['environment']['fonts']==y['environment']['fonts'],'freetype_versions':[x['freetype'],y['freetype']],
            'raster_exact':all(x['controls'][k]['raster']==y['controls'][k]['raster'] for k in x['controls']),
            'outline_wkb_exact':all(x['controls'][k]['normalized_wkb']==y['controls'][k]['normalized_wkb'] for k in x['controls']),
            'maximum_outline_area_delta':max(abs(p-q) for k in x['controls'] for p,q in zip(x['controls'][k]['areas'],y['controls'][k]['areas'])),
            'solver_json_exact':x['solver']==y['solver'],'numeric_checkpoint_arrays_exact':x['numeric_checkpoint_arrays']==y['numeric_checkpoint_arrays'] if x['full_resume'] else None,
            'environment_equal':run.same_environment(x['environment'],y['environment'])}
    print(json.dumps(result,indent=2))
    return result


if __name__=='__main__':
    p=argparse.ArgumentParser();sub=p.add_subparsers(dest='mode',required=True)
    q=sub.add_parser('probe');q.add_argument('out',type=Path);q.add_argument('--full-resume',action='store_true')
    q=sub.add_parser('compare');q.add_argument('a',type=Path);q.add_argument('b',type=Path)
    a=p.parse_args()
    if a.mode=='probe':probe(a.out,a.full_resume)
    else:compare(a.a,a.b)
