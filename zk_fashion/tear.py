"""Create a real hole in a thick, oriented triangle mesh by joining paired cut boundaries.
No boolean, no body intersection guarantee. The two patches must be selected explicitly.
"""
import math
from collections import Counter, defaultdict

def _edges(f): return list(zip(f,f[1:]+f[:1]))
def _length(a,b):return math.dist(a,b)
def _area(a,b,c):
    u=[b[i]-a[i] for i in range(3)];v=[c[i]-a[i] for i in range(3)]
    return math.hypot(u[1]*v[2]-u[2]*v[1],u[2]*v[0]-u[0]*v[2],u[0]*v[1]-u[1]*v[0])
def _validate(v,f):
    e=Counter();d=Counter()
    for t in f:
        if len(t)!=3 or len(set(t))!=3 or any(i<0 or i>=len(v) for i in t) or _area(*(v[i] for i in t))<1e-10:raise ValueError('Cara degenerada o inválida')
        for a,b in _edges(t):e[tuple(sorted((a,b)))]+=1;d[a,b]+=1
    if any(k!=2 or d[a,b]!=1 for (a,b),k in e.items()):raise ValueError('La malla debe ser cerrada y orientada; une duplicados UV primero si procede.')
def cut(v,faces,selected,max_gap=.10,budget=4000):
    v=[tuple(map(float,p)) for p in v];f=[tuple(map(int,t)) for t in faces];s=set(selected)
    if not v or any(len(p)!=3 or not all(map(math.isfinite,p)) for p in v) or not math.isfinite(max_gap) or max_gap<=0 or not isinstance(budget,int) or budget<4:raise ValueError('Medidas inválidas')
    if not s or min(s)<0 or max(s)>=len(f) or len(s)>=len(f):raise ValueError('Selecciona dos zonas, exterior e interior')
    _validate(v,f)
    links=defaultdict(list)
    for i in s:
        for a,b in _edges(f[i]):links[tuple(sorted((a,b)))].append(i)
    adj=defaultdict(set)
    for ids in links.values():
        for i in ids:adj[i].update(set(ids)-{i})
    todo=set(s);components=[]
    while todo:
        q=[todo.pop()];part=set(q)
        while q:
            for i in adj[q.pop()]&todo:todo.remove(i);part.add(i);q.append(i)
        components.append(part)
    if len(components)!=2:raise ValueError('Se requieren exactamente dos parches separados: exterior e interior')
    def ring(part):
        es=Counter(tuple(sorted(e)) for i in part for e in _edges(f[i]));boundary=[(a,b) for i in part for a,b in _edges(f[i]) if es[tuple(sorted((a,b)))]==1];nexts=dict(boundary)
        if len(nexts)!=len(boundary) or len(set(nexts.values()))!=len(boundary) or len(boundary)<3:raise ValueError('Borde de corte no simple')
        start=min(nexts);out=[start];nxt=nexts[start]
        while nxt!=start:
            if nxt in out or nxt not in nexts:raise ValueError('Borde no válido')
            out.append(nxt);nxt=nexts[nxt]
        if len(out)!=len(boundary):raise ValueError('Cada parche debe tener un único contorno')
        return out
    a,b=map(ring,components)
    if len(a)!=len(b) or set(a)&set(b):raise ValueError('Los bordes deben tener igual número de vértices y no tocarse')
    b=b[::-1];n=len(a);b=min((b[k:]+b[:k] for k in range(n)),key=lambda z:sum(_length(v[i],v[j])**2 for i,j in zip(a,z)))
    gap=max(_length(v[i],v[j]) for i,j in zip(a,b))
    if gap>max_gap:raise ValueError(f'Parches no correspondientes: distancia {gap:.4f} > {max_gap:.4f}')
    keep=[i for i in range(len(f)) if i not in s];rim=[]
    for k in range(n):
        l=(k+1)%n;rim.extend([(a[k],a[l],b[l]),(a[k],b[l],b[k])])
    result=[f[i] for i in keep]+rim
    if len(result)>budget:raise ValueError(f'Presupuesto excedido: {len(result)} > {budget}')
    _validate(v,result)
    return keep,rim,{'triangles_before':len(f),'triangles_after':len(result),'removed_faces':len(s),'rim_triangles':len(rim),'hole_boundary_vertices':n,'max_pair_gap':gap,'boundary_edges':0,'native_validated':False,'self_intersections_tested':False}
