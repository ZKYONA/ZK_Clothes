"""Pure geometry for six flat pieces, paired sewing springs and seam closure.
Coordinates use Z up; no host dependencies. No claims of cloth simulation here.
"""
import math
from collections import Counter, defaultdict

def top_panels(width=1.8, length=1.35, depth=.40, sleeve=.85, cuff=.42, neck=.54, style='HOODIE', nx=16, ny=16, ns=10, arm=6, height=3.5):
    if not all(math.isfinite(x) and x>0 for x in (width,length,depth,sleeve,cuff,neck,height)) or not 0.15<neck/width<.55 or not (nx%4==0 and 8<=nx<=24 and 4<=arm<ny<=24 and 4<=ns<=18):
        raise ValueError('Medidas o resolución no compatibles')
    if cuff>length*arm/ny*1.8: raise ValueError('Puño demasiado ancho para la sisa')
    if style not in ('HOODIE','TEE','BOMBER'): raise ValueError('Patrón desconocido')
    v=[]; uv=[]; faces=[]; seams=[]; pins=[]; panels=[]
    # UV islands with margins; all panel dimensions remain independent of UV.
    def panel(name,n,m,fn,flip):
        idx=len(panels);start=len(v);col=idx%3;row=idx//3
        for j in range(m+1):
            for i in range(n+1):
                v.append(fn(i/n,j/m));uv.append(((col+.04+.92*i/n)/3,(row+.04+.92*(1-j/m))/2))
        for j in range(m):
            for i in range(n):
                a=start+j*(n+1)+i;q=(a,a+1,a+n+2,a+n+1);faces.append(q[::-1] if flip else q)
        g=lambda i,j:start+j*(n+1)+i
        panels.append({'name':name,'start':start,'nx':n,'ny':m});return g
    # neckline occupies central half of the top edge, shaped by depth.
    neck_index=nx//4
    def torso_point(u,t,sign):
        a=abs(2*u-1);topx=math.copysign(neck*(a/.5) if a<=.5 else neck+(width/2-neck)*((a-.5)/.5),2*u-1)
        regular=(u-.5)*width
        blend=min(1,t*4);x=topx*(1-blend)+regular*blend
        taper={'TEE':.03,'BOMBER':.16,'HOODIE':.07}[style]
        x*=1-taper*max(0,(t-arm/ny)/(1-arm/ny))
        notch=(.15 if sign<0 else .075)*max(0,1-(a/.5)**2)*(1-t)**5
        # shoulder slopes gently towards the sleeve, zero at neck.
        slope=.045*max(0,(a-.5)/.5)*(1-t)**3
        return x,sign*depth,height-length*t-notch-slope
    front=panel('Delantero',nx,ny,lambda u,t:torso_point(u,t,-1),True)
    back=panel('Espalda',nx,ny,lambda u,t:torso_point(u,t,1),False)
    def seam(a,b):
        if a!=b:seams.append(tuple(sorted((a,b))))
    for i in list(range(neck_index+1))+list(range(nx-neck_index,nx+1)):
        seam(front(i,0),back(i,0))
        # Pin one side of each shoulder, never both sides of a sewing spring.
        if neck_index//2<=i<=neck_index or nx-neck_index<=i<=nx-neck_index//2:pins.append(back(i,0))
    for j in range(arm,ny+1):
        for i in (0,nx):seam(front(i,j),back(i,j))
    for side in (-1,1):
        k=0 if side<0 else nx; pair=[]
        for sign,tor in [(-1,front),(1,back)]:
            def sleeve_point(u,t,sign=sign,tor=tor,side=side,k=k):
                # interpolate the actual armhole edge; straight pattern at the cuff.
                ztop=v[tor(k,0)][2];zbot=v[tor(k,arm)][2];z0=ztop+(zbot-ztop)*t
                center=(ztop+zbot)/2-.09*u
                return side*(width/2+.035+sleeve*u),sign*(depth*(1-u)+min(depth,cuff*.65)*u),z0*(1-u)+(center+cuff*(.5-t))*u
            g=panel(('Manga izq.' if side<0 else 'Manga der.')+(' / frente' if sign<0 else ' / espalda'),ns,arm,sleeve_point,side*sign<0)
            # orientation: right grid (+x,-z) faces +y, left reverses.
            # reverse if sign*side is negative.
            pair.append(g)
            for j in range(arm+1):seam(tor(k,j),g(0,j))
        a,b=pair
        for i in range(ns+1):
            for j in (0,arm):seam(a(i,j),b(i,j))
    return v,sorted(set(seams)),faces,sorted(set(pins)),uv,panels

def stitch(vertices, faces, seams, max_gap):
    if not math.isfinite(max_gap) or max_gap<=0:raise ValueError('Tolerancia inválida')
    if not vertices or any(len(p)!=3 or not all(math.isfinite(x) for x in p) for p in vertices):raise ValueError('Vértices inválidos')
    n=len(vertices);parent=list(range(n))
    def root(i):
        while parent[i]!=i:parent[i]=parent[parent[i]];i=parent[i]
        return i
    gaps=[]
    for a,b in seams:
        if not (0<=a<n and 0<=b<n and a!=b):raise ValueError('Costura inválida')
        gaps.append(math.dist(vertices[a],vertices[b]));parent[root(a)]=root(b)
    worst=max(gaps,default=0)
    if worst>max_gap:raise ValueError(f'Costuras aún separadas: {worst:.4f} > {max_gap:.4f}. Continúa la simulación.')
    groups=defaultdict(list)
    for i in range(n):groups[root(i)].append(i)
    out=[];remap={}
    for members in groups.values():
        # Transitive seam corners must not hide a bigger gap than the threshold.
        if any(math.dist(vertices[a],vertices[b])>max_gap for k,a in enumerate(members) for b in members[k+1:]):raise ValueError('Esquina de costura demasiado separada')
        for i in members:remap[i]=len(out)
        out.append(tuple(sum(vertices[i][k] for i in members)/len(members) for k in range(3)))
    polys=[tuple(remap[i] for i in f) for f in faces]
    if any(len(set(f))!=len(f) for f in polys):raise ValueError('La unión colapsaría una cara')
    counts=Counter();directions=Counter()
    for f in polys:
        for a,b in zip(f,f[1:]+f[:1]):counts[tuple(sorted((a,b)))]+=1;directions[(a,b)]+=1
    boundary=[e for e,c in counts.items() if c==1];adj=defaultdict(set)
    for a,b in boundary:adj[a].add(b);adj[b].add(a)
    nonman=sum(c>2 for c in counts.values());winding=sum(c==2 and directions[e]!=1 for e,c in counts.items())
    if nonman or winding or any(len(x)!=2 for x in adj.values()):raise ValueError(f'Costuras no válidas: {nonman} no-manifold, {winding} orientación')
    seen=set();loops=0
    for a in adj:
        if a in seen:continue
        loops+=1;todo=[a]
        while todo:
            i=todo.pop()
            if i not in seen:seen.add(i);todo.extend(adj[i]-seen)
    tris=sum(len(f)-2 for f in polys)
    return out,polys,{'seam_pairs':len(seams),'max_gap':worst,'boundary_edges':len(boundary),'boundary_loops':loops,'surface_triangles':tris,'predicted_solidify_triangles':2*tris+2*len(boundary),'welded_vertices':n-len(out)}

def closed_shell(v, f, uv_faces, thickness=.012):
    """Offset inward along averaged normals. Separate UV zones for lining/rims.
    No self-intersection guarantee. Reject degenerate faces instead of hiding them.
    """
    if not math.isfinite(thickness) or thickness<=0 or len(f)!=len(uv_faces):raise ValueError('Grosor o UV inválidos')
    n=len(v);norm=[[0.,0.,0.] for _ in v];directed={};counts=Counter()
    def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
    def sub(a,b):return tuple(x-y for x,y in zip(a,b))
    for face,uv in zip(f,uv_faces):
        if len(face)!=len(uv):raise ValueError('UV por esquina inválida')
        normal=[0.,0.,0.]
        for i in range(1,len(face)-1):
            q=cross(sub(v[face[i]],v[face[0]]),sub(v[face[i+1]],v[face[0]]))
            if math.hypot(*q)<1e-10:raise ValueError('Cara degenerada después de coser')
            normal=[x+y for x,y in zip(normal,q)]
        for k in face:norm[k]=[x+y for x,y in zip(norm[k],normal)]
        for a,b in zip(face,face[1:]+face[:1]):e=tuple(sorted((a,b)));counts[e]+=1;directed[e]=(a,b)
    if any(math.hypot(*q)<1e-10 for q in norm):raise ValueError('Normal indefinida')
    if any(c>2 for c in counts.values()):raise ValueError('Superficie no manifold')
    inner=[tuple(p[k]-thickness*q[k]/math.hypot(*q) for k in range(3)) for p,q in zip(v,norm)]
    out=list(v)+inner;polys=list(f)+[tuple(i+n for i in reversed(face)) for face in f]
    uvs=[tuple((.02+.96*u,.52+.46*w) for u,w in face) for face in uv_faces]+[tuple((.02+.96*u,.02+.46*w) for u,w in reversed(face)) for face in uv_faces]
    boundary=[directed[e] for e,c in counts.items() if c==1]
    for k,(a,b) in enumerate(boundary):
        polys.append((b,a,a+n,b+n));lo=(k+.08)/len(boundary);hi=(k+.92)/len(boundary);uvs.append(((hi,.486),(lo,.486),(lo,.514),(hi,.514)))
    edges=Counter();dirs=Counter();tri=0
    for face,uv in zip(polys,uvs):
        for i in range(1,len(face)-1):
            q=cross(sub(out[face[i]],out[face[0]]),sub(out[face[i+1]],out[face[0]]));a,b,c=uv[0],uv[i],uv[i+1];area=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0]);tri+=1
            if math.hypot(*q)<1e-10 or abs(area)<1e-12:raise ValueError('Triángulo o UV degenerada en la copia gruesa')
        for a,b in zip(face,face[1:]+face[:1]):edges[tuple(sorted((a,b)))]+=1;dirs[(a,b)]+=1
    if any(c!=2 or dirs[e]!=1 for e,c in edges.items()):raise ValueError('Fallo de cierre u orientación')
    return out,polys,uvs,{'triangles':tri,'boundary_edges':0,'nonmanifold_edges':0,'uv_degenerate':0,'self_intersections_tested':False}
