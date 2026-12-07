import sys,json
from pathlib import Path
import numpy as np
from score import context,load_partition,rankvalues,summarize,boot,write,digest

def main(path,out):
    f=json.loads((out/'freeze.json').read_text());assert digest(out/'predictions.npz')==f['prediction_sha256'] and digest(out/'metadata.json')==f['metadata_sha256']
    m,rows,bm=context(out);ri,rr,y=load_partition(path,m,rows,bm,'eval');assert len(rr)==9504
    group=np.array([rows[i]['group'] for i in rr]);item=np.array([rows[i]['item'] for i in rr]);st=np.array([rows[i]['stage'] for i in rr]);correct=np.array([rows[i]['correct'] for i in rr]);counts=np.zeros((len(rows),3),int);np.add.at(counts,(rr,y),1)
    pred=dict(np.load(out/'predictions.npz'));ref=np.full((len(rows),3),-np.log(3.));G=m['groups'];groups={g:np.where(group==g)[0] for g in G}
    for a,b in [(G[0],G[1]),(G[1],G[0])]:
        assert not set(ri[groups[a]])&set(ri[groups[b]])
        for i,j in zip(bm[a,'greebles'],bm[b,'greebles']):
            assert rows[i]['item']==rows[j]['item'] and rows[i]['correct']==rows[j]['correct'];c=counts[j]+.5;ref[i]=np.log(c/c.sum());assert int(counts[j].sum())==len(set(ri[groups[b]]))
    assert np.max(abs(np.exp(ref).sum(1)-1))<1e-12;pred['cross_language']=ref
    vals={k:rankvalues(lp,rr,y,correct) for k,lp in pred.items()}
    masks={'all':np.ones(len(rr),bool),'learning':st=='learning','membership':st=='membership'}
    for g in G:
        masks[g]=group==g
        for s in ['learning','membership']:masks[g+'_'+s]=(group==g)&(st==s)
    results={};details={}
    for name,mask in masks.items():
        results[name]={};details[name]={}
        for model,lp in sorted(pred.items()):
            sm,detail=summarize(vals[model],lp,rr,y,rows,mask);results[name][model]=sm;details[name][model]=detail
        results[name]['cross_language']['paired']={}
        for base in ['uniform','elastic','rgb_mean']:
            d=vals['cross_language']-vals[base];d[:,3]=vals['cross_language'][:,3];n=int(mask.sum());w=int(d[mask,3].sum());results[name]['cross_language']['paired'][base]={'full_nll':float(d[mask,0].mean()),'wrong_nll':float(d[mask,4].sum()/w),'wrong_rank':float(d[mask,5].sum()/w),'reader_ci':boot(d,ri,mask),'item_ci':boot(d,item,mask)}
        print(name, {k:round(results[name]['cross_language'][k],6) for k in ['full_nll','wrong_nll','wrong_rank','worst_item_rank','tail_rank_macro','absolute_wrong_l1_per_trial','predicted_accuracy']})
    write(out/'reference177.json',{'phase176_results_sha256':digest(out/'results.json'),'source_sha256':digest(Path(__file__)),'subsets':results,'item_detail':details})
    for name in ['all','learning','membership']:
        print(name,json.dumps(results[name]['cross_language'],indent=2))

if __name__=='__main__':main(Path(sys.argv[1]),Path(sys.argv[2]))
