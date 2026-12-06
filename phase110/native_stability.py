"""Necessary topology/stability tests for the historical medial extractor.
Not a perceptual specificity test. A topological failure invalidates incidence
claims from that extraction; proximity alone cannot repair the missing graph.
"""
import json
import sys
from pathlib import Path
from concurrent.futures import ProcessPoolExecutor
import numpy as np
import shapely as S
from shapely import affinity as A
from scipy import __version__ as scipy_version
from fontTools import __version__ as fonttools_version

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'phase107'))
from native_graph import graph
from outline_controls import CH,NAMES,load_font


def parts(p):
    return list(p.geoms) if p.geom_type=='MultiPolygon' else [p]


def native_topology(p):
    return [len(parts(p)),sum(len(q.interiors) for q in parts(p))]


def extract(p,spacing,filtered):
    try:
        x,g,info=graph(p,spacing,filter_ridges=filtered)
        c=info['components'];r=info['edges']-info['nodes']+c
        return {'topology':[c,r],'length':info['total_length'],'nodes':len(x),
                'unavailable_reasons':info['unavailable_reasons'],'contracted_edges':info['contracted_edges']}
    except Exception as e:
        return {'error':type(e).__name__+': '+str(e)}


def run(job):
    font,ch,p=job;top=native_topology(p)
    rows={}
    for filtered in (True,False):
        data={str(spacing):extract(p,spacing,filtered) for spacing in (.175,.35,.7)}
        data['rot37']=extract(A.rotate(p,37,origin=(0,0)),.35,filtered)
        rows['filtered' if filtered else 'unfiltered']=data
    return {'font':font,'glyph':ch,'native_topology':top,'rows':rows}


def main():
    jobs=[];fonts={}
    for name in NAMES:
        shapes,meta=load_font(name);fonts[name]=meta
        jobs.extend((name,ch,p) for ch,p in zip(CH,shapes))
    with ProcessPoolExecutor(max_workers=4) as ex:rows=list(ex.map(run,jobs))
    summary={}
    for mode in ('filtered','unfiltered'):
        summary[mode]={}
        for condition in ('0.175','0.35','0.7','rot37'):
            bad=[r['font']+':'+r['glyph'] for r in rows if r['rows'][mode][condition].get('topology')!=r['native_topology']]
            summary[mode][condition]={'failed':len(bad),'total':len(rows),'glyphs':bad}
    dest=ROOT/'.ci-output/phase110';dest.mkdir(parents=True,exist_ok=True)
    out={'scope':'native topology only','fonts':fonts,'runtime':{'python':sys.version,'numpy':np.__version__,'scipy':scipy_version,'shapely':S.__version__,'geos':S.geos_version_string,'fonttools':fonttools_version},'summary':summary,'rows':rows}
    (dest/'native_stability.json').write_text(json.dumps(out,indent=2,allow_nan=False)+'\n')
    print(json.dumps({mode:{k:v['failed'] for k,v in d.items()} for mode,d in summary.items()}))


if __name__=='__main__':main()
