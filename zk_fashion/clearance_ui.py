import bpy,json,numpy as np
from .clearance import audit
from .caging_ui import nearest,check_contacts

def evaluated_mesh(obj,dg):
    if obj.type!='MESH': raise ValueError('Referencia debe ser una malla')
    ev=obj.evaluated_get(dg);m=ev.to_mesh()
    try:
        if not m or len(m.vertices)>100000: raise ValueError('Malla inválida o demasiado densa')
        m.calc_loop_triangles()
        return np.array([tuple(ev.matrix_world@v.co) for v in m.vertices],float),np.array([tuple(t.vertices) for t in m.loop_triangles],int)
    finally:ev.to_mesh_clear()

class ZK_OT_clearance(bpy.types.Operator):
    bl_idname='zk.clearance_audit';bl_label='Auditar penetraciones y cobertura';bl_options={'REGISTER'}
    def execute(self,c):
        s=c.scene.zk_fashion;o=c.object
        try:
            if c.mode!='OBJECT' or not o or o.type!='MESH':raise ValueError('Selecciona prenda en Object Mode')
            refs={k:r for k,r in [('body',s.clearance_body),('inner',s.clearance_inner),('outer',s.clearance_outer)] if r}
            if o in refs.values() or len(set(refs.values()))!=len(refs):raise ValueError('Referencias distintas de la prenda y entre sí')
            dg=c.evaluated_depsgraph_get();v,f=evaluated_mesh(o,dg);data={}
            for k,r in refs.items():
                rv,rf=evaluated_mesh(r,dg)
                # Closed components may intentionally overlap on bodies; require
                # nonadjacent-contact-free cage meshes before classifying them.
                if k!='body':check_contacts(rv,rf)
                data[k]=(rv,rf)
            result=audit(v,f,data,nearest,s.clearance_tolerance/100)
            result.update({'garment':o.name,'frame':c.scene.frame_current+c.scene.frame_subframe,'coordinate_space':'evaluated_world','objects':{k:r.name for k,r in refs.items()},'official_validation':False,'indices':'evaluated mesh, not necessarily base mesh'})
            text=bpy.data.texts.get('ZK_Holgura.json') or bpy.data.texts.new('ZK_Holgura.json');text.clear();text.write(json.dumps(result,indent=2,ensure_ascii=False,allow_nan=False))
            s.clearance_report=' · '.join(f"{k}: {r['failed_samples']} alertas" for k,r in result['references'].items())
            self.report({'INFO' if result['within_sampled_clearance'] else 'WARNING'},s.clearance_report);return {'FINISHED'}
        except Exception as e:
            s.clearance_report=str(e);self.report({'ERROR'},str(e));return {'CANCELLED'}
CLASSES=(ZK_OT_clearance,)
