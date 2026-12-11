"""Host-independent panel geometry for the native Blender cloth solver."""
import math

def skirt_panels(waist=1.35, hem=2.2, length=1.1, depth=.48, nx=24, ny=20, height=2.0):
    if not all(math.isfinite(x) and x>0 for x in (waist,hem,length,depth,height)) or not (4<=nx<=80 and 4<=ny<=80):
        raise ValueError('Dimensiones fuera de rango')
    v=[]; f=[]; sew=[]; pins=[]; uv=[]
    count=(nx+1)*(ny+1)
    for side in range(2):
        sign=1 if side==0 else -1
        for j in range(ny+1):
            t=j/ny; width=waist+(hem-waist)*t
            for i in range(nx+1):
                u=i/nx; x=(u-.5)*width
                # Slight curvature of the initial placement, not a simulated fold.
                y=sign*(depth+.025*math.sin(math.pi*u))
                v.append((x,y,height-length*t)); uv.append((.04+side*.5+.42*u,.05+.9*(1-t)))
                if j==0 and nx*.25<=i<=nx*.75:pins.append(len(v)-1)
        for j in range(ny):
            for i in range(nx):
                a=side*count+j*(nx+1)+i; q=(a,a+1,a+nx+2,a+nx+1)
                f.append(q if side==0 else q[::-1])
    for j in range(ny+1):
        for i in (0,nx):
            a=j*(nx+1)+i;sew.append((a,a+count))
    return v,sew,f,pins,uv
