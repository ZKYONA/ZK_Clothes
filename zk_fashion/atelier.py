"""Geometry helpers independent of Blender: cubic curves, all-quad refinement, stitches."""
import math
from collections import Counter, defaultdict
from .sketch import validate

def cubic(a,b,c,d,t):
    s=1-t
    return tuple(s**3*x+3*s*s*t*y+3*s*t*t*z+t**3*w for x,y,z,w in zip(a,b,c,d))

def outline(knots,samples=3):
    """Closed cubic curve; knots are (anchor, left handle, right handle) in XZ."""
    if not 3<=len(knots)<=32 or type(samples)!=int or not 1<=samples<=12 or len(knots)*samples>96:
        raise ValueError('3–32 anclas; máximo 96 muestras en total.')
    if any(len(k)!=3 or any(len(p)!=2 or not all(math.isfinite(x) for x in p) for p in k) for k in knots):raise ValueError('Controles Bézier inválidos.')
    pts=[]
    for j,(a,left,right) in enumerate(knots):
        b,bl,br=knots[(j+1)%len(knots)]
        pts.extend(cubic(a,right,bl,b,i/samples) for i in range(samples))
    return validate(pts)[0]

def midpoint(a,b):return tuple((x+y)/2 for x,y in zip(a,b))
def centroid(a):return tuple(sum(p[k] for p in a)/len(a) for k in range(len(a[0])))

def quad_refine(v,f,uv,limit=120000):
    """Split each triangle into 3 quads. Shared midpoints, independent UV loops.
    No smoothing or topology optimization. Original piecewise planar shape preserved."""
    if not f or 6*len(f)>limit or len(uv)!=len(f):raise ValueError('Presupuesto de refinamiento excedido o malla vacía.')
    if any(len(p)!=3 or not all(math.isfinite(x) for x in p) for p in v):raise ValueError('Posiciones inválidas.')
    if any(len(t)!=3 or len(set(t))!=3 or any(type(i)!=int or not 0<=i<len(v) for i in t) for t in f):raise ValueError('Triángulos inválidos.')
    if any(len(q)!=3 or any(len(p)!=2 or not all(math.isfinite(x) for x in p) for p in q) for q in uv):raise ValueError('UV inválidas.')
    edges=Counter(tuple(sorted((a,b))) for t in f for a,b in zip(t,t[1:]+t[:1]))
    if max(edges.values())>2:raise ValueError('Aristas no-manifold: corrige la malla primero.')
    directed=Counter((a,b) for t in f for a,b in zip(t,t[1:]+t[:1]))
    if any(n==2 and directed[e]!=1 for e,n in edges.items()):raise ValueError('Orientación inconsistente.')
    out=list(v);faces=[];coords=[];parents=[];mid={}
    def m(a,b):
        key=tuple(sorted((a,b)))
        if key not in mid:mid[key]=len(out);out.append(midpoint(v[a],v[b]))
        return mid[key]
    for j,(t,u) in enumerate(zip(f,uv)):
        a,b,c=(v[i] for i in t);ab=[b[k]-a[k] for k in range(3)];ac=[c[k]-a[k] for k in range(3)]
        if math.hypot(ab[1]*ac[2]-ab[2]*ac[1],ab[2]*ac[0]-ab[0]*ac[2],ab[0]*ac[1]-ab[1]*ac[0])<1e-12:raise ValueError('Triángulo degenerado.')
        center=len(out);out.append(centroid([v[i] for i in t]));cu=centroid(u)
        for i in range(3):
            k=(i+1)%3;l=(i-1)%3
            faces.append((t[i],m(t[i],t[k]),center,m(t[l],t[i])))
            coords.append((u[i],midpoint(u[i],u[k]),cu,midpoint(u[l],u[i])));parents.append(j)
    return out,faces,coords,parents

def stitch_segments(v,edges,spacing=.07,length=.04,limit=5000):
    """Continuous arclength dashes along unbranched edge paths; no bridges across corners."""
    if not 0<length<spacing or not math.isfinite(spacing) or not edges:raise ValueError('Longitud de puntada debe ser menor que separación; selecciona aristas.')
    if any(len(p)!=3 or not all(math.isfinite(x) for x in p) for p in v):raise ValueError('Posiciones inválidas.')
    adj=defaultdict(set);todo=set()
    for a,b in edges:
        if not 0<=a<len(v) or not 0<=b<len(v) or a==b or math.dist(v[a],v[b])<1e-8:raise ValueError('Arista inválida.')
        key=tuple(sorted((a,b)))
        if key in todo:raise ValueError('Arista duplicada.')
        todo.add(key);adj[a].add(b);adj[b].add(a)
    if max(map(len,adj.values()))>2:raise ValueError('Selecciona caminos de costura sin bifurcaciones.')
    paths=[]
    while todo:
        active={i for e in todo for i in e};ends=[i for i in active if len(adj[i])==1];a=min(ends or active);path=[a]
        while True:
            opts=[b for b in sorted(adj[a]) if tuple(sorted((a,b))) in todo]
            if not opts:break
            b=opts[0];todo.remove(tuple(sorted((a,b))));path.append(b);a=b
        paths.append(path)
    result=[]
    for p in paths:
        cum=[0.]
        for a,b in zip(p,p[1:]):cum.append(cum[-1]+math.dist(v[a],v[b]))
        total=cum[-1];n=max(1,int(total/spacing));step=total/n;dash=min(length,step*.8)
        if len(result)+n>limit:raise ValueError('Demasiadas puntadas: aumenta separación.')
        def at(s):
            import bisect
            j=min(len(p)-2,max(0,bisect.bisect_right(cum,s)-1));t=(s-cum[j])/(cum[j+1]-cum[j]);return tuple((1-t)*a+t*b for a,b in zip(v[p[j]],v[p[j+1]]))
        for i in range(n):
            lo=(i+.5)*step-dash/2;hi=lo+dash
            result.append([at(lo)]+[v[p[j]] for j,s in enumerate(cum) if lo<s<hi]+[at(hi)])
    return result
