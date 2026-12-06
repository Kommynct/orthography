"""Joint search with position-tolerant matching and continuous motif repulsion."""
import argparse
import numpy as np
import synth95b as B
M=B.M;Q=B.Q
prev=M.matrices
Q.CHANNELS[9]='relative translation shape separation';Q.CHANNELS[10]='relative translation cell separation'
Q.FLOORS[9:11]=[.070,.045];Q.SCALES=Q.FLOORS.copy()
Q.CHANNELS+=['fixed-template position stress','fixed-template cell stress'];Q.FLOORS=np.r_[Q.FLOORS,.012,.012];Q.SCALES=np.r_[Q.SCALES,.16,.16]
def matrices(f):
    d,cc,ink=prev(f);n=len(f);v,w=map(np.stack,zip(*[x[-2:] for x in f]));extra=d[9:11].copy()
    for j,x in enumerate((v,w)):
        z=(1-(x.reshape(-1,x.shape[-1])@x[:,0].T).reshape(n,x.shape[1],n)).min(1);d[9+j]=np.maximum(0,np.minimum(z,z.T))
    # Explicit applicability: absent counter comparison cannot earn a reward.
    h=np.array([bool(x[-4]) for x in f]);d[4]=np.where(h[:,None]&h[None,:],d[4],1.)
    return np.concatenate([d,extra]),cc,ink
Q.matrices=matrices
# Fixed-template positional errors remain explicit diagnostics and soft risk,
# not hard constraints in the translation-tolerant observer. All other channels
# are constrained. Above-floor structural crowding gets no exemption bonus.
s=B.s.replace('bad=np.maximum(0,1-z).max(0)','bad=np.maximum(0,1-z[:12]).max(0)').replace('channel=int(np.argmin(z[:,i,rival]))','channel=int(np.argmin(z[:12,i,rival]))').replace('-.012*np.minimum(z[[0,6,7,9,10]],3).mean()','-.012*np.minimum(z[[0,6,7,9,10]],3).mean()+.12*np.maximum(0,1-z[12:]).mean()+.08*np.exp(-dd[4,p[I],p[J]]/.035).mean()+.055*np.exp(-dd[8,p[I],p[J]]/.10).mean()+.04*np.exp(-dd[11,p[I],p[J]]/.025).mean()').replace("'min':dd[:,I,J].min(1).tolist()","'min':dd[:,I,J].min(1).tolist(),'hard_channels':12,'fixed_template_stress_violations':(dd[12:,I,J]<FLOORS[12:,None]).sum(1).tolist()")
exec(s,Q.__dict__)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--seed',type=int,default=95003);p.add_argument('--rounds',type=int,default=24);p.add_argument('--export',type=Q.Path);a=p.parse_args();Q.export(a.export) if a.export else Q.main(a.seed,a.rounds)
