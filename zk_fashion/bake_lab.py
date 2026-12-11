"""Independent UV preflight: sampled pixel centres, strict triangle interiors.
Not an exact overlap or cage/coverage proof. Requires NumPy (bundled with Blender).
"""
import numpy as np


def uv_report(tris, size=256):
    a=np.asarray(tris,dtype=np.float64)
    if a.ndim!=3 or a.shape[1:]!=(3,2) or not len(a) or len(a)>200000: raise ValueError('Triángulos UV vacíos o inválidos.')
    if not np.isfinite(a).all(): raise ValueError('UV no finitas.')
    if not 16<=size<=1024: raise ValueError('Resolución de auditoría inválida.')
    d=a[:,1]-a[:,0];e=a[:,2]-a[:,0];det=d[:,0]*e[:,1]-d[:,1]*e[:,0]
    outside=int(np.sum(np.any((a < -1e-7)|(a > 1+1e-7),axis=(1,2))))
    deg=int(np.sum(np.abs(det)<1e-12)); hits=np.zeros((size,size),np.uint32)
    if not outside and not deg:
        for t,p,q,k in zip(a,d,e,det):
            lo=np.maximum(0,np.ceil(t.min(axis=0)*size-.5).astype(int));hi=np.minimum(size-1,np.floor(t.max(axis=0)*size-.5).astype(int))
            if np.any(hi<lo):continue
            x=(np.arange(lo[0],hi[0]+1)+.5)/size-t[0,0];y=(np.arange(lo[1],hi[1]+1)+.5)/size-t[0,1];x,y=np.meshgrid(x,y)
            b=(x*q[1]-y*q[0])/k;c=(p[0]*y-p[1]*x)/k
            mask=(b>1e-9)&(c>1e-9)&(1-b-c>1e-9)
            hits[lo[1]:hi[1]+1,lo[0]:hi[0]+1]+=mask
    return {'triangles':len(a),'outside':outside,'degenerate':deg,'overlap_pixels':int((hits>1).sum()),'covered_pixels_strict':int((hits>0).sum()),'sample_resolution':size,'exact_overlap_test':False}
