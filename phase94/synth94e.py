"""Active conflict-specific graph rewrites with geometric symmetry as an optional relation."""
import argparse,copy
import numpy as np
import synth94d as D
Q=D.Q
oldfresh=Q.fresh;oldrewrite=Q.rewrite

def fresh(r):
    g=oldfresh(r)
    if g is None:return None
    if r.random()<.30:
        p=np.asarray(g['p']);n=len(p)
        if n>=3 and n<=8:
            ax=int(r.integers(2));c=np.array([Q.A/2,Q.P/2]);order=np.argsort(p[:,ax]);pairs=[]
            for i,j in zip(order[:n//2],order[::-1][:n//2]):
                v=(p[i].copy()+p[j])/2;off=(p[j,ax]-p[i,ax])/2;v[ax]=c[ax];p[i]=v;p[j]=v;p[i,ax]-=off;p[j,ax]+=off;pairs.append([int(i),int(j),ax])
            if n%2:p[order[n//2],ax]=c[ax]
            if len(np.unique(p.round(6),axis=0))==n:g['p']=p.tolist();g['mirror']=pairs;g['ties']=[]
    return g

def branch(g,r):
    q=copy.deepcopy(g);p=np.asarray(q['p']);n=len(p)
    if n>=11:return fresh(r)
    # Add a salient arm at a real shared node, not a near intersection or cut.
    if q['faces'] and r.random()<.58:
        f=q['faces'][int(r.integers(len(q['faces'])))];k=int(r.choice(f['ids']))
    elif q['e'] and r.random()<.45:
        j=int(r.integers(len(q['e'])));a,b=q['e'].pop(j);v=(p[a]+p[b])/2;q['p'].append(v.tolist());q['w'].append(float((q['w'][a]+q['w'][b])/2));q['e'] += [[a,n],[n,b]];p=np.asarray(q['p']);k=n;n+=1
    else:k=int(r.integers(n))
    angle=float(r.choice([r.uniform(0,2*np.pi),r.integers(8)*np.pi/4]));v=p[k]+r.uniform(4.8,10.)*np.array([np.cos(angle),np.sin(angle)]);q['p'].append(v.tolist());q['w'].append(float(r.uniform(.95,2.35)));q['e'].append([k,n]);return q

def cycle_rewrite(g,r):
    q=copy.deepcopy(g)
    if q['faces'] and r.random()<.58:
        j=int(r.integers(len(q['faces'])));f=q['faces'][j];ids=f['ids']
        if r.random()<.48:
            q['faces'].pop(j);k=int(r.integers(len(ids)));seq=ids[k:]+ids[:k];q['e'] += [list(e) for e in zip(seq[:-1],seq[1:])];return q
        if r.random()<.55:f['wall']=0. if f['wall'] else float(r.uniform(1.3,2.5));return q
    return branch(q,r)

def targeted(g,r,rad,structural,ch):
    if not structural or ch<0 or r.random()<.27:return oldrewrite(g,r,rad,structural)
    if r.random()<.28:return fresh(r)
    if ch in (2,5):
        if r.random()<.60:return branch(g,r)
        q=copy.deepcopy(g);p=np.asarray(q['p']);es=[e for e in Q.planar(p) if tuple(e) not in {tuple(sorted(x)) for x in q['e']}];
        if es:q['e'].append(list(es[int(r.integers(len(es)))]));return q
        return cycle_rewrite(g,r)
    if ch==4:return cycle_rewrite(g,r)
    if ch in (1,3):
        if r.random()<.5:return branch(g,r)
        return cycle_rewrite(g,r)
    return oldrewrite(g,r,rad,True)

Q.fresh=fresh;Q.targeted=targeted
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=94005);p.add_argument('--rounds',type=int,default=42);p.add_argument('--export',type=Q.Path);a=p.parse_args();Q.export(a.export) if a.export else Q.main(a.seed,a.rounds)
