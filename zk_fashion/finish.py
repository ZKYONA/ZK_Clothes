"""Pure NumPy UV finishing. Straight alpha RGBA, rows increasing with V.
Only base color is modified; effects imitate printing, thread and wear, not geometry.
"""
import math
import numpy as np

def islands(tri_uv, vertices):
    uv=np.asarray(tri_uv,float);v=np.asarray(vertices)
    if uv.ndim!=3 or uv.shape[1:]!=(3,2) or len(v)!=len(uv) or not np.isfinite(uv).all():raise ValueError('Triángulos UV inválidos')
    parent=list(range(len(uv)));edges={}
    def root(i):
        while i!=parent[i]:parent[i]=parent[parent[i]];i=parent[i]
        return i
    for i,t in enumerate(uv):
        for a,b in ((0,1),(1,2),(2,0)):
            ka=(int(v[i,a]),*np.round(t[a],6));kb=(int(v[i,b]),*np.round(t[b],6));key=tuple(sorted((ka,kb)))
            if key in edges:parent[root(i)]=root(edges[key])
            else:edges[key]=i
    return np.array([root(i) for i in range(len(uv))])

def island_mask(uv,shape):
    h,w=shape;out=np.zeros((h,w),bool)
    for t in np.asarray(uv,float):
        p=t*np.array([w,h]);x0=max(0,int(np.floor(p[:,0].min())));x1=min(w,int(np.ceil(p[:,0].max())));y0=max(0,int(np.floor(p[:,1].min())));y1=min(h,int(np.ceil(p[:,1].max())))
        if x1<=x0 or y1<=y0:continue
        a,b,c=p;den=(b[1]-c[1])*(a[0]-c[0])+(c[0]-b[0])*(a[1]-c[1])
        if abs(den)<1e-10:continue
        y,x=np.ogrid[y0:y1,x0:x1];x=x+.5;y=y+.5
        u=((b[1]-c[1])*(x-c[0])+(c[0]-b[0])*(y-c[1]))/den;v=((c[1]-a[1])*(x-c[0])+(a[0]-c[0])*(y-c[1]))/den
        out[y0:y1,x0:x1]|=(u>=-1e-7)&(v>=-1e-7)&(u+v<=1+1e-7)
    return out

def stamp(base,center,width,kind='PRINT',color=(1,1,1),opacity=1,angle=0,decal=None,mask=None,aspect_scale=1.):
    a=np.asarray(base);h,w=a.shape[:2];center=np.asarray(center,float);color=np.asarray(color,float)
    if a.ndim!=3 or a.shape[2]!=4 or not np.issubdtype(a.dtype,np.floating) or not np.isfinite(a).all():raise ValueError('Imagen RGBA flotante requerida')
    if center.shape!=(2,) or not np.isfinite(center).all() or np.any(center<0) or np.any(center>1):raise ValueError('Centro UV fuera de atlas')
    if color.shape!=(3,) or not np.isfinite(color).all() or np.any(color<0) or np.any(color>1) or not (0<width<=.8 and 0<=opacity<=1 and math.isfinite(angle)) or not (0.1<=aspect_scale<=10) or kind not in ('PRINT','THREAD','WEAR','PAINT'):raise ValueError('Ajuste inválido')
    if mask is not None and (mask.shape!=(h,w) or mask.dtype!=bool):raise ValueError('Máscara UV inválida')
    if decal is not None:
        decal=np.asarray(decal,float)
        if decal.ndim!=3 or decal.shape[2]!=4 or min(decal.shape[:2])<2 or not np.isfinite(decal).all() or decal.min()<0 or decal.max()>1:raise ValueError('Calcomanía RGBA inválida')
    aspect=decal.shape[0]/decal.shape[1] if decal is not None else 1.;sx=width*w;sy=sx*aspect*aspect_scale;cx,cy=center*np.array([w,h]);theta=math.radians(angle);cs,sn=math.cos(theta),math.sin(theta);r=math.hypot(sx,sy)/2+2
    x0=max(0,int(cx-r));x1=min(w,int(math.ceil(cx+r)));y0=max(0,int(cy-r));y1=min(h,int(math.ceil(cy+r)))
    yy,xx=np.mgrid[y0:y1,x0:x1];dx=xx+.5-cx;dy=yy+.5-cy;u=(dx*cs+dy*sn)/sx+.5;v=(-dx*sn+dy*cs)/sy+.5
    if decal is not None:
        # Bilinear interpolation of premultiplied RGB avoids dark transparent-edge halos.
        px=np.clip(u*(decal.shape[1]-1),0,decal.shape[1]-1);py=np.clip(v*(decal.shape[0]-1),0,decal.shape[0]-1);ix=px.astype(int);iy=py.astype(int);fx=px-ix;fy=py-iy;ix1=np.minimum(ix+1,decal.shape[1]-1);iy1=np.minimum(iy+1,decal.shape[0]-1)
        prem=np.concatenate([decal[:,:,:3]*decal[:,:,3:],decal[:,:,3:]],2);s=(prem[iy,ix]*(1-fx)[...,None]+prem[iy,ix1]*fx[...,None])*(1-fy)[...,None]+(prem[iy1,ix]*(1-fx)[...,None]+prem[iy1,ix1]*fx[...,None])*fy[...,None]
        weight=s[:,:,3]*((u>=0)&(u<=1)&(v>=0)&(v<=1));rgb=s[:,:,:3]/np.maximum(s[:,:,3:],1e-8)*color
    else:
        rad=np.sqrt((2*u-1)**2+(2*v-1)**2);weight=np.clip((1-rad)*4,0,1);rgb=np.broadcast_to(color,(*weight.shape,3)).copy()
    if kind=='THREAD':
        # Alternating diagonal thread sheen and fine stitch rows, baked in color only.
        wave=.80+.20*np.cos((xx*0.9+yy*.42)*math.pi);rgb=np.clip(rgb*wave[...,None]+.035*(1-wave[...,None]),0,1)
    if kind=='WEAR':
        grain=np.mod(np.sin(xx*12.9898+yy*78.233)*43758.5453,1);weight*=np.clip((grain-.22)*1.7,0,1);weight*=.55
    weight*=opacity
    if mask is not None:weight*=mask[y0:y1,x0:x1]
    out=a.copy();tile=out[y0:y1,x0:x1];tile[:,:,:3]=tile[:,:,:3]*(1-weight[...,None])+rgb*weight[...,None];return out,int(np.count_nonzero(np.max(np.abs(tile[:,:,:3]-a[y0:y1,x0:x1,:3]),axis=2)>1e-7))
