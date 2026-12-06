"""Full-count analytical sequence oracle, not font or alphabet synthesis."""
import argparse,json,time
from pathlib import Path
import numpy as np
from sequence_oracle import scenes,blocks,nearest,brute
DEST=Path(__file__).resolve().parents[1]/'.ci-output/phase110'


def parity():
    rng=np.random.default_rng(110401);errors=[]
    for n in (2,3,4,5,6):
        for i in range(4):
            b=rng.normal(size=(3,n,15 if i!=3 else 3));b[:,-1]=0
            if i==1:b[:,0]=b[:,1]
            a=nearest(b,force_blocks=True,block=17);d=brute(b);errors.append(float(np.max(abs(d-a['distance']))));assert errors[-1]<1e-10
    return max(errors)


def run(part):
    t=time.monotonic();k=37;b=np.zeros((3,k,108));
    for p in range(3):b[p,:36,p*36:(p+1)*36]=np.eye(36)
    l,z=scenes(b);start=part*len(l)//2;end=(part+1)*len(l)//2;rivals=[];dist=[];err=0.
    a=np.array([1.,2-np.sqrt(2),2-2*np.sqrt(2/3),2-2*np.sqrt(2/3)]);c=np.array([1.,2-2/np.sqrt(3),1.,2-2/np.sqrt(3)])
    for i,j,r,d in blocks(l,z,block=256,start=start,stop=end):
        m=(l[i:j]!=36).sum(1);expected=np.column_stack((a[m],c[m]));err=max(err,float(abs(d-expected).max()));assert err<1e-10;assert np.all((l[i:j,None]!=l[r]).sum(2)>=np.array([1,2]));rivals.append(r);dist.append(d)
    np.savez_compressed(DEST/f'sequence-full-{part}.npz',start=start,end=end,rivals=np.vstack(rivals),distance=np.vstack(dist));out={'part':part,'rows':end-start,'rivals_per_row':len(l)-1,'max_error':err,'seconds':time.monotonic()-t,'scope':'analytical orthogonal slot basis'}
    if part==0:
        b=np.zeros((3,10,30))
        for p in range(3):b[p,:,p*10:(p+1)*10]=np.eye(10)
        a=nearest(b,force_blocks=True);out['numeric_only_rows']=len(a['labels']);out['numeric_only_error']=float(abs(a['distance']-np.array([2/3,4/3])).max());assert out['numeric_only_error']<1e-10;out['small_independent_parity']=parity()
    (DEST/f'sequence-full-{part}.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out),flush=True)

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('part',type=int,choices=[0,1]);run(p.parse_args().part)
