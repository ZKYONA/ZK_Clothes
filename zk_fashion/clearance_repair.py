"""Bounded static cloth clearance repair. Sampled only, not a collision proof."""
import numpy as np
from .clearance import classify, components
from .caging import sample_garment
from .fit import edge_guard
from .intersections import scan


def states(p, f, refs, nearest, tolerance):
    samples=sample_garment(p,f)
    return {k:classify(samples,v,t,nearest,tolerance,require_single=k!='body')[0] != ('inside' if k=='outer' else 'outside') for k,(v,t) in refs.items()}


def normals(p,f):
    t=p[f]; n=np.cross(t[:,1]-t[:,0],t[:,2]-t[:,0]); a=np.linalg.norm(n,axis=1)
    return n,a


def validate_change(p,q,f,refs,nearest,tolerance,max_move,max_ratio,limit=100000):
    """Validate both candidate and actual stored copy with identical criteria."""
    p=np.asarray(p,float);q=np.asarray(q,float);f=np.asarray(f)
    sample_garment(p,f);sample_garment(q,f)
    if q.shape!=p.shape:raise ValueError('Topología no correspondiente')
    scale=float(np.linalg.norm(np.ptp(refs['body'][0],axis=0)))
    displacement=float(np.linalg.norm(q-p,axis=1).max()/scale)
    old=states(p,f,refs,nearest,tolerance);new=states(q,f,refs,nearest,tolerance)
    counts=lambda x:{k:int(v.sum()) for k,v in x.items()}
    report={'before':counts(old),'after':counts(new),'max_displacement_fraction':displacement,'accepted':False}
    if displacement>max_move+1e-9:return dict(report,reason='displacement_limit')
    edges=np.unique(np.sort(np.concatenate([f[:,[0,1]],f[:,[1,2]],f[:,[2,0]]]),axis=1),axis=0)
    guard=edge_guard(p,q,edges,max_ratio);report['edge_guard']=guard
    n,a=normals(p,f);m,b=normals(q,f)
    if not guard['accepted'] or np.any(a<=1e-12*scale**2) or np.any(b<a*.3) or np.any(np.sum(n*m,axis=1)<=0):return dict(report,reason='distortion_guard')
    if any(np.any(new[k]&~old[k]) for k in old):return dict(report,reason='new_failed_samples')
    if report['after']['body']>=report['before']['body']:return dict(report,reason='no_body_improvement')
    s=scan(p,f,limit=limit);t=scan(q,f,limit=limit)
    report['contacts_before']=s['classified_counts'];report['contacts_after']=t['classified_counts']
    if not(s['complete_within_scope'] and t['complete_within_scope']) or s['degenerate_skipped'] or t['degenerate_skipped'] or t['components']!=s['components'] or any(t['classified_counts'][k]>v for k,v in s['classified_counts'].items()):return dict(report,reason='contact_guard')
    return dict(report,accepted=True,reason='fewer_body_alerts',scope='Static sampled clearance; no continuous collision or Marketplace certification')


def repair(vertices,triangles,refs,nearest,tolerance=1e-5,max_move=.03,max_ratio=1.5,limit=100000):
    if 'body' not in refs or not set(refs)<= {'body','inner','outer'}:raise ValueError('Cuerpo cerrado obligatorio; jaulas opcionales')
    if not(0<max_move<=.1 and 1<max_ratio<=3):raise ValueError('Límites inválidos')
    p=np.asarray(vertices,float);f=np.asarray(triangles);samples=sample_garment(p,f)
    if len(f)>15000:raise ValueError('Máximo 15.000 triángulos')
    v,bf=refs['body'];parts=components(v,bf);scale=float(np.linalg.norm(np.ptp(v,axis=0)))
    base=states(p,f,refs,nearest,tolerance);counts={k:int(x.sum()) for k,x in base.items()}
    result={'accepted':False,'before':counts,'after':counts.copy(),'attempts':[],'reason':'no_body_alerts','max_displacement_fraction':0.}
    if not counts['body']:return p.copy(),result
    # Collect local displacements for failed vertex and face samples. Each body
    # component is treated separately; union membership is rechecked on candidates.
    bad=np.flatnonzero(base['body']);x=samples[bad];d=np.zeros_like(x);hits=np.zeros(len(x))
    for vv,ff in parts:
        status,_,_=classify(x,vv,ff,nearest,tolerance)
        active=np.flatnonzero(np.isin(status,['inside','boundary']))
        if not len(active):continue
        loc,ids=nearest(vv,ff,x[active]);loc=np.asarray(loc,float);ids=np.asarray(ids,int)
        n,a=normals(vv,ff);unit=n/a[:,None]
        delta=loc-x[active]+unit[ids]*scale*max(tolerance*4,1e-5)
        d[active]+=delta;hits[active]+=1
    d/=np.maximum(hits,1)[:,None]
    total=np.zeros_like(p);weights=np.zeros(len(p));nv=len(p);nf=len(f)
    # sample ordering follows caging.sample_garment
    for idx,delta,h in zip(bad,d,hits):
        if h==0:continue
        if idx<nv:ids=[idx]
        else:
            kind,face=divmod(int(idx)-nv,nf);t=f[face];ids=t if kind==0 else t[[kind-1,kind%3]]
        np.add.at(total,ids,delta);np.add.at(weights,ids,1.)
    # Preserve exact duplicate positions (e.g. split UV seams) by shared displacement.
    _,group=np.unique(p,axis=0,return_inverse=True);group=group.reshape(-1)
    sums=np.zeros((int(group.max())+1,3));w=np.zeros(len(sums));np.add.at(sums,group,total);np.add.at(w,group,weights)
    delta=(sums/np.maximum(w,1)[:,None])[group]
    mag=np.linalg.norm(delta,axis=1);delta*=np.minimum(1,scale*max_move/np.maximum(mag,1e-30))[:,None]
    best=p.copy();result['reason']='no_verified_improvement'
    for factor in (.25,.5,1.,1.5,2.):
        move=delta*factor;mag=np.linalg.norm(move,axis=1);move*=np.minimum(1,scale*max_move/np.maximum(mag,1e-30))[:,None]
        q=p+move;r=validate_change(p,q,f,refs,nearest,tolerance,max_move,max_ratio,limit)
        result['attempts'].append(dict(r,factor=factor))
        if r['accepted'] and r['after']['body']<result['after']['body']:
            best=q;result.update({k:v for k,v in r.items()})
        if result['after']['body']==0:break
    return best,result
