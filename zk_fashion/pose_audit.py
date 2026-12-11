"""Topology-preserving pose strain diagnostics, independent of Blender."""
import numpy as np


def audit_pose(rest, posed, edges, triangles, *, stretch=1.5, compression=.5, area_min=.25, area_max=2.5):
    r=np.asarray(rest,dtype=float); p=np.asarray(posed,dtype=float)
    if r.ndim!=2 or r.shape[1]!=3 or p.shape!=r.shape or not 3<=len(r)<=100000 or not np.isfinite(r).all() or not np.isfinite(p).all():
        raise ValueError('Coordenadas o correspondencia inválidas')
    if not np.isfinite([stretch,compression,area_min,area_max]).all() or not (0<compression<1<stretch and 0<area_min<1<area_max):
        raise ValueError('Umbrales inválidos')
    def indices(x,n):
        a=np.asarray(x)
        if a.ndim!=2 or a.shape[1]!=n or not 0<len(a)<=300000 or a.dtype.kind not in 'iu' or a.min()<0 or a.max()>=len(r) or np.any(np.diff(np.sort(a,axis=1),axis=1)==0):
            raise ValueError('Índices inválidos')
        return a
    e=indices(edges,2); t=indices(triangles,3)
    diagonal=float(np.linalg.norm(np.ptp(r,axis=0)))
    if not np.isfinite(diagonal) or diagonal<=0:raise ValueError('Referencia sin dimensiones')
    def lengths(v):return np.linalg.norm(v[e[:,1]]-v[e[:,0]],axis=1)
    def areas(v):return .5*np.linalg.norm(np.cross(v[t[:,1]]-v[t[:,0]],v[t[:,2]]-v[t[:,0]]),axis=1)
    le,la=lengths(r),areas(r)
    if np.any(le<=diagonal*1e-9) or np.any(la<=diagonal**2*1e-12):raise ValueError('Referencia con aristas o triángulos degenerados')
    er,ar=lengths(p)/le,areas(p)/la
    if not np.isfinite(er).all() or not np.isfinite(ar).all():raise ValueError('Resultado numérico inválido')
    flags={'stretched_edges':np.flatnonzero(er>stretch),'compressed_edges':np.flatnonzero(er<compression),'expanded_triangles':np.flatnonzero(ar>area_max),'compressed_triangles':np.flatnonzero(ar<area_min)}
    bad_e=np.union1d(flags['stretched_edges'],flags['compressed_edges']);bad_t=np.union1d(flags['expanded_triangles'],flags['compressed_triangles'])
    verts=np.union1d(e[bad_e].ravel(),t[bad_t].ravel())
    return {'vertices':len(r),'edges':len(e),'triangles':len(t),'thresholds':{'stretch':stretch,'compression':compression,'area_min':area_min,'area_max':area_max},'min_edge_ratio':float(er.min()),'max_edge_ratio':float(er.max()),'min_area_ratio':float(ar.min()),'max_area_ratio':float(ar.max()),'collapsed_triangles':int(np.count_nonzero(ar<=1e-6)),'counts':{k:len(v) for k,v in flags.items()},'flagged_indices':{k:v.tolist() for k,v in flags.items()},'affected_vertices':verts.tolist(),'affected_vertex_count':len(verts),'within_thresholds':not bool(len(verts))}


def summarize(samples):
    if not samples:raise ValueError('No hay poses')
    affected=set(); failing=[]
    for f,r in samples:
        affected.update(r['affected_vertices'])
        if not r['within_thresholds']:failing.append(f)
    return {'sample_count':len(samples),'failed_frames':failing,'affected_vertices':sorted(affected),'affected_vertex_count':len(affected),'within_thresholds':not failing,'collision_validated':False,'roblox_validated':False}
