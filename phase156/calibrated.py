"""Stronger nested calibration of every comparator using training-source readers only.

A retrospective development extension: the first fixed-ridge results were already
seen. The tested sources are not blind, and no model is promoted from this audit.
"""
import argparse
import collections
import io
import json
import hashlib
import zipfile
from pathlib import Path
import numpy as np
from scipy.io import loadmat
from phase155 import evaluate as old
from phase156 import compare
from phase156 import sequence_audit
from phase156.metrics import require, wrong, score, paired_bootstrap, logscore, uniform

RIDGES=(.001,.01,.1,1.)
FEATURES={k:[k] for k in ('raw','optical','csf','shape_context','moments','learned')}
FEATURES['combined']=list(FEATURES)


def sloan_aligned(paths):
    data=collections.defaultdict(lambda:collections.defaultdict(lambda:np.zeros((9,9),int)));hashes=[];total=valid=0
    with zipfile.ZipFile(paths/'crowding-data.zip') as z:
        for k in sorted(k for k in z.namelist() if k.endswith('.mat')):
            b=z.read(k);hashes.append(hashlib.sha1(f'blob {len(b)}\0'.encode()+b).hexdigest())
            for o in loadmat(io.BytesIO(b),simplify_cells=True)['oo']:
                e=int(np.linalg.norm(o['eccentricityXYDeg']));require(o['alphabet']==old.A and o['getAlphabetFromDisk']==1 and o['wordLength']==3 and o['task']=='identify','Sloan metadata');require(sum(t['gazeOk'] for t in o['trialData'])==35,'gaze roster')
                for t in o['trialData']:
                    total+=1
                    if not t['gazeOk']:continue
                    require(len(t['targets'])==1 and abs(t['spacingDeg']-1.4*t['targetDeg'])<1e-12,'spacing');i,j=map(old.A.index,(t['targets'],t['responses']));require((i==j)==bool(t['targetScores'])==bool(t['responseScores']),'response parity');data[str(e)][o['observer']][i,j]+=1;valid+=1
    require(len(hashes)==196 and old.sha(' '.join(hashes).encode())=='395598ed675c40dba38e4d26bcba7a6682aca3287c1bbf84aa993fa67c04e483' and (total,valid)==(30106,27440),'Sloan source parity')
    keys=sorted(data['5']);require(len(keys)==49 and keys==sorted(data['10']),'shared Sloan reader roster');order=sorted(range(len(keys)),key=lambda i:old.sha(('phase156-sloan-reader:'+str(keys[i])).encode()));return {('Sloan',e+'deg'):(list(old.A),np.stack([v[k] for k in keys])) for e,v in data.items()},np.array_split(order,2)


def load(paths,results):
    old.check(paths);pred=json.loads((results/'geometry.json').read_text());prev=json.loads((results/'results.json').read_text());h1,folds1=sloan_aligned(paths);targets,r,folds2=sequence_audit.counts(paths);h2={}
    for a,z in r.items():
        cs=sequence_audit.role_counts(z['counts'],targets)
        for role,L,c in zip(('consonants','vowels'),(old.C,old.V),cs):h2[a,role]=(list(L),c)
    sets={}
    for (s,t),(labels,c) in sorted({**h1,**h2}.items()):
        name=s+'/'+t;z=pred[s];ix=[z['labels'].index(k) for k in labels];mat={k:np.array(v)[np.ix_(ix,ix)] for k,v in z.items() if k!='labels'};require(np.array_equal(c.sum(0),prev['sets'][name]['counts']),'aggregate parity');group='Sloan' if s=='Sloan' else 'Rastle';folds=folds1 if group=='Sloan' else folds2;require(len(set(folds[0])&set(folds[1]))==0 and len(folds[0])+len(folds[1])==len(c),'reader fold coverage');sets[name]=dict(source=group,counts=c,labels=labels,matrix=mat,folds=folds)
    return sets


def predict(s,features,b):
    return compare.choice(np.stack([compare.scale_matrix(s['matrix'][j]) for j in features],axis=-1),b)


def main(paths,results):
    sets=load(paths,results);out={};frozen={}
    for held in ('Sloan','Rastle'):
        train={k:v for k,v in sets.items() if v['source']!=held};test={k:v for k,v in sets.items() if v['source']==held};require(set(train).isdisjoint(test),'source leakage');frozen[held]={}
        for method,features in FEATURES.items():
            values=[]
            for lam in RIDGES:
                losses=[]
                for fold in range(2):
                    tr={k:{**v,'counts':v['counts'][v['folds'][1-fold]]} for k,v in train.items()};b,_=compare.fit(tr,features,lam)
                    for s in train.values():
                        c=wrong(s['counts'][s['folds'][fold]]).sum(0);loss=logscore(c,predict(s,features,b));require(loss is not None,'infinite calibration loss');losses.append(loss)
                values.append({'ridge':lam,'mean_reader_disjoint_train_source_nll':float(np.mean(losses)),'per_condition_fold_nll':losses})
            # Larger ridge is deterministic tie-break. No evaluation source labels used.
            lam=min(values,key=lambda z:(z['mean_reader_disjoint_train_source_nll'],-z['ridge']))['ridge'];b,f=compare.fit(train,features,lam);frozen[held][method]={'selected_fit':f,'calibration_grid':values}
    compare.write(results/'nested_fits.json',frozen)
    for held in ('Sloan','Rastle'):
        for name,s in sets.items():
            if s['source']!=held:continue
            c=s['counts'];n=c.shape[1];u=uniform(n);p0=predict(s,FEATURES['optical'],np.array(frozen[held]['optical']['selected_fit']['coefficients']));v={}
            for method,features in FEATURES.items():
                f=frozen[held][method]['selected_fit'];p=predict(s,features,np.array(f['coefficients']));z=score(c,-p,p,s['labels']);z['vs_uniform']=paired_bootstrap(c,-p,-u,p,u);z['vs_calibrated_optical']=paired_bootstrap(c,-p,-p0,p,p0);v[method]=z
            out[name]=v;print(name,[(k,round(a['wrong_nll'],5),round(a['micro'][0],4),frozen[held][k]['selected_fit']['ridge']) for k,a in v.items()],flush=True)
    compare.write(results/'nested_results.json',out)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('paths',type=Path);ap.add_argument('results',type=Path);a=ap.parse_args();main(a.paths,a.results)
