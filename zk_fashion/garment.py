"""Volume from an editable silhouette, with explicit functional openings.
No inverse cloth reconstruction: two graph surfaces, joined along selected seams.
"""
import math
from .sketch import mesh,validate,cross
from collections import defaultdict
from .tailoring import stitch,closed_shell

def distance_segment(p,a,b):
    x,y=b[0]-a[0],b[1]-a[1];t=max(0,min(1,((p[0]-a[0])*x+(p[1]-a[1])*y)/(x*x+y*y)))
    return math.hypot(p[0]-a[0]-t*x,p[1]-a[1]-t*y)

def opening_groups(n,opens):
    return [[(i+j)%n for j in range(n) if all((i+k)%n in opens for k in range(j+1))] for i in range(n) if i in opens and (i-1)%n not in opens]

def improve_faces(v,faces,passes=10):
    """Flip only interior diagonals of convex quads; preserve every boundary segment."""
    f=list(faces);flips=0
    def quality(t):
        a,b,c=(v[i] for i in t);den=sum(math.dist(x,y)**2 for x,y in ((a,b),(b,c),(c,a)))
        return cross(a,b,c)/den if den else 0
    def mean():return sum(quality(t) for t in f)/len(f)
    before=mean()
    for _ in range(passes):
        adj=defaultdict(list)
        for j,t in enumerate(f):
            for a,b,c in zip(t,t[1:]+t[:1],t[2:]+t[:2]):adj[tuple(sorted((a,b)))].append((j,a,b,c))
        used=set();changes=0;new_edges=set()
        for edge,items in adj.items():
            if len(items)!=2:continue
            (i,a,b,c),(j,bb,aa,d)=items
            if i in used or j in used or (a,b)!=(aa,bb) or c==d or tuple(sorted((c,d))) in adj or tuple(sorted((c,d))) in new_edges:continue
            x,y=(c,d,b),(d,c,a);q1,q2=quality(x),quality(y);old=min(quality(f[i]),quality(f[j]))
            if min(q1,q2)<=max(old*1.025,1e-12) or q1+q2<quality(f[i])+quality(f[j])-1e-12:continue
            f[i],f[j]=x,y;used.update((i,j));changes+=1;new_edges.add(tuple(sorted((c,d))))
        flips+=changes
        if not changes:break
    return f,{'interior_edge_flips':flips,'mean_triangle_quality_before':before,'mean_triangle_quality_after':mean()}

def garment(points,opens,depth=.36,thickness=.012,density=1,budget=4000,plane=0,back_ratio=.85,expected=0):
    p,_=validate(points);n=len(p);opens=set(opens)
    if any(type(i)!=int or not 0<=i<n for i in opens) or not 0<len(opens)<n:raise ValueError('Marca aberturas y conserva costuras.')
    if not all(math.isfinite(x) for x in (depth,thickness,plane,back_ratio)) or not .01<=depth<=3 or not .001<=thickness<=.08 or not .5<=back_ratio<=1.5:raise ValueError('Volumen o grosor inválido.')
    groups=opening_groups(n,opens)
    if expected and len(groups)!=expected:raise ValueError(f'Se esperaban {expected} aberturas continuas; hay {len(groups)}.')
    v,f,uv,chains,meta=mesh(p,density,budget,True,opens);N=len(v);f,quality=improve_faces(v,f)
    sewn={i for j,ch in enumerate(chains) if j not in opens for i in ch};segments=[(p[j],p[(j+1)%n]) for j in range(n) if j not in opens]
    width=max(x for x,z in p)-min(x for x,z in p);length=max(z for x,z in p)-min(z for x,z in p)
    if min(width,length)<.04:raise ValueError('Prenda demasiado pequeña.')
    # Saturating depth field: zero on sewn boundaries, maximum in the free interior.
    # The two faces cannot cross each other before thickness is added: their XZ triangulations agree.
    scale=max(min(width,length)*.14,depth*.48)
    d=[0 if i in sewn else depth*math.tanh(min(distance_segment(q,a,b) for a,b in segments)/scale) for i,q in enumerate(v)]
    if any(x<=1e-8 for i,x in enumerate(d) if i not in sewn):raise ValueError('Punto libre coincide con una costura.')
    # Require actual width at each opening, before constructing a lining.
    clearance=[]
    for g in groups:
        ids={i for j in g for i in chains[j]};gap=max(d[i]*(1+back_ratio) for i in ids)
        if gap<max(thickness*6,.015):raise ValueError('Abertura demasiado estrecha para el grosor elegido.')
        clearance.append(gap)
    pos=[(x,plane-d[i],z) for i,(x,z) in enumerate(v)]+[(x,plane+back_ratio*d[i],z) for i,(x,z) in enumerate(v)]
    faces=f+[tuple(i+N for i in reversed(t)) for t in f];u=[(.02+.46*a,b) for a,b in uv]+[(.52+.46*a,b) for a,b in uv]
    seams=[(i,i+N) for i in sorted(sewn)];weld,faces2,sr=stitch(pos,faces,seams,1e-7)
    if sr['boundary_loops']!=len(groups):raise ValueError('La topología no conserva las aberturas solicitadas.')
    corneruv=[tuple(u[i] for i in t) for t in faces]
    vv,ff,uu,rep=closed_shell(weld,faces2,corneruv,thickness)
    if rep['triangles']>budget or rep['triangles']!=meta['predicted_closed_triangles']:raise ValueError('Presupuesto no reproducible.')
    report={**meta,**sr,**rep,**quality,'opening_groups':groups,'opening_max_depth':clearance,'depth':depth,'thickness':thickness,'front_back_ratio':back_ratio,'method':'two-sided silhouette loft, not simulated','body_fit_tested':False}
    return {'v':vv,'f':ff,'uv':uu,'surface_v':weld,'surface_f':faces2,'surface_uv':corneruv,'report':report,'points':p,'opens':sorted(opens)}
