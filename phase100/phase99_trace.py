#!/usr/bin/env python3
"""Read-only audit of saved Phase 99 synthesis. Run with extracted archive root."""
import json, sys
from pathlib import Path
import numpy as np
from scipy.ndimage import gaussian_filter, label

root = Path(sys.argv[1]).resolve()
sys.path[:0] = [str(root / p) for p in ('phase97', 'orthography_phase58', 'orthography_phase85')]
import combined_junction as C
import combined as B
import outline58 as O
import physical85 as P

ch = 'abcdefghijklmnopqrstuvwxyz0123456789'
I, J = np.triu_indices(36, 1)
ref = C.references()
threshold = float(np.exp(-.1 / .2))
result = {'threshold': threshold, 'note': 'Reference rank flag is experimental, not a human confusion threshold.'}
for seed in (98001, 99001):
    folder = root / 'phase97' / str(seed)
    prog = json.loads((folder / 'programs.json').read_text())
    g = prog['mapping']
    d = np.load(folder / 'native_structural.npz')['d']
    risk = np.stack([B.channel_risk(x, y) for x, y in zip(d, ref)])
    m = risk.max(0)
    np.fill_diagonal(m, 0)
    agg = m + .25 * risk.mean(0)
    np.fill_diagonal(agg, 0)
    rings = ''.join(k for k, v in g.items() if any(f['wall'] for f in v['faces']))
    curves = json.loads((folder / 'alphabet92.json').read_text())
    a = np.stack([O.raster([np.asarray(x) for x in curves['mapping'][k]], 60, 116, ss=4) for k in ch])
    def holes(a):
        return sum(label(~np.pad(x > .5*x.max(), 1))[1]-1 for x in a)
    half_peak_rings = ''.join(k for k, x in zip(ch, a) if holes(x[None]))
    audit = json.loads((folder / 'audit.json').read_text())
    exported_rings = ''.join(x['id'] for x in audit['banks'][str(seed)]['stroke']['per_identity'] if x['holes'])
    ix = np.array([ch.index(k) for k in exported_rings]); i,j = np.triu_indices(len(ix),1); u,v = ix[i],ix[j]
    def pair(k,l):
        i,j=ch.index(k),ch.index(l)
        return {'max_risk':float(m[i,j]),'aggregated_risk':float(agg[i,j]),'rank_descending':int((m[I,J]>m[i,j]).sum()+1),'counter_cost':float(risk[6,i,j]),'dominant_channel':C.CHANNELS[risk[:,i,j].argmax()]}
    out = {'wall_face_glyphs':rings,'reported_ring_glyphs':exported_rings,'half_peak_raster_ring_glyphs':half_peak_rings,'ring_pair_count':len(u),'finite_counter_pairs':int(np.isfinite(d[6,u,v]).sum()),'counter_flags':int((risk[6,u,v]>=threshold).sum()),'any_channel_flags':int((m[u,v]>=threshold).sum()),'counter_median_cost':float(np.median(risk[6,u,v])), 'counter_median_raw_distance':float(np.nanmedian(d[6,u,v])), 'counter_reference_10th_percentile':float(np.quantile(ref[6],.1)), 'counter_reference_median':float(np.median(ref[6])), 'dominant_channels':dict(zip(C.CHANNELS,map(int,np.bincount(risk[:,I,J].argmax(0),minlength=len(ref))))), 'finite_channels':dict(zip(C.CHANNELS,map(int,np.isfinite(d[:,I,J]).sum(1)))), 'faces':sum(len(v['faces']) for v in g.values()),'faces_zero_tension':sum(f['tension']==0 for v in g.values() for f in v['faces']),'nodes':sum(len(v['p']) for v in g.values()),'smooth_nodes':sum(sum(v['smooth']) for v in g.values()),'edges':sum(len(v['e']) for v in g.values()),'straight_edges':sum(v['bend'].get(f'{min(i,j)}:{max(i,j)}',0)==0 for v in g.values() for i,j in v['e']), 'counter_persistence_half_peak':{str(s):holes(gaussian_filter(a,(0,4*s,4*s))) for s in (0,1.2,2.5)},'rounds':[{k:r[k] for k in ('round','options','changed','worst_risk','mean_risk','max_load','exact_optical_after')}|{'solver_statuses':[t['status'] for t in r['attempts']], 'solver_gaps':[t.get('mip_gap') for t in r['attempts']]} for r in prog['meta']['trace']], 'example_pairs':{k+l:pair(k,l) for k,l in ('08','t9','t1','op','15','j7','j2','ks','fw')},'mean_max_risk':float(m[I,J].mean()),'max_risk':float(m.max())}
    result[str(seed)] = out
result['controls_counter_persistence_half_peak'] = {}
for name in P.NAMES:
    a=P.control(name,116)
    result['controls_counter_persistence_half_peak'][name]={str(s):sum(label(~np.pad(x>.5*x.max(),1))[1]-1 for x in gaussian_filter(a,(0,4*s,4*s))) for s in (0,1.2,2.5)}
print(json.dumps(result, indent=2))
