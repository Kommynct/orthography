"""Generator-only variation in physical openings at fixed input bytes."""
from math import ceil, pi, sqrt, tan

from response_audit import check

PITCH = 24/112
STEP = 3/2**19


def snap(z):
    return STEP*round(z/STEP)


def span(left,right,low,high):
    """Extend the existing four smooth quadrants to unequal depths."""
    l,y,r = left
    h,v,s = right
    check(y==v and l<h and low<y<high,"span anchors")
    radius = (h-l)/2
    mid = (l+h)/2
    poles = [[h,y],[mid,low],[l,y],[mid,high]]
    widths = [s,(r+s)/2,r,(r+s)/2]
    tape = []
    for j,p in enumerate(poles):
        k = (j+1)%4
        x = poles[k]
        sign = 1 if j%2==0 else -1
        a,b = (p,x) if sign==1 else (x,p)
        depth = abs(b[1]-y)
        factor = 4*tan(pi/8)/3
        dy = snap(depth*factor)
        dx = max(snap(radius*factor),STEP*ceil(sqrt(2*depth*(depth-dy)/3)/STEP))
        check(0<dy<depth and 0<dx<radius,"support at extrema")
        handles = [[a[0],y+(dy if b[1]>y else -dy)],
                   [mid+(dx if a[0]>mid else -dx),b[1]]]
        tape.append(dict(ends=[p,x],radii=[widths[j],widths[k]],handles=handles[::sign]))
    return tape


def displace(plan,first,second):
    # No reads of the originals' answer settings or of any observations.
    raw = bytes.fromhex(plan["entropy"])
    def uniform(i):
        return (int.from_bytes(raw[i:i+2],"big")+.5)/65536
    a,b = plan["slots"][:2]
    if first:
        edge, = a["before"]
        left,right = [[*pt,r] for pt,r in zip(edge["ends"],edge["radii"],strict=True)]
        half = (right[0]-left[0])/2
        # Continuous spread relative to the chord, about the physical cell center.
        low = -snap(half*(.90+.08*uniform(60)))
        high = snap(half*(.90+.08*uniform(62)))
        a["after"] = span(left,right,low,high)
        mid = [(x+y)/2 for x,y in zip(*edge["ends"],strict=True)]
        a["switches"] = [[[mid[0],v],True] for v in (low,high)]+[[mid,False]]
    if second:
        edge = b["before"][0]
        reach,y = edge["ends"][0]
        r = edge["radii"][0]
        # Move both hubs inward and both outer arcs outward by a physical scale.
        gap = snap(reach/4-PITCH*(1.5+uniform(22)/4))
        aperture = snap(reach/2+PITCH*(1.25+uniform(24)/2))
        bridge = dict(ends=[[-gap,y],[gap,y]],radii=[r,r],handles=None)
        b["after"] = (span([-reach,y,r],[-gap,y,r],-aperture,aperture)+[bridge]+
                      span([gap,y,r],[reach,y,r],-aperture,aperture))
    plan["physical"] = [first,second]
    return plan
