"""Pure geometry for high-poly fashion hardware. Units are scene units.
Parts are closed independent shells; UVs are per face, intended for bake sources.
"""
import math,bisect
from collections import defaultdict

def add(a,b):return tuple(x+y for x,y in zip(a,b))
def sub(a,b):return tuple(x-y for x,y in zip(a,b))
def mul(a,t):return tuple(x*t for x in a)
def dot(a,b):return sum(x*y for x,y in zip(a,b))
def cross(a,b):return (a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0])
def unit(a):
    n=math.hypot(*a)
    if n<1e-9 or not math.isfinite(n):raise ValueError('Dirección degenerada.')
    return mul(a,1/n)
def lerp(a,b,t):return add(mul(a,1-t),mul(b,t))
def finite3(v):return len(v)==3 and all(math.isfinite(x) for x in v)

def edge_path(v,edges):
    adj=defaultdict(set)
    if not edges or not all(finite3(p) for p in v):raise ValueError('Selecciona un camino de aristas válido.')
    for a,b in edges:
        if not 0<=a<len(v) or not 0<=b<len(v) or a==b or b in adj[a] or math.dist(v[a],v[b])<1e-8:raise ValueError('Arista inválida.')
        adj[a].add(b);adj[b].add(a)
    end=sorted(k for k,n in adj.items() if len(n)==1)
    if len(end)!=2 or any(len(n)>2 for n in adj.values()):raise ValueError('El camino debe ser abierto y sin bifurcaciones.')
    path=[end[0]];seen=set(path)
    while True:
        nxt=adj[path[-1]]-seen
        if not nxt:break
        i=min(nxt);path.append(i);seen.add(i)
    if len(path)!=len(adj):raise ValueError('Selecciona un solo camino conectado.')
    return path

class Path:
    def __init__(self,points,normals):
        if len(points)<2 or len(points)!=len(normals) or not all(finite3(x) for x in [*points,*normals]):raise ValueError('Camino o normales inválidas.')
        self.p=list(points);self.n=[unit(n) for n in normals];self.s=[0.];self.t=[]
        for a,b in zip(points,points[1:]):
            self.t.append(unit(sub(b,a)));self.s.append(self.s[-1]+math.dist(a,b))
        if any(dot(a,b)<.15 for a,b in zip(self.t,self.t[1:])):raise ValueError('Camino demasiado anguloso; suaviza las aristas.')
        if any(dot(a,b)<.1 for a,b in zip(self.n,self.n[1:])):raise ValueError('Normales inconsistentes.')
        self.length=self.s[-1]
    def sample(self,s):
        s=max(0,min(self.length,s));i=min(len(self.t)-1,bisect.bisect_right(self.s,s)-1);a,b=self.s[i:i+2];t=(s-a)/(b-a)
        p=lerp(self.p[i],self.p[i+1],t);n=unit(lerp(self.n[i],self.n[i+1],t));ta=self.t[i]
        if t<1e-8 and i>0:ta=unit(add(self.t[i-1],ta))
        if t>1-1e-8 and i+1<len(self.t):ta=unit(add(ta,self.t[i+1]))
        side=unit(cross(ta,n));up=unit(cross(side,ta));return p,side,up,ta
    def stations(self,step):
        n=max(1,math.ceil(self.length/step));
        if n>1024:raise ValueError('Camino demasiado largo: aumenta tamaño.')
        values=sorted(set(self.s+[self.length*i/n for i in range(n+1)]));out=[values[0]]
        for x in values[1:]:
            if x-out[-1]>1e-8:out.append(x)
        return out

class Mesh:
    def __init__(self):self.v=[];self.f=[];self.u=[];self.mat=[]
    def face(self,ids,mat):
        self.f.append(tuple(ids));self.mat.append(mat);self.u.append([(0,0),(1,0),(1,1),(0,1)][:len(ids)])
    def rings(self,rings,mat):
        # Input rings CCW viewed along sweep tangent. Caps triangulated with own centers.
        k=len(rings[0]);start=len(self.v)
        for ring in rings:self.v.extend(ring)
        for j in range(len(rings)-1):
            for i in range(k):
                a=start+j*k+i;b=start+j*k+(i+1)%k;self.face((a,b,b+k,a+k),mat)
        for j,rev in [(0,True),(len(rings)-1,False)]:
            ring=rings[j];c=len(self.v);self.v.append(tuple(sum(p[i] for p in ring)/k for i in range(3)))
            for i in range(k):
                a=start+j*k+i;b=start+j*k+(i+1)%k;self.face((c,b,a) if rev else (c,a,b),mat)
    def tris(self):return sum(len(f)-2 for f in self.f)
    def check(self):
        if self.tris()>100000:raise ValueError('Presupuesto de detalle excedido.')
        return self

def point(frame,x,y,z=0):
    p,s,n,t=frame;return add(add(add(p,mul(s,x)),mul(n,y)),mul(t,z))
def rect(w,h):return [(-w/2,-h/2),(w/2,-h/2),(w/2,h/2),(-w/2,h/2)]
def sweep(m,path,stations,section,offset,raise_,mat):
    # side x up = tangent by construction (side = tangent x normal, up = side x tangent -> side x up = -tangent).
    # Reverse profile so the ring normal points along tangent.
    m.rings([[point(path.sample(s),x+offset,y+raise_) for x,y in reversed(section)] for s in stations],mat)
def block(m,frame,w,h,l,x,y,z,mat):
    m.rings([[point(frame,a+x,b+y,z+d) for a,b in reversed(rect(w,h))] for d in (-l/2,l/2)],mat)

def zipper(points,normals,width=.065,pitch=.045,clearance=.012):
    if not all(math.isfinite(x) and x>0 for x in (width,pitch,clearance)) or pitch<width*.25:raise ValueError('Ancho, paso y holgura inválidos.')
    p=Path(points,normals);count=int(p.length/pitch)
    if not 3<=count<=300:raise ValueError('Cierre: se requieren 3–300 pasos.')
    m=Mesh();h=width*.13;stations=p.stations(pitch)
    for sign in (-1,1):sweep(m,p,stations,rect(width*.6,h),sign*width*.52,clearance+h/2,0)
    step=p.length/count
    for i in range(count):
        for sign,shift in [(-1,.25),(1,.75)]:
            f=p.sample((i+shift)*step);block(m,f,width*.62,h*1.4,step*.41,sign*width*.23,clearance+h*1.7,0,1)
    f=p.sample(step*.55);block(m,f,width*1.25,h*2.1,step*1.35,0,clearance+h*3,0,2)
    block(m,f,width*.37,h*1.25,step*1.2,0,clearance+h*4.7,step*.65,2)
    return m.check(),{'teeth':count*2,'triangles':m.tris()}

def cord(points,normals,radius=.015,clearance=.01):
    if not all(math.isfinite(x) and x>0 for x in (radius,clearance)):raise ValueError('Radio y holgura inválidos.')
    p=Path(points,normals)
    if p.length<radius*8:raise ValueError('Cordón demasiado corto.')
    m=Mesh();sec=[(radius*math.cos(i*math.tau/8),radius*math.sin(i*math.tau/8)) for i in range(8)]
    sweep(m,p,p.stations(radius*4),sec,0,clearance+radius,0)
    sec2=[(radius*1.16*math.cos(i*math.tau/8),radius*1.16*math.sin(i*math.tau/8)) for i in range(8)]
    for s in ([0,radius*2.5],[p.length-radius*2.5,p.length]):sweep(m,p,s,sec2,0,clearance+radius,2)
    return m.check(),{'triangles':m.tris()}

def buttons(points,normals,radius=.035,clearance=.008):
    if not 1<=len(points)<=100 or len(points)!=len(normals) or not all(finite3(x) for x in [*points,*normals]) or not all(math.isfinite(x) and x>0 for x in (radius,clearance)):raise ValueError('Selecciona 1–100 puntos válidos.')
    m=Mesh()
    for p,n in zip(points,normals):
        n=unit(n);a=unit(cross(n,(1,0,0) if abs(n[0])<.8 else (0,1,0)));b=cross(n,a)
        rings=[]
        for r,h in [(.82,0),(1,.13),(1,.33),(.8,.45)]:rings.append([add(add(p,mul(n,clearance+h*radius)),add(mul(a,r*radius*math.cos(i*math.tau/12)),mul(b,r*radius*math.sin(i*math.tau/12)))) for i in range(12)])
        m.rings(rings,2)
        # A raised cross-thread detail, not drilled holes.
        for axis in (a,b):
            frame=(add(p,mul(n,clearance+radius*.53)),unit(cross(axis,n)),n,axis)
            block(m,frame,radius*.12,radius*.12,radius*.75,0,0,0,0)
    return m.check(),{'buttons':len(points),'triangles':m.tris()}
