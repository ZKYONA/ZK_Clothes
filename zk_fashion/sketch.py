"""Host-independent outline triangulation. No external packages required."""
import math
from collections import Counter
from .pattern_quality import improve

def cross(a,b,c):return (b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
def area(p):return sum(a[0]*b[1]-a[1]*b[0] for a,b in zip(p,p[1:]+p[:1]))/2

def validate(points):
    p=[tuple(map(float,x)) for x in points];n=len(p)
    if not 3<=n<=96 or any(len(x)!=2 or not all(math.isfinite(v) and abs(v)<1e4 for v in x) for x in p):raise ValueError('Dibuja 3–96 puntos finitos.')
    scale=max(max(x[k] for x in p)-min(x[k] for x in p) for k in (0,1));eps=max(scale*scale*1e-10,1e-12)
    if scale<.001 or any(math.dist(a,b)<max(scale*1e-5,1e-6) for i,a in enumerate(p) for b in p[i+1:]):raise ValueError('Puntos repetidos o demasiado próximos.')
    def hit(a,b,c,d):
        if any(max(a[k],b[k])+1e-9<min(c[k],d[k]) or max(c[k],d[k])+1e-9<min(a[k],b[k]) for k in (0,1)):return False
        q=[cross(a,b,c),cross(a,b,d),cross(c,d,a),cross(c,d,b)]
        return min(q[:2])<=eps and max(q[:2])>=-eps and min(q[2:])<=eps and max(q[2:])>=-eps
    for i in range(n):
        if abs(cross(p[i-1],p[i],p[(i+1)%n]))<=eps and sum((p[i-1][k]-p[i][k])*(p[(i+1)%n][k]-p[i][k]) for k in (0,1))>0:raise ValueError('El contorno retrocede sobre sí mismo.')
        for j in range(i+1,n):
            if j==i+1 or i==0 and j==n-1:continue
            if hit(p[i],p[(i+1)%n],p[j],p[(j+1)%n]):raise ValueError('El contorno se cruza. Corrige los puntos.')
    if abs(area(p))<=eps:raise ValueError('Área insuficiente.')
    return p,eps

def mesh(points, density=1, budget=4000, pair=False, open_edges=(), quality_passes=4):
    p,eps=validate(points);n=len(p);open_edges=set(open_edges)
    if any(type(i)!=int or not 0<=i<n for i in open_edges):raise ValueError('Abertura inválida.')
    if pair and not 0<len(open_edges)<n:raise ValueError('Marca al menos una abertura y deja al menos una costura.')
    if type(density)!=int or not 0<=density<=3 or not 100<=budget<=200000:raise ValueError('Densidad o presupuesto inválido.')
    remaining=list(range(n));faces=[]
    if area(p)<0:remaining.reverse()
    while len(remaining)>3:
        ears=[]
        for j,b in enumerate(remaining):
            a=remaining[j-1];c=remaining[(j+1)%len(remaining)];ar=cross(p[a],p[b],p[c]);
            if ar<=eps:continue
            if any(min(cross(p[a],p[b],p[k]),cross(p[b],p[c],p[k]),cross(p[c],p[a],p[k]))>=-eps for k in remaining if k not in (a,b,c)):continue
            quality=ar/sum(math.dist(p[x],p[y])**2 for x,y in ((a,b),(b,c),(c,a)))
            ears.append((quality,j,(a,b,c)))
        if not ears:raise ValueError('No se pudo triangular: simplifica el contorno.')
        _,j,f=max(ears);faces.append(f);remaining.pop(j)
    if cross(*(p[i] for i in remaining))<=eps:raise ValueError('Triángulo final degenerado.')
    faces.append(tuple(remaining))
    # Ensure each ear contains a free interior vertex (important for sewn pairs).
    v=p[:];f=[];base_mid={}
    def base_m(a,b):
        key=tuple(sorted((a,b)))
        if key not in base_mid:base_mid[key]=len(v);v.append(tuple((v[a][i]+v[b][i])/2 for i in (0,1)))
        return base_mid[key]
    for a,b,c in faces:
        ab,bc,ca=base_m(a,b),base_m(b,c),base_m(c,a)
        k=len(v);v.append(tuple((v[a][i]+v[b][i]+v[c][i])/3 for i in (0,1)))
        rim=(a,ab,b,bc,c,ca);f.extend((x,y,k) for x,y in zip(rim,rim[1:]+rim[:1]))
    chains=[[i,base_m(i,(i+1)%n),(i+1)%n] for i in range(n)]
    def predicted(d):return (4*len(f)*4**d+8*len(open_edges)*2**d) if pair else (2*len(f)*4**d+4*n*2**d)
    actual=density
    while actual and predicted(actual)>budget:actual-=1
    if predicted(actual)>budget:raise ValueError('Contorno supera el presupuesto incluso con densidad mínima.')
    target=predicted(actual)
    for _ in range(actual):
        mid={}
        def m(a,b):
            key=tuple(sorted((a,b)))
            if key not in mid:mid[key]=len(v);v.append(tuple((v[a][i]+v[b][i])/2 for i in (0,1)))
            return mid[key]
        new=[]
        for a,b,c in f:
            ab,bc,ca=m(a,b),m(b,c),m(c,a);new.extend(((a,ab,ca),(ab,b,bc),(ca,bc,c),(ab,bc,ca)))
        f=new
        chains=[[x for a,b in zip(q,q[1:]) for x in (a,m(a,b))]+[q[-1]] for q in chains]
    assert all(cross(*(v[i] for i in q))>eps*1e-4 for q in f)
    v,quality=improve(v,f,chains,quality_passes)
    lo=[min(x[k] for x in v) for k in (0,1)];size=max(max(x[k] for x in v)-lo[k] for k in (0,1));uv=[tuple(.04+.92*(x[k]-lo[k])/size for k in (0,1)) for x in v]
    return v,f,uv,chains,{'requested_density':density,'actual_density':actual,'surface_triangles':len(f)*(2 if pair else 1),'predicted_closed_triangles':target,**quality}

def build(points,density,budget,pair,open_edges,depth=.45,y=0):
    v,f,uv,chains,r=mesh(points,density,budget,pair,open_edges);n=len(v)
    if not math.isfinite(depth) or depth<=0:raise ValueError('Separación inválida')
    if not pair:return [(x,y,z) for x,z in v],[],f,[],uv,r
    sewn=sorted({i for j,ch in enumerate(chains) if j not in open_edges for i in ch});seams=[(i,i+n) for i in sewn]
    # CCW in XZ points toward -Y, so front uses original winding.
    pos=[(x,y-depth,z) for x,z in v]+[(x,y+depth,z) for x,z in v]
    faces=f+[tuple(i+n for i in reversed(q)) for q in f];u=[(.02+.46*a,b) for a,b in uv]+[(.52+.46*a,b) for a,b in uv]
    highest=max(z for x,z in points);top=[i for i in sewn if v[i][1]>=highest-.12*(highest-min(z for x,z in points))]
    pins=[i+n for i in top]
    return pos,seams,faces,pins,u,r

TEE=[(-.43,1.65),(-.28,1.48),(0,1.43),(.28,1.48),(.43,1.65),(.86,1.56),(1.52,1.30),(1.37,.86),(.87,1.05),(.87,0),(-.87,0),(-.87,1.05),(-1.37,.86),(-1.52,1.30),(-.86,1.56)]
TEE_OPEN={0,1,2,3,6,9,12}
