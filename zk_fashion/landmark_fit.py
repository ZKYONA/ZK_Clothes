"""Topology-independent deformation using paired 3D anatomical landmarks.
Pure NumPy. Gaussian RBF with affine tail; no automatic anatomical matching.
"""
import numpy as np


def _points(a, label):
    a=np.asarray(a,dtype=float)
    if a.ndim!=2 or a.shape[1]!=3 or not len(a) or not np.isfinite(a).all():
        raise ValueError(f'{label}: puntos inválidos')
    return a


def deform(points, source, target, max_ratio=2., coverage=.65):
    p,s,t=(_points(x,n) for x,n in [(points,'Prenda'),(source,'Origen'),(target,'Destino')])
    if s.shape!=t.shape or not 4<=len(s)<=64: raise ValueError('Se requieren 4–64 pares de marcadores')
    if not np.isfinite([max_ratio,coverage]).all() or max_ratio<=1 or not 0<coverage<=1: raise ValueError('Límites inválidos')
    center=s.mean(axis=0); scale=float(np.linalg.norm(np.ptp(s,axis=0)))
    if scale<1e-9: raise ValueError('Marcadores sin volumen')
    x=(s-center)/scale; y=(t-center)/scale
    d2=np.sum((x[:,None]-x[None,:])**2,axis=2)
    if np.any(d2[np.triu_indices(len(s),1)]<1e-10): raise ValueError('Marcadores origen duplicados')
    target_dist=np.sum((y[:,None]-y[None,:])**2,axis=2)
    if np.any(target_dist[np.triu_indices(len(s),1)]<1e-10): raise ValueError('Marcadores destino duplicados')
    a=np.column_stack((np.ones(len(x)),x))
    if np.linalg.matrix_rank(a,tol=1e-5)<4: raise ValueError('Distribuye marcadores en las tres dimensiones')
    width=float(np.median(np.sqrt(d2[np.triu_indices(len(s),1)])))
    k=np.exp(-d2/(width*width))
    system=np.block([[k,a],[a.T,np.zeros((4,4))]])
    cond=float(np.linalg.cond(system))
    if not np.isfinite(cond) or cond>1e9: raise ValueError('Marcadores mal condicionados')
    w=np.linalg.solve(system,np.vstack((y,np.zeros((4,3)))))
    error=float(np.max(np.linalg.norm(k@w[:-4]+a@w[-4:]-y,axis=1)))
    if error>1e-6: raise ValueError('Error de ajuste de marcadores')
    out=[]; min_sv=float('inf'); max_sv=0.; min_det=float('inf'); max_dist=0.
    # Validate local differential of mapping in chunks, including all garment vertices.
    samples=np.concatenate((p,s),axis=0)
    for start in range(0,len(samples),2048):
        v=(samples[start:start+2048]-center)/scale
        diff=v[:,None,:]-x[None,:,:]; dist=np.sum(diff*diff,axis=2)
        local=float(np.sqrt(dist.min(axis=1)).max());max_dist=max(max_dist,local)
        if local>coverage: raise ValueError('Prenda fuera de cobertura de los marcadores')
        kernel=np.exp(-dist/(width*width)); base=np.column_stack((np.ones(len(v)),v))
        mapped=(kernel@w[:-4]+base@w[-4:])*scale+center
        grad=-2*diff*kernel[:,:,None]/(width*width)
        jac=np.einsum('nki,kj->nji',grad,w[:-4])+w[-3:].T[None,:,:]
        det=np.linalg.det(jac); sv=np.linalg.svd(jac,compute_uv=False)
        min_sv=min(min_sv,float(sv.min()));max_sv=max(max_sv,float(sv.max()));min_det=min(min_det,float(det.min()))
        if min_det<=1e-6 or min_sv<1/max_ratio-1e-8 or max_sv>max_ratio+1e-8: raise ValueError('Deformación local excesiva o invertida')
        out.append(mapped)
    q=np.vstack(out)[:len(p)]
    if not np.isfinite(q).all(): raise ValueError('Resultado no finito')
    return q,{'landmarks':len(s),'condition':cond,'max_landmark_error':error*scale,'min_local_scale':min_sv,'max_local_scale':max_sv,'min_sampled_jacobian_det':min_det,'max_distance_fraction':max_dist,'collision_validated':False,'requires_review':True}
