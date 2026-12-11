"""Editable original silhouette templates and conservative opening suggestions."""
import math
from .sketch import TEE,TEE_OPEN,validate
from .garment import garment,distance_segment,opening_groups
# Each silhouette is authored in XZ. Opening indices are explicit and never inferred from filename.
def upper(neck=.35, drop=.20, shoulder=.82, sleeve=1.50, cuff=.33, torso=.83, height=1.6, hem=.83):
    p=[(-neck,height),(-neck*.65,height-drop*.8),(0,height-drop),(neck*.65,height-drop*.8),(neck,height),(shoulder,height-.09),(sleeve,height-.24),(sleeve-.11,height-.24-cuff),(torso,height-.16-cuff),(hem,0),(-hem,0),(-torso,height-.16-cuff),(-sleeve+.11,height-.24-cuff),(-sleeve,height-.24),(-shoulder,height-.09)]
    return p,{0,1,2,3,6,9,12}
def entry(label,category,p,o,depth,color,cloth='COTTON'):
    return dict(label=label,category=category,points=p,opens=sorted(o),depth=depth,color=color,fabric=cloth,expected=len(opening_groups(len(p),set(o))))
TEMPLATES={
 'oversize':entry('Studio Oversize','Urbano',*upper(.39,.20,.91,1.62,.50,.91,1.70,.96),.36,(.19,.22,.25)),
 'jersey':entry('Pitch Division','Deporte',*upper(.32,.14,.76,1.28,.31,.74,1.48,.72),.30,(.04,.24,.12)),
 'longsleeve':entry('Tokyo Long Sleeve','K-pop',*upper(.34,.14,.80,1.88,.33,.80,1.65,.75),.33,(.48,.36,.23)),
 'crop':entry('Seoul Crop','K-pop',*upper(.31,.16,.78,1.35,.31,.73,1.05,.82),.29,(.51,.19,.31)),
 'sweater':entry('Heritage Knit','Elegante',*upper(.32,.11,.88,1.82,.43,.89,1.65,.76),.40,(.22,.15,.10)),
 'tunic':entry('Arcane Tunic','RPG',*upper(.33,.19,.80,1.44,.43,.76,2.20,1.05),.36,(.13,.16,.26)),
 'vest':entry('Atelier Vest','Elegante',[(-.28,1.55),(-.17,1.25),(0,1.12),(.17,1.25),(.28,1.55),(.72,1.50),(.87,1.20),(.70,.90),(.80,0),(-.80,0),(-.70,.90),(-.87,1.20),(-.72,1.50)],{0,1,2,3,5,6,8,10,11},.32,(.18,.20,.22),'SATIN'),
 'skirt':entry('Heritage A-Line','Elegante',[(-1.06,0),(1.06,0),(.68,.95),(.59,1.15),(-.59,1.15),(-.68,.95)],{0,3},.35,(.20,.15,.11)),
 'maxi':entry('Nocturne Maxi','Elegante',[(-1.25,0),(1.25,0),(.88,.75),(.63,1.65),(.60,2.0),(-.60,2.0),(-.63,1.65),(-.88,.75)],{0,4},.38,(.09,.12,.22),'SATIN'),
 'shorts':entry('Court Shorts','Deporte',[(-.90,1.10),(.90,1.10),(1.02,0),(.13,0),(0,.39),(-.13,0),(-1.02,0)],{0,2,5},.32,(.09,.15,.26)),
}

def pattern(key,width_scale=1,length_scale=1):
    if key not in TEMPLATES:raise ValueError('Plantilla desconocida.')
    if not all(math.isfinite(x) and .6<=x<=1.5 for x in (width_scale,length_scale)):raise ValueError('Escala fuera de rango.')
    t=TEMPLATES[key];p=[(x*width_scale,z*length_scale) for x,z in t['points']];validate(p);return p,set(t['opens']),t

def build_template(key,width_scale=1,length_scale=1,depth_scale=1,thickness=.009,density=1,budget=4000,plane=0):
    if not math.isfinite(depth_scale) or not .6<=depth_scale<=1.5:raise ValueError('Profundidad fuera de rango.')
    p,o,t=pattern(key,width_scale,length_scale);d=garment(p,o,t['depth']*depth_scale,thickness,density,budget,plane,expected=t['expected']);return d

def normalize(p):
    lo=[min(v[k] for v in p) for k in (0,1)];span=[max(v[k] for v in p)-lo[k] for k in (0,1)]
    if min(span)<1e-6:raise ValueError('Contorno sin extensión.')
    return [tuple((v[k]-lo[k])/span[k] for k in (0,1)) for v in p]

def inside(x,y,p):
    hit=False
    for (a,b),(c,d) in zip(p,p[1:]+p[:1]):
        if (b>y)!=(d>y) and x<(c-a)*(y-b)/(d-b)+a:hit=not hit
    return hit

def suggest(points,key):
    """Compare selected template shape; propose labels only, not garment recognition."""
    p,_=validate(points);_,_,t=pattern(key);a=normalize(p);b=normalize(t['points']);segments=list(zip(b,b[1:]+b[:1]));n=64
    aa=bb=ab=0
    for i in range(n):
        for j in range(n):
            x,y=(i+.5)/n,(j+.5)/n;u=inside(x,y,a);v=inside(x,y,b);aa+=u;bb+=v;ab+=u and v
    iou=ab/max(1,aa+bb-ab)
    if iou<.86:raise ValueError(f'Silueta incompatible con la plantilla (IoU {iou:.0%}). Marca aberturas manualmente.')
    opens=set();maxdist=0
    for i,(u,v) in enumerate(zip(a,a[1:]+a[:1])):
        m=tuple((x+y)/2 for x,y in zip(u,v));j=min(range(len(b)),key=lambda j:distance_segment(m,*segments[j]));dist=distance_segment(m,*segments[j]);maxdist=max(maxdist,dist)
        if j in t['opens']:opens.add(i)
    if maxdist>.075 or len(opening_groups(len(p),opens))!=t['expected'] or not 0<len(opens)<len(p):raise ValueError('No hay correspondencia fiable de aberturas. Marca a mano.')
    return opens,{'iou':iou,'max_normalized_distance':maxdist,'expected':t['expected'],'requires_review':True}


def rank_shapes(points, count=3):
    """Compare normalized silhouettes. Similar cuts can tie; never auto-accept."""
    p,_=validate(points);a=normalize(p);n=48
    coords=[((i+.5)/n,(j+.5)/n) for i in range(n) for j in range(n)]
    mask=[inside(x,y,a) for x,y in coords];scores=[]
    for key,t in TEMPLATES.items():
        b=normalize(t['points']);bm=[inside(x,y,b) for x,y in coords]
        iou=sum(u and v for u,v in zip(mask,bm))/max(1,sum(u or v for u,v in zip(mask,bm)))
        scores.append({'key':key,'label':t['label'],'iou':iou})
    scores.sort(key=lambda r:(-r['iou'],r['key']))
    return scores[:count]
