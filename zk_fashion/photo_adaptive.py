"""Isolated garment segmentation on a smooth, approximately planar RGB background.
No semantic AI. Coordinates use pixel centers, as supplied by Blender.
"""
from collections import deque
from math import isfinite, sqrt


def separate_adaptive(w,h,rgba,tolerance=.12):
    if not (8<=w<=512 and 8<=h<=512 and len(rgba)==4*w*h and isfinite(tolerance) and .02<=tolerance<=.45):
        raise ValueError('Dimensiones o tolerancia de fondo inválidas.')
    if any(not isfinite(v) or not 0<=v<=1 for v in rgba):
        raise ValueError('Se requiere imagen RGBA normalizada, no HDR.')
    border=list(range(w))+list(range((h-1)*w,h*w))+[y*w+x for y in range(1,h-1) for x in (0,w-1)]
    if any(rgba[4*i+3]<.98 for i in border):
        raise ValueError('Usa modo PNG transparente para fondo con alfa.')
    xs=[2*x/(w-1)-1 for x in range(w)];ys=[2*y/(h-1)-1 for y in range(h)]
    # Border sampling is exactly symmetric: constant, x and y columns are orthogonal.
    coords=[(xs[i%w],ys[i//w]) for i in border]
    dx=sum(x*x for x,y in coords);dy=sum(y*y for x,y in coords)
    coeff=[]
    for c in range(3):
        z=[rgba[4*i+c] for i in border]
        coeff.append((sum(z)/len(z),sum(a*x for a,(x,y) in zip(z,coords))/dx,sum(a*y for a,(x,y) in zip(z,coords))/dy))
    def dist(i):
        x=xs[i%w];y=ys[i//w]
        return sum((rgba[4*i+c]-max(0,min(1,a+b*x+d*y)))**2 for c,(a,b,d) in enumerate(coeff))
    cap=tolerance*tolerance
    max_border=max(dist(i) for i in border)
    if max_border>cap*.81:
        raise ValueError('Borde incompatible con un fondo de gradiente suave. Revisa margen, contraste o tolerancia.')
    bg=bytearray(w*h);q=deque(border)
    for i in border:bg[i]=1
    while q:
        i=q.popleft();x=i%w;y=i//w
        for j,ok in ((i-1,x>0),(i+1,x<w-1),(i-w,y>0),(i+w,y<h-1)):
            if ok and not bg[j] and (rgba[4*j+3]<.02 or dist(j)<=cap):
                bg[j]=1;q.append(j)
    mask=[not v for v in bg];n=sum(mask)
    if n<24 or n>.90*w*h:
        raise ValueError('No se encontró una prenda aislada fiable; revisa contraste.')
    return mask,{'method':'border_connected_rgb_planar','background_coefficients':coeff,'border_max_distance':sqrt(max_border),'tolerance':tolerance,'foreground_pixels':n,'foreground_fraction':n/(w*h),'requires_review':True,'semantic_segmentation':False}
