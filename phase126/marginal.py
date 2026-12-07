"""Phase126: task-specific, marginal Sloan central report; no flanker labels."""
import argparse
from collections import Counter
import hashlib
from io import BytesIO
import json
from pathlib import Path
import zipfile

import numpy as np
from scipy.io import loadmat
from scipy.optimize import minimize
from scipy.special import expit

ALPHABET = 'DHKNORSVZ'
MERIDIANS = {(1, 0): 0, (-1, 0): 1, (0, 1): 2, (0, -1): 3}
HERE = Path(__file__).resolve().parent


def load(archive):
    manifest = json.loads((HERE / 'crowding_source_manifest.json').read_text())
    expected = {f['path']: f for f in manifest['files']}
    conditions = []
    with zipfile.ZipFile(archive) as z:
        names = [n for n in z.namelist() if not n.endswith('/')]
        assert len(names) == len(expected) and set(names) == set(expected)
        for n in sorted(names):
            raw = z.read(n)
            f = expected[n]
            assert len(raw) == f['bytes']
            assert hashlib.sha1(f'blob {len(raw)}\0'.encode() + raw).hexdigest() == f['git_blob_sha1']
            for a in loadmat(BytesIO(raw), simplify_cells=True)['oo']:
                assert a['alphabet'] == ALPHABET and a['targetFont'] == 'Sloan'
                assert a['getAlphabetFromDisk'] == 1 and a['wordLength'] == 3
                assert a['durationSec'] == .15 and a['flankingDirection'] == 'radial'
                assert a['fixedSpacingOverSize'] == 1.4
                assert sum(t['gazeOk'] for t in a['trialData']) == 35
                for t in a['trialData']:
                    assert t['targets'] in ALPHABET and len(t['targets']) == 1
                    assert abs(t['targetDeg'] * 1.4 - t['spacingDeg']) < 1e-12
                conditions.append(a)
    readers = sorted({a['observer'] for a in conditions},
                     key=lambda s: hashlib.sha256(('phase126-reader:' + s).encode()).digest())
    assert len(conditions) == 784 and len(readers) == 49
    assert sum(len(a['trialData']) for a in conditions) == 30106
    assert Counter((a['observer'], a['session'], tuple(a['eccentricityXYDeg'])) for a in conditions).most_common(1)[0][1] == 1
    return conditions, readers


def collect(conditions, readers, role, session, ecc):
    roles = {r: 0 if i < 29 else 1 if i < 39 else 2 for i, r in enumerate(readers)}
    vals = []
    for a in conditions:
        xy = np.asarray(a['eccentricityXYDeg'], dtype=int)
        if roles[a['observer']] != role or a['session'] != session or np.linalg.norm(xy) != ecc:
            continue
        mer = MERIDIANS[tuple(xy // ecc)]
        for t in a['trialData']:
            if not t['gazeOk']:
                continue
            target = ALPHABET.index(t['targets'])
            response = ALPHABET.index(t['responses'])
            assert bool(t['targetScores']) == bool(t['responseScores']) == (target == response)
            vals.append((readers.index(a['observer']), mer, target, response, float(t['spacingDeg']), ecc))
    return np.array(vals)


def design(rows, model, transfer='ratio'):
    x = np.column_stack([np.ones(len(rows)), np.eye(9)[rows[:, 2].astype(int), 1:],
                         np.eye(4)[rows[:, 1].astype(int), 1:]])
    if model != 'A':
        denom = rows[:, 5] if transfer == 'ratio' else 5.
        x = np.column_stack([x, np.log(rows[:, 4] / denom)])
    return x


def predict(w, x, link):
    f = expit(x @ w)
    lo = 1 / 9 if link == 'floor' else 0.
    return lo + (.99 - lo) * f


def obj(w, x, y, link, lam):
    f = expit(x @ w)
    lo = 1 / 9 if link == 'floor' else 0.
    a = .99 - lo
    p = np.clip(lo + a * f, 1e-14, 1 - 1e-14)
    d = (p - y) / (p * (1 - p)) * a * f * (1 - f)
    r = w.copy()
    r[0] = 0
    return -np.sum(y * np.log(p) + (1 - y) * np.log1p(-p)) + lam / 2 * (r @ r), x.T @ d + lam * r


def ce(p, y):
    return -np.log(np.where(y, p, 1 - p))


def fit(conditions, readers):
    dev = collect(conditions, readers, 0, 1, 5)
    cal = collect(conditions, readers, 1, 1, 5)
    ydev, ycal = dev[:, 2] == dev[:, 3], cal[:, 2] == cal[:, 3]
    fits = {}
    for model in ['A', 'B']:
        X, Xcal = design(dev, model), design(cal, model)
        for link in ['logit', 'floor']:
            for lam in [1, 10, 50]:
                res = minimize(obj, np.zeros(X.shape[1]), args=(X, ydev, link, lam),
                               jac=True, method='L-BFGS-B',
                               options={'ftol': 1e-12, 'gtol': 1e-8, 'maxiter': 500})
                assert res.success, res.message
                loss = ce(predict(res.x, Xcal, link), ycal).mean()
                fits[model, link, lam] = (loss, res.x)
    selected = {m: min((k for k in fits if k[0] == m), key=lambda k: fits[k][0]) for m in ['A', 'B']}
    rng = np.random.default_rng(126)
    for m in ['A', 'B']:
        X = design(dev, m)
        v = rng.normal(size=X.shape[1])
        v /= np.linalg.norm(v)
        w = rng.normal(size=X.shape[1]) * .3
        for link in ['logit', 'floor']:
            h = 1e-5
            _, g = obj(w, X, ydev, link, 10)
            fd = (obj(w + h*v, X, ydev, link, 10)[0] - obj(w - h*v, X, ydev, link, 10)[0]) / (2*h)
            assert abs(fd - v @ g) < 1e-5
    counts = np.ones((9, 9))
    np.fill_diagonal(counts, 0)
    np.add.at(counts, (dev[~ydev, 2].astype(int), dev[~ydev, 3].astype(int)), 1)
    wrong = counts / counts.sum(1, keepdims=True)
    return {'selected': {m: {'link': k[1], 'ridge': k[2], 'weights': fits[k][1].tolist(),
                            'cal_nll': float(fits[k][0])} for m, k in selected.items()},
            'grid': [{'model': m, 'link': link, 'ridge': lam, 'cal_nll': float(loss)}
                     for (m, link, lam), (loss, _) in fits.items()],
            'wrong_distribution': wrong.tolist(), 'development_n': len(dev),
            'calibration_n': len(cal), 'calibration_correct': float(ycal.mean())}


def evaluate(conditions, readers, frozen):
    out = {}
    wrong = np.asarray(frozen['wrong_distribution'])
    for session in (1, 2):
        for ecc in (5, 10):
            rows = collect(conditions, readers, 2, session, ecc)
            y = rows[:, 2] == rows[:, 3]
            wp = wrong[rows[:, 2].astype(int), rows[:, 3].astype(int)]
            err = np.zeros(len(rows))
            err[~y] = -np.log(wp[~y])
            base, losses = {}, {}
            for name, m, tr in [('A', 'A', 'ratio'), ('B_absolute', 'B', 'absolute'),
                                ('C_ratio', 'B', 'ratio')]:
                k = frozen['selected'][m]
                p = predict(np.asarray(k['weights']), design(rows, m, tr), k['link'])
                l = ce(p, y)
                losses[name] = l
                base[name] = {'correct_nll': float(l.mean()), 'predicted_correct': float(p.mean()),
                              'correct_brier': float(((p-y)**2).mean()),
                              'full_nll': float((l+err).mean()),
                              'full_nll_uniform_wrong': float(l.mean()+(~y).mean()*np.log(8)),
                              'meridians': [{'n': int((rows[:, 1] == mer).sum()),
                                             'correct_nll': float(l[rows[:, 1] == mer].mean()),
                                             'obs': float(y[rows[:, 1] == mer].mean()),
                                             'pred': float(p[rows[:, 1] == mer].mean())} for mer in range(4)]}
            for a, b in [('A', 'C_ratio'), ('B_absolute', 'C_ratio')]:
                d = losses[a] - losses[b]
                grp = np.array([d[rows[:, 0] == r].mean() for r in np.unique(rows[:, 0])])
                base[b]['paired_vs_' + a] = {'improved': int((grp > 1e-10).sum()), 'readers': len(grp),
                                           'min': float(grp.min()), 'max': float(grp.max()), 'mean': float(grp.mean())}
            out[f's{session}_e{ecc}'] = {'n': len(y), 'observed_correct': float(y.mean()),
                                      'wrong_nll_empirical': float(err[~y].mean()),
                                      'wrong_nll_uniform': float(np.log(8)), 'models': base}
    return out


def main():
    p = argparse.ArgumentParser()
    p.add_argument('archive')
    p.add_argument('stage', choices=['fit', 'eval'])
    p.add_argument('--calibration', type=Path, default=HERE / 'calibration.json')
    args = p.parse_args()
    conditions, readers = load(args.archive)
    result = fit(conditions, readers) if args.stage == 'fit' else evaluate(
        conditions, readers, json.loads(args.calibration.read_text()))
    print(json.dumps(result, indent=2))


if __name__ == '__main__':
    main()
