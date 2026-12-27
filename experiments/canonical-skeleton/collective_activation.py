"""Simultaneous empty activation with a centered, exchangeable physical perturbation."""
import numpy as np

import autonomous_free_geometry as q
import joint_response as jr

require = jr.require
a = q.a
PROBES = ("baseline", "theta1-plus", "theta1-minus", "theta2-plus", "theta2-minus",
          "theta3-plus", "theta3-minus", "radius-plus", "radius-minus")


# Verbatim Phase246 numerical chart, checked against the pinned source.
# The isolated process does not import its experiment or archive loaders.
def contrast():
    H = np.zeros((4, 3))
    for j in range(1, 4):
        H[:j, j-1] = 1
        H[j, j-1] = -j
        H[:, j-1] /= np.sqrt(j * (j+1))
    return 1.08 * H @ a.dct(np.eye(3), type=2, norm="ortho")


def chart(delta):
    d = jr.finite(delta, (16,)).reshape(4, 4)
    coef = contrast() + .12 * d[:, :3]
    radii = 1.08 + .08 * d[:, 3]
    basis = np.cos(np.pi * np.linspace(0, 1, 9)[:, None] * np.arange(1, 4))
    theta = coef @ basis.T
    velocity = np.stack([np.sin(theta), np.cos(theta)], axis=-1)
    states = []
    for s, u, radius in zip(q.joint_empty(), velocity, radii, strict=True):
        require(not s.graph.edges and s.added.is_empty and s.cut.is_empty, "nonempty start")
        x = np.zeros(2)
        last = None
        length = 12.4 / 4
        for k in range(0, 8, 2):
            y = x + length * (u[k] + 4*u[k+1] + u[k+2]) / 6
            controls = [x, x + length/3*u[k], y - length/3*u[k+2], y]
            s, (_, last) = s.insert(controls, [radius, radius], (last, None))
            x = y
        states.append(q.center(s))
    return states


def parameters(basis,initial):
    """Two independent streams. A continuous orthogonal mixing and physical step."""
    rng = np.random.default_rng(int.from_bytes(basis,"big"))
    q0,r = np.linalg.qr(rng.standard_normal((3,3)))
    rotation = q0*np.where(np.diag(r)<0,-1.,1.)
    rng = np.random.default_rng(int.from_bytes(initial,"big"))
    scale = rng.uniform(.8,1.05)
    radius = rng.uniform(1.04,1.16)
    z = rng.uniform(-1.,1.,4)
    d = (contrast()@rotation*scale-contrast())/.12
    width = (radius-1.08)/.08+.4*(z-z.mean())
    return np.column_stack((d,width))


def activation(empty,delta,order):
    require(len(empty)==len(order)==4 and sorted(order)==list(range(4)),"joint order")
    for s in empty:
        require(s.added.is_empty and s.cut.is_empty and not s.graph.edges and
                not len(s.graph.nodes) and s.region().is_empty,"nonempty joint origin")
    d = jr.finite(delta,(4,4))
    theta = (contrast()+.12*d[:,:3])[list(order)]
    radii = (1.08+.08*d[:,3])[list(order)]
    require(np.linalg.matrix_rank(theta)==3 and np.linalg.norm(theta.sum(0))<1e-12,
            "collective rank")
    basis = np.cos(np.pi*np.linspace(0,1,9)[:,None]*np.arange(1,4))
    heading = theta@basis.T
    speed = np.stack([np.sin(heading),np.cos(heading)],axis=-1)
    states = list(empty)
    tails = [None]*len(empty)
    xy = np.zeros((len(empty),2))
    step = 12.4/4
    for k in range(0,8,2):
        end = xy+step*(speed[:,k]+4*speed[:,k+1]+speed[:,k+2])/6
        controls = np.stack((xy,xy+step/3*speed[:,k],end-step/3*speed[:,k+2],end),axis=1)
        for i in range(len(states)):
            states[i],(_,tails[i]) = states[i].insert(controls[i],[radii[i]]*2,(tails[i],None))
        xy = end
    return tuple(q.center(s) for s in states),dict(coefficients=theta,widths=radii,
                                            gram=theta@theta.T,rank=np.linalg.matrix_rank(theta))


def historical(initial,start,log):
    """Phase246 joint LP on the fresh activation. Only the nominal seven observations."""
    require([q.serial(z) for z in chart(initial.ravel())]==
            [q.serial(log.items[k]["s"]) for k in start],"historical center")
    branches = [start]
    for k,name in enumerate(PROBES[1:]):
        step = np.zeros((4,4))
        step[:,k//2] = 1 if k%2==0 else -1
        states = chart((initial+step).ravel())
        branches.append(log.project(states,name))
    score = log.table
    p = []
    J = np.zeros((42,16))
    interactions = []
    for h,(i,j) in enumerate(q.PAIRS):
        left,right = start[i],start[j]
        base = score.rows(left,right)
        p.extend(base)
        mixed = []
        secants = []
        for branch in branches[1:]:
            x,y = branch[i],branch[j]
            first,second = score.rows(x,right),score.rows(left,y)
            mixed.append(score.rows(x,y)-first-second+base)
            secants.append((first,second))
        interactions.append(mixed)
        for k in range(4):
            for no,site in enumerate((i,j)):
                J[7*h:7*h+7,4*site+k] = (secants[k*2][no]-secants[k*2+1][no])/2
    p = np.asarray(p)
    steps,history = jr.directions(p,J)
    directions = steps["joint"]
    record = dict(start=p,finite=J,rank=np.linalg.matrix_rank(J),
                  flat=np.flatnonzero(~J.any(axis=0)),diagonal_mixed=np.array(interactions),
                  solutions=steps,history=history,predicted=p+J@directions,selected="joint")
    return chart(initial.ravel()+directions),record
