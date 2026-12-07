"""Observed joint CVC phonetic responses; development only, not direct visual report."""
import argparse
import itertools
import json
import io
import zipfile
from pathlib import Path
import numpy as np
import pandas as pd
from scipy.special import expit, softmax
from phase155 import evaluate as old
from phase156 import compare as baseline
from phase156.metrics import wrong, score, paired_bootstrap, require
from phase156.trials import pattern_distribution, sequence_score

C,V=old.C,old.V
ROLES=[C,V,C]
VALID=list(itertools.product(*ROLES))
RESPONSE=VALID+[('NO_RESPONSE',),('OTHER',)]
INDEX={x:i for i,x in enumerate(RESPONSE)}
BITS=((np.arange(8)[:,None]>>np.arange(3))&1).astype(bool)


def counts(paths):
    with zipfile.ZipFile(paths/'rtx5j-osfstorage-archive.zip') as z:b=z.read('Data and Analyses/OrthographyTraining_ReadAloud.csv')
    require(old.sha(b)=='52716d938994f4eecceca4aa288cd52d66100731db15da037cdf79b7ca860940','source table')
    d=pd.read_csv(io.BytesIO(b),encoding='latin1',low_memory=False);d=d[~d.Subject.astype(str).isin(['317','318'])].copy();require(len(d)==75648 and d.Subject.nunique()==48,'included roster');d=d[d.Experiment=='Exp2'];targets=sorted(set(tuple(x) for x in d.Aud));require(len(targets)==48 and all(t in INDEX for t in targets),'target vocabulary');tidx={x:i for i,x in enumerate(targets)}
    sets={};readers={}
    for script,group in d.groupby('Language'):
        ids=sorted(group.Subject.unique());require(len(ids)==24,'reader roster');readers[script]=set(ids);idmap={r:i for i,r in enumerate(ids)};c=np.zeros((len(ids),len(targets),len(RESPONSE)),int);audit={'mapping_excluded':0,'missing':0,'valid_cvc':0,'no_response':0,'other':0}
        for subj,a,v,y in group[['Subject','Aud','Vis','ParticipantResponse']].itertuples(index=False,name=None):
            if not(v.startswith(a+'S') and v.endswith('_'+script)):audit['mapping_excluded']+=1;continue
            if pd.isna(y):audit['missing']+=1;continue
            if y=='no response':r=('NO_RESPONSE',);audit['no_response']+=1
            elif len(y)==3 and all(x in role for x,role in zip(y,ROLES)):r=tuple(y);audit['valid_cvc']+=1
            else:r=('OTHER',);audit['other']+=1
            c[idmap[subj],tidx[tuple(a)],INDEX[r]]+=1
        require(c.sum()+audit['missing']+audit['mapping_excluded']==len(group),'outcome coverage');sets[script]={'counts':c,'audit':audit}
    require(readers['G']==readers['H'],'paired source roster changed')
    # Both scripts are read by exactly the same 24 people. Split by the shared reader, not script.
    roster=sorted(readers['G']);order=sorted(range(len(roster)),key=lambda i:old.sha(('phase156-paired-reader:'+str(roster[i])).encode()))
    halves=np.array_split(order,2)
    return targets,sets,halves


def patterns(c,targets):
    q=np.zeros((len(targets),len(VALID)),int)
    for i,t in enumerate(targets):
        for j,y in enumerate(VALID):q[i,j]=sum((x!=z)<<k for k,(x,z) in enumerate(zip(t,y)))
    return q,np.bincount(q.ravel(),weights=c[:,:,:len(VALID)].sum(0).ravel(),minlength=8)


def role_counts(c,targets):
    # Pooled consonant/vowel actual substitutions, preserving observed role.
    out=[np.zeros((len(c),8,8),int) for _ in range(2)];ri=[np.array([role.index(y[k]) for y in VALID]) for k,role in enumerate(ROLES)]
    for i,t in enumerate(targets):
        for k,role in enumerate(ROLES):
            z=out[k==1];ti=role.index(t[k]);
            for j in range(8):z[:,ti,j]+=c[:,i,:len(VALID)][:,ri[k]==j].sum(1)
    return out


def build(targets,pattern,conditional,category):
    p=np.zeros((len(targets),len(RESPONSE)));require(np.isclose(pattern.sum(),1) and np.isclose(category.sum(),1),'mass')
    for i,t in enumerate(targets):
        for j,y in enumerate(VALID):
            mask=sum((x!=z)<<k for k,(x,z) in enumerate(zip(t,y)));v=category[0]*pattern[mask]
            for k,(a,b,role) in enumerate(zip(t,y,ROLES)):
                if a!=b:v*=conditional[k==1][role.index(a),role.index(b)]
            p[i,j]=v
        p[i,-2:]=category[1:]
    require(np.allclose(p.sum(1),1,atol=1e-12,rtol=0),'joint distribution mass')
    return p


def main(paths,results_dir):
    old.check(paths);targets,sets,halves=counts(paths);prior=json.loads((results_dir/'results.json').read_text());geo=json.loads((results_dir/'geometry.json').read_text());fits=json.loads((results_dir/'readout_fits.json').read_text());fit=fits['Rastle']['optical'];b=np.array(fit['coefficients']);frozen=json.loads(old.FROZEN.read_text());l=float(expit(frozen['best']['elastic_only']['beta'][-1]));out={}
    for held,train in [('G','H'),('H','G')]:
        allc=sets[held]['counts'];allt=sets[train]['counts'];prior_s=prior['sets'];z=geo[held]
        allroles=role_counts(allc,targets)
        for k,name in enumerate(['consonants','vowels']):require(np.array_equal(allroles[k].sum(0),prior_s[held+'/'+name]['counts']),'role count parity')
        out[held]={'training_script':train,'audit':sets[held]['audit'],'shared_readers_in_source':24,'folds':[]}
        for fold in range(2):
            test_ids=halves[fold];train_ids=halves[1-fold];require(len(set(test_ids)&set(train_ids))==0,'reader leakage');c=allc[test_ids];tr=allt[train_ids];q,pt=patterns(tr,targets);pat=(pt+.5)/(pt.sum()+4);marg=pat@BITS;fac=pattern_distribution(marg);require(np.max(np.abs(fac@BITS-marg))<1e-12,'pattern marginals differ');cat=np.array([tr[:,:,:512].sum(),tr[:,:,512].sum(),tr[:,:,513].sum()],float)+.5;cat/=cat.sum();cs=role_counts(c,targets);ts=role_counts(tr,targets);cond=[];native=[];frozen_roles=[];comparisons={}
            for k,role in enumerate([C,V]):
                name='consonants' if k==0 else 'vowels';ix=[z['labels'].index(a) for a in role];dist=np.array(z['optical'])[np.ix_(ix,ix)];raw=np.array(z['learned'])[np.ix_(ix,ix)];u=np.eye(8,dtype=bool);a=wrong(ts[k]).sum(0)+.5*(~u);emp=a/a.sum(1,keepdims=True);p=baseline.choice(baseline.scale_matrix(dist)[...,None],b);fr=(1-l)*softmax(-raw,axis=1)+l/8;cond.append(emp);native.append(p);frozen_roles.append(fr);comparisons[name]={'cross_script_label_reference':score(cs[k],-emp,emp,list(role)),'cross_script_vs_uniform':paired_bootstrap(cs[k],-emp,-((~u)/7),emp,(~u)/7),'source_held_optical':score(cs[k],-p,p,list(role))}
            valid_frozen=np.zeros((len(targets),len(VALID)))
            for i,t in enumerate(targets):
                for j,y in enumerate(VALID):valid_frozen[i,j]=np.prod([frozen_roles[k==1][role.index(a),role.index(b)] for k,(a,b,role) in enumerate(zip(t,y,ROLES))])
            result={'fold':fold,'training_readers':len(train_ids),'test_readers':len(test_ids),'role_confusion':comparisons,'training_wrong_position_pattern':pat.tolist(),'training_wrong_position_marginals':marg.tolist(),'models':{'frozen_factorized_conditional_on_valid_CVC':sequence_score(c[:,:,:512],valid_frozen,targets,VALID,ROLES)}}
            for name,condp in [('optical',native),('cross_script_label_reference',cond)]:
                for model,pattern in [('factorized',fac),('joint_position_pattern',pat)]:result['models'][name+'_'+model]=sequence_score(c,build(targets,pattern,condp,cat),targets,RESPONSE,ROLES)
            out[held]['folds'].append(result)
        result=out[held];fs=result['folds'];summary={}
        for k in fs[0]['models']:
            x=[v['models'][k] for v in fs];n=sum(v['trials'] for v in x);summary[k]={'trials':n,'full_nll':sum(v['trials']*v['full_nll'] for v in x)/n,'error_count_observed':np.sum([v['error_count_observed'] for v in x],0).tolist(),'error_count_predicted':np.sum([v['error_count_predicted'] for v in x],0).tolist()}
        result['pooled_disjoint_folds']=summary
        role_summary={}
        for role in ['consonants','vowels']:
            role_summary[role]={}
            for method in ['cross_script_label_reference','source_held_optical']:
                x=[v['role_confusion'][role][method] for v in fs];n=sum(v['errors'] for v in x);role_summary[role][method]={'errors':n,'rank':sum(v['errors']*v['micro'][0] for v in x)/n,'wrong_nll':sum(v['errors']*v['wrong_nll'] for v in x)/n}
        result['pooled_role_confusion']=role_summary
        print(held,[(k,round(x['full_nll'],4),x['error_count_observed'],[round(y,2) for y in x['error_count_predicted']]) for k,x in summary.items()],flush=True)
    baseline.write(results_dir/'sequence.json',out)

if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('paths',type=Path);ap.add_argument('results_dir',type=Path);a=ap.parse_args();main(a.paths,a.results_dir)
