import bpy,numpy as np
from mathutils import Vector
from mathutils.bvhtree import BVHTree
from .fit_ui import static,mesh_coords,publish
from .fit import edge_guard
from .landmark_fit import deform

PREFIX='ZK_FIT_'

def markers(o):
    groups={g.index:g.name for g in o.vertex_groups if g.name.startswith(PREFIX)}
    result={n:[] for n in groups.values()}
    for v in o.data.vertices:
        for g in v.groups:
            if g.group in groups and g.weight>0:
                result[groups[g.group]].append(tuple(o.matrix_world @ v.co))
    if any(len(v)!=1 for v in result.values()):raise ValueError('Cada grupo ZK_FIT_ debe contener exactamente un vértice con peso positivo')
    return {k:v[0] for k,v in result.items()}

def proximity(o, points, fraction):
    coords=mesh_coords(o);o.data.calc_loop_triangles();tris=[tuple(t.vertices) for t in o.data.loop_triangles]
    if not tris or len(tris)>200000:raise ValueError('Referencia sin triángulos o demasiado densa')
    diag=float(np.linalg.norm(np.ptp(coords,axis=0)))
    if diag<=1e-9:raise ValueError('Referencia sin dimensiones')
    tree=BVHTree.FromPolygons(coords.tolist(),tris,all_triangles=True)
    hits=[tree.find_nearest(v.tolist(),diag*fraction) for v in points]
    if any(h[2] is None for h in hits):raise ValueError('Prenda demasiado alejada de la superficie de referencia')
    return max(float(h[3]) for h in hits)

class ZK_OT_fit_landmarks(bpy.types.Operator):
    bl_idname='zk.fit_landmarks';bl_label='Adaptar con marcadores (topologías distintas)';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        clone=None;mesh=None
        try:
            s=c.scene.zk_fashion;o=c.object;a=s.fit_source;b=s.fit_target
            if c.mode!='OBJECT' or not all(static(x) for x in (o,a,b)) or len({o,a,b})!=3:raise ValueError('Selecciona tres mallas estáticas distintas en Object Mode')
            if o.vertex_groups or o.data.has_custom_normals or o.parent or o.constraints or o.animation_data:raise ValueError('Prenda sin pesos, normales personalizadas, padre, restricciones ni animación')
            if max(len(x.data.vertices) for x in (o,a,b))>100000:raise ValueError('Límite: 100.000 vértices por objeto')
            ma,mb=markers(a),markers(b)
            if set(ma)!=set(mb):raise ValueError('Los nombres ZK_FIT_ deben coincidir en ambos cuerpos')
            keys=sorted(ma);p=mesh_coords(o);dist=proximity(a,p,s.fit_distance/100)
            q,r=deform(p,[ma[k] for k in keys],[mb[k] for k in keys],s.fit_edge_limit,s.fit_landmark_coverage/100)
            edges=[tuple(e.vertices) for e in o.data.edges];guard=edge_guard(p,q,edges,s.fit_edge_limit)
            if not guard['accepted']:raise ValueError('Deformación de aristas fuera de límite')
            dst_dist=proximity(b,q,s.fit_distance/100)
            mesh=o.data.copy();inv=o.matrix_world.inverted()
            for v,co in zip(mesh.vertices,q):v.co=inv @ Vector(co.tolist())
            mesh.update();clone=o.copy();clone.data=mesh;clone.name=o.name+'_ZK_LANDMARK_FIT';c.collection.objects.link(clone);c.view_layer.update()
            actual=mesh_coords(clone)
            if not edge_guard(p,actual,edges,s.fit_edge_limit)['accepted']:raise ValueError('Copia fuera de límite')
            proximity(b,actual,s.fit_distance/100)
            r.update({'source':a.name,'target':b.name,'garment':o.name,'source_vertices':len(a.data.vertices),'target_vertices':len(b.data.vertices),'marker_names':keys,'edge_guard':guard,'max_source_surface_distance':dist,'max_target_surface_distance':dst_dist,'native_copy_created':True,'message':'Candidato por marcadores: revisa colisiones, pesos y jaulas.'})
            publish(c,r)
            for obj in c.selected_objects:obj.select_set(False)
            clone.select_set(True);c.view_layer.objects.active=clone
            self.report({'INFO'},r['message']);return {'FINISHED'}
        except Exception as ex:
            if clone is not None:bpy.data.objects.remove(clone,do_unlink=True)
            if mesh is not None and mesh.users==0:bpy.data.meshes.remove(mesh)
            s=c.scene.zk_fashion;s.fit_report=str(ex);self.report({'ERROR'},str(ex));return {'CANCELLED'}

CLASSES=(ZK_OT_fit_landmarks,)
