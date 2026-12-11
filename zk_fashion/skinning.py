"""Sparse barycentric skin-weight transfer; independent of Blender."""
import math
import numpy as np

ROOT_NAMES={'root','humanoidrootpart'}

def barycentric(point, triangle):
    p=np.asarray(point,dtype=float); t=np.asarray(triangle,dtype=float)
    if p.shape!=(3,) or t.shape!=(3,3) or not np.isfinite(p).all() or not np.isfinite(t).all():
        raise ValueError('Coordenadas inválidas')
    a,b,c=t; u=b-a; v=c-a; w=p-a
    uu=float(u@u); vv=float(v@v); uv=float(u@v); d=uu*vv-uv*uv
    if uu<=0 or vv<=0 or d<=uu*vv*1e-12: raise ValueError('Triángulo degenerado')
    s=(vv*(w@u)-uv*(w@v))/d; r=(uu*(w@v)-uv*(w@u))/d
    weights=np.array([1-s-r,s,r]);
    if min(weights)<-1e-5 or max(weights)>1+1e-5: raise ValueError('Punto fuera del triángulo')
    weights=np.clip(weights,0,1); return weights/weights.sum()

def transfer_weights(source, triangles, source_weights, hits, allowed, max_distance, max_loss=.25):
    """hits: (triangle index, closest point, distance) for each garment vertex."""
    v=np.asarray(source,dtype=float); t=np.asarray(triangles,dtype=int)
    allowed=set(allowed)-{n for n in allowed if n.casefold() in ROOT_NAMES}
    if v.ndim!=2 or v.shape[1]!=3 or not len(v) or not np.isfinite(v).all(): raise ValueError('Referencia inválida')
    if t.ndim!=2 or t.shape[1]!=3 or not len(t) or t.min()<0 or t.max()>=len(v): raise ValueError('Índices inválidos')
    if len(source_weights)!=len(v) or not allowed or not hits or not math.isfinite(max_distance) or max_distance<=0 or not 0<=max_loss<1: raise ValueError('Configuración inválida')
    result=[]; losses=[]; distances=[]; cache={}
    for i,(idx,point,dist) in enumerate(hits):
        if idx is None or not 0<=idx<len(t) or not math.isfinite(dist) or not 0<=dist<=max_distance*(1+1e-7): raise ValueError(f'Vértice {i}: fuera de radio')
        ids=t[idx]; coeff=barycentric(point,v[ids]); combined={}
        for j,c in zip(ids,coeff):
            if c<=1e-10: continue
            if j not in cache:
                w=source_weights[j]
                if any(not math.isfinite(x) or x<0 for x in w.values()): raise ValueError(f'Peso origen inválido {j}')
                total=sum(w.values())
                if total<=1e-10: raise ValueError(f'Vértice origen {j} sin pesos de hueso')
                cache[j]={k:x/total for k,x in w.items() if x>0}
            for k,x in cache[j].items(): combined[k]=combined.get(k,0)+float(c)*x
        candidates=sorted(((k,x) for k,x in combined.items() if k in allowed and x>1e-8),key=lambda item:(-item[1],item[0]))[:4]
        kept=sum(x for _,x in candidates); total=sum(combined.values()); loss=max(0.,1-kept/total) if total>0 else 1.
        if kept<=1e-10 or loss>max_loss+1e-9: raise ValueError(f'Vértice {i}: pérdida de influencia {loss:.1%}, supera {max_loss:.1%}')
        result.append({k:x/kept for k,x in candidates}); losses.append(loss); distances.append(float(dist))
    return result,{'vertices':len(result),'max_influences':max(map(len,result)),'max_loss':max(losses),'mean_loss':sum(losses)/len(losses),'max_distance':max(distances),'max_normalization_error':max(abs(sum(w.values())-1) for w in result),'bones_used':sorted({k for w in result for k in w})}
