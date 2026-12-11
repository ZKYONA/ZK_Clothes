"""Multi-panel sewing kernel. Edge numbers are zero-based internally.
All panels must have the same effective subdivision. Geometry is never resampled silently.
"""
import math
from collections import Counter, defaultdict
from .sketch import mesh
from .tailoring import stitch, closed_shell


def panel(points,density=0,budget=4000):
    v,f,u,ch,r=mesh(points,density,budget)
    return {'points':points,'v':[(x,0,z) for x,z in v],'f':f,'u':u,'chains':ch,'density':r['actual_density']}


def assemble(panels,pairs,budget=4000,ratio=1.5):
    if not 2<=len(panels)<=12 or not pairs or len(pairs)>96:raise ValueError('Selecciona 2–12 paneles y 1–96 pares de bordes.')
    if not math.isfinite(ratio) or ratio<1:raise ValueError('Relación de largos inválida.')
    v=[];f=[];u=[];owners=[];chains={};graph=defaultdict(set);n=len(panels);cols=math.ceil(math.sqrt(n));rows=math.ceil(n/cols)
    for j,p in enumerate(panels):
        start=len(v);pv=p['v'];pf=p['f'];pu=p['u'];ch=p['chains'];N=len(pv)
        if not pv or len(pu)!=N or any(len(q)!=3 or not all(math.isfinite(x) for x in q) for q in pv):raise ValueError('Vértices inválidos.')
        if any(len(t)!=3 or len(set(t))!=3 or not all(type(i)==int and 0<=i<N for i in t) for t in pf):raise ValueError('Caras inválidas.')
        if any(len(q)!=2 or not all(math.isfinite(x) and 0<=x<=1 for x in q) for q in pu):raise ValueError('UV inválidas.')
        ds=Counter((a,b) for t in pf for a,b in zip(t,t[1:]+t[:1]));ec=Counter(tuple(sorted(e)) for e,k in ds.items() for _ in range(k));boundary={e for e,k in ec.items() if k==1};seen=set()
        for k,c in enumerate(ch):
            if len(c)<2 or any(type(i)!=int or not 0<=i<N for i in c):raise ValueError('Cadena inválida.')
            seg=[tuple(sorted((a,b))) for a,b in zip(c,c[1:])]
            if any(e not in boundary or e in seen for e in seg):raise ValueError('Cadena no pertenece al borde libre.')
            seen.update(seg)
            if all(ds[(a,b)]==1 for a,b in zip(c,c[1:])):directed=c
            elif all(ds[(b,a)]==1 for a,b in zip(c,c[1:])):directed=c[::-1]
            else:raise ValueError('Orientación del panel inválida.')
            chains[j,k]=[start+i for i in directed]
        if seen!=boundary or any(k>2 for k in ec.values()) or any(k==2 and ds[e]!=1 for e,k in ec.items()):raise ValueError('Topología de panel no válida.')
        owners.extend([j]*N);v.extend(pv);f.extend(tuple(start+i for i in t) for t in pf);u.extend(((j%cols+.04+.92*a)/cols,(j//cols+.04+.92*b)/rows) for a,b in pu)
    used=set();seams=set();details=[]
    for a,b in pairs:
        a,b=tuple(a),tuple(b)
        if a not in chains or b not in chains or a[0]==b[0] or a in used or b in used:raise ValueError('Cada borde se cose una sola vez, entre paneles diferentes.')
        A,B=chains[a],chains[b][::-1]
        if len(A)!=len(B):raise ValueError('Densidades distintas: vuelve a crear paneles con la misma densidad efectiva.')
        la,lb=(sum(math.dist(v[i],v[j]) for i,j in zip(c,c[1:])) for c in (A,B))
        if min(la,lb)<=1e-6 or max(la,lb)/min(la,lb)>ratio:raise ValueError('Longitudes incompatibles; ajusta escala o contorno.')
        used.update((a,b));graph[a[0]].add(b[0]);graph[b[0]].add(a[0]);seams.update(tuple(sorted((i,j))) for i,j in zip(A,B));details.append({'a':a,'b':b,'samples':len(A),'length_ratio':max(la,lb)/min(la,lb),'max_initial_gap':max(math.dist(v[i],v[j]) for i,j in zip(A,B))})
    reached={0};todo=[0]
    while todo:
        k=todo.pop()
        for j in graph[k]-reached:reached.add(j);todo.append(j)
    if len(reached)!=n:raise ValueError('Hay paneles sin conectar.')
    if not any(k not in used for k in chains):raise ValueError('Deja aberturas funcionales sin coser.')
    seams=sorted(seams)
    # Check virtual weld topology before allocating a Blender object. No claim of simulated positions.
    parent=list(range(len(v)))
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for a,b in seams:parent[root(a)]=root(b)
    groups=defaultdict(list)
    for i in range(len(v)):groups[root(i)].append(i)
    if any(len({owners[i] for i in g})!=len(g) for g in groups.values()):raise ValueError('Costuras colapsan puntos distintos de un mismo panel.')
    snap=v[:]
    for g in groups.values():
        p=tuple(sum(v[i][k] for i in g)/len(g) for k in range(3))
        for i in g:snap[i]=p
    welded,faces,r=stitch(snap,f,seams,1e-6)
    # Vertex fan connectivity: reject bow-tie vertices even if edge counts look valid.
    fans=defaultdict(list)
    for t in faces:
        for i,a in enumerate(t):fans[a].append((t[i-1],t[(i+1)%3]))
    for edges in fans.values():
        adj=defaultdict(set)
        for a,b in edges:adj[a].add(b);adj[b].add(a)
        seen={next(iter(adj))};todo=list(seen)
        while todo:
            for j in adj[todo.pop()]-seen:seen.add(j);todo.append(j)
        if len(seen)!=len(adj) or max(map(len,adj.values()))>2:raise ValueError('Costura crea vértice no-manifold.')
    if r['predicted_solidify_triangles']>budget:raise ValueError('Prenda supera presupuesto; baja densidad de todos los paneles.')
    # Pin only one vertex per seam-equivalence class, along top of panel 1.
    n0=len(panels[0]['v']);zs=[p[2] for p in v[:n0]];threshold=max(zs)-.06*(max(zs)-min(zs));pins=[];pin_groups=set()
    for i,z in enumerate(zs):
        if z>=threshold and root(i) not in pin_groups:pins.append(i);pin_groups.add(root(i))
    return v,seams,f,pins,u,{'panels':n,'edge_pairs':len(pairs),'expected_openings':r['boundary_loops'],'predicted_closed_triangles':r['predicted_solidify_triangles'],'seams':details,'synthetic_topology_only':True},snap


def demo_tee(density=1,width=1,depth=.4):
    from .sketch import TEE
    points=TEE[2:10]+[(0,0)];ps=[]
    for sign in (-1,1):
        for side in (1,-1):
            p=panel([(side*x*width,z) for x,z in points],density,200000)
            p['v']=[(x+side*.02,sign*depth,z) for x,y,z in p['v']]
            if sign>0:p['f']=[t[::-1] for t in p['f']]
            ps.append(p)
    pairs=[((0,8),(1,8)),((2,8),(3,8))]+[((j,k),(j+2,k)) for j in range(2) for k in (2,3,5,6)]
    return ps,pairs
