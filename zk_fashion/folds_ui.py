"""Blender operator: sculpt a static copy along selected edges."""
import bpy, json
from .folds import fold

class ZK_OT_fold(bpy.types.Operator):
    bl_idname='zk.fashion_fold';bl_label='Esculpir pliegue (copia HIGH)';bl_options={'REGISTER','UNDO'}
    @classmethod
    def poll(cls,c):return c.object and c.object.type=='MESH' and c.mode=='OBJECT'
    def execute(self,c):
        obj=None;me=None
        try:
            o=c.object;s=c.scene.zk_fashion
            if o.modifiers or o.data.shape_keys or o.vertex_groups:raise ValueError('Usa una copia estática subdividida, sin modificadores, pesos ni shape keys.')
            if o.data.has_custom_normals:raise ValueError('Quita las normales personalizadas de la copia HIGH antes de esculpir.')
            if abs(o.matrix_world.to_3x3().determinant())<1e-9:raise ValueError('Transformación singular.')
            if o.matrix_world.to_3x3().determinant()<0:raise ValueError('Aplica escala negativa antes de esculpir.')
            o.data.calc_loop_triangles();v=[tuple(o.matrix_world@p.co) for p in o.data.vertices];f=[tuple(t.vertices) for t in o.data.loop_triangles]
            selected=[tuple(e.vertices) for e in o.data.edges if e.select]
            out,r=fold(v,f,selected,s.fold_radius,s.fold_depth,s.fold_kind,s.fold_protect)
            me=o.data.copy();inv=o.matrix_world.inverted()
            from mathutils import Vector
            for p,q in zip(me.vertices,out):p.co=inv@Vector(q)
            me.update();obj=bpy.data.objects.new(o.name+'_ZK_Fold',me);c.collection.objects.link(obj);obj.matrix_world=o.matrix_world.copy()
            obj['zk_fold_source']=o.name;obj['zk_fold_report']=json.dumps(r);obj['zk_fold_note']='Relieve geométrico estático. Sin simulación ni prueba de autocolisión. Original intacto.'
            from . import choose
            choose(c,obj);s.fold_report=f'{r["changed_vertices"]} vértices · {r["strength_applied"]*100:.0f}% intensidad · estiramiento {r["max_edge_stretch"]:.2f}x';self.report({'INFO'},s.fold_report);return {'FINISHED'}
        except Exception as e:
            if obj is not None:bpy.data.objects.remove(obj,do_unlink=True)
            if me is not None and me.users==0:bpy.data.meshes.remove(me)
            self.report({'ERROR'},str(e));return {'CANCELLED'}

CLASSES=(ZK_OT_fold,)
