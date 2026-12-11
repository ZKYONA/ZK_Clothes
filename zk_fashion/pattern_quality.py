"""Conservative planar triangulation smoothing; no Blender dependency.

Boundary chains, vertex indices and triangle indices are immutable. Each
accepted move improves the sum of incident triangle quality without reducing
its local minimum or reversing any triangle.
"""
import math


def triangle_quality(a,b,c):
    signed=(b[0]-a[0])*(c[1]-a[1])-(b[1]-a[1])*(c[0]-a[0])
    denominator=sum((x[0]-y[0])**2+(x[1]-y[1])**2 for x,y in ((a,b),(b,c),(c,a)))
    return 2*math.sqrt(3)*signed/denominator if denominator else 0.0


def improve(points,faces,chains,passes=4):
    if type(passes) is not int or not 0<=passes<=8:
        raise ValueError('Iteraciones de calidad fuera de rango.')
    v=[tuple(p) for p in points]
    fixed={i for chain in chains for i in chain}
    incident=[[] for _ in v];neighbors=[set() for _ in v]
    for j,t in enumerate(faces):
        for i in t:
            incident[i].append(j);neighbors[i].update(k for k in t if k!=i)
    def q(j):return triangle_quality(*(v[i] for i in faces[j]))
    quality=[q(j) for j in range(len(faces))]
    if not quality or min(quality)<=0 or not all(math.isfinite(x) for x in quality):
        raise ValueError('Triangulación inicial inválida.')
    before=quality[:];moves=0
    free=[i for i in range(len(v)) if i not in fixed and incident[i]]
    for _ in range(passes):
        changed=0
        for i in free:
            ids=incident[i];old=v[i];oldq=[quality[j] for j in ids];lo=min(oldq);total=sum(oldq)
            ns=sorted(neighbors[i]);target=tuple(sum(v[k][axis] for k in ns)/len(ns) for axis in (0,1))
            for step in (.8,.4,.2,.1):
                candidate=tuple(a+step*(b-a) for a,b in zip(old,target))
                v[i]=candidate;new=[q(j) for j in ids]
                if min(new)>=lo and sum(new)>total+1e-9:
                    for j,val in zip(ids,new):quality[j]=val
                    changed+=1;break
                v[i]=old
        moves+=changed
        if not changed:break
    return v,{'pattern_quality_method':'boundary_locked_local_relaxation_v1','pattern_moves':moves,'pattern_fixed_vertices':len(fixed),'pattern_mean_before':sum(before)/len(before),'pattern_mean_after':sum(quality)/len(quality),'pattern_min_before':min(before),'pattern_min_after':min(quality),'pattern_skinny_before':sum(x<.2 for x in before),'pattern_skinny_after':sum(x<.2 for x in quality)}
