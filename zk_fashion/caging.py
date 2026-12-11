"""Conservative local inflation of a closed reference cage; no topology or UV edits.
Nearest surface sign is a heuristic, not a containment or marketplace certificate.
"""
import numpy as np
from collections import defaultdict

def geometry(v, f):
    v=np.asarray(v,float); raw=np.asarray(f)
    if v.ndim!=2 or v.shape[1]!=3 or len(v)<4 or not np.isfinite(v).all(): raise ValueError('Vértices de jaula inválidos')
    if raw.ndim!=2 or raw.shape[1]!=3 or not np.issubdtype(raw.dtype,np.integer) or len(raw)<4 or raw.min()<0 or raw.max()>=len(v): raise ValueError('Triángulos de jaula inválidos')
    f=raw.astype(int); scale=float(np.linalg.norm(np.ptp(v,axis=0)))
    if scale<=1e-9: raise ValueError('Jaula sin dimensiones')
    t=v[f]; cross=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); area=np.linalg.norm(cross,axis=1)
    if np.any(area<scale**2*1e-10): raise ValueError('Triángulos degenerados')
    edges=defaultdict(list); adj=[set() for _ in v]
    for a,b,c in f:
        for i,j in ((a,b),(b,c),(c,a)):
            edges[tuple(sorted((i,j)))].append(1 if i<j else -1);adj[i].add(j);adj[j].add(i)
    if any(len(x)!=2 or sum(x)!=0 for x in edges.values()): raise ValueError('Jaula debe ser cerrada y orientada consistentemente')
    visited={0}; stack=[0]
    while stack:
        for j in adj[stack.pop()]-visited: visited.add(j);stack.append(j)
    if len(visited)!=len(v): raise ValueError('Jaula requiere una sola pieza conectada y sin vértices sueltos')
    tt=t-v.mean(0); vol=float(np.einsum('ij,ij->i',tt[:,0],np.cross(tt[:,1],tt[:,2])).sum()/6)
    if vol<=scale**3*1e-10: raise ValueError('Normales invertidas o volumen insuficiente')
    n=np.zeros_like(v)
    for k in range(3): np.add.at(n,f[:,k],cross)
    norm=np.linalg.norm(n,axis=1)
    if np.any(norm<scale**2*1e-10): raise ValueError('Normales de vértice indefinidas')
    return v,f,scale,cross/area[:,None],n/norm[:,None],np.array(list(edges)),adj

def sample_garment(vertices,triangles):
    p=np.asarray(vertices,float); f=np.asarray(triangles)
    if p.ndim!=2 or p.shape[1]!=3 or not len(p) or not np.isfinite(p).all(): raise ValueError('Prenda inválida')
    if f.ndim!=2 or f.shape[1]!=3 or not np.issubdtype(f.dtype,np.integer) or not len(f) or f.min()<0 or f.max()>=len(p): raise ValueError('Triángulos de prenda inválidos')
    if len(p)+4*len(f)>300000: raise ValueError('Demasiadas muestras de prenda (máx. 300.000)')
    t=p[f];return np.concatenate([p,t.mean(1),(t[:,0]+t[:,1])/2,(t[:,1]+t[:,2])/2,(t[:,2]+t[:,0])/2])

def distances(points,v,f,face_normals,nearest):
    loc,ids=nearest(v,f,points);loc=np.asarray(loc,float);ids=np.asarray(ids)
    if loc.shape!=points.shape or ids.shape!=(len(points),) or not np.isfinite(loc).all() or not np.issubdtype(ids.dtype,np.integer) or ids.min()<0 or ids.max()>=len(f): raise ValueError('Correspondencias de superficie inválidas')
    return np.einsum('ij,ij->i',points-loc,face_normals[ids]),ids

def inflate(vertices,triangles,points,nearest,margin=.003,max_move=.12,max_ratio=2.,iterations=12,inner_tol=.003):
    p=np.asarray(points,float)
    if p.ndim!=2 or p.shape[1]!=3 or not len(p) or not np.isfinite(p).all(): raise ValueError('Muestras inválidas')
    if not (0<margin<=.03 and 0<max_move<=.3 and 1<max_ratio<=5 and 1<=iterations<=30 and 0<=inner_tol<=.03): raise ValueError('Ajustes inválidos')
    v,f,scale,fn,vn,edges,adj=geometry(vertices,triangles); q=v.copy(); goal=scale*margin; cap=scale*max_move; eps=scale*1e-6
    before,_=distances(p,v,f,fn,nearest)
    if before.min() < -scale*inner_tol: raise ValueError('Muestras penetran la jaula interna; corrige alineación o jaula manualmente')
    old=np.linalg.norm(v[edges[:,0]]-v[edges[:,1]],axis=1); offsets=np.zeros(len(v)); best=None; best_count=len(p)+1; history=[]
    for step in range(iterations+1):
        _,_,_,curfn,_,_,_=geometry(q,f)
        d,ids=distances(p,q,f,curfn,nearest)
        need=d+goal; missing=need>eps; count=int(missing.sum()); history.append(count)
        if count<best_count: best_count=count; best=q.copy()
        if not count: return q,{'accepted':True,'samples':len(p),'outside_before':int((before>eps).sum()),'clearance_failures_before':history[0],'clearance_failures_after':0,'iterations':step,'max_displacement_fraction':float(offsets.max()/scale),'history':history,'coverage_method':'nearest oriented triangle; sampled vertices, centroids and edge midpoints; not a containment proof'}
        if step==iterations: break
        hits=f[ids[missing]]; dots=np.einsum('ijk,ik->ij',vn[hits],curfn[ids[missing]])
        if np.any(dots<.12): raise ValueError('Región cóncava o normal inadecuada: ajusta manualmente')
        delta=np.zeros(len(v)); np.maximum.at(delta,hits.ravel(),(need[missing,None]/dots).ravel()*1.05)
        # small neighbor support avoids isolated spikes; only moves outward.
        spread=delta.copy()
        for i in np.flatnonzero(delta):
            for j in adj[i]: spread[j]=max(spread[j],delta[i]*.25)
        candidate=offsets+spread
        if candidate.max()>cap: raise ValueError('Ajuste excede desplazamiento máximo; revisa escala y forma')
        r=v+vn*candidate[:,None]; _,_,_,newfn,_,_,_=geometry(r,f)
        ratio=np.linalg.norm(r[edges[:,0]]-r[edges[:,1]],axis=1)/old
        if np.any(ratio>max_ratio) or np.any(ratio<1/max_ratio) or np.any(np.einsum('ij,ij->i',fn,newfn)<.3): raise ValueError('Ajuste genera deformación excesiva o inversión de caras')
        offsets=candidate;q=r
    raise ValueError(f'No converge: {best_count} muestras sin holgura (no se crea copia)')
