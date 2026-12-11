"""Sampled containment using oriented solid angles, not nearest-normal sign.
Closed, consistently oriented components only. Not a continuous collision proof.
"""
import numpy as np
from .caging import geometry, sample_garment

MAX_PAIRS=40_000_000

def components(v,f):
    v=np.asarray(v,float); f=np.asarray(f)
    if v.ndim!=2 or v.shape[1]!=3 or len(v)<4 or not np.isfinite(v).all(): raise ValueError('Superficie inválida')
    if f.ndim!=2 or f.shape[1]!=3 or len(f)<4 or not np.issubdtype(f.dtype,np.integer) or f.min()<0 or f.max()>=len(v): raise ValueError('Índices inválidos')
    parent=list(range(len(v)))
    def root(a):
        while parent[a]!=a:
            parent[a]=parent[parent[a]];a=parent[a]
        return a
    for a,b,c in f:
        a=root(a);parent[root(b)]=a;parent[root(c)]=a
    groups={}
    for i,face in enumerate(f):groups.setdefault(root(face[0]),[]).append(i)
    if len(np.unique(f))!=len(v): raise ValueError('Vértices sueltos en superficie')
    if len(groups)>64: raise ValueError('Máximo 64 componentes cerrados')
    result=[]
    for rows in groups.values():
        ids,inv=np.unique(f[rows],return_inverse=True); vv=v[ids];ff=inv.reshape(-1,3)
        geometry(vv,ff);result.append((vv,ff))
    return result

def winding(points,tri):
    # Normalize offsets before dot/cross to avoid overflow; points on surface
    # must be removed by the caller using the nearest-distance tolerance.
    out=np.empty(len(points)); step=max(1,min(128,100000//len(tri)))
    for i in range(0,len(points),step):
        x=tri[None,:,:,:]-points[i:i+step,None,None,:]
        norm=np.linalg.norm(x,axis=-1)
        x=x/np.maximum(norm[...,None],1e-300)
        a,b,c=x[:,:,0],x[:,:,1],x[:,:,2]
        num=np.einsum('...i,...i->...',a,np.cross(b,c))
        den=1+np.einsum('...i,...i->...',a,b)+np.einsum('...i,...i->...',b,c)+np.einsum('...i,...i->...',c,a)
        out[i:i+step]=np.sum(2*np.arctan2(num,den),axis=1)/(4*np.pi)
    return out

def classify(points,v,f,nearest,tolerance=1e-5,require_single=False):
    p=np.asarray(points,float)
    if p.ndim!=2 or p.shape[1]!=3 or not len(p) or not np.isfinite(p).all(): raise ValueError('Muestras inválidas')
    if not np.isfinite(tolerance) or not 0<tolerance<=.1: raise ValueError('Tolerancia relativa inválida')
    parts=components(v,f)
    if require_single and len(parts)!=1: raise ValueError('La jaula debe ser una sola pieza cerrada')
    if len(p)*len(f)>MAX_PAIRS: raise ValueError('Auditoría excede presupuesto; reduce densidad de referencia o prenda')
    scale=float(np.linalg.norm(np.ptp(np.asarray(v,float),axis=0)));eps=scale*tolerance
    inside=np.zeros(len(p),bool);border=inside.copy();ambiguous=inside.copy()
    for vv,ff in parts:
        loc,ids=nearest(vv,ff,p);loc=np.asarray(loc,float);ids=np.asarray(ids)
        if loc.shape!=p.shape or not np.isfinite(loc).all() or ids.shape!=(len(p),) or not np.issubdtype(ids.dtype,np.integer) or ids.min()<0 or ids.max()>=len(ff):raise ValueError('Superficie cercana inválida')
        near=np.linalg.norm(p-loc,axis=1)<=eps; border|=near
        ids2=np.flatnonzero(~near); w=winding(p[ids2],vv[ff]);good=np.abs(w-1)<1e-4;out=np.abs(w)<1e-4
        inside[ids2[good]]=True;ambiguous[ids2[~(good|out)]]=True
    # Union of closed body components: a point inside any component is inside.
    status=np.full(len(p),'outside',dtype='<U10');status[border]='boundary';status[ambiguous]='ambiguous';status[inside]='inside'
    return status,len(parts),eps

def audit(vertices,triangles,references,nearest,tolerance=1e-5):
    if not references or not set(references)<= {'body','inner','outer'}: raise ValueError('Selecciona cuerpo y/o jaulas')
    p=sample_garment(vertices,triangles);nv=len(vertices);nf=len(triangles);results={}
    for name,(v,f) in references.items():
        state,n,eps=classify(p,v,f,nearest,tolerance,require_single=name!='body')
        expected='inside' if name=='outer' else 'outside'
        bad=np.flatnonzero(state!=expected);face_ids=np.unique((bad[bad>=nv]-nv)%nf)
        results[name]={'expected':expected,'components':n,'tolerance_world':eps,'counts':{k:int((state==k).sum()) for k in ('inside','outside','boundary','ambiguous')},'failed_samples':int(len(bad)),'failed_vertex_indices':bad[bad<nv].tolist(),'failed_triangle_indices':face_ids.tolist(),'within_sampled_clearance':not len(bad)}
    return {'samples':len(p),'vertex_samples':nv,'triangle_samples':4*nf,'references':results,'within_sampled_clearance':all(x['within_sampled_clearance'] for x in results.values()),'scope':'Sampled points only; closed oriented references; no continuous triangle collision or marketplace certification'}
