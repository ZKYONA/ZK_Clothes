import bpy,json,numpy as np
from mathutils.bvhtree import BVHTree
from mathutils import Vector
from .fit import transfer,edge_guard

def mesh_coords(o):
    return np.array([tuple(o.matrix_world @ v.co) for v in o.data.vertices],dtype=float)

def static(o):
    return o and o.type=='MESH' and not o.modifiers and not o.data.shape_keys

def publish(c,r):
    t=bpy.data.texts.get('ZK_Ajuste.json') or bpy.data.texts.new('ZK_Ajuste.json');t.clear();t.write(json.dumps(r,indent=2,ensure_ascii=False))
    c.scene.zk_fashion.fit_report=r['message']

class ZK_OT_fit(bpy.types.Operator):
    bl_idname='zk.fit_reference';bl_label='Adaptar prenda a referencia (copia)';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        clone=None;mesh=None
        try:
            s=c.scene.zk_fashion;o=c.object;a=s.fit_source;b=s.fit_target
            if c.mode!='OBJECT' or not all(static(x) for x in (o,a,b)) or len({o,a,b})!=3: raise ValueError('Selecciona prenda y dos referencias estáticas distintas en Object Mode')
            if o.vertex_groups or o.data.has_custom_normals or o.parent or o.constraints or o.animation_data: raise ValueError('Prenda estática sin pesos, normales personalizadas, padre, restricciones ni animación')
            if len(a.data.vertices)!=len(b.data.vertices) or [tuple(p.vertices) for p in a.data.polygons]!=[tuple(p.vertices) for p in b.data.polygons]: raise ValueError('Cuerpos: misma topología e índices de vértice obligatorios')
            if max(len(x.data.vertices) for x in (o,a,b))>100000: raise ValueError('Límite: 100.000 vértices por objeto')
            a.data.calc_loop_triangles();tri=[tuple(t.vertices) for t in a.data.loop_triangles]
            if not tri or len(tri)>200000: raise ValueError('Referencia sin triángulos o demasiado densa')
            p=mesh_coords(o);src=mesh_coords(a);dst=mesh_coords(b)
            diagonal=float(np.linalg.norm(np.ptp(src,axis=0)))
            if diagonal<=1e-9: raise ValueError('Referencia sin dimensiones')
            tree=BVHTree.FromPolygons(src.tolist(),tri,all_triangles=True)
            limit=diagonal*s.fit_distance/100
            hits=[tree.find_nearest(v.tolist(),limit) for v in p]
            if any(h[2] is None for h in hits): raise ValueError('Hay vértices fuera del radio de búsqueda; revisa alineación y escala')
            q=transfer(p,src,dst,tri,[h[2] for h in hits],s.fit_scale_normal)
            edges=[tuple(e.vertices) for e in o.data.edges]
            r=edge_guard(p,q,edges,s.fit_edge_limit)
            r.update({'source':a.name,'target':b.name,'garment':o.name,'vertices':len(p),'reference_triangles':len(tri),'max_binding_distance':max(float(h[3]) for h in hits),'native_copy_created':False,'collision_validated':False,'message':'Ajuste rechazado: deformación de aristas fuera de límite' if not r['accepted'] else 'Ajuste candidato; requiere revisión de colisiones'})
            if not r['accepted']:publish(c,r);self.report({'WARNING'},r['message']);return {'CANCELLED'}
            mesh=o.data.copy();inv=o.matrix_world.inverted()
            for v,co in zip(mesh.vertices,q):v.co=inv @ Vector(co.tolist())
            mesh.update();clone=o.copy();clone.data=mesh;clone.name=o.name+'_ZK_FIT';c.collection.objects.link(clone)
            c.view_layer.update()
            actual=edge_guard(p,mesh_coords(clone),edges,s.fit_edge_limit)
            if not actual['accepted']:raise ValueError('La copia real no supera el control de aristas')
            r['native_copy_created']=True;r['actual_edge_guard']=actual;publish(c,r)
            for obj in c.selected_objects:obj.select_set(False)
            clone.select_set(True);c.view_layer.objects.active=clone
            self.report({'INFO'},'Copia adaptada; revisa cruces y colisiones antes de exportar');return {'FINISHED'}
        except Exception as ex:
            if clone is not None:bpy.data.objects.remove(clone,do_unlink=True)
            if mesh is not None and mesh.users==0:bpy.data.meshes.remove(mesh)
            c.scene.zk_fashion.fit_report=str(ex);self.report({'ERROR'},str(ex));return {'CANCELLED'}

CLASSES=(ZK_OT_fit,)
