"""Authoritative normalized cubic contours; even-odd fill, no automatic fit."""
import numpy as np
import cairocffi as cairo
from skimage.measure import find_contours, approximate_polygon

# Knot: [anchor, outgoing handle, incoming handle]. Coordinates in cell units.
def lines(p):
    p=np.asarray(p,float)
    return np.stack((p,p+(np.roll(p,-1,axis=0)-p)/3,p+(np.roll(p,1,axis=0)-p)/3),axis=1)

def edge(c,i):
    j=(i+1)%len(c)
    return np.array([c[i,0],c[i,1],c[j,2],c[j,0]])

def split(c,i):
    j=(i+1)%len(c); a,b,d,e=edge(c,i); ab=(a+b)/2;bd=(b+d)/2;de=(d+e)/2;u=(ab+bd)/2;v=(bd+de)/2;m=(u+v)/2
    c=c.copy();c[i,1]=ab;c[j,2]=de
    return np.insert(c,i+1,np.array([m,v,u]),axis=0)

def merge(c,i):
    # Exact inverse for midpoint splits; otherwise a local approximate simplification.
    if len(c)<=2:return c.copy()
    j=(i-1)%len(c);k=(i+1)%len(c);q=c.copy()
    q[j,1]=2*c[j,1]-c[j,0];q[k,2]=2*c[k,2]-c[k,0]
    return np.delete(q,i,axis=0)

def path(ctx,g):
    for c in g:
        ctx.move_to(*c[0,0])
        for i in range(len(c)):
            ctx.curve_to(*edge(c,i)[1:].ravel())
        ctx.close_path()

def extrema(g):
    # Analytic extrema of cubic Bezier segments, not control-point bounds.
    p=np.concatenate([np.array([edge(c,i) for i in range(len(c))]) for c in g]);a=-p[:,0]+3*p[:,1]-3*p[:,2]+p[:,3];b=3*p[:,0]-6*p[:,1]+3*p[:,2];c=3*(p[:,1]-p[:,0]);d=p[:,0]
    lo=np.minimum(p[:,0],p[:,3]);hi=np.maximum(p[:,0],p[:,3]);A=3*a;B=2*b;C=c;disc=B*B-4*A*C
    with np.errstate(divide='ignore',invalid='ignore'):
        for t in [(-B+np.sqrt(np.maximum(disc,0)))/(2*A),(-B-np.sqrt(np.maximum(disc,0)))/(2*A),-C/B]:
            ok=(t>0)&(t<1)&np.isfinite(t);v=((a*t+b)*t+c)*t+d;lo=np.where(ok,np.minimum(lo,v),lo);hi=np.where(ok,np.maximum(hi,v),hi)
    # The linear-derivative candidate is redundant for quadratic segments; extra
    # interior evaluations cannot exceed true extrema. Ignore imaginary roots.
    return np.array([lo.min(0),hi.max(0)])

def valid(g):
    if not g or any(c.ndim!=3 or c.shape[1:]!=(3,2) or len(c)<2 or not np.isfinite(c).all() for c in g):return False
    e=extrema(g);return bool((e[0]>=0).all() and (e[1]<=1).all())

def raster(g,w=72,h=120,phase=(0,0),ss=2):
    # Direct curve raster, supersampling optional. No cropping, fitting or thresholding.
    surf=cairo.ImageSurface(cairo.FORMAT_A8,w*ss,h*ss);ctx=cairo.Context(surf);ctx.set_tolerance(.025);ctx.translate(phase[0]*ss,phase[1]*ss);ctx.scale(w*ss,h*ss);ctx.set_fill_rule(cairo.FILL_RULE_EVEN_ODD);path(ctx,g);ctx.set_source_rgba(1,1,1,1);ctx.fill();surf.flush()
    a=np.frombuffer(surf.get_data(),np.uint8).reshape(h*ss,surf.get_stride())[:,:w*ss].copy().astype(np.float32)/255
    return a.reshape(h,ss,w,ss).mean((1,3))

def svg(g,w=72,h=120):
    f=lambda z: ' '.join(format(float(x),'.17g') for x in z)
    d=' '.join('M '+f(c[0,0])+' '+' '.join('C '+f(edge(c,i)[1:].ravel()) for i in range(len(c)))+' Z' for c in g)
    return f'<svg xmlns="http://www.w3.org/2000/svg" width="{w}" height="{h}" viewBox="0 0 1 1" preserveAspectRatio="none"><path fill="black" fill-rule="evenodd" d="{d}"/></svg>'

def contour(r,center=None,size=None):
    n=int(r.integers(3,10));theta=np.sort(r.uniform(0,2*np.pi,n));center=r.uniform([.23,.34],[.77,.74]) if center is None else np.asarray(center);size=r.uniform([.13,.12],[.37,.32]) if size is None else np.asarray(size);rad=r.uniform(.45,1.15,n);p=center+np.stack([np.cos(theta),np.sin(theta)],1)*size*rad[:,None];c=lines(p)
    # Free handles, not a shared smoothing coefficient. Local corners remain possible.
    for k in (1,2):c[:,k]+=r.normal(0,.28,(n,2))*size
    return c

def birth(r):
    for _ in range(100):
        g=[contour(r) for _ in range(1+int(r.poisson(.55)))];
        if valid(g) and raster(g,24,40).sum()>0:return g
    raise RuntimeError('birth exhaustion')

def field_sample(r,n=129):
    # Independent proposal prior, signed Gaussian mixture. No field is authoritative.
    k=int(r.integers(3,13));centers=r.uniform([.15,.19],[.85,.90],(k,2));scales=r.uniform(.06,.26,(k,2));weights=r.normal(.3,1,k);threshold=float(r.uniform(.12,.5))
    return centers,scales,weights,threshold

def evaluate_field(params,n):
    c,s,w,t=params;y,x=np.mgrid[0:1:complex(n),0:1:complex(n)];a=np.zeros((n,n))
    for (cx,cy),(sx,sy),v in zip(c,s,w):a+=v*np.exp(-.5*((x-cx)/sx)**2-.5*((y-cy)/sy)**2)
    return a-t

def from_field(params,n=129):
    a=evaluate_field(params,n)
    if np.any(np.r_[a[0],a[-1],a[:,0],a[:,-1]]>=0):return None
    g=[]
    for p in find_contours(a,0):
        q=approximate_polygon(p,tolerance=.35)[:-1,::-1]/(n-1)
        if len(q)>=3:g.append(lines(q))
    return g if valid(g) else None

def field_birth(r):
    for _ in range(200):
        p=field_sample(r);g=from_field(p)
        if g:return g,p
    raise RuntimeError('field birth exhaustion')

OPS=('anchor','handle','deform','translate','split','merge','insert','delete','field')
def mutate(g,r,op=None):
    q=[c.copy() for c in g];j=int(r.integers(len(q)));c=q[j];i=int(r.integers(len(c)));op=r.choice(OPS) if op is None else op
    if op=='anchor':c[i]+=r.normal(0,.055,2)
    elif op=='handle':c[i,int(r.integers(1,3))]+=r.normal(0,.08,2)
    elif op=='deform':
        center=c[:,0].mean(0);M=np.eye(2)+r.normal(0,.16,(2,2));q[j]=(c-center)@M.T+center
    elif op=='translate':c+=r.normal(0,.06,2)
    elif op=='split':q[j]=split(c,i)
    elif op=='merge':q[j]=merge(c,i)
    elif op=='insert':q.append(contour(r,c[i,0]+r.normal(0,.12,2),r.uniform(.035,.22,2)))
    elif op=='delete':
        if len(q)>1:q.pop(j)
    elif op=='field':q,_=field_birth(r)
    else:raise ValueError(op)
    return (q if valid(q) else None),str(op)

def coherent_contour(r):
    # Random closed polygon, initially coherent handles. Mutations are unrestricted.
    n=int(r.integers(3,13));theta=(np.arange(n)+r.uniform(-.42,.42,n))*2*np.pi/n+r.uniform(0,2*np.pi);size=np.exp(r.uniform(np.log(.065),np.log(.39),2));center=r.uniform([.15,.20]+size*.35,[.85,.90]-size*.35);rad=r.uniform(.35,1.15,n);p=center+np.stack([np.cos(theta),np.sin(theta)],1)*size*rad[:,None];c=lines(p)
    a=p-np.roll(p,1,axis=0);b=np.roll(p,-1,axis=0)-p;u=a/np.maximum(np.linalg.norm(a,axis=1,keepdims=True),1e-12)+b/np.maximum(np.linalg.norm(b,axis=1,keepdims=True),1e-12);u/=np.maximum(np.linalg.norm(u,axis=1,keepdims=True),1e-12)
    # Corners and smooth joins are both reachable; no subsequent constraint.
    for i in range(n):
        if r.random()<.7:
            c[i,1]=p[i]+u[i]*np.linalg.norm(b[i])*r.uniform(.12,.40);c[i,2]=p[i]-u[i]*np.linalg.norm(a[i])*r.uniform(.12,.40)
    return c

def coherent_birth(r):
    for _ in range(200):
        g=[coherent_contour(r) for _ in range(1+int(r.poisson(.55)))];
        if valid(g) and raster(g,24,40).sum()>0:return g
    raise RuntimeError('birth exhaustion')

def sculpt_mutate(g,r):
    q=[c.copy() for c in g];j=int(r.integers(len(q)));c=q[j];i=int(r.integers(len(c)));op=str(r.choice(['sculpt','handle','deform','translate','split','merge','insert','delete','field']))
    if op=='sculpt':
        # Subdivide the actual boundary, then displace the new knot and handles
        # together. Both indentation and protrusion are possible at any edge.
        p=edge(c,i);v=p[3]-p[0];n=np.array([-v[1],v[0]])/max(np.linalg.norm(v),1e-12);c=split(c,i);c[i+1]+=n*r.normal(0,.45)*np.linalg.norm(v);q[j]=c
    elif op=='insert':
        # Coherent local filled patch, parity permits either addition or incision.
        z=coherent_contour(r);a=z[:,0].mean(0);size=np.ptp(z[:,0],axis=0).max();z=(z-a)*r.uniform(.05,.30)/max(size,1e-12)+c[i,0]+r.normal(0,.08,2);q.append(z)
    elif op=='handle':
        k=int(r.integers(1,3));length=np.linalg.norm(c[i,k]-c[i,0]);c[i,k]+=r.normal(0,.5,2)*length
    elif op=='merge':
        if len(c)>2:
            a=merge(c,i);restored=split(a,(i-1)%len(a));
            # Arbitrary reverse-subdivision is NOT an exact merge. Fit a simple
            # chord-scaled handle pair instead if the inverse is not accurate.
            if i==0 or restored.shape!=c.shape or np.max(np.abs(restored-c))>1e-9:
                prev=(i-1)%len(c);nxt=(i+1)%len(c);chord=np.linalg.norm(c[nxt,0]-c[prev,0]);a=np.delete(c,i,axis=0);prev2=(i-1)%len(a);next2=i%len(a)
                for z,k in ((prev2,1),(next2,2)):
                    u=a[z,k]-a[z,0];a[z,k]=a[z,0]+u*min(1.,.45*chord/max(np.linalg.norm(u),1e-12))
            q[j]=a
    else:return mutate(g,r,op)
    return (q if valid(q) else None),op
