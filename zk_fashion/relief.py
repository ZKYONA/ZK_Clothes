"""Local, tangent-space normal and roughness finishing. Rows increase with UV V.
Height is in texel units, not physical displacement. No alpha/metal/AO changes.
"""
import numpy as np
from .finish import stamp

def relief(normal,orm,center,width,kind='THREAD',opacity=1,angle=0,decal=None,mask=None,aspect_scale=1,strength=.8):
    n=np.asarray(normal);r=np.asarray(orm)
    if n.ndim!=3 or n.shape[-1]!=4 or n.shape!=r.shape or min(n.shape[:2])<3 or max(n.shape[:2])>2048:raise ValueError('Normal y ORM RGBA deben tener igual resolución (3–2048).')
    if any(not np.issubdtype(a.dtype,np.floating) or not np.isfinite(a).all() or a.min()<0 or a.max()>1 for a in (n,r)):raise ValueError('Mapas lineales inválidos.')
    if kind not in ('THREAD','WEAR') or not np.isfinite(strength) or not 0<=strength<=2:raise ValueError('Relieve inválido.')
    h,w=n.shape[:2]
    # Same geometric envelope as the color brush; wear relief is intentionally smoother. Unmodified source is never overwritten.
    blank=np.zeros_like(n)
    coverage,_=stamp(blank,center,width,'PRINT' if kind=='THREAD' else 'PAINT',(1,1,1),opacity,angle,decal if kind=='THREAD' else None,mask,aspect_scale)
    a=coverage[:,:,0]
    no=n.copy();ro=r.copy()
    if strength==0 or not np.any(a>0):return no,ro,0
    yy,xx=np.mgrid[:h,:w];theta=np.deg2rad(angle);u=xx*np.cos(theta)+yy*np.sin(theta);v=-xx*np.sin(theta)+yy*np.cos(theta)
    if kind=='THREAD':
        # Rounded parallel stitches with short crosswise segmentation.
        weave=(.5+.5*np.cos(2*np.pi*(u/5+v/12)))**2*(.75+.25*np.cos(2*np.pi*v/11))
        height=strength*a*(.4+.85*weave);rough=.52
    else:
        fibers=(.5+.5*np.sin(2*np.pi*u/7+np.sin(v*.23)))**3
        height=-strength*a*(.2+.45*fibers);rough=.86
    dy,dx=np.gradient(height)
    active=a>1e-7
    q=n[active,:3]*2-1;z=np.maximum(q[:,2],.08)
    slope=q[:,:2]/z[:,None]-np.stack([dx[active],dy[active]],axis=1)
    v3=np.column_stack([slope,np.ones(len(slope))]);v3/=np.linalg.norm(v3,axis=1,keepdims=True)
    no[active,:3]=v3*.5+.5
    blend=np.minimum(1,strength*.65)*a[active];ro[active,1]=r[active,1]*(1-blend)+rough*blend
    return no,ro,int(active.sum())
