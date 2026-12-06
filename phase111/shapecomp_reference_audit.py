"""Reproduce stored ShapeComp 2021 analyses; not a network execution."""
import hashlib
import io
import json
import sys
import zipfile
import numpy as np
import scipy
from scipy.io import loadmat
from scipy.spatial.distance import pdist, squareform
from scipy.stats import spearmanr

PREFIX = 'selective-shapecomp/generated/shapecomp-data-v2/'
INPUTS = {
    'Figure 8/data/Figure8NetComparison.mat': '7ab665f6108104cf5e2c3b9660dedd3db378a49d72fae49b5f8dd951998ca57e',
    'Figure 5 and 11A/rating_expt/results/ShapeSimRatings.mat': 'e5316ba6924cf5b0a50c03a749e7b0037504894160c826745add360dc6ec475f',
    'Figure 5 and 11A/rating_expt/stim/Fig5B_shapeStim4RatingExpt.mat': '4f41bc7faa428dd5ef41d1a8581b664ec4ff223acbcb96049faf64f80f90d075',
}


def correlation(a, b):
    return {'pearson': float(np.corrcoef(a, b)[0, 1]), 'spearman': float(spearmanr(a, b).statistic)}


def neighbors(reference, predicted):
    n = reference.shape[0]
    r, p = reference.copy(), predicted.copy()
    np.fill_diagonal(r, np.inf)
    np.fill_diagonal(p, np.inf)
    rows = np.arange(n)
    ri, pi = np.argmin(r, axis=1), np.argmin(p, axis=1)
    rank = 1 + np.sum(r < r[rows, pi, None], axis=1)
    reverse_rank = 1 + np.sum(p < p[rows, ri, None], axis=1)
    ratio = np.divide(r[rows, pi], r[rows, ri], out=np.full(n, np.nan), where=r[rows, ri]>0)
    finite = ratio[np.isfinite(ratio)]
    worst = np.argsort(np.where(np.isfinite(ratio), ratio, -np.inf))[-5:][::-1]
    return {
        'reference_nearest_ties': int(np.sum(np.sum(r == r[rows, ri, None], axis=1)>1)),
        'predicted_nearest_ties': int(np.sum(np.sum(p == p[rows, pi, None], axis=1)>1)),
        'exact_nearest_fraction': float(np.mean(rank==1)),
        'predicted_nearest_in_reference_top5': float(np.mean(rank<=5)),
        'reference_nearest_in_predicted_top5': float(np.mean(reverse_rank<=5)),
        'median_reference_rank_of_predicted_nearest': float(np.median(rank)),
        'ratio_quantiles': dict(zip(['median','p95','max'],np.quantile(finite,[.5,.95,1]).tolist())),
        'zero_reference_nearest': int(np.sum(r[rows,ri]==0)),
        'worst_ratio': [{'query_index':int(i),'reference_rival':int(ri[i]),'predicted_rival':int(pi[i]),'reference_distance_to_own_nearest':float(r[i,ri[i]]),'reference_distance_to_predicted_nearest':float(r[i,pi[i]]),'reference_rank':int(rank[i])} for i in worst],
        'all_rows': [{'query_index':int(i),'reference_rival':int(ri[i]),'predicted_rival':int(pi[i]),'reference_rank':int(rank[i]),'reverse_rank':int(reverse_rank[i]),'reference_distance_ratio':float(ratio[i]) if np.isfinite(ratio[i]) else None} for i in rows],
    }


def run(path):
    with zipfile.ZipFile(path) as z:
        data = {}
        for name, digest in INPUTS.items():
            raw = z.read(PREFIX + name)
            if hashlib.sha256(raw).hexdigest() != digest:
                raise ValueError('input digest mismatch: '+name)
            data[name] = loadmat(io.BytesIO(raw), squeeze_me=True, struct_as_record=False)
    net, ratings, stimuli = (data[k] for k in INPUTS)
    sc = net['SC']
    if sc.shape != (1000,40) or any(net[k].shape!=(1000,22) for k in ('matnet','kernet1','kernet2')):
        raise ValueError('unexpected reference dimensions')
    if net['shapes'].shape!=(1000,) or any(s.c.shape!=(384,2) for s in net['shapes']):
        raise ValueError('unexpected contour data')
    d = pdist(sc)
    d22 = pdist(sc[:,:22])
    reference = squareform(d)
    networks = {}
    for k in ('matnet','kernet1','kernet2'):
        p = pdist(net[k])
        networks[k] = {'published_formula':correlation(d,p), 'first22_diagnostic':correlation(d22,p), 'neighbors':neighbors(reference,squareform(p))}
    y = ratings['sim_ratings']
    pairs = stimuli['rate_stim']
    if y.shape!=(250,14) or pairs.shape!=(250,) or not np.isfinite(y).all():
        raise ValueError('unexpected rating data')
    normalized = 100*(y-y.min())/(y.max()-y.min())
    mean = normalized.mean(axis=1)
    x = np.array([float(s.dist) for s in pairs])
    own_dist = np.array([np.linalg.norm(s.shape1SC-s.shape2SC) for s in pairs])
    loo = [correlation(normalized[:,i],np.delete(normalized,i,axis=1).mean(axis=1)) for i in range(14)]
    return {'protocol':'phase111-shapecomp-reference-v1','source_run':'47706435586-1','inputs':INPUTS,'numpy':np.__version__,'scipy':scipy.__version__,'figure8':{'full_shapecomp_dims':40,'network_dims':22,'shapes':1000,'pairs':len(d),'full_vs_first22':correlation(d,d22),'networks':networks},'figure5b':{'pairs':250,'observers':14,'full_shapecomp_distance_vs_mean_human_rating':correlation(x,mean),'stored_distance_vs_22d_coordinates_max_abs_error':float(np.max(np.abs(x-own_dist))),'leave_one_observer_out':loo,'pair_rows':[{'index':i,'shapecomp_distance':float(x[i]),'human_mean_rating':float(mean[i])} for i in range(250)]}}


if __name__ == '__main__':
    if len(sys.argv)!=2:
        raise SystemExit('usage: shapecomp_reference_audit.py SELECTIVE_REFERENCE_ARTIFACT.zip')
    print(json.dumps(run(sys.argv[1]),indent=2,allow_nan=False))
