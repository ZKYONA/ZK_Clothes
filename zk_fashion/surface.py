"""Surface-conforming patch, host-independent geometry. A projection callback
returns world-space hit and outward normal, or None. No external dependencies.
"""
import math
try:
    from .sketch import mesh
    from .tailoring import closed_shell
except ImportError:
    from sketch import mesh
    from tailoring import closed_shell

def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):
    n=math.hypot(*a)
    if n<1e-12 or not math.isfinite(n):raise ValueError('Normal inválida')
    return tuple(x/n for x in a)
def mean(xs):return tuple(sum(p[k] for p in xs)/len(xs) for k in range(len(xs[0])))

def conform(points, project, density=1, budget=4000, clearance=.035, thickness=.012, max_angle=55, tolerance=.025):
    if not all(math.isfinite(x) for x in (clearance,thickness,max_angle,tolerance)) or not 0<thickness<clearance or tolerance<=0 or not 10<=max_angle<=80:raise ValueError('Holgura debe superar grosor; ángulo y tolerancia válidos.')
    v,f,uv,chains,meta=mesh(points,density,budget,False); hits={}; cos=math.cos(math.radians(max_angle))
    def hit(p):
        p=tuple(p)
        if p not in hits:
            r=project(p)
            if r is None:raise ValueError('El dibujo cruza una zona sin superficie. Reduce el contorno.')
            pos,n=map(tuple,r)
            if len(pos)!=3 or len(n)!=3 or not all(math.isfinite(x) for x in pos+n):raise ValueError('Proyección inválida.')
            hits[p]=(pos,norm(n))
        return hits[p]
    samples=[hit(p) for p in v];p=[a for a,n in samples];n=[n for a,n in samples]
    # Check all mesh edges and triangle centers to reject coarse jumps/gaps.
    errors=[];edges=set()
    for tri in f:
        for a,b in zip(tri,tri[1:]+tri[:1]):edges.add(tuple(sorted((a,b))))
    for ids in list(edges)+f:
        q,m=hit(mean([v[i] for i in ids]));pred=mean([p[i] for i in ids]);err=math.dist(q,pred);errors.append(err)
        span=max(math.dist(p[i],p[j]) for i in ids for j in ids)
        if err>min(tolerance,max(1e-5,span*.20)):raise ValueError('Salto de profundidad o curvatura excesiva. Aumenta densidad o dibuja por piezas.')
        if any(dot(m,n[i])<cos for i in ids):raise ValueError('Cambio brusco de normal. Dibuja cada cara por separado.')
    outside=[tuple(x+clearance*y for x,y in zip(a,b)) for a,b in samples]
    # Align winding to outward normal; reject local reversals rather than flipping independently.
    signs=[]
    for a,b,c in f:
        fn=norm(cross(sub(outside[b],outside[a]),sub(outside[c],outside[a])))
        signs.append(dot(fn,norm(mean([n[a],n[b],n[c]]))))
    if all(s<-.15 for s in signs):f=[tuple(reversed(q)) for q in f]
    elif not all(s>.15 for s in signs):raise ValueError('Proyección plegada o invertida.')
    shell,faces,uvs,report=closed_shell(outside,f,[[uv[i] for i in q] for q in f],thickness)
    if report['triangles']>budget:raise ValueError('Presupuesto excedido.')
    return outside,f,uv,shell,faces,uvs,{**meta,**report,'projection_samples':len(hits),'max_probe_deviation':max(errors,default=0.),'clearance':clearance,'thickness':thickness,'body_collision_tested':False,'native_validation':False}
