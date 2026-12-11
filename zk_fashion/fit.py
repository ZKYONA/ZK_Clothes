"""Reference-body surface transfer; pure NumPy, no Blender dependency."""
import numpy as np

def frames(vertices, triangles):
    v=np.asarray(vertices,dtype=float); t=np.asarray(triangles,dtype=int)
    if v.ndim!=2 or v.shape[1]!=3 or not np.isfinite(v).all() or not len(v): raise ValueError('Coordenadas inválidas')
    if t.ndim!=2 or t.shape[1]!=3 or not len(t) or t.min()<0 or t.max()>=len(v): raise ValueError('Triángulos inválidos')
    a,b,c=v[t].transpose(1,0,2); x=b-a; y=c-a
    n=np.cross(x,y); area=np.linalg.norm(n,axis=1)
    scale=max(float(np.ptp(v,axis=0).max()),1e-12)
    if np.any(area<=scale**2*1e-10): raise ValueError('Triángulo de referencia degenerado')
    return a,np.stack((x,y,n/area[:,None]),axis=2),area

def transfer(points, source, target, triangles, nearest_indices, normal_scale=False):
    p=np.asarray(points,dtype=float); ids=np.asarray(nearest_indices,dtype=int)
    if p.ndim!=2 or p.shape[1]!=3 or not len(p) or not np.isfinite(p).all(): raise ValueError('Prenda inválida')
    if np.shape(source)!=np.shape(target): raise ValueError('Referencias no correspondientes')
    a,f,ar=frames(source,triangles); b,g,br=frames(target,triangles)
    if ids.shape!=(len(p),) or ids.min()<0 or ids.max()>=len(a): raise ValueError('Correspondencias incompletas')
    # Solve normalized tangent frame; third coefficient is signed normal offset.
    coeff=np.linalg.solve(f[ids],(p-a[ids])[...,None])[...,0]
    if normal_scale: coeff[:,2]*=np.sqrt(br[ids]/ar[ids])
    out=b[ids]+np.einsum('nij,nj->ni',g[ids],coeff)
    if not np.isfinite(out).all(): raise ValueError('Resultado no finito')
    return out

def edge_guard(before,after,edges,max_ratio=2.0):
    p=np.asarray(before,dtype=float); q=np.asarray(after,dtype=float); e=np.asarray(edges,dtype=int)
    if p.shape!=q.shape or p.ndim!=2 or p.shape[1]!=3 or not np.isfinite(p).all() or not np.isfinite(q).all(): raise ValueError('Geometría inválida')
    if e.ndim!=2 or e.shape[1]!=2 or not len(e) or e.min()<0 or e.max()>=len(p) or max_ratio<1: raise ValueError('Aristas o límite inválidos')
    old=np.linalg.norm(p[e[:,0]]-p[e[:,1]],axis=1); new=np.linalg.norm(q[e[:,0]]-q[e[:,1]],axis=1)
    eps=max(float(np.ptp(p,axis=0).max()),1e-12)*1e-8
    good=old>eps; zero=int(np.sum(~good)); collapsed=int(np.sum(good & (new<=eps)))
    ratio=new[good]/old[good]; bad=int(np.sum((ratio>max_ratio)|(ratio<1/max_ratio)))
    opened=int(np.sum((~good)&(new>eps)))
    return {'accepted':bool(len(ratio) and not (bad or collapsed or opened)), 'edges':len(e),'zero_before':zero,'zero_opened':opened,'collapsed':collapsed,'outside_limit':bad,'min_ratio':float(ratio.min()) if len(ratio) else None,'max_ratio':float(ratio.max()) if len(ratio) else None,'limit':float(max_ratio)}
