import bpy,json,numpy as np
from mathutils import Vector
from .clearance_repair import repair,validate_change
from .clearance_ui import evaluated_mesh
from .caging_ui import nearest,check_contacts,signature
from .fit_ui import mesh_coords

class ZK_OT_clearance_repair(bpy.types.Operator):
    bl_idname='zk.clearance_repair';bl_label='Corregir penetraciones (copia experimental)';bl_options={'REGISTER','UNDO'}
    def execute(self,c):
        s=c.scene.zk_fashion;o=c.object;clone=None;mesh=None
        try:
            if c.mode!='OBJECT' or not o or o.type!='MESH' or o.modifiers or o.data.shape_keys or o.parent or o.constraints or o.animation_data or o.data.has_custom_normals or o.vertex_groups:raise ValueError('Prenda estática antes del rigging, sin modificadores ni normales personalizadas')
            if o.matrix_world.to_3x3().determinant()<=1e-12:raise ValueError('Transformación singular o invertida')
            refs={k:r for k,r in [('body',s.clearance_body),('inner',s.clearance_inner),('outer',s.clearance_outer)] if r}
            if 'body' not in refs or o in refs.values() or len(set(refs.values()))!=len(refs):raise ValueError('Cuerpo obligatorio y referencias distintas')
            dg=c.evaluated_depsgraph_get();data={}
            for k,r in refs.items():
                rv,rf=evaluated_mesh(r,dg)
                if k!='body':check_contacts(rv,rf)
                data[k]=(rv,rf)
            o.data.calc_loop_triangles();f=np.array([tuple(t.vertices) for t in o.data.loop_triangles],int);p=mesh_coords(o)
            args=(data,nearest,s.clearance_tolerance/100,s.clearance_repair_move/100,s.clearance_repair_ratio)
            q,r=repair(p,f,*args);r.update({'garment':o.name,'native_copy_created':False,'official_validation':False})
            if r['accepted']:
                mesh=o.data.copy();inv=o.matrix_world.inverted()
                for v,pos in zip(mesh.vertices,q):v.co=inv@Vector(pos.tolist())
                mesh.update();clone=o.copy();clone.data=mesh;clone.name=o.name+'_ZK_CLEARANCE';c.collection.objects.link(clone);c.view_layer.update()
                mesh.calc_loop_triangles()
                actual_f=np.array([tuple(t.vertices) for t in mesh.loop_triangles],int)
                if not np.array_equal(actual_f,f):raise ValueError('Triangulación cambió; triangula primero la prenda')
                actual=validate_change(p,mesh_coords(clone),actual_f,*args)
                if not actual['accepted'] or signature(mesh)!=signature(o.data):raise ValueError('Copia almacenada rechazada por control geométrico o UV')
                r.update(native_copy_created=True,actual=actual,copy=clone.name)
            text=bpy.data.texts.get('ZK_ReparacionHolgura.json') or bpy.data.texts.new('ZK_ReparacionHolgura.json');text.clear();text.write(json.dumps(r,indent=2,ensure_ascii=False,allow_nan=False))
            s.clearance_report=f"Cuerpo: {r['before']['body']} → {r['after']['body']} alertas · {r['reason']}"
            if clone:
                for obj in c.selected_objects:obj.select_set(False)
                clone.select_set(True);c.view_layer.objects.active=clone
            self.report({'INFO' if clone else 'WARNING'},s.clearance_report);return {'FINISHED'} if clone else {'CANCELLED'}
        except Exception as e:
            if clone is not None:bpy.data.objects.remove(clone,do_unlink=True)
            if mesh is not None and mesh.users==0:bpy.data.meshes.remove(mesh)
            s.clearance_report=str(e);self.report({'ERROR'},str(e));return {'CANCELLED'}
CLASSES=(ZK_OT_clearance_repair,)
