"""Rest-space trouser shaping. Same continuous deformation for inner/outer and UV seams.
Coordinate convention: X across, Y up, Z forward (glTF). No collision solver.
"""
from math import exp, sin, tanh, pi, sqrt, isfinite
STYLES={'STACK':(.19,.18,.065),'WIDE':(.29,.09,.035),'TAPER':(-.13,.16,.045)}
def smooth(v):
    v=max(0.,min(1.,v));return v*v*(3-2*v)
def gauss(t,c,w):return exp(-((t-c)/w)**2)
def bounds(points):
    lo=[min(p[i] for p in points) for i in range(3)];hi=[max(p[i] for p in points) for i in range(3)]
    if any(not isfinite(x) for x in lo+hi) or min(hi[i]-lo[i] for i in range(3))<1e-5:raise ValueError('Malla sin volumen suficiente')
    return ((hi[0]+lo[0])/2,lo[1],(hi[2]+lo[2])/2,hi[1]-lo[1],(hi[0]-lo[0])/2)
def deform(p,b,style,strength):
    if style not in STYLES or not 0<=strength<=1.5:raise ValueError('Estilo o intensidad inválidos')
    cx,base,cz,h,w=b;x,y,z=p;t=(y-base)/h;xx=(x-cx)/w;flare,fold,shift=STYLES[style]; lower=1-smooth((t-.36)/.29);hem=smooth(t/.075);phase=.62*tanh(xx*3)
    # Ankle folds and knee volume; waist remains identical, with smooth fade.
    stacks=(gauss(t,.12,.055)-.50*gauss(t,.19,.048)+.80*gauss(t,.27,.062)-.33*gauss(t,.34,.05))
    wave=stacks*(.86+.14*sin(5*xx+phase)); knee=gauss(t,.45,.11)*(1-smooth((t-.52)/.14));
    sx=1+strength*(flare*lower*(.75+.25*hem)+fold*.42*wave)
    sz=1+strength*(fold*wave+.09*knee+max(0,flare)*.30*lower)
    # Lower leg shift is antisymmetric, zero at the pelvis, with no hard seam.
    offset=strength*shift*w*tanh(xx*3)*lower*hem
    zshift=strength*.014*h*sin(pi*t*5+phase)*lower*hem
    return (cx+(x-cx)*sx+offset,y,cz+(z-cz)*sz+zshift)
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def norm(a):return sqrt(dot(a,a))
def jac(p,b,style,s):
    e=b[3]*1e-5;cols=[]
    for i in range(3):
        a=list(p);q=list(p);a[i]+=e;q[i]-=e;cols.append(tuple(x/(2*e) for x in sub(deform(a,b,style,s),deform(q,b,style,s))))
    return cols
def transform_normal(p,n,b,style,s):
    a,c,d=jac(p,b,style,s);u,v,w=cross(c,d),cross(d,a),cross(a,c);det=dot(a,u)
    if det<=.1:raise ValueError('Jacobiano no válido')
    q=tuple((n[0]*u[i]+n[1]*v[i]+n[2]*w[i])/det for i in range(3));l=norm(q)
    if l<1e-10:raise ValueError('Normal inválida')
    return tuple(x/l for x in q)
def metrics(p,q,tri):
    mn=1e10;mx=0;cosmin=1;emin=1e10;emax=0
    for a,b,c in tri:
        v=cross(sub(p[b],p[a]),sub(p[c],p[a]));w=cross(sub(q[b],q[a]),sub(q[c],q[a]));n,m=norm(v),norm(w)
        if min(n,m)<1e-10:raise ValueError('Triángulo degenerado')
        r=m/n;mn=min(mn,r);mx=max(mx,r);cosmin=min(cosmin,dot(v,w)/(n*m))
        for i,j in [(a,b),(b,c),(c,a)]:
            ratio=norm(sub(q[i],q[j]))/norm(sub(p[i],p[j]));emin=min(emin,ratio);emax=max(emax,ratio)
    return {'min_area_ratio':mn,'max_area_ratio':mx,'min_face_normal_dot':cosmin,'min_edge_ratio':emin,'max_edge_ratio':emax}
def sculpt(points,tri,style='STACK',strength=1.):
    if not points or not tri or len(points)>300000 or len(tri)>600000 or style not in STYLES or not isfinite(strength) or not 0<=strength<=1.5:raise ValueError('Entrada fuera de límites')
    if any(len(p)!=3 or not all(isfinite(x) for x in p) for p in points) or any(len(f)!=3 or any(i<0 or i>=len(points) for i in f) for f in tri):raise ValueError('Malla inválida')
    b=bounds(points)
    for k in range(7):
        s=strength*(.7**k);q=[deform(p,b,style,s) for p in points];m=metrics(points,q,tri)
        if m['min_area_ratio']>.35 and m['max_area_ratio']<2.8 and m['min_face_normal_dot']>.30 and m['min_edge_ratio']>.45 and m['max_edge_ratio']<1.75:
            determinants=[dot(a,cross(c,d)) for a,c,d in (jac(p,b,style,s) for p in points)]
            if min(determinants)>.25:
                return q,b,{**m,'style':style,'requested_strength':strength,'applied_strength':s,'min_sampled_jacobian':min(determinants),'changed_vertices':sum(norm(sub(a,b))>1e-6 for a,b in zip(points,q)),'max_displacement':max(norm(sub(a,b)) for a,b in zip(points,q)),'triangles':len(tri),'collision_tested':False}
    raise ValueError('La deformación no supera los límites locales; original conservado')
