"""Conservative graph-based skin weight regularization; no Blender dependency."""
import math

ROOT={'root','humanoidrootpart'}

def refine(weights, edges, allowed, *, locked=(), iterations=5, strength=.35, max_change=.35, max_loss=.12):
    """max_change is total variation from original (half L1); no pose optimization."""
    n=len(weights); allowed=set(allowed)-{k for k in allowed if k.casefold() in ROOT}
    if not 1<=n<=100000 or not allowed or not isinstance(iterations,int) or not 1<=iterations<=20 or not 0<strength<=1 or not 0<=max_change<=1 or not 0<=max_loss<1:
        raise ValueError('Configuración de suavizado inválida')
    orig=[]
    for w in weights:
        if any(k not in allowed or not math.isfinite(v) or v<0 for k,v in w.items()): raise ValueError('Peso inválido o hueso no permitido')
        w={k:float(v) for k,v in w.items() if v>0}
        if not 1<=len(w)<=4 or abs(sum(w.values())-1)>1e-5: raise ValueError('Se requieren 1–4 pesos normalizados por vértice')
        orig.append(w)
    locked=set(locked)
    if any(not isinstance(i,int) or not 0<=i<n for i in locked):raise ValueError('Ancla inválida')
    pairs=set(); neighbors=[set() for _ in range(n)]
    for a,b in edges:
        if not 0<=a<n or not 0<=b<n or a==b:raise ValueError('Arista inválida')
        pairs.add((min(a,b),max(a,b)));neighbors[a].add(b);neighbors[b].add(a)
        if len(pairs)>400000:raise ValueError('Demasiadas aristas')
    pairs=sorted(pairs); neighbors=[sorted(x) for x in neighbors]
    permitted=[set(w).union(*(orig[j].keys() for j in neighbors[i])) for i,w in enumerate(orig)]
    def tv(a,b):return .5*sum(abs(a.get(k,0)-b.get(k,0)) for k in a.keys()|b.keys())
    def energy(ws):return sum(sum((ws[a].get(k,0)-ws[b].get(k,0))**2 for k in ws[a].keys()|ws[b].keys()) for a,b in pairs)/max(1,len(pairs))
    current=[dict(w) for w in orig]; baseline=score=energy(current); history=[score]
    for _ in range(iterations):
        proposal=[]
        for i,w in enumerate(current):
            if i in locked or not neighbors[i]:proposal.append(dict(w));continue
            mix={k:(1-strength)*v for k,v in w.items()}
            for j in neighbors[i]:
                for k,v in current[j].items():mix[k]=mix.get(k,0)+strength*v/len(neighbors[i])
            top=sorted(((k,v) for k,v in mix.items() if k in permitted[i] and v>1e-10),key=lambda p:(-p[1],p[0]))[:4]
            kept=sum(v for _,v in top)
            if kept<=0 or 1-kept/sum(mix.values())>max_loss+1e-9:proposal.append(dict(w));continue
            candidate={k:v/kept for k,v in top}
            if tv(candidate,orig[i])>max_change+1e-9:proposal.append(dict(w));continue
            proposal.append(candidate)
        after=energy(proposal)
        if after>=score-1e-12:break
        current=proposal;score=after;history.append(score)
    return current,{'vertices':n,'edges':len(pairs),'locked':len(locked),'changed':sum(tv(a,b)>1e-8 for a,b in zip(orig,current)), 'energy_before':baseline,'energy_after':score,'accepted_iterations':len(history)-1,'energy_history':history,'max_change':max(tv(a,b) for a,b in zip(orig,current)), 'max_influences':max(map(len,current)), 'pose_validated':False}
