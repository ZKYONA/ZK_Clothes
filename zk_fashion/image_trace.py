"""Raster silhouette tracing without external packages. Rows run bottom to top.
Not AI, not garment segmentation; one solid isolated silhouette per operation.
"""
import math
from collections import deque
try:
    from .sketch import validate, area
except ImportError:
    from sketch import validate, area

def mask_rgba(w,h,rgba,mode='ALPHA',threshold=.5):
    if not (1<=w<=512 and 1<=h<=512 and len(rgba)==4*w*h and 0<threshold<1):raise ValueError('Dimensiones o umbral inválidos.')
    if mode not in ('ALPHA','DARK','LIGHT'):raise ValueError('Modo inválido.')
    result=[]
    for k in range(0,len(rgba),4):
        r,g,b,a=rgba[k:k+4]
        if not all(math.isfinite(x) for x in (r,g,b,a)):raise ValueError('Píxel no finito.')
        lum=.2126*r+.7152*g+.0722*b
        result.append(a>=threshold if mode=='ALPHA' else a>.01 and (lum<=threshold if mode=='DARK' else lum>=threshold))
    return result

def _dist(p,a,b):
    dx,dy=b[0]-a[0],b[1]-a[1];d=dx*dx+dy*dy
    t=max(0,min(1,((p[0]-a[0])*dx+(p[1]-a[1])*dy)/d)) if d else 0
    return math.hypot(p[0]-a[0]-t*dx,p[1]-a[1]-t*dy)

def _rdp(p,eps):
    if len(p)<3:return p
    d,i=max((_dist(q,p[0],p[-1]),i) for i,q in enumerate(p[1:-1],1))
    if d<=eps:return [p[0],p[-1]]
    return _rdp(p[:i+1],eps)[:-1]+_rdp(p[i:],eps)

def _simplify(loop,eps):
    # split at a far point, simplify two open arcs; retain deterministic orientation
    a=loop[0];k=max(range(1,len(loop)),key=lambda i:math.dist(a,loop[i]))
    return _rdp(loop[:k+1],eps)[:-1]+_rdp(loop[k:]+[a],eps)[:-1]

def _iou(poly,component,w,h):
    covered=overlap=0
    for y in range(h):
        cy=y+.5;xs=[]
        for a,b in zip(poly,poly[1:]+poly[:1]):
            if (a[1]<=cy<b[1]) or (b[1]<=cy<a[1]):xs.append(a[0]+(cy-a[1])*(b[0]-a[0])/(b[1]-a[1]))
        xs.sort()
        for a,b in zip(xs[::2],xs[1::2]):
            lo=max(0,math.ceil(a-.5));hi=min(w,math.ceil(b-.5));covered+=max(0,hi-lo)
            overlap+=sum(y*w+x in component for x in range(lo,hi))
    return overlap/(covered+len(component)-overlap) if covered else 0

def trace(w,h,mask,max_points=32,tolerance=1.25,largest=False):
    if not (8<=w<=512 and 8<=h<=512 and len(mask)==w*h and 8<=max_points<=96 and .1<=tolerance<=8):raise ValueError('Parámetros de trazado inválidos.')
    todo={i for i,m in enumerate(mask) if m};total=len(todo);components=[]
    if total<24:raise ValueError('No se encontró una silueta suficientemente grande.')
    while todo:
        seed=todo.pop();q=deque([seed]);comp={seed}
        while q:
            i=q.popleft();x=i%w;y=i//w
            for j,ok in ((i-1,x>0),(i+1,x<w-1),(i-w,y>0),(i+w,y<h-1)):
                if ok and j in todo:todo.remove(j);comp.add(j);q.append(j)
        components.append(comp)
    components.sort(key=lambda c:(-len(c),min(c)));comp=components[0]
    if len(components)>1 and not largest:raise ValueError('Hay varias islas. Limpia la máscara o activa conservar solo la mayor.')
    if len(comp)<24:raise ValueError('Componente demasiado pequeña.')
    if any(i%w in (0,w-1) or i//w in (0,h-1) for i in comp):raise ValueError('La silueta toca el borde. Recorta con margen de fondo.')
    edges={}
    def add(a,b):
        if a in edges:raise ValueError('Contorno ambiguo (contacto diagonal). Limpia la máscara.')
        edges[a]=b
    for i in comp:
        x=i%w;y=i//w
        if i-w not in comp:add((x,y),(x+1,y))
        if i+1 not in comp:add((x+1,y),(x+1,y+1))
        if i+w not in comp:add((x+1,y+1),(x,y+1))
        if i-1 not in comp:add((x,y+1),(x,y))
    first=min(edges);cur=first;loop=[]
    while cur in edges:
        loop.append(cur);cur=edges.pop(cur)
    if cur!=first or edges:raise ValueError('La máscara tiene huecos o contornos ambiguos; traza cada panel sin huecos.')
    if len(loop)>8192:raise ValueError('Borde demasiado complejo; limpia la máscara.')
    # remove exactly collinear staircase runs before RDP
    loop=[b for a,b,c in zip(loop[-1:]+loop[:-1],loop,loop[1:]+loop[:1]) if (b[0]-a[0])*(c[1]-b[1])!=(b[1]-a[1])*(c[0]-b[0])]
    eps=tolerance;best=None
    while eps<=max(w,h)*.08:
        poly=_simplify(loop,eps)
        if 3<=len(poly)<=max_points:
            try:
                validate(poly);score=_iou(poly,comp,w,h)
                if score>=.92:best=(poly,score);break
            except ValueError:pass
        eps*=1.23
    if best is None:raise ValueError('No se obtuvo un contorno válido con IoU ≥92%; usa más puntos o limpia el dibujo.')
    poly,score=best
    return poly,{'points':len(poly),'iou':score,'discarded_pixels':total-len(comp),'components':len(components),'threshold_tolerance_px':eps,'mask_pixels':len(comp)}

def to_pattern(poly,width):
    if not math.isfinite(width) or not .05<=width<=10:raise ValueError('Ancho inválido.')
    lo=min(x for x,y in poly);hi=max(x for x,y in poly);bottom=min(y for x,y in poly)
    p=[((x-(lo+hi)/2)*width/(hi-lo),(y-bottom)*width/(hi-lo)) for x,y in poly]
    validate(p);return p
