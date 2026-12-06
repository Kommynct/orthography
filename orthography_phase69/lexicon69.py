"""Full corpus, exact one-edit lexical neighborhoods. No length/rank truncation.
The query budget is explicit and separate from the rival set. Lexical neighbors
are not the full open-text hypothesis space. Cross-token order is not fabricated.
"""
import csv,gzip,hashlib,json,string
from pathlib import Path
import numpy as np
R=Path(__file__).resolve().parent;ROOT=R.parent
CH=string.ascii_lowercase+string.digits

def read(kind):
    folder='numeric_corpus' if kind.startswith('number') else 'corpus';out={}
    with gzip.open(ROOT/'orthography_phase24'/folder/'tokens.tsv.gz','rt') as f:
        for row in csv.DictReader(f,delimiter='\t'):
            w=row['token'];n=int(row['strict_count'] if kind=='number_strict' else row['count'])
            if not w or not n or any(c not in CH for c in w):continue
            if kind.startswith('number') and not w.isdigit():continue
            if kind=='word' and not w.isalpha():continue
            if kind=='mixed' and (w.isdigit() or w.isalpha()):continue
            out[w]=out.get(w,0)+n
    return out

def split(rows):
    # Freeze on token identities. Frequency strata maintain approximate mass
    # coverage, but the largest individual word cannot be shared across folds.
    parts=[{}, {}, {}];ranked=sorted(rows,key=lambda w:(-rows[w],w))
    for i in range(0,len(ranked),5):
        group=ranked[i:i+5];group.sort(key=lambda w:hashlib.blake2s(w.encode(),digest_size=8).digest())
        for j,w in enumerate(group):parts[min(2,max(0,j-2))][w]=rows[w]
    assert not any(set(parts[i])&set(parts[j]) for i in range(3) for j in range(i));assert sum(map(len,parts))==len(rows)
    return parts

def rivals(w,lex,alphabet):
    candidates=set()
    for i in range(len(w)):
        candidates.add(w[:i]+w[i+1:]);candidates.update(w[:i]+c+w[i+1:] for c in alphabet if c!=w[i])
        if i+1<len(w):candidates.add(w[:i]+w[i+1]+w[i]+w[i+2:])
    for i in range(len(w)+1):candidates.update(w[:i]+c+w[i:] for c in alphabet)
    candidates.discard(w);return sorted(v for v in candidates if v in lex)

def samples(lex,kind,rng,n,weighted):
    keys=list(lex);mass=np.array(list(lex.values()),float);mass/=mass.sum();alphabet=string.ascii_lowercase if kind=='word' else string.digits if kind.startswith('number') else CH
    # Sampling WITH replacement preserves the token distribution, including frequent repeats.
    groups=[];empty=0
    for i in rng.choice(len(keys),n,replace=True,p=mass if weighted else None):
        w=keys[i];v=rivals(w,lex,alphabet);empty+=not v
        # Keep all edit neighbors. Include a nonlocal rival set as a separate arm.
        groups.append((w,v))
    return groups,empty

def main():
    report={};r=np.random.default_rng(69001)
    for kind in ('word','number','number_strict','mixed'):
        rows=read(kind);parts=split(rows);total=sum(rows.values());ranked=list(rows.items());old=[(w,n) for w,n in ranked if len(w)<=8][:16000];report[kind]={'types':len(rows),'tokens':total,'max_length':max(map(len,rows)),'legacy_types':len(old),'legacy_token_coverage':sum(n for _,n in old)/total,'legacy_type_coverage':len(old)/len(rows),'parts':[{'types':len(p),'tokens':sum(p.values()),'mass':sum(p.values())/total} for p in parts],'queries':{}}
        for i,part in enumerate(parts):
            for mode in ('weighted','balanced'):
                groups,empty=samples(part,kind,r,64,mode=='weighted');counts=[len(v) for _,v in groups];report[kind]['queries'][f'{i}/{mode}']={'n':len(groups),'no_edit_neighbor':empty,'rivals':sum(counts),'max':max(counts),'median':float(np.median(counts))}
    (R/'coverage69.json').write_text(json.dumps(report,indent=2));print(json.dumps(report,indent=2))
if __name__=='__main__':main()
