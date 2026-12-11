"""Non-destructive fold profiles along a selected edge path, in world units.
Graph distance limits edits to the connected surface. Not a physics solver.
"""
import math, heapq
from collections import Counter, defaultdict
from .trims import add, sub, mul, dot, cross, unit, finite3, edge_path


def smooth(t):
    t=max(0.,min(1.,t));return t*t*(3-2*t)


def profile(kind,t):
    if t>=1:return 0.
    envelope=(1-t*t)**2
    if kind=='RIDGE':return envelope*math.exp(-5*t*t)
    if kind=='VALLEY':return -envelope*math.exp(-5*t*t)
    if kind=='PINCH':return envelope*(math.exp(-18*t*t)-.44*math.exp(-20*(t-.48)**2))
    if kind=='RIPPLE':return envelope*math.cos(t*math.tau)
    raise ValueError('Perfil desconocido.')


def fold(v,tri,selected,width=.18,depth=.04,kind='PINCH',protect=True):
    if not 0<width<=10 or not 0<depth<=width or not all(map(math.isfinite,(width,depth))) or kind not in ('RIDGE','VALLEY','PINCH','RIPPLE'):
        raise ValueError('Radio y relieve inválidos: relieve positivo y menor que radio.')
    if not 3<=len(v)<=180000 or not 1<=len(tri)<=360000 or not all(finite3(p) for p in v):raise ValueError('Malla vacía, inválida o demasiado densa.')
    if any(len(t)!=3 or len(set(t))!=3 or any(type(i)!=int or not 0<=i<len(v) for i in t) for t in tri):raise ValueError('Triangulación inválida.')
    path=edge_path(v,selected)
    counts=Counter();directed=Counter();norm=[(0.,0.,0.) for _ in v];faces=[]
    for t in tri:
        a,b,c=(v[i] for i in t);n=cross(sub(b,a),sub(c,a));area=math.hypot(*n)
        if area<1e-10:raise ValueError('Caras degeneradas: corrige antes de esculpir.')
        faces.append((n,area))
        for i in t:norm[i]=add(norm[i],n)
        for i,j in zip(t,t[1:]+t[:1]):counts[tuple(sorted((i,j)))]+=1;directed[(i,j)]+=1
    if any(n>2 or (n==2 and directed[e]!=1) for e,n in counts.items()):raise ValueError('Corrige aristas no-manifold u orientación.')
    if any(tuple(sorted(e)) not in counts for e in selected):raise ValueError('Selecciona aristas de caras, no aristas sueltas.')
    boundary={i for e,n in counts.items() if n==1 for i in e};fixed=boundary if protect else set()
    if protect and any(i in fixed for i in path):raise ValueError('El trazo toca el borde protegido; usa una línea interior o desactiva protección.')
    # Graph follows triangle edges; no jumps to disconnected islands.
    graph=defaultdict(list);lengths={}
    for a,b in counts:
        d=math.dist(v[a],v[b]);lengths[a,b]=d;graph[a].append((b,d));graph[b].append((a,d))
    arc=[0.]
    for a,b in zip(path,path[1:]):arc.append(arc[-1]+math.dist(v[a],v[b]))
    if arc[-1]<width*.5:raise ValueError('El trazo es demasiado corto para ese radio.')
    if max(math.dist(v[a],v[b]) for a,b in zip(path,path[1:]))>width:raise ValueError('Densidad insuficiente: subdivide la malla o aumenta radio.')
    dist={i:0. for i in path};owner={i:k for k,i in enumerate(path)};heap=[(0.,k,i) for k,i in enumerate(path)];heapq.heapify(heap)
    while heap:
        d,k,i=heapq.heappop(heap)
        if d!=dist.get(i) or k!=owner[i]:continue
        for j,w in graph[i]:
            nd=d+w
            if nd<width and nd<dist.get(j,math.inf)-1e-12:
                dist[j]=nd;owner[j]=k;heapq.heappush(heap,(nd,k,j))
    offsets={};taper=min(width*.8,arc[-1]*.45)
    for i,d in dist.items():
        if i in fixed:continue
        s=arc[owner[i]];a=depth*profile(kind,d/width)*smooth(min(s,arc[-1]-s)/taper)
        if abs(a)>1e-8:offsets[i]=mul(unit(norm[i]),a)
    if len(offsets)<3:raise ValueError('Pocos vértices afectados: subdivide la copia HIGH.')
    affected=[(t,f) for t,f in zip(tri,faces) if any(i in offsets for i in t)]
    edges=[(e,l) for e,l in lengths.items() if any(i in offsets for i in e)]
    for strength in (1.,.75,.5,.25,.125):
        out=list(v)
        for i,d in offsets.items():out[i]=add(v[i],mul(d,strength))
        mincos=1.;minarea=1.;stretch=1.;compress=1.
        for (a,b,c),(n,area) in affected:
            nn=cross(sub(out[b],out[a]),sub(out[c],out[a]));ar=math.hypot(*nn)
            mincos=min(mincos,dot(n,nn)/(area*max(ar,1e-30)));minarea=min(minarea,ar/area)
        for (a,b),length in edges:
            ratio=math.dist(out[a],out[b])/length;stretch=max(stretch,ratio);compress=min(compress,ratio)
        if mincos>=.50 and minarea>=.35 and stretch<=1.5 and compress>=.65:
            return out,{'changed_vertices':len(offsets),'protected_boundary_vertices':len(fixed),'strength_applied':strength,'min_normal_cosine':mincos,'min_area_ratio':minarea,'max_edge_stretch':stretch,'min_edge_ratio':compress,'max_displacement':max(math.dist(v[i],out[i]) for i in offsets),'profile':kind,'radius':width,'requested_depth':depth,'triangles':len(tri),'self_intersection_tested':False}
    raise ValueError('Relieve inseguro: reduce profundidad o subdivide la copia HIGH.')
