"""Independent coverage and finite-condition replay, plus path diagnostics."""
import json
from pathlib import Path
import sys
import numpy as np
import shapely as S
from envelope import PROTOCOL, Evaluator, ROOT, T, coverage, summary
from polygon_coverage import area_coverage
from registered_paths import describe, pair
from gate import assess


def run():
    e=Evaluator(); x=np.load(ROOT/'phase104/restored/native_checkpoint.npz')['parameters']; e.native.assign(x)
    shapes,_=e.native.m.native(); cell=e.native.m.cell
    with np.load(ROOT/'phase106/native/checkpoint.npz',allow_pickle=False) as d:
        expected=d['initial'].copy(); keys=tuple(d['keys'])
    historical=np.load(ROOT/'phase105/sampling/raster_stability.npz',allow_pickle=False)
    old_keys=tuple(historical['keys']); assert old_keys==keys
    history_error=float(np.max(np.abs(expected[:9]-historical['residuals'])))
    if history_error>1e-10: raise ValueError('historical residual mismatch')
    # Analytically known coverage, including a cutout, and area conservation.
    geom=S.box(.125,.125,.875,.875); expected_box=np.array([[.5625,.5625],[.5625,.5625]])
    if not np.allclose(area_coverage([geom],(1.,1.))[0],expected_box,atol=1e-14,rtol=0): raise ValueError('rectangle coverage mismatch')
    hole=geom.difference(S.box(.375,.375,.625,.625))
    if not np.allclose(area_coverage([hole],(1.,1.))[0],np.full((2,2),.5),atol=1e-14,rtol=0): raise ValueError('hole coverage mismatch')
    rows=[]; matrix=[]; coverage_error=[]; path_scores=[]
    for index,(kind,samples,offset) in enumerate(PROTOCOL):
        a=area_coverage(shapes,cell,offset) if kind=='polygon_area' else coverage(shapes,cell,samples,offset)
        values,wit=assess(a,e.native.p)
        if tuple(values)!=keys: raise ValueError('uncached key mismatch')
        matrix.append([values[k] for k in keys])
        exact=area_coverage(shapes,cell,offset)
        desc=[describe(g) for g in a]
        paths=[]
        for i in range(len(a)):
            for j in range(i+1,len(a)):
                r=pair(desc[i],desc[j]); paths.append({'pair':[i,j],**r})
        path_scores.append([[q[c]['score'] if q[c]['score'] is not None else np.nan for c in ('retained','observed')] for q in paths])
        area_error=np.abs(exact.sum((1,2))/4-np.array([g.intersection(S.box(offset[0],offset[1],cell[0]+offset[0],cell[1]+offset[1])).area for g in shapes]))
        coverage_error.append(float(area_error.max()))
        rows.append({'case':index,'condition':PROTOCOL[index], 'mean_absolute_coverage_error':np.mean(abs(a-exact),axis=(1,2)).tolist(),
                     'maximum_coverage_error':float(abs(a-exact).max()), 'area_conservation_error':float(area_error.max()),
                     'original_lengths':[z['original_total_length'] for z in desc], 'pair_paths':paths})
    actual=np.array(matrix); error=float(abs(actual-expected).max()); assert error<1e-10
    scores=np.array(path_scores)
    result={'scope':'independent uncached baseline replay; all path channels diagnostic only','cases':rows,
            'independent_uncached_residuals':int(actual.size),'max_cached_uncached_error':error,'historical_nine_condition_error':history_error,
            'max_exact_area_conservation_error':max(coverage_error),'baseline':summary(actual,keys),
            'path_pair_order':[[i,j] for i in range(4) for j in range(i+1,4)],
            'path_score_min':np.nanmin(scores,axis=0).tolist(),'path_score_max':np.nanmax(scores,axis=0).tolist(),
            'path_exact_area_min':np.nanmin(scores[9:],axis=0).tolist(),'path_exact_area_max':np.nanmax(scores[9:],axis=0).tolist(),
            'qualification':False}
    np.savez_compressed(ROOT/'phase106/audit.npz',residuals=actual,keys=np.array(keys),path_scores=scores)
    (ROOT/'phase106/audit.json').write_text(json.dumps(result,indent=2)+'\n')
    print(json.dumps({k:v for k,v in result.items() if k!='cases'},indent=2))
if __name__=='__main__':
    T.set_num_threads(1)
    try: run()
    except Exception as error:
        print('audit: '+str(error or type(error).__name__).replace('\n',' '),file=sys.stderr);raise SystemExit(2)
