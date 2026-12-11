"""Front pattern + side outline: calibrated cross-section envelope, not inverse cloth.
Coordinates X across, Y depth (negative forward), Z up. Pure Python.
"""
import math
from bisect import bisect_left,bisect_right
from collections import Counter,defaultdict
from .sketch import validate
from .garment import garment
from .tailoring import closed_shell


def side_profile(side):
    p,_=validate(side)
    lo=min(z for _,z in p);hi=max(z for _,z in p);xmin=min(x for x,_ in p);xmax=max(x for x,_ in p)
    if hi-lo<.001 or xmax-xmin<.001:raise ValueError('Perfil lateral sin extensión suficiente.')
    p=[((x-(xmin+xmax)/2)/(xmax-xmin),(z-lo)/(hi-lo)) for x,z in p]
    edges=list(zip(p,p[1:]+p[:1]));levels=sorted({z for _,z in p})
    def slice_at(t):
        t=max(1e-8,min(1-1e-8,t))
        hits=sorted(a[0]+(b[0]-a[0])*(t-a[1])/(b[1]-a[1]) for a,b in edges if (a[1]<=t<b[1] or b[1]<=t<a[1]))
        if len(hits)!=2 or hits[1]-hits[0]<1e-10:raise ValueError('Perfil lateral debe tener una sola sección continua por altura.')
        return hits[0],hits[1]
    for a,b in zip(levels,levels[1:]):slice_at((a+b)/2)
    return slice_at


def envelopes(v,f,levels):
    """Y extents of triangle sections at specified world Z heights."""
    levels=sorted(set(levels));low=[math.inf]*len(levels);high=[-math.inf]*len(levels)
    edges={tuple(sorted((a,b))) for face in f for a,b in zip(face,face[1:]+face[:1])}
    for i,j in edges:
        a,b=v[i],v[j]
        if a[2]>b[2]:a,b=b,a
        for k in range(bisect_left(levels,a[2]),bisect_right(levels,b[2])):
            if a[2]==b[2]:l,h=sorted((a[1],b[1]))
            else:l=h=a[1]+(b[1]-a[1])*(levels[k]-a[2])/(b[2]-a[2])
            low[k]=min(low[k],l);high[k]=max(high[k],h)
    if any(not math.isfinite(a+b) for a,b in zip(low,high)):raise ValueError('Sección sin geometría.')
    return dict(zip(levels,zip(low,high)))


def multiview(front,opens,side,max_depth=.72,blend=1.,thickness=.009,density=1,budget=4000,plane=0,back_ratio=.85,expected=0):
    if not all(math.isfinite(x) for x in (max_depth,blend,plane)) or not .08<=max_depth<=3 or not 0<=blend<=1:raise ValueError('Profundidad o influencia fuera de rango.')
    profile=side_profile(side)
    data=garment(front,opens,max_depth/(1+back_ratio),thickness,density,budget,plane,back_ratio,expected)
    v,f,u=data['surface_v'],data['surface_f'],data['surface_uv'];z0=min(z for _,_,z in v);z1=max(z for _,_,z in v);height=z1-z0
    sample=[z0+height*(i+.5)/64 for i in range(64)];levels=sorted({p[2] for p in v}|set(sample));env=envelopes(v,f,levels)
    clamps=0;scales={};centers={}
    def target(z):
        a,b=profile((z-z0)/height);return plane+a*max_depth,plane+b*max_depth
    for z in levels:
        a,b=env[z];c,d=target(z);width=b-a
        # Degenerate sections at silhouette tips cannot be expanded. Preserve them.
        raw=(d-c)/width if width>1e-7 else 1.
        scale=max(.4,min(2.5,raw));clamps+=int(abs(scale-raw)>1e-9)
        scales[z]=1+blend*(scale-1);centers[z]=(a+b)/2+blend*((c+d-a-b)/2)
    q=[(x,centers[z]+(y-sum(env[z])/2)*scales[z],z) for x,y,z in v]
    # Check clearance for each actual boundary loop after changing the envelope.
    edges=Counter(tuple(sorted((a,b))) for face in f for a,b in zip(face,face[1:]+face[:1]))
    adj=defaultdict(set)
    for (a,b),count in edges.items():
        if count==1:adj[a].add(b);adj[b].add(a)
    remaining=set(adj);clearances=[]
    while remaining:
        stack=[remaining.pop()];group=[]
        while stack:
            i=stack.pop();group.append(i)
            for j in adj[i]&remaining:remaining.remove(j);stack.append(j)
        sections=defaultdict(list)
        for i in group:
            x,y,z=q[i];sections[(x,z)].append(y)
        gap=max(max(ys)-min(ys) for ys in sections.values());clearances.append(gap)
        if gap<max(thickness*6,.015):raise ValueError('Perfil lateral deja una abertura demasiado estrecha.')
    if len(clearances)!=data['report']['boundary_loops']:raise ValueError('Se perdieron aberturas.')
    # Openings remain the same topological loops, but the geometry is new.
    vv,ff,uu,report=closed_shell(q,f,u,thickness)
    if report['triangles']>budget:raise ValueError('Excede presupuesto.')
    after=envelopes(q,f,sample)
    def mae(e):return sum((abs(e[z][0]-target(z)[0])+abs(e[z][1]-target(z)[1]))/2 for z in sample)/len(sample)
    base_error,new_error=mae(env),mae(after)
    data.update(v=vv,f=ff,uv=uu,surface_v=q)
    data['report'].update(report,method='front pattern with side section envelope',side_max_depth=max_depth,side_blend=blend,side_clamped_sections=clamps,side_sample_count=len(sample),side_edge_mae_before=base_error,side_edge_mae_after=new_error,side_alignment='normalized vertical extent; lateral horizontal axis negative toward front',side_profile=list(side),side_opening_clearance=clearances,body_fit_tested=False)
    return data
