"""Disjoint set-size diagnostic of published stored outputs, not human recognition."""
import hashlib
import io
import json
import sys
import zipfile
import numpy as np
from scipy.io import loadmat
from scipy.spatial.distance import pdist, squareform
from shapecomp_reference_audit import PREFIX, INPUTS, neighbors


def run(path):
    name = 'Figure 8/data/Figure8NetComparison.mat'
    with zipfile.ZipFile(path) as z:
        raw = z.read(PREFIX+name)
    if hashlib.sha256(raw).hexdigest()!=INPUTS[name]:
        raise ValueError('input digest mismatch')
    data = loadmat(io.BytesIO(raw),variable_names=['SC','matnet','kernet1','kernet2'])
    if data['SC'].shape!=(1000,40) or any(data[k].shape!=(1000,22) for k in ('matnet','kernet1','kernet2')):
        raise ValueError('unexpected reference dimensions')
    result = {}
    for size in (36,10):
        seed = 111000+size
        order = np.random.Generator(np.random.PCG64(seed)).permutation(1000)
        count = len(order)//size
        groups = order[:count*size].reshape(count,size)
        out = {'seed':seed,'groups':groups.tolist(),'unused':order[count*size:].tolist(),'networks':{}}
        for k in ('matnet','kernet1','kernet2'):
            rows, fractions = [], []
            for group in groups:
                r = squareform(pdist(data['SC'][group]))
                p = squareform(pdist(data[k][group]))
                a = neighbors(r,p)
                fractions.append(a['exact_nearest_fraction'])
                for row in a['all_rows']:
                    for field in ('query_index','reference_rival','predicted_rival'):
                        row[field]=int(group[row[field]])
                    rows.append(row)
            ratio = np.array([r['reference_distance_ratio'] for r in rows if r['reference_distance_ratio'] is not None])
            ranks = np.array([r['reference_rank'] for r in rows])
            reverse = np.array([r['reverse_rank'] for r in rows])
            out['networks'][k] = {'exact_nearest_fraction':float(np.mean(ranks==1)),'reference_nearest_in_predicted_top5':float(np.mean(reverse<=5)),'median_reference_rank_of_predicted_nearest':float(np.median(ranks)),'ratio_quantiles':dict(zip(['median','p95','max'],np.quantile(ratio,[.5,.95,1]).tolist())),'group_exact_fraction_range':[min(fractions),max(fractions)],'worst_ratio':sorted((r for r in rows if r['reference_distance_ratio'] is not None),key=lambda r:r['reference_distance_ratio'],reverse=True)[:5],'all_rows':rows}
        result[str(size)]=out
    return {'protocol':'phase111-shapecomp-disjoint-set-v1','input_sha256':INPUTS[name],'source_run':'47706435586-1','set_sizes':result}


if __name__ == '__main__':
    print(json.dumps(run(sys.argv[1]),indent=2,allow_nan=False))
