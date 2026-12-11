"""Bounded local relaxation, with before/after validation. No topology edits."""
import numpy as np
from .intersections import scan

KEY='same_shell_transverse'

def relax(vertices, faces, max_move=0.015, limit=100000):
    v=np.asarray(vertices,dtype=float); f=np.asarray(faces)
    if not 0 < max_move <= .03: raise ValueError('Maximum displacement must be in (0, 0.03]')
    if len(f)>30000: raise ValueError('Triangle limit: 30,000')
    before=scan(v,f,limit=limit)
    report=dict(before=before,after=before,accepted=False,attempts=[],max_displacement_fraction=0.,reason='')
    if not before['complete_within_scope'] or before['degenerate_skipped']:
        report['reason']='incomplete_or_degenerate_input';return v.copy(),report
    marked=before['marked_triangles'][KEY]
    if not marked:
        report['reason']='no_same_shell_transverse';return v.copy(),report
    scale=float(np.ptp(v,axis=0).max()); origin=v.min(0); x=(v-origin)/scale
    _,ids=np.unique(np.rint(x/1e-7).astype(np.int64),axis=0,return_inverse=True)
    ids=ids.reshape(-1); n=int(ids.max())+1
    centers=np.zeros((n,3));np.add.at(centers,ids,x);centers/=np.bincount(ids)[:,None]
    w=ids[f];edges=np.sort(np.concatenate([w[:,[0,1]],w[:,[1,2]],w[:,[2,0]]]),axis=1)
    edges=edges[edges[:,0]!=edges[:,1]];edges,counts=np.unique(edges,axis=0,return_counts=True)
    # Freeze open borders and non-manifold junctions.
    fixed=np.unique(edges[counts!=2]);sums=np.zeros_like(centers);deg=np.zeros(n)
    for a,b in ((edges[:,0],edges[:,1]),(edges[:,1],edges[:,0])):
        np.add.at(sums,a,centers[b]);np.add.at(deg,a,1)
    delta=sums/np.maximum(deg,1)[:,None]-centers
    mask=np.zeros(n,bool);mask[np.unique(w[marked])]=True;mask[fixed]=False;mask[deg==0]=False
    delta[~mask]=0
    norm=np.linalg.norm(delta,axis=1);delta*=np.minimum(1,max_move/np.maximum(norm,1e-30))[:,None]
    if not np.any(np.linalg.norm(delta,axis=1)>1e-12):
        report['reason']='no_movable_vertices';return v.copy(),report
    normals=np.cross(x[f[:,1]]-x[f[:,0]],x[f[:,2]]-x[f[:,0]])
    areas=np.linalg.norm(normals,axis=1);best=v.copy();best_score=before['classified_counts'][KEY]
    for factor in (.25,.5,1.):
        # Preserve duplicate-position seam offsets and validate float32 output (Blender storage).
        candidate=(v+delta[ids]*factor*scale).astype(np.float32).astype(float)
        y=(candidate-origin)/scale
        new_normals=np.cross(y[f[:,1]]-y[f[:,0]],y[f[:,2]]-y[f[:,0]])
        new_areas=np.linalg.norm(new_normals,axis=1)
        disp=float(np.linalg.norm(candidate-v,axis=1).max()/scale)
        row=dict(factor=factor,displacement_fraction=disp,accepted=False)
        if disp>max_move+1e-6 or np.any(new_areas<areas*.25) or np.any((normals*new_normals).sum(1)<=0):
            row['reason']='distortion_guard';report['attempts'].append(row);continue
        after=scan(candidate,f,limit=limit);row['counts']=after['classified_counts']
        ok=after['complete_within_scope'] and not after['degenerate_skipped'] and after['components']==before['components'] and all(after['classified_counts'][k]<=n for k,n in before['classified_counts'].items()) and after['classified_counts'][KEY]<best_score
        if ok:
            best=candidate;best_score=after['classified_counts'][KEY];report.update(after=after,accepted=True,max_displacement_fraction=disp,reason='reduced_detected_crossings');row['accepted']=True
        else:row['reason']='no_verified_improvement'
        report['attempts'].append(row)
    if not report['accepted']:report['reason']='no_verified_improvement'
    return best,report
