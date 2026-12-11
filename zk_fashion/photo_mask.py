"""Conservative background removal for isolated flat-lay photos.
No external libraries or semantic AI. Pixel rows may run either direction.
"""
from collections import deque
from math import isfinite, sqrt
from statistics import median


def separate(w,h,rgba,tolerance=.16):
    """Find border-connected pixels similar to the median border RGB.
    Interior pixels of the same color remain foreground unless connected to
    the border. The user must review the mask; shadows may be retained.
    RGB values are linear [0,1] in Blender's normal image workflow.
    """
    if not (8<=w<=512 and 8<=h<=512 and len(rgba)==4*w*h and isfinite(tolerance) and .02<=tolerance<=.45):
        raise ValueError('Dimensiones o tolerancia de fondo inválidas.')
    if any(not isfinite(v) or not 0<=v<=1 for v in rgba):raise ValueError('Se requiere imagen RGBA normalizada, no HDR.')
    border=list(range(w))+list(range((h-1)*w,h*w))+[y*w+x for y in range(1,h-1) for x in (0,w-1)]
    if sum(rgba[4*i+3]>.98 for i in border)<.99*len(border):raise ValueError('Fondo transparente: usa el modo PNG transparente.')
    rgb=tuple(median(rgba[4*i+c] for i in border) for c in range(3))
    dist=lambda i:sum((rgba[4*i+c]-rgb[c])**2 for c in range(3))
    d=sorted(sqrt(dist(i)) for i in border)
    if d[-1]>tolerance:raise ValueError('Borde no uniforme o prenda recortada. Usa fondo liso y margen, o ajusta tolerancia.')
    cap=tolerance*tolerance
    bg=bytearray(w*h);q=deque(border)
    for i in border:bg[i]=1
    while q:
        i=q.popleft();x=i%w;y=i//w
        for j,ok in ((i-1,x>0),(i+1,x<w-1),(i-w,y>0),(i+w,y<h-1)):
            if ok and not bg[j] and (rgba[4*j+3]<.02 or dist(j)<=cap):bg[j]=1;q.append(j)
    mask=[not v for v in bg];n=sum(mask)
    if n<24 or n>.90*w*h:raise ValueError('No se encontró una prenda aislada fiable; revisa contraste y tolerancia.')
    return mask,{'method':'border_connected_rgb','background_linear_rgb':rgb,'border_max_distance':d[-1],'tolerance':tolerance,'foreground_pixels':n,'foreground_fraction':n/(w*h),'requires_review':True,'semantic_segmentation':False}
